"""Database connection settings."""

from __future__ import annotations

import os

import psycopg

DEFAULT_DSN = "postgresql://postgres:postgres@localhost:5432/casebook"


def connect(dsn: str | None = None) -> psycopg.Connection:
    """Connect using the given DSN, else CASEBOOK_DSN, else a local default."""
    return psycopg.connect(
        dsn or os.environ.get("CASEBOOK_DSN", DEFAULT_DSN),
        connect_timeout=5,
        options="-c search_path=casebook",
    )
