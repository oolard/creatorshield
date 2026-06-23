"""
OpenTimestamps integration — anchors SHA-256 digests to the Bitcoin blockchain.
Falls back to a Merkle-calendar proof that is later upgraded to on-chain proof.

OTS calendar API docs: https://opentimestamps.org
"""
import base64
import hashlib
import struct
import time
from pathlib import Path

import requests

# Public OTS calendar servers
CALENDARS = [
    "https://alice.btc.calendar.opentimestamps.org",
    "https://bob.btc.calendar.opentimestamps.org",
    "https://finney.calendar.opentimestamps.org",
]


def _digest_bytes(sha256_hex: str) -> bytes:
    return bytes.fromhex(sha256_hex)


def submit_to_calendar(sha256_hex: str) -> dict:
    """
    Submit a SHA-256 digest to OTS calendars.
    Returns {'proof_b64': str, 'servers': [str], 'submitted_at': float}
    or {'error': str} on failure.
    """
    digest = _digest_bytes(sha256_hex)
    proofs = []
    servers_ok = []

    for calendar in CALENDARS:
        try:
            url = f"{calendar}/digest"
            resp = requests.post(
                url,
                data=digest,
                headers={"Content-Type": "application/octet-stream"},
                timeout=10,
            )
            if resp.status_code == 200:
                proofs.append(resp.content)
                servers_ok.append(calendar)
        except requests.RequestException:
            continue

    if not proofs:
        return {"error": "All OTS calendars unreachable"}

    # Store the first proof (they'll all be upgraded to Bitcoin later)
    proof_b64 = base64.b64encode(proofs[0]).decode()
    return {
        "proof_b64": proof_b64,
        "servers": servers_ok,
        "submitted_at": time.time(),
    }


def verify_from_calendar(sha256_hex: str, proof_b64: str) -> dict:
    """
    Attempt to upgrade a pending OTS proof to a confirmed Bitcoin timestamp.
    Returns status dict.
    """
    digest = _digest_bytes(sha256_hex)
    proof_bytes = base64.b64decode(proof_b64)

    for calendar in CALENDARS:
        try:
            url = f"{calendar}/timestamp/{sha256_hex}"
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                return {
                    "status": "confirmed",
                    "calendar": calendar,
                    "timestamp_data": base64.b64encode(resp.content).decode(),
                }
        except requests.RequestException:
            continue

    return {"status": "pending", "note": "Bitcoin confirmation takes ~1 hour"}


def opentimestamps_status_url(sha256_hex: str) -> str:
    return f"https://opentimestamps.org/cgi-bin/stamp.cgi?sha256={sha256_hex}"
