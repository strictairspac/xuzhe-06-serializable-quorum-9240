from fastapi import APIRouter, Depends, HTTPException

from src.repositories.users import get_user
from src.schemas.auth import Credentials, LoginResponse
from src.security.access import Actor, actor
from src.security.passwords import matches
from src.security.tokens import issue


router = APIRouter(prefix="/api/auth", tags=["authentication"])
dummy_hash = "0" * 32 + ":" + "0" * 64


@router.post("/login", response_model=LoginResponse)
def login(body: Credentials):
    user = get_user(body.email.strip().lower())
    if not matches(body.password, user["password_hash"] if user else dummy_hash) or user is None:
        raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    return LoginResponse(access_token=issue(user["email"]), role=user["role"])


@router.get("/me")
def me(current: Actor = Depends(actor)):
    return {"email": current.email, "role": current.role}
