from dataclasses import dataclass

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError

from src.constants import Role, WRITERS
from src.repositories.users import get_user
from src.security.tokens import subject


@dataclass(frozen=True)
class Actor:
    email: str
    role: Role


bearer = HTTPBearer(auto_error=False)


def actor(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Actor:
    try:
        username = subject(credentials.credentials) if credentials else None
    except InvalidTokenError:
        username = None
    user = get_user(username) if username else None
    if user is None:
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return Actor(user["email"], Role(user["role"]))


def can_write(current: Actor = Depends(actor)) -> Actor:
    if current.role not in WRITERS:
        raise HTTPException(403, "Operator or admin role required")
    return current


def is_admin(current: Actor = Depends(actor)) -> Actor:
    if current.role != Role.ADMIN:
        raise HTTPException(403, "Admin role required")
    return current
