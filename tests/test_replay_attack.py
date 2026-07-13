from datetime import datetime, timezone

from modules.device_registration import register_device
from modules.gateway_validator import authenticate_device
from modules.hash_chain import generate_auth_hash
from tests.conftest import reset_database


def test_replay_attack_is_denied_after_chain_advances():
    reset_database()
    device = register_device("Replay Test Device")
    first_timestamp = datetime.now(timezone.utc).isoformat()
    first_hash = generate_auth_hash(device["device_id"], device["secret_key"], first_timestamp, device["last_hash"])
    first = authenticate_device(device["device_id"], first_timestamp, first_hash, device["last_hash"], "TC-05-first")
    replay_timestamp = datetime.now(timezone.utc).isoformat()
    replay_hash = generate_auth_hash(device["device_id"], device["secret_key"], replay_timestamp, device["last_hash"])
    replay = authenticate_device(device["device_id"], replay_timestamp, replay_hash, device["last_hash"], "TC-05-replay")
    assert first["access"] == "granted"
    assert replay["access"] == "denied"
    assert "replay" in replay["reason"].lower() or "chain" in replay["reason"].lower()

