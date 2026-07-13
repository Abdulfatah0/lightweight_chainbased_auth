import os
import sqlite3
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import DATABASE_DIR, DATABASE_PATH


SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL UNIQUE,
    device_name TEXT NOT NULL,
    device_role TEXT NOT NULL DEFAULT 'sensor',
    service_zone TEXT NOT NULL DEFAULT 'local-lab',
    secret_key TEXT NOT NULL,
    registered_at TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    last_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS authentication_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    submitted_hash TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    request_status TEXT NOT NULL,
    reason TEXT NOT NULL,
    latency_ms REAL NOT NULL,
    source_ip TEXT DEFAULT 'local',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS authentication_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    previous_hash TEXT NOT NULL,
    current_hash TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    authentication_status TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS system_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    device_id TEXT,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT,
    alert_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    test_case TEXT NOT NULL,
    latency_ms REAL NOT NULL,
    cpu_usage REAL,
    memory_usage REAL,
    result TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS admin_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active',
    two_factor_enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    last_login_at TEXT
);
"""

MIGRATIONS = {
    "devices": {
        "device_role": "ALTER TABLE devices ADD COLUMN device_role TEXT NOT NULL DEFAULT 'sensor'",
        "service_zone": "ALTER TABLE devices ADD COLUMN service_zone TEXT NOT NULL DEFAULT 'local-lab'",
    },
    "authentication_requests": {
        "source_ip": "ALTER TABLE authentication_requests ADD COLUMN source_ip TEXT DEFAULT 'local'",
    },
    "admin_users": {
        "two_factor_enabled": "ALTER TABLE admin_users ADD COLUMN two_factor_enabled INTEGER NOT NULL DEFAULT 1",
    },
}


def get_connection():
    os.makedirs(DATABASE_DIR, exist_ok=True)
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        for table, columns in MIGRATIONS.items():
            existing = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
            for column, statement in columns.items():
                if column not in existing:
                    conn.execute(statement)
        conn.commit()


if __name__ == "__main__":
    init_database()
    print(f"Database ready: {DATABASE_PATH}")
