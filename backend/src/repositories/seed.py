from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert


def insert_if_missing(connection, table, values: dict, natural_key: str) -> None:
    if connection.dialect.name == "postgresql":
        statement = pg_insert(table).values(**values).on_conflict_do_nothing(index_elements=[natural_key])
    else:
        base = mysql_insert(table).values(**values)
        statement = base.on_duplicate_key_update(**{natural_key: table.c[natural_key]})
    connection.execute(statement)
