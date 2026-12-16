from itertools import pairwise

from sql_tuning_casebook.data import SMALL, _money, load, transaction_rows


def test_same_seed_gives_same_rows_and_other_seed_does_not():
    first = list(transaction_rows(SMALL, seed=1))
    assert first == list(transaction_rows(SMALL, seed=1))
    assert first != list(transaction_rows(SMALL, seed=2))


def test_transactions_are_in_time_order_within_2025():
    times = [row[2] for row in transaction_rows(SMALL, seed=1)]
    assert all(a <= b for a, b in pairwise(times))
    assert {t.year for t in times} == {2025}


def test_money_is_formatted_exactly():
    assert _money(100) == "1.00"
    assert _money(1234505) == "12345.05"


def test_load_creates_expected_row_counts(conn):
    for table in ("branches", "customers", "accounts", "transactions"):
        count = conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        assert count == getattr(SMALL, table)


def test_channel_mix_is_skewed_towards_upi(conn):
    share = conn.execute("SELECT avg((channel = 'UPI')::int) FROM transactions").fetchone()[0]
    assert 0.68 < share < 0.72


def test_load_can_be_repeated_with_identical_content(conn):
    checksum = "SELECT md5(string_agg(t::text, '|' ORDER BY txn_id)) FROM transactions t"
    first = conn.execute(checksum).fetchone()
    conn.commit()
    load(conn, SMALL)
    assert conn.execute(checksum).fetchone() == first
