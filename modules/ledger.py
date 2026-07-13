from datetime import datetime, timezone

from database.init_db import get_connection
from modules.performance_monitor import get_cpu_usage, get_memory_usage


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def row_to_dict(row):
    return dict(row) if row is not None else None


def fetch_all(query, params=()):
    with get_connection() as conn:
        return [dict(row) for row in conn.execute(query, params).fetchall()]


def fetch_one(query, params=()):
    with get_connection() as conn:
        return row_to_dict(conn.execute(query, params).fetchone())


def execute(query, params=()):
    with get_connection() as conn:
        cur = conn.execute(query, params)
        conn.commit()
        return cur.lastrowid


def insert_authentication_request(device_id, timestamp, submitted_hash, previous_hash, status, reason, latency_ms):
    execute(
        """
        INSERT INTO authentication_requests
        (device_id, timestamp, submitted_hash, previous_hash, request_status, reason, latency_ms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (device_id, timestamp, submitted_hash, previous_hash, status, reason, latency_ms, now_iso()),
    )


def insert_ledger_record(device_id, previous_hash, current_hash, timestamp, status):
    execute(
        """
        INSERT INTO authentication_ledger
        (device_id, previous_hash, current_hash, timestamp, authentication_status, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (device_id, previous_hash, current_hash, timestamp, status, now_iso()),
    )


def log_event(event_type, device_id, description):
    execute(
        "INSERT INTO system_logs (event_type, device_id, description, created_at) VALUES (?, ?, ?, ?)",
        (event_type, device_id, description, now_iso()),
    )


def create_alert(device_id, alert_type, severity, description):
    execute(
        "INSERT INTO alerts (device_id, alert_type, severity, description, created_at) VALUES (?, ?, ?, ?, ?)",
        (device_id, alert_type, severity, description, now_iso()),
    )


def record_metric(test_case, latency_ms, result):
    execute(
        """
        INSERT INTO metrics (test_case, latency_ms, cpu_usage, memory_usage, result, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (test_case, latency_ms, get_cpu_usage(), get_memory_usage(), result, now_iso()),
    )

