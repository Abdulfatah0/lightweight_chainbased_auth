from datetime import datetime, timezone

from modules.gateway_validator import authenticate_device
from modules.hash_chain import generate_auth_hash
from modules.ledger import fetch_one
from tests.conftest import reset_database


def test_unregistered_device_is_denied_and_alerted():
    reset_database()
    timestamp = datetime.now(timezone.utc).isoformat()
    submitted_hash = generate_auth_hash("DEV-UNKNOWN", "secret", timestamp, "GENESIS")
    result = authenticate_device("DEV-UNKNOWN", timestamp, submitted_hash, "GENESIS", "TC-02")
    alert_count = fetch_one("SELECT COUNT(*) AS count FROM alerts")["count"]
    assert result["access"] == "denied"
    assert alert_count == 1

