import hashlib
import os


def hash_password(password):
    """
    Convert a plain-text password into a secure salted hash.
    Uses PBKDF2 HMAC SHA-256 with 100,000 iterations.
    """
    if not password:
        return ""

    salt = os.urandom(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100_000
    )
    return f"{salt.hex()}:{derived.hex()}"


def verify_password(password, stored_hash):
    """
    Verify a password against stored hash.
    Supports seamless fallback and upgrade for legacy plaintext records.
    """
    if not password or not stored_hash:
        return False

    # Check for salted format: salt:hash
    if ":" in stored_hash:
        try:
            salt_hex, hash_hex = stored_hash.split(":", 1)
            salt = bytes.fromhex(salt_hex)
            stored_bytes = bytes.fromhex(hash_hex)
            derived = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt,
                100_000
            )
            return derived == stored_bytes
        except Exception:
            return False

    # Backward compatibility fallback for legacy plaintext passwords
    return password == stored_hash
