from contextlib import contextmanager
from uuid import uuid4

from sqlalchemy import Connection, Engine, text

from src.domain.inputs import Assignment


def _bind_timeouts(connection: Connection) -> None:
    connection.exec_driver_sql("SET LOCAL lock_timeout = '3s'")
    connection.exec_driver_sql("SET LOCAL statement_timeout = '5s'")


@contextmanager
def sandbox(db: Engine, roster: list[Assignment]):
    # PostgreSQL temporary tables belong to one connection. A unique ordinary
    # table allows both experiment sessions to see the same fixture.
    table = f"relay_replay_{uuid4().hex}"
    with db.begin() as connection:
        _bind_timeouts(connection)
        connection.exec_driver_sql(
            f"CREATE TABLE {table} ("
            "post varchar(32) PRIMARY KEY, observer varchar(32) NOT NULL, active boolean NOT NULL)"
        )
        connection.execute(
            text(f"INSERT INTO {table} (post, observer, active) VALUES (:post, :observer, :active)"),
            [assignment.model_dump() for assignment in roster],
        )
    try:
        yield table
    finally:
        with db.begin() as connection:
            _bind_timeouts(connection)
            connection.exec_driver_sql(f"DROP TABLE {table}")


def active_count(connection: Connection, table: str) -> int:
    return connection.execute(text(f"SELECT count(*) FROM {table} WHERE active")).scalar_one()


def deactivate(connection: Connection, table: str, post: str) -> None:
    changed = connection.execute(
        text(f"UPDATE {table} SET active = false WHERE post = :post AND active"),
        {"post": post},
    ).rowcount
    if changed != 1:
        raise RuntimeError("申请对应的岗位不再处于在岗状态")


def active_posts(db: Engine, table: str) -> list[str]:
    with db.begin() as connection:
        _bind_timeouts(connection)
        return list(connection.execute(text(f"SELECT post FROM {table} WHERE active ORDER BY post")).scalars())


@contextmanager
def db_session(db: Engine, isolation: str):
    with db.connect() as connection:
        connection = connection.execution_options(isolation_level=isolation)
        transaction = connection.begin()
        try:
            _bind_timeouts(connection)
            yield connection
        finally:
            if transaction.is_active:
                transaction.rollback()
