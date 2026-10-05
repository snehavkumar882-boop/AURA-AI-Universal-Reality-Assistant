import hashlib
import os


# ============================================================
# AURA PASSWORD SECURITY
# ============================================================


def hash_password(password):
    """
    Convert a plain-text password into a secure hash.

    The actual password is never stored in the database.
    """

    salt = os.urandom(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100_000
    )

    return (
        salt.hex()
        + ":"
        + password_hash.hex()
    )


# ============================================================
# VERIFY PASSWORD
# ============================================================

def verify_password(
    password,
    stored_hash
):
    """
    Verify a password against the stored hash.
    """

    try:

        salt_hex, hash_hex = stored_hash.split(":")

        salt = bytes.fromhex(
            salt_hex
        )

        stored_password_hash = bytes.fromhex(
            hash_hex
        )

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            100_000
        )

        return password_hash == stored_password_hash

    except (
        ValueError,
        AttributeError
    ):

        return False


# ============================================================
# TEST
# ============================================================

if __name__ == "__main__":

    password = "AURA_test_password"

    hashed = hash_password(
        password
    )

    print(
        "Original password :",
        password
    )

    print(
        "Stored hash       :",
        hashed
    )

    print(
        "Correct password  :",
        verify_password(
            password,
            hashed
        )
    )

    print(
        "Wrong password    :",
        verify_password(
            "wrong_password",
            hashed
        )
    )