from sqlalchemy import select

from src.database import engine
from src.encoding import new_id, now_ms
from src.models import audits


def record(connection, actor: str, action: str, subject: str) -> None:
    connection.execute(audits.insert().values(
        id=new_id(), actor=actor, action=action, subject=subject, created_at_ms=now_ms(),
    ))


def list_audits(limit: int, offset: int):
    query = select(audits).order_by(audits.c.created_at_ms.desc(), audits.c.id.desc())
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(query.limit(limit).offset(offset)).mappings()]
