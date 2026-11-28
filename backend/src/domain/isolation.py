from sqlalchemy import Connection, Engine
from sqlalchemy.exc import DBAPIError

from src.domain.sandbox import active_count, db_session, deactivate

REPEATABLE_READ = "REPEATABLE READ"
SERIALIZABLE = "SERIALIZABLE"


def _read(connection: Connection, table: str, post: str) -> dict:
    return {
        "post": post,
        "observed_active": active_count(connection, table),
        "isolation": connection.exec_driver_sql("SHOW transaction_isolation").scalar_one(),
    }


def _finish(connection: Connection, table: str, evidence: dict, minimum: int) -> dict:
    if evidence["observed_active"] - 1 < minimum:
        connection.rollback()
        return {**evidence, "decision": "insufficient_coverage"}
    try:
        deactivate(connection, table, evidence["post"])
        connection.commit()
    except DBAPIError as error:
        sqlstate = getattr(error.orig, "sqlstate", None) or getattr(error.orig, "pgcode", None)
        if sqlstate != "40001":
            raise
        connection.rollback()
        return {**evidence, "decision": "serialization_failure", "sqlstate": sqlstate}
    return {**evidence, "decision": "committed"}


def overlap(db: Engine, table: str, isolation: str, posts: list[str], minimum: int) -> list[dict]:
    with db_session(db, isolation) as first, db_session(db, isolation) as second:
        snapshots = [_read(first, table, posts[0]), _read(second, table, posts[1])]
        return [
            _finish(first, table, snapshots[0], minimum),
            _finish(second, table, snapshots[1], minimum),
        ]


def retry(db: Engine, table: str, post: str, minimum: int) -> dict:
    with db_session(db, SERIALIZABLE) as connection:
        return _finish(connection, table, _read(connection, table, post), minimum)
