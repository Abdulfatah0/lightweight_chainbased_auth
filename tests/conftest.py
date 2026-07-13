import sys
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from database.init_db import get_connection, init_database


def reset_database():
    init_database()
    with get_connection() as conn:
        for table in (
            "devices",
            "authentication_requests",
            "authentication_ledger",
            "system_logs",
            "alerts",
            "metrics",
        ):
            conn.execute(f"DELETE FROM {table}")
        conn.commit()
