from sqlalchemy import select

from src.database import engine
from src.models import users


def get_user(email: str):
    with engine.connect() as connection:
        return connection.execute(select(users).where(users.c.email == email)).mappings().first()
