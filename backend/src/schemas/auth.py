from pydantic import BaseModel, ConfigDict, Field

from src.constants import Role


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=3, max_length=160, pattern=r"^[^\s@]+@[^\s@]+$")
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role
