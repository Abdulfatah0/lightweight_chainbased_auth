from datetime import datetime, timezone

from modules.device_registration import register_device
from modules.gateway_validator import authenticate_device
from modules.hash_chain import generate_auth_hash
from tests.conftest import reset_database


def test_valid_authentication_grants_access():
    reset_database()
    device = register_device("Valid Test Device")
    timestamp = datetime.now(timezone.utc).isoformat()
    submitted_hash = generate_auth_hash(device["device_id"], device["secret_key"], timestamp, device["last_hash"])
    result = authenticate_device(device["device_id"], timestamp, submitted_hash, device["last_hash"], "TC-01")
    assert result["access"] == "granted"

