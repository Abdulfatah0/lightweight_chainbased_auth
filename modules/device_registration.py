import secrets
import uuid

from modules.hash_chain import initial_hash
from modules.ledger import execute, log_event, now_iso


ALLOWED_DEVICE_ROLES = {"sensor", "actuator", "camera-node", "gateway-client", "smart-lock", "environmental-node"}


def register_device(device_name, device_role="sensor", service_zone="local-lab"):
    clean_name = (device_name or "IoT Device").strip()
    clean_role = (device_role or "sensor").strip().lower()
    clean_zone = (service_zone or "local-lab").strip().lower()
    if clean_role not in ALLOWED_DEVICE_ROLES:
        clean_role = "sensor"
    device_id = f"DEV-{uuid.uuid4().hex[:4].upper()}"
    secret_key = secrets.token_hex(16)
    execute(
        """
        INSERT INTO devices (device_id, device_name, device_role, service_zone, secret_key, registered_at, status, last_hash)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (device_id, clean_name, clean_role, clean_zone, secret_key, now_iso(), "active", initial_hash()),
    )
    log_event("DEVICE_REGISTERED", device_id, f"Device '{clean_name}' registered as {clean_role} in {clean_zone}.")
    return {
        "device_id": device_id,
        "device_name": clean_name,
        "device_role": clean_role,
        "service_zone": clean_zone,
        "secret_key": secret_key,
        "last_hash": initial_hash(),
    }
