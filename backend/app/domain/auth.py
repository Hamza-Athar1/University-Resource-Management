"""Pure-stdlib password hashing (PBKDF2-SHA256) and HMAC-signed session tokens."""

import hashlib
import hmac
import secrets

_ITERATIONS = 100_000


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a plain password with PBKDF2-HMAC-SHA256 and return 'salt$hex_digest'."""
    chosen_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        chosen_salt.encode("utf-8"),
        _ITERATIONS,
    ).hex()
    return f"{chosen_salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a candidate password against a stored 'salt$hex_digest' string."""
    if "$" not in stored_hash:
        return False
    salt, expected_digest = stored_hash.split("$", 1)
    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _ITERATIONS,
    ).hex()
    return hmac.compare_digest(candidate_digest, expected_digest)


def sign_user_id(user_id: int, secret: str) -> str:
    """Create an HMAC-SHA256 signed session token '<user_id>.<signature>'."""
    payload = str(user_id)
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def verify_signed_token(token: str, secret: str) -> int | None:
    """Verify an HMAC-signed token and return the integer user_id, or None if invalid."""
    if "." not in token:
        return None
    payload, provided_sig = token.rsplit(".", 1)
    expected_sig = hmac.new(
        secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None
    try:
        return int(payload)
    except ValueError:
        return None
