from datetime import datetime, timezone

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from config import DATABASE_PATH, FRESHNESS_WINDOW_SECONDS, SECRET_KEY
from database.init_db import init_database
from modules.admin_auth import (
    api_key_required,
    authenticate_admin,
    complete_login_without_2fa,
    current_admin,
    generate_two_factor_code,
    login_required,
    seed_default_admin,
    verify_two_factor_code,
)
from modules.device_registration import register_device
from modules.gateway_validator import authenticate_device
from modules.hash_chain import generate_auth_hash
from modules.ledger import fetch_all, fetch_one
from modules.performance_monitor import get_cpu_usage, get_disk_usage, get_memory_usage


app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
init_database()
seed_default_admin()


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def dashboard_stats():
    success = fetch_one("SELECT COUNT(*) AS count FROM authentication_requests WHERE request_status = 'granted'")["count"]
    failed = fetch_one("SELECT COUNT(*) AS count FROM authentication_requests WHERE request_status = 'denied'")["count"]
    ledger = fetch_one("SELECT COUNT(*) AS count FROM authentication_ledger")["count"]
    return {
        "devices": fetch_one("SELECT COUNT(*) AS count FROM devices")["count"],
        "success": success,
        "failed": failed,
        "alerts": fetch_one("SELECT COUNT(*) AS count FROM alerts")["count"],
        "impersonation": fetch_one("SELECT COUNT(*) AS count FROM alerts WHERE alert_type LIKE '%Impersonation%' OR alert_type LIKE '%Unregistered%'")["count"],
        "ledger": ledger,
        "avg_latency": fetch_one("SELECT ROUND(AVG(latency_ms), 3) AS avg FROM authentication_requests")["avg"] or 0,
        "cpu_usage": get_cpu_usage(),
        "memory_usage": get_memory_usage(),
        "disk_usage": get_disk_usage(),
        "total_auth": success + failed,
    }


def chart_series():
    rows = fetch_all(
        """
        SELECT substr(created_at, 1, 10) AS day,
               SUM(CASE WHEN request_status = 'granted' THEN 1 ELSE 0 END) AS success,
               SUM(CASE WHEN request_status = 'denied' THEN 1 ELSE 0 END) AS failed
        FROM authentication_requests
        GROUP BY day
        ORDER BY day DESC
        LIMIT 7
        """
    )
    rows = list(reversed(rows))
    if not rows:
        return {
            "labels": ["Day 1", "Day 2", "Day 3", "Day 4", "Day 5", "Day 6", "Day 7"],
            "success": [0, 0, 0, 0, 0, 0, 0],
            "failed": [0, 0, 0, 0, 0, 0, 0],
        }
    return {
        "labels": [row["day"] for row in rows],
        "success": [row["success"] or 0 for row in rows],
        "failed": [row["failed"] or 0 for row in rows],
    }


def success_rate(stats):
    total = stats["success"] + stats["failed"]
    return round((stats["success"] / total) * 100, 1) if total else 0


@app.context_processor
def inject_admin_context():
    return {"current_admin": current_admin(), "now": datetime.now().strftime("%I:%M:%S %p")}


@app.route("/")
def index():
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        user = authenticate_admin(request.form.get("username", ""), request.form.get("password", ""))
        if user:
            if user["two_factor_enabled"]:
                code = generate_two_factor_code(user)
                return redirect(url_for("verify_2fa", demo_code=code, next=request.args.get("next", url_for("dashboard"))))
            complete_login_without_2fa(user)
            return redirect(request.args.get("next") or url_for("dashboard"))
        error = "Invalid username or password"
    return render_template("login.html", error=error)


@app.route("/verify-2fa", methods=["GET", "POST"])
def verify_2fa():
    error = None
    demo_code = request.args.get("demo_code") or session.get("pending_2fa_code")
    if request.method == "POST":
        user = verify_two_factor_code(request.form.get("code", ""))
        if user:
            return redirect(request.args.get("next") or url_for("dashboard"))
        error = "Invalid or expired 2FA code"
    return render_template("verify_2fa.html", error=error, demo_code=demo_code)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required("dashboard")
