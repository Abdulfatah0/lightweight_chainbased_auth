import time
from datetime import datetime, timezone

from config import FRESHNESS_WINDOW_SECONDS
from modules.hash_chain import generate_auth_hash, generate_ledger_hash
from modules.impersonation_detector import raise_security_alert
from modules.ledger import (
    fetch_one,
    insert_authentication_request,
    insert_ledger_record,
    log_event,
    record_metric,
)


def parse_timestamp(value):
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(cleaned)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def is_fresh(timestamp):
    parsed = parse_timestamp(timestamp)
    if parsed is None:
        return False, None
    age = abs((datetime.now(timezone.utc) - parsed).total_seconds())
    return age <= FRESHNESS_WINDOW_SECONDS, age


def authenticate_device(device_id, timestamp, submitted_hash, previous_hash, test_case="manual"):
    started = time.perf_counter()
    status = "denied"
    reason = "Unknown error"
    current_hash = None

    device = fetch_one("SELECT * FROM devices WHERE device_id = ?", (device_id,))
    if device is None:
        reason = "Unregistered device ID"
        raise_security_alert(device_id, "UNREGISTERED_DEVICE", reason)
    else:
        fresh, age = is_fresh(timestamp)
        if not fresh:
            reason = "Expired or invalid timestamp"
            raise_security_alert(device_id, "EXPIRED_TIMESTAMP", f"{reason}. Age: {age if age is not None else 'invalid'} seconds.")
        elif previous_hash != device["last_hash"]:
            reason = "Replay attack or hash-chain mismatch detected"
            raise_security_alert(device_id, "REPLAY_ATTACK", reason)
        else:
            expected_hash = generate_auth_hash(device_id, device["secret_key"], timestamp, previous_hash)
            if submitted_hash != expected_hash:
                reason = "Forged hash or wrong secret key"
                raise_security_alert(device_id, "FORGED_HASH", reason)
            else:
                status = "granted"
                reason = "Access granted"
                current_hash = generate_ledger_hash(device_id, submitted_hash, timestamp, previous_hash)

    latency_ms = round((time.perf_counter() - started) * 1000, 3)
    insert_authentication_request(device_id, timestamp, submitted_hash, previous_hash, status, reason, latency_ms)

    if status == "granted":
        insert_ledger_record(device_id, previous_hash, current_hash, timestamp, "success")
        from modules.ledger import execute

        execute("UPDATE devices SET last_hash = ? WHERE device_id = ?", (current_hash, device_id))
        log_event("AUTH_SUCCESS", device_id, "Authentication accepted and hash-chain ledger updated.")
    else:
        log_event("AUTH_FAILED", device_id, reason)

    record_metric(test_case, latency_ms, status)
    return {
        "access": "granted" if status == "granted" else "denied",
        "status": status,
        "reason": reason,
        "latency_ms": latency_ms,
        "current_hash": current_hash,
    }

