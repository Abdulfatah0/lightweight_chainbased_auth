# Lightweight Chain-Based Authentication Protocol for Resource-Constrained IoT Devices

Final-year project prototype for Abdulfatah Mwicha Gobu, admission number 192181.

This project implements a local Flask-based Gateway Validator for a lightweight, blockchain-inspired, hash-chain authentication protocol. Smartphones, browser clients, Postman, or Python scripts can simulate IoT devices over the same local Wi-Fi network. The system uses only local Flask, SQLite, SHA-256 hashing, and optional `psutil` metrics. It does not use cloud services, external APIs, public blockchains, mining, or internet-dependent services.

## Tools Used

- Python 3
- Flask
- SQLite
- `hashlib` for SHA-256
- `datetime` and `time` for freshness and latency checks
- `psutil` for CPU and memory metrics when installed
- HTML, CSS, and local JavaScript
- Pytest for automated test cases

## Folder Structure

```text
iot_chain_auth/
|-- app.py
|-- config.py
|-- requirements.txt
|-- README.md
|-- run.bat
|-- database/
|   |-- init_db.py
|   |-- auth_ledger.db
|-- modules/
|   |-- device_registration.py
|   |-- hash_chain.py
|   |-- gateway_validator.py
|   |-- ledger.py
|   |-- impersonation_detector.py
|   |-- performance_monitor.py
|   |-- test_clients.py
|-- templates/
|   |-- base.html
|   |-- dashboard.html
|   |-- register.html
|   |-- authenticate.html
|   |-- devices.html
|   |-- logs.html
|   |-- alerts.html
|   |-- metrics.html
|-- static/
|   |-- style.css
|   |-- script.js
|-- tests/
|   |-- test_valid_auth.py
|   |-- test_unregistered_device.py
|   |-- test_wrong_secret.py
|   |-- test_expired_timestamp.py
|   |-- test_replay_attack.py
```

## Install and Run

Open CMD or PowerShell in the `iot_chain_auth` folder.

```bat
python -m pip install -r requirements.txt
python database\init_db.py
python app.py
```

You can also run:

```bat
run.bat
```

Open the dashboard on the laptop:

```text
http://127.0.0.1:5000
```

The Flask server starts on:

```text
0.0.0.0:5000
```

That means other devices on the same Wi-Fi can access it through the laptop IP address.

## Find Laptop IP on Windows

Run:

```bat
ipconfig
```

Find the Wi-Fi adapter and copy the `IPv4 Address`, for example:

```text
192.168.1.25
```

From a phone on the same Wi-Fi, open:

```text
http://192.168.1.25:5000
```

If it does not open, allow Python through Windows Firewall for private networks.

## Demo Flow

1. Start the system with `python app.py`.
2. Open `/register`.
3. Enter a device name such as `Phone Sensor 01`.
4. Copy the generated `device_id`, `secret_key`, and `last_hash`.
5. Open `/authenticate`.
6. Enter the copied values. Leave the submitted hash blank and keep hash generation checked.
7. Submit the request and show `Access Granted`.
8. Open `/logs` to show the authentication record.
9. Open `/devices` to show that the device `last_hash` changed.
10. Submit an old previous hash, wrong key, expired timestamp, or unknown device ID.
11. Open `/alerts` to show replay, impersonation, expired timestamp, and unregistered-device detection.
12. Open `/metrics` to show latency, CPU, memory, success rate, and failure rate.

## Command-Line Test Clients

Start the Flask server first:

```bat
python app.py
```

In another CMD or PowerShell window, run:

```bat
python modules\test_clients.py valid
python modules\test_clients.py unregistered
python modules\test_clients.py wrong_secret
python modules\test_clients.py expired
python modules\test_clients.py replay
```

Each command prints the request sent, response received, access result, reason, and latency.

## Automated Tests

Run:

```bat
pytest
```

The tests cover:

- TC-01 valid authentication
- TC-02 unregistered device
- TC-03 wrong secret or forged hash
- TC-04 expired timestamp
- TC-05 replay attack

## API Endpoints

- `GET /`
- `GET /dashboard`
- `GET /register`
- `POST /register`
- `GET /authenticate`
- `POST /authenticate`
- `GET /devices`
- `GET /logs`
- `GET /alerts`
- `GET /metrics`
- `POST /api/register`
- `POST /api/authenticate`
- `GET /api/status`

Example API registration:

```json
{
  "device_name": "Phone Sensor 01"
}
```

Example API authentication:

```json
{
  "device_id": "DEV-ABC123",
  "timestamp": "2026-06-23T12:00:00+00:00",
  "previous_hash": "GENESIS",
  "submitted_hash": "sha256_output_here"
}
```

## Hash-Chain Authentication Process

During registration, the gateway creates a unique `device_id`, a random `secret_key`, and an initial `last_hash` value of `GENESIS`.

During authentication, the simulated IoT device sends:

```text
device_id
timestamp
submitted_hash
previous_hash
```

The gateway recomputes:

```text
SHA256(device_id + secret_key + timestamp + previous_hash)
```

Access is granted only when:

- the device exists,
- the timestamp is inside the freshness window,
- the submitted `previous_hash` matches the stored device `last_hash`,
- and the submitted hash matches the gateway-generated expected hash.

After a successful authentication, the gateway appends a new ledger record and updates the device `last_hash`. This makes later replay of the old hash chain state fail.

## Impersonation Detection

The system creates alerts when it detects:

- unregistered device IDs,
- forged hashes or wrong secrets,
- expired timestamps,
- replay attempts,
- hash-chain mismatches.

Alerts and system logs are visible in the admin dashboard.

## Why No External API Is Used

The proposal targets resource-constrained IoT authentication using a lightweight local gateway. This prototype keeps all computation and storage local:

- SQLite stores devices, logs, alerts, metrics, and ledger records.
- SHA-256 hashing is performed locally with Python `hashlib`.
- Browser and phone clients communicate only with the local Flask server.
- No public blockchain, mining, cloud API, or external authentication service is required.

## Proposal Objectives Satisfied

- Lightweight authentication: SHA-256 and SQLite avoid heavyweight consensus or cloud dependencies.
- Chain-based security: each successful authentication updates a per-device hash chain.
- Replay prevention: timestamp freshness and previous-hash validation reject reused requests.
- Gateway validation: Flask acts as the local gateway for phones, browsers, and scripts.
- Resource-constrained simulation: phones and browser clients only send simple JSON or form requests.
- Tamper-evident ledger: successful authentication entries are hash-linked through `previous_hash` and `current_hash`.
- Monitoring: dashboard, logs, alerts, and metrics support project defense demonstration.

## Troubleshooting

Install dependencies:

```bat
python -m pip install -r requirements.txt
```

Reinitialize the database:

```bat
python database\init_db.py
```

Check Python version:

```bat
python --version
```

Check whether Flask is running:

```bat
curl http://127.0.0.1:5000/api/status
```

Find laptop IP:

```bat
ipconfig
```

Allow local network access if phone cannot connect:

```text
Windows Security > Firewall & network protection > Allow an app through firewall > allow Python on Private networks
```

