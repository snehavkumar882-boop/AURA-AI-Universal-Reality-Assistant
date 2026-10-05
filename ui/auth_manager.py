from ui.auth_database import (
    create_user,
    get_user,
    username_exists,
    email_exists
)

from ui.auth_password import (
    hash_password,
    verify_password
)


# ============================================================
# AURA AUTHENTICATION MANAGER
# ============================================================


def register_user(
    name,
    username,
    email,
    password
):
    """
    Register a new AURA user.
    """

    name = name.strip()
    username = username.strip()
    email = email.strip().lower()

    if not name or not username or not email or not password:
        return False, "All fields are required."

    if username_exists(username):
        return False, "Username already exists."

    if email_exists(email):
        return False, "Email already exists."

    password_hash = hash_password(password)

    success = create_user(
        name=name,
        username=username,
        email=email,
        password_hash=password_hash
    )

    if not success:
        return False, "Unable to create account."

    return True, "Account created successfully."


# ============================================================
# LOGIN
# ============================================================


def login_user(
    username,
    password
):
    """
    Authenticate an existing AURA user.
    """

    username = username.strip()

    if not username or not password:
        return False, "Username and password are required."

    user = get_user(username)

    if user is None:
        return False, "Invalid username or password."

    if not verify_password(
        password,
        user["password_hash"]
    ):
        return False, "Invalid username or password."

    return True, user


# ============================================================
# GET USER
# ============================================================


def get_logged_in_user(username):
    """
    Retrieve a user by username.
    """

    return get_user(
        username.strip()
    )


# ============================================================
# TEST
# ============================================================


if __name__ == "__main__":

    print("AURA authentication manager: OK")