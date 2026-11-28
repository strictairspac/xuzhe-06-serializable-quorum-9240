from redis import Redis
from sqlalchemy import create_engine, text

from src.config import DATABASE, PROJECT, REDIS_URL


engine = create_engine(DATABASE, pool_pre_ping=True, pool_size=6, max_overflow=4)
cache = Redis.from_url(REDIS_URL, socket_timeout=2, socket_connect_timeout=2)
worker_key = f"{PROJECT}:worker"


def dependencies_ready() -> None:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    cache.ping()
