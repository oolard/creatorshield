"""
Creator identity management.
Generates and stores an Ed25519 keypair locally.
The public key is included in certificates as a verifiable creator identifier.
"""
import base64
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat, PublicFormat
)

ID_PATH = Path.home() / ".creatorshield" / "identity.json"


def load_or_create_identity(name: str = None, email: str = None) -> dict:
    if ID_PATH.exists():
        identity = json.loads(ID_PATH.read_text())
        # Update name/email if provided
        if name:
            identity["name"] = name
        if email:
            identity["email"] = email
        ID_PATH.write_text(json.dumps(identity, indent=2))
        return identity

    private_key = Ed25519PrivateKey.generate()
    pub_bytes = private_key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    priv_bytes = private_key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())

    identity = {
        "name": name or "Unknown Creator",
        "email": email or "",
        "public_key": base64.b64encode(pub_bytes).decode(),
        "private_key": base64.b64encode(priv_bytes).decode(),  # stored locally only
        "created_at": __import__("datetime").datetime.utcnow().isoformat(),
    }
    ID_PATH.parent.mkdir(parents=True, exist_ok=True)
    ID_PATH.write_text(json.dumps(identity, indent=2))
    ID_PATH.chmod(0o600)
    return identity


def sign_data(data: bytes, identity: dict) -> str:
    """Sign bytes with the creator's private key. Returns base64 signature."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    priv_bytes = base64.b64decode(identity["private_key"])
    private_key = Ed25519PrivateKey.from_private_bytes(priv_bytes)
    sig = private_key.sign(data)
    return base64.b64encode(sig).decode()


def verify_signature(data: bytes, signature_b64: str, public_key_b64: str) -> bool:
    """Verify a signature against a public key."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
    from cryptography.exceptions import InvalidSignature
    try:
        pub_bytes = base64.b64decode(public_key_b64)
        pub_key = Ed25519PublicKey.from_public_bytes(pub_bytes)
        pub_key.verify(base64.b64decode(signature_b64), data)
        return True
    except (InvalidSignature, Exception):
        return False


def get_identity() -> dict | None:
    if ID_PATH.exists():
        return json.loads(ID_PATH.read_text())
    return None
