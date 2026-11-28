from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = token_bytes(16) if salt is None else salt
    digest = pbkdf2_hmac("sha256", password.encode(), salt, 250_000)
    return f"{salt.hex()}:{digest.hex()}"


def matches(password: str, stored: str) -> bool:
    salt, _ = stored.split(":", 1)
    return compare_digest(hash_password(password, bytes.fromhex(salt)), stored)
