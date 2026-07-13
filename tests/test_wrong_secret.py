from datetime import datetime, timezone

from modules.device_registration import register_device
from modules.gateway_validator import authenticate_device
from modules.hash_chain import generate_auth_hash
from modules.ledger import fetch_one
from tests.conftest import reset_database


def test_wrong_secret_forged_hash_is_denied():
    reset_database()
    device = register_device("Forged Test Device")
    timestamp = datetime.now(timezone.utc).isoformat()
    forged_hash = generate_auth_hash(device["device_id"], "wrong-secret", timestamp, device["last_hash"])
    result = authenticate_device(device["device_id"], timestamp, forged_hash, device["last_hash"], "TC-03")
    alert = fetch_one("SELECT * FROM alerts ORDER BY id DESC LIMIT 1")
    assert result["access"] == "denied"
    assert "Impersonation" in alert["alert_type"]

