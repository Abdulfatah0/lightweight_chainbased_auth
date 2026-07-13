from modules.ledger import create_alert, log_event


ALERT_TYPES = {
    "UNREGISTERED_DEVICE": ("Unregistered Device", "high"),
    "FORGED_HASH": ("Impersonation Attempt", "critical"),
    "REPLAY_ATTACK": ("Replay Attack", "high"),
    "EXPIRED_TIMESTAMP": ("Expired Timestamp", "medium"),
    "CHAIN_MISMATCH": ("Hash Chain Mismatch", "high"),
}


def raise_security_alert(device_id, code, description):
    alert_type, severity = ALERT_TYPES.get(code, ("Authentication Alert", "medium"))
    create_alert(device_id, alert_type, severity, description)
    log_event(code, device_id, description)

