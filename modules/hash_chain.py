import hashlib

from config import INITIAL_PREVIOUS_HASH


def sha256_hex(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def generate_auth_hash(device_id, secret_key, timestamp, previous_hash):
    payload = f"{device_id}{secret_key}{timestamp}{previous_hash}"
    return sha256_hex(payload)


def generate_ledger_hash(device_id, submitted_hash, timestamp, previous_hash):
    payload = f"{device_id}{submitted_hash}{timestamp}{previous_hash}"
    return sha256_hex(payload)


def initial_hash():
    return INITIAL_PREVIOUS_HASH

