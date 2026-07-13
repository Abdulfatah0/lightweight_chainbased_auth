import random
import time
from functools import wraps

from flask import jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import (
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_ADMIN_ROLE,
    DEFAULT_ADMIN_USERNAME,
    LOCAL_API_KEY,
    TWO_FACTOR_ENABLED,
    TWO_FACTOR_EXPIRY_SECONDS,
)
from modules.ledger import execute, fetch_one, log_event, now_iso


ROLE_PERMISSIONS = {
    "security_admin": {"dashboard", "register", "authenticate", "devices", "logs", "alerts", "metrics", "settings"},
    "operator": {"dashboard", "authenticate", "devices", "logs", "metrics"},
    "auditor": {"dashboard", "devices", "logs", "alerts", "metrics"},
}


def seed_default_admin():
    existing = fetch_one("SELECT * FROM admin_users WHERE username = ?", (DEFAULT_ADMIN_USERNAME,))
    if existing:
        return
    execute(
        """
        INSERT INTO admin_users (username, password_hash, role, status, two_factor_enabled, created_at, last_login_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            DEFAULT_ADMIN_USERNAME,
            generate_password_hash(DEFAULT_ADMIN_PASSWORD),
            DEFAULT_ADMIN_ROLE,
            "active",
            1 if TWO_FACTOR_ENABLED else 0,
            now_iso(),
            None,
        ),
    )
    log_event("ADMIN_SEEDED", DEFAULT_ADMIN_USERNAME, "Default security administrator account created with local 2FA enabled.")


def authenticate_admin(username, password):
    user = fetch_one("SELECT * FROM admin_users WHERE username = ? AND status = 'active'", (username,))
    if not user or not check_password_hash(user["password_hash"], password):
        log_event("ADMIN_LOGIN_FAILED", username, "Invalid administrator login attempt.")
        return None
    return user


def generate_two_factor_code(user):
    code = f"{random.SystemRandom().randint(0, 999999):06d}"
    session["pending_admin_id"] = user["id"]
    session["pending_admin_role"] = user["role"]
    session["pending_admin_username"] = user["username"]
    session["pending_2fa_code"] = code
    session["pending_2fa_expires"] = int(time.time()) + TWO_FACTOR_EXPIRY_SECONDS
    log_event("ADMIN_2FA_ISSUED", user["username"], "Local two-factor code issued for administrator login.")
    return code


def verify_two_factor_code(code):
    expected = session.get("pending_2fa_code")
    expires = session.get("pending_2fa_expires", 0)
    admin_id = session.get("pending_admin_id")
    if not expected or not admin_id or int(time.time()) > int(expires):
        return None
    if str(code).strip() != str(expected):
        username = session.get("pending_admin_username")
        log_event("ADMIN_2FA_FAILED", username, "Invalid local two-factor code submitted.")
        return None
    user = fetch_one("SELECT * FROM admin_users WHERE id = ? AND status = 'active'", (admin_id,))
    if not user:
        return None
    session.clear()
    session["admin_id"] = user["id"]
    session["admin_role"] = user["role"]
    execute("UPDATE admin_users SET last_login_at = ? WHERE id = ?", (now_iso(), user["id"]))
    log_event("ADMIN_LOGIN_SUCCESS", user["username"], f"Administrator completed password and 2FA login as {user['role']}.")
    return user


def complete_login_without_2fa(user):
    session.clear()
    session["admin_id"] = user["id"]
    session["admin_role"] = user["role"]
    execute("UPDATE admin_users SET last_login_at = ? WHERE id = ?", (now_iso(), user["id"]))
    log_event("ADMIN_LOGIN_SUCCESS", user["username"], f"Administrator logged in with role {user['role']}.")


def current_admin():
    admin_id = session.get("admin_id")
    if not admin_id:
        return None
    return fetch_one("SELECT id, username, role, status, last_login_at FROM admin_users WHERE id = ?", (admin_id,))


def can_access(user, permission):
    if not user:
        return False
    return permission in ROLE_PERMISSIONS.get(user["role"], set())


def login_required(permission):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_admin()
            if not user:
                return redirect(url_for("login", next=request.path))
            if not can_access(user, permission):
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def api_key_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        supplied = request.headers.get("X-Gateway-Key") or request.args.get("api_key")
        if supplied != LOCAL_API_KEY:
            return jsonify({"ok": False, "reason": "Missing or invalid local gateway API key"}), 403
        return view(*args, **kwargs)

    return wrapped
