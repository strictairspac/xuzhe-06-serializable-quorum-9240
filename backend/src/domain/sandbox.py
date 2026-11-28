import logging
from contextlib import contextmanager
from uuid import uuid4

from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.domain.inputs import Assignment


logger = logging.getLogger(__name__)

SANDBOX_PREFIX = "relay_replay_"
# A sweep must never stall the worker loop behind a table that a lingering
# transaction still uses, so contended drops give up almost immediately.
SWEEP_LOCK_TIMEOUT_MS = 500


def _bind_timeouts(connection: Connection) -> None:
    connection.exec_driver_sql("SET LOCAL lock_timeout = '3s'")
    connection.exec_driver_sql("SET LOCAL statement_timeout = '5s'")


def _quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


@contextmanager
def sandbox(db: Engine, roster: list[Assignment]):
    # PostgreSQL temporary tables belong to one connection. A unique ordinary
    # table allows both experiment sessions to see the same fixture.
    table = f"{SANDBOX_PREFIX}{uuid4().hex}"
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


def sweep_leftovers(db: Engine) -> list[str]:
    """Drop experiment tables left behind by interrupted executions.

    Tables locked by any session belong to a live execution (possibly a
    concurrent drill whose previous attempt still has open transactions) and
    are kept. A drop that still races a lock fails fast via lock_timeout and
    is retried on a later sweep.
    """
    with db.connect() as connection:
        names = list(connection.execute(
            text(
                "SELECT c.relname FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = current_schema() AND c.relkind = 'r' "
                "AND starts_with(c.relname, :prefix) "
                "AND NOT EXISTS (SELECT 1 FROM pg_locks l WHERE l.relation = c.oid)"
            ),
            {"prefix": SANDBOX_PREFIX},
        ).scalars())
    dropped = []
    for name in names:
        try:
            with db.begin() as connection:
                connection.exec_driver_sql(f"SET LOCAL lock_timeout = {SWEEP_LOCK_TIMEOUT_MS}")
                connection.exec_driver_sql(f"DROP TABLE IF EXISTS {_quote_identifier(name)}")
            dropped.append(name)
        except SQLAlchemyError:
            logger.info("Experiment table %s is still in use; keeping it for a later sweep", name)
    return dropped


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
