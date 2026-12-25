"""External fingerprint machine simulator for testing Odoo REST push API.

Usage:
    python simulate_fingerprint.py --url http://localhost:8069 --sn FP-LOBBY-01 --key <API_KEY> --bio 101
    python simulate_fingerprint.py --url http://localhost:8069 --sn FP-LOBBY-01 --key <API_KEY> --batch-demo --bio 101
"""

import argparse
import json
import urllib.request
import urllib.error


def post_json(url, api_key, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": api_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"HTTP {resp.status}: {resp.read().decode('utf-8')}")
    except urllib.error.HTTPError as exc:
        print(f"HTTP {exc.code}: {exc.read().decode('utf-8')}")


def main():
    parser = argparse.ArgumentParser(description="Simulate fingerprint machine pushes to Odoo 20")
    parser.add_argument("--url", default="http://localhost:8069", help="Odoo base URL")
    parser.add_argument("--sn", required=True, help="Device Serial Number")
    parser.add_argument("--key", required=True, help="Device X-Device-Key API Key")
    parser.add_argument("--bio", required=True, help="Employee Fingerprint / Biometric ID")
    parser.add_argument("--time", default="", help="Timestamp (YYYY-MM-DD HH:MM:SS in WIB or ISO-8601)")
    parser.add_argument("--type", default="auto", choices=["auto", "in", "out"], help="Punch type")
    parser.add_argument("--batch-demo", action="store_true", help="Send a 4-scan demo batch (in, double-tap, out, unmatched)")
    args = parser.parse_args()

    if args.batch_demo:
        endpoint = f"{args.url.rstrip('/')}/api/v1/attendance/fingerprint/batch"
        payload = {
            "device_sn": args.sn,
            "logs": [
                {"biometric_id": args.bio, "timestamp": "2026-12-25 08:10:00", "punch_type": "auto"},
                {"biometric_id": args.bio, "timestamp": "2026-12-25 08:11:00", "punch_type": "auto"},
                {"biometric_id": args.bio, "timestamp": "2026-12-25 18:10:00", "punch_type": "auto"},
                {"biometric_id": "UNKNOWN-999", "timestamp": "2026-12-25 09:00:00", "punch_type": "auto"},
            ],
        }
    else:
        endpoint = f"{args.url.rstrip('/')}/api/v1/attendance/fingerprint/push"
        payload = {
            "device_sn": args.sn,
            "biometric_id": args.bio,
            "timestamp": args.time,
            "punch_type": args.type,
        }

    post_json(endpoint, args.key, payload)


if __name__ == "__main__":
    main()
