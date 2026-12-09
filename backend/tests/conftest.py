"""Fixtures communes aux tests qui utilisent PostgreSQL."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import OperationalError

from app.config import get_settings

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def pg_engine() -> Iterator[Engine]:
    """La base de DATABASE_URL, migrée une fois avant tout test qui l'utilise.

    Ignorée si elle n'est pas joignable (en local : docker compose -f docker-compose.dev.yml up -d).
    La migration ici, et non dans un seul fichier de tests, rend les tables présentes quel que soit
    l'ordre des tests : sur une base vide (la CI), test_analysis_api passait avant la migration.
    """
    url = get_settings().database_url
    # connect_timeout : sans lui, une base absente bloque chaque test plusieurs minutes.
    engine = create_engine(url, connect_args={"connect_timeout": 2})
    try:
        engine.connect().close()
    except OperationalError:
        pytest.skip("PostgreSQL non disponible (docker compose -f docker-compose.dev.yml up -d)")
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")  # teste aussi la migration
    yield engine
    engine.dispose()