def dashboard():
    stats = dashboard_stats()
    recent_logs = fetch_all("SELECT * FROM system_logs ORDER BY id DESC LIMIT 6")
    recent_alerts = fetch_all("SELECT * FROM alerts ORDER BY id DESC LIMIT 5")
    latest_requests = fetch_all("SELECT * FROM authentication_requests ORDER BY id DESC LIMIT 6")
    active_devices = fetch_all(
        """
        SELECT d.*, COUNT(ar.id) AS successful_auth, MAX(ar.created_at) AS last_seen
        FROM devices d
        LEFT JOIN authentication_requests ar ON ar.device_id = d.device_id AND ar.request_status = 'granted'
        GROUP BY d.id
        ORDER BY successful_auth DESC, d.id DESC
        LIMIT 5
        """
    )
    chain_tip = fetch_one("SELECT * FROM authentication_ledger ORDER BY id DESC LIMIT 1")
    return render_template(
        "dashboard.html",
        stats=stats,
        recent_logs=recent_logs,
        recent_alerts=recent_alerts,
        latest_requests=latest_requests,
        active_devices=active_devices,
        chain_tip=chain_tip,
        chart=chart_series(),
        success_rate=success_rate(stats),
    )


@app.route("/register", methods=["GET", "POST"])
@login_required("register")
def register():
    created = None
    if request.method == "POST":
        created = register_device(request.form.get("device_name"), request.form.get("device_role"), request.form.get("service_zone"))
    return render_template("register.html", created=created)


@app.route("/authenticate", methods=["GET", "POST"])
@login_required("authenticate")
def authenticate():
    devices = fetch_all("SELECT * FROM devices ORDER BY id DESC")
    result = None
    generated = None
    if request.method == "POST":
        device_id = request.form.get("device_id", "").strip()
        secret_key = request.form.get("secret_key", "").strip()
        timestamp = request.form.get("timestamp") or utc_now()
        previous_hash = request.form.get("previous_hash", "").strip()
        submitted_hash = request.form.get("submitted_hash", "").strip()
        if request.form.get("generate_hash") or not submitted_hash:
            submitted_hash = generate_auth_hash(device_id, secret_key, timestamp, previous_hash)
        result = authenticate_device(device_id, timestamp, submitted_hash, previous_hash, "web-form")
        generated = {"device_id": device_id, "timestamp": timestamp, "previous_hash": previous_hash, "submitted_hash": submitted_hash}
    return render_template("authenticate.html", devices=devices, result=result, generated=generated, now=utc_now())


@app.route("/devices")
@login_required("devices")
def devices():
    rows = fetch_all("SELECT * FROM devices ORDER BY id DESC")
    return render_template("devices.html", devices=rows)


@app.route("/logs")
@login_required("logs")
def logs():
    rows = fetch_all("SELECT * FROM system_logs ORDER BY id DESC")
    requests = fetch_all("SELECT * FROM authentication_requests ORDER BY id DESC")
    return render_template("logs.html", logs=rows, requests=requests)


@app.route("/alerts")
@login_required("alerts")
def alerts():
    rows = fetch_all("SELECT * FROM alerts ORDER BY id DESC")
    return render_template("alerts.html", alerts=rows)


@app.route("/metrics")
@login_required("metrics")
def metrics():
    rows = fetch_all("SELECT * FROM metrics ORDER BY id DESC")
    stats = dashboard_stats()
    total = stats["success"] + stats["failed"]
    success_value = round((stats["success"] / total) * 100, 2) if total else 0
    failure_rate = round((stats["failed"] / total) * 100, 2) if total else 0
    return render_template("metrics.html", metrics=rows, stats=stats, success_rate=success_value, failure_rate=failure_rate)


@app.route("/settings")
@login_required("settings")
def settings():
    return render_template("settings.html")


@app.route("/api/register", methods=["POST"])
@api_key_required
def api_register():
    data = request.get_json(silent=True) or request.form
    created = register_device(data.get("device_name", "Phone IoT Device"), data.get("device_role", "sensor"), data.get("service_zone", "local-lab"))
    return jsonify({"ok": True, "device": created})


@app.route("/api/authenticate", methods=["POST"])
def api_authenticate():
    data = request.get_json(silent=True) or request.form
    result = authenticate_device(
        data.get("device_id", ""),
        data.get("timestamp", ""),
        data.get("submitted_hash") or data.get("authentication_hash", ""),
        data.get("previous_hash", ""),
        data.get("test_case", "api"),
    )
    return jsonify(result), 200 if result["access"] == "granted" else 401


@app.route("/api/status")
@api_key_required
def api_status():
    return jsonify({"ok": True, "database": DATABASE_PATH, "freshness_window_seconds": FRESHNESS_WINDOW_SECONDS, "stats": dashboard_stats()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
