"""Repeatable synthetic banking data.

The rows come from a seeded random generator, so every machine gets the same
data and plans can be compared between runs. Nothing here is real.

Two properties are deliberate because the cases depend on them:
* values are skewed (UPI dominates the channels, few transactions fail or stay
  pending), as in a real system, so selectivity matters;
* transactions are written in time order, so txn_id and txn_at rise together.
"""

from __future__ import annotations

import argparse
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from importlib.resources import files
from random import Random

import psycopg

from .db import connect

START = datetime(2025, 1, 1)
DAYS = 365
REGIONS = ("NORTH", "SOUTH", "EAST", "WEST")
CHANNELS = {"UPI": 70, "NEFT": 12, "ATM": 12, "BRANCH": 5, "RTGS": 1}
TXN_STATUS = {"SUCCESS": 970, "FAILED": 25, "PENDING": 5}
ACCOUNT_TYPES = {"SAVINGS": 80, "CURRENT": 15, "LOAN": 5}
ACCOUNT_STATUS = {"ACTIVE": 90, "DORMANT": 7, "CLOSED": 3}


@dataclass(frozen=True)
class Scale:
    """Row counts for one load."""

    branches: int
    customers: int
    accounts: int
    transactions: int


FULL = Scale(branches=50, customers=20_000, accounts=30_000, transactions=300_000)
SMALL = Scale(branches=10, customers=2_000, accounts=3_000, transactions=30_000)


def _pick(rng: Random, weights: dict[str, int]) -> str:
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def _money(paise: int) -> str:
    """Format an integer number of paise exactly, without using floats."""
    return f"{paise // 100}.{paise % 100:02d}"


def branch_rows(scale: Scale) -> Iterator[tuple]:
    for i in range(1, scale.branches + 1):
        yield i, f"BR{i:04d}", REGIONS[i % len(REGIONS)]


def customer_rows(scale: Scale, seed: int) -> Iterator[tuple]:
    rng = Random(f"{seed}-customers")
    for i in range(1, scale.customers + 1):
        created = date(2015, 1, 1) + timedelta(days=rng.randrange(3650))
        yield i, f"Customer {i:06d}", f"Customer{i:06d}@Example.com", created


def account_rows(scale: Scale, seed: int) -> Iterator[tuple]:
    rng = Random(f"{seed}-accounts")
    for i in range(1, scale.accounts + 1):
        branch = rng.randint(1, scale.branches)
        yield (
            i,
            f"{branch:04d}{i:010d}",
            rng.randint(1, scale.customers),
            branch,
            _pick(rng, ACCOUNT_TYPES),
            _pick(rng, ACCOUNT_STATUS),
            _money(rng.randrange(50_000_000)),
        )


def transaction_rows(scale: Scale, seed: int) -> Iterator[tuple]:
    rng = Random(f"{seed}-transactions")
    step = DAYS * 86_400 / scale.transactions  # average seconds between transactions
    for i in range(1, scale.transactions + 1):
        channel = _pick(rng, CHANNELS)
        txn_at = START + timedelta(seconds=int((i - 1 + rng.random()) * step))
        yield (
            i,
            rng.randint(1, scale.accounts),
            txn_at,
            channel,
            rng.choice("DC"),
            _money(rng.randint(100, 5_000_000)),
            _pick(rng, TXN_STATUS),
            f"{channel}/{rng.randrange(10**12):012d}/PAYMENT",
        )


def load(conn: psycopg.Connection, scale: Scale = FULL, seed: int = 2026) -> None:
    """Drop and rebuild the casebook schema, then refresh optimizer statistics."""
    tables = {
        "branches": branch_rows(scale),
        "customers": customer_rows(scale, seed),
        "accounts": account_rows(scale, seed),
        "transactions": transaction_rows(scale, seed),
    }
    with conn.transaction():
        conn.execute(files(__package__).joinpath("schema.sql").read_text(encoding="utf-8"))
        for table, rows in tables.items():
            with conn.cursor().copy(f"COPY casebook.{table} FROM STDIN") as copy:
                for row in rows:
                    copy.write_row(row)
    conn.commit()

    # VACUUM cannot run inside a transaction. It sets the visibility map, which
    # index-only scans need; ANALYZE gives the planner accurate row estimates.
    previous, conn.autocommit = conn.autocommit, True
    try:
        for table in tables:
            conn.execute(f"VACUUM (ANALYZE) casebook.{table}")
    finally:
        conn.autocommit = previous


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the synthetic base data")
    parser.add_argument("--small", action="store_true", help="a tenth of the rows")
    scale = SMALL if parser.parse_args().small else FULL
    with connect() as conn:
        load(conn, scale)
    print(f"Loaded {scale}")


if __name__ == "__main__":
    main()
