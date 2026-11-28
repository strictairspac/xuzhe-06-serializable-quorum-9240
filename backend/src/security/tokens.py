from datetime import UTC, datetime, timedelta

import jwt

from src.config import JWT_SECRET, PROJECT


def issue(email: str) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {"sub": email, "iss": PROJECT, "iat": now, "exp": now + timedelta(hours=2)},
        JWT_SECRET,
        algorithm="HS256",
    )


def subject(token: str) -> str:
    return jwt.decode(
        token, JWT_SECRET, issuer=PROJECT, algorithms=["HS256"],
        options={"require": ["exp", "iat", "sub", "iss"]},
    )["sub"]
