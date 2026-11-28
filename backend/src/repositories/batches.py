from sqlalchemy import select

from src.constants import Action
from src.database import engine
from src.encoding import checksum, new_id, now_ms
from src.models import inputs
from src.repositories.audit import record


def create_batch(label: str, payload: dict, owner: str):
    row = {
        "id": new_id(), "label": label, "owner": owner, "payload": payload,
        "checksum": checksum(payload), "is_demo": False, "created_at_ms": now_ms(),
    }
    with engine.begin() as connection:
        connection.execute(inputs.insert().values(**row))
        record(connection, owner, Action.NEW_INPUT, row["id"])
    return row


def read_batch(batch_id: str):
    with engine.connect() as connection:
        row = connection.execute(select(inputs).where(inputs.c.id == batch_id)).mappings().first()
        return dict(row) if row else None


def list_batches(limit: int, offset: int):
    columns = [column for column in inputs.c if column.name != "payload"]
    query = select(*columns).order_by(inputs.c.created_at_ms.desc(), inputs.c.id.desc())
    with engine.connect() as connection:
        return [dict(row) for row in connection.execute(query.limit(limit).offset(offset)).mappings()]
