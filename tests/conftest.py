import os

import psycopg
import pytest

from sql_tuning_casebook.data import SMALL, load
from sql_tuning_casebook.db import connect


@pytest.fixture(scope="session")
def loaded_conn():
    """A connection to a database freshly loaded with the small data set."""
    try:
        conn = connect()
    except psycopg.OperationalError as exc:
        # CI sets CASEBOOK_REQUIRE_DB so a missing database fails instead of skipping.
        if os.environ.get("CASEBOOK_REQUIRE_DB"):
            raise
        pytest.skip(f"PostgreSQL not reachable: {exc}")
    load(conn, SMALL)
    yield conn
    conn.close()


@pytest.fixture
def conn(loaded_conn):
    yield loaded_conn
    loaded_conn.rollback()
