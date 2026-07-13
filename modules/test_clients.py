import json
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:5000"
LOCAL_API_KEY = "local-gateway-api-key"


def sha256_hex(value):
    import hashlib

    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate_auth_hash(device_id, secret_key, timestamp, previous_hash):
    return sha256_hex(f"{device_id}{secret_key}{timestamp}{previous_hash}")


def post_json(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = Request(f"{BASE_URL}{path}", data=data, headers={"Content-Type": "application/json", "X-Gateway-Key": LOCAL_API_KEY}, method="POST")
    started = time.perf_counter()
    try:
        with urlopen(req, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
            status = response.status
    except HTTPError as exc:
        body = json.loads(exc.read().decode("utf-8"))
        status = exc.code
    latency = round((time.perf_counter() - started) * 1000, 3)
    return status, body, latency


def register_device(name):
    _, body, _ = post_json("/api/register", {"device_name": name, "device_role": "sensor", "service_zone": "test-lab"})
    return body["device"]


def send_auth(test_case, device_id, secret_key, previous_hash, timestamp=None, submitted_hash=None):
    timestamp = timestamp or datetime.now(timezone.utc).isoformat()
    submitted_hash = submitted_hash or generate_auth_hash(device_id, secret_key, timestamp, previous_hash)
    payload = {
        "test_case": test_case,
        "device_id": device_id,
        "timestamp": timestamp,
        "previous_hash": previous_hash,
        "submitted_hash": submitted_hash,
    }
    status, body, latency = post_json("/api/authenticate", payload)
    print("Request sent:")
    print(json.dumps(payload, indent=2))
    print("Response received:")
    print(json.dumps(body, indent=2))
    print(f"HTTP status: {status}")
    print(f"Access: {body.get('access', 'unknown')}")
    print(f"Reason: {body.get('reason', 'unknown')}")
    print(f"Client latency: {latency} ms")
    print(f"Gateway latency: {body.get('latency_ms', 'N/A')} ms")
    return body


def valid():
    device = register_device("TC-01 Phone Sensor")
    send_auth("TC-01 valid", device["device_id"], device["secret_key"], device["last_hash"])


def unregistered():
    timestamp = datetime.now(timezone.utc).isoformat()
    send_auth("TC-02 unregistered", "DEV-UNKNOWN", "bad-secret", "GENESIS", timestamp)


def wrong_secret():
    device = register_device("TC-03 Forged Sensor")
    timestamp = datetime.now(timezone.utc).isoformat()
    bad_hash = generate_auth_hash(device["device_id"], "wrong-secret", timestamp, device["last_hash"])
    send_auth("TC-03 wrong secret", device["device_id"], device["secret_key"], device["last_hash"], timestamp, bad_hash)


def expired():
    device = register_device("TC-04 Expired Sensor")
    old_time = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
    send_auth("TC-04 expired", device["device_id"], device["secret_key"], device["last_hash"], old_time)


def replay():
    device = register_device("TC-05 Replay Sensor")
    first = send_auth("TC-05 first valid", device["device_id"], device["secret_key"], device["last_hash"])
    old_previous = device["last_hash"]
    timestamp = datetime.now(timezone.utc).isoformat()
    old_hash = generate_auth_hash(device["device_id"], device["secret_key"], timestamp, old_previous)
    print("\nReplaying with the old previous_hash after the chain advanced:")
    send_auth("TC-05 replay", device["device_id"], device["secret_key"], old_previous, timestamp, old_hash)
    return first


COMMANDS = {
    "valid": valid,
    "unregistered": unregistered,
    "wrong_secret": wrong_secret,
    "expired": expired,
    "replay": replay,
}


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python modules/test_clients.py valid|unregistered|wrong_secret|expired|replay")
        sys.exit(1)
    COMMANDS[sys.argv[1]]()



