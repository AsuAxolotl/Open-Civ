import os
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_initial_migration_creates_core_schema(tmp_path: Path) -> None:
    database_url = f"sqlite:///{tmp_path / 'civic.db'}"
    previous_url = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = database_url
    try:
        config = Config("alembic.ini")
        command.upgrade(config, "head")
    finally:
        if previous_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous_url
    tables = set(inspect(create_engine(database_url)).get_table_names())
    assert {"civic_entities", "people", "meetings", "votes"} <= tables
