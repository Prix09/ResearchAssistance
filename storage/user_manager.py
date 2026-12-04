import hashlib
import hmac
import secrets
from uuid import uuid4
from storage.database import get_connection

HASH_ALGORITHM = "pbkdf2_sha256"
HASH_ITERATIONS = 600000

def hash_password(password):
    if not isinstance(password, str) or len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        HASH_ITERATIONS
    ).hex()

    return (
        f"{HASH_ALGORITHM}${HASH_ITERATIONS}"
        f"${salt}${password_hash}")

def verify_password(password, stored_hash):
    try:
        algorithm, iterations, salt, expected_hash = stored_hash.split("$")

        if algorithm != HASH_ALGORITHM:
            return False

        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations)
        ).hex()

        return hmac.compare_digest(
            calculated_hash,
            expected_hash)
    except (ValueError, TypeError, AttributeError):
        return False

def create_user(email, password):
    if not isinstance(email, str) or not email.strip():
        raise ValueError("Please enter a valid email address.")

    email = email.strip().lower()

    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise ValueError("Please enter a valid email address.")

    password_hash = hash_password(password)
    user_id = str(uuid4())

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO users (
                    user_id,
                    email,
                    password_hash
                )
                VALUES (?, ?, ?)
                """,
                (user_id, email, password_hash)
            )
            connection.commit()

    except Exception as error:
        if "UNIQUE constraint failed" in str(error):
            raise ValueError(
                "An account with this email already exists."
            ) from error
        raise
    return {
        "user_id": user_id,
        "email": email
    }

def authenticate_user(email, password):
    if not isinstance(email, str) or not isinstance(password, str):
        return None

    email = email.strip().lower()

    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT user_id, email, password_hash
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()

    if not user:
        return None
    if not verify_password(password, user["password_hash"]):
        return None
    return {
        "user_id": user["user_id"],
        "email": user["email"]
    }

def get_user_by_id(user_id):
    with get_connection() as connection:
        user = connection.execute(
            """
            SELECT user_id, email, created_at
            FROM users
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()
    return dict(user) if user else None