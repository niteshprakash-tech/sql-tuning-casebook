"""Run the real cases and check that each plan changes for the reason given in its notes."""

from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

from sql_tuning_casebook.data import SMALL
from sql_tuning_casebook.runner import discover_cases, load_case, run_case

ROOT = Path(__file__).parent.parent / "cases"
CASES = discover_cases(ROOT)


@pytest.fixture
def run(conn):
    return lambda name: run_case(conn, load_case(ROOT / name), repeats=1)


def scanned_tables(measurement):
    return {n["Relation Name"] for n in measurement.nodes() if "Relation Name" in n}


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_fix_keeps_the_answer_and_reads_far_fewer_pages(conn, case):
    result = run_case(conn, case, repeats=1)
    assert result.same_rows
    assert result.before.plan["Actual Rows"] > 0  # an empty result would prove nothing
    assert result.after.buffers < result.before.buffers / 3


@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_notes_cover_problem_fix_and_oracle(case):
    for heading in ("## Problem", "## Fix", "## In Oracle"):
        assert heading in case.notes


def test_missing_index_puts_both_filters_in_the_index_condition(run):
    result = run("01-missing-index")
    assert "Seq Scan" in result.before.node_types()
    conditions = [n["Index Cond"] for n in result.after.nodes() if "Index Cond" in n]
    assert len(conditions) == 1
    assert "account_id" in conditions[0] and "txn_at" in conditions[0]


def test_function_on_column_ignores_the_plain_index(run):
    result = run("02-function-on-column")
    assert result.before.index_names() == set()  # customers_email_ix exists but is unusable
    assert result.after.index_names() == {"customers_email_lower_ix"}


def test_implicit_conversion_is_applied_to_the_column(run):
    result = run("03-implicit-conversion")
    assert "(txn_id)::numeric" in result.before.plan["Filter"]
    assert result.after.index_names() == {"transactions_pkey"}


def test_decimal_bind_from_python_causes_the_conversion(conn):
    """The case is not contrived: psycopg sends a Decimal as numeric."""
    plan = "EXPLAIN (FORMAT JSON) SELECT * FROM transactions WHERE txn_id = %s"
    slow = conn.execute(plan, [Decimal(12345)]).fetchone()[0][0]["Plan"]
    fast = conn.execute(plan, [12345]).fetchone()[0][0]["Plan"]
    assert slow["Node Type"] == "Seq Scan"
    assert fast["Node Type"] == "Index Scan"


def test_postgres_rejects_text_compared_with_a_number(conn):
    """Oracle would silently apply TO_NUMBER(account_no) here."""
    with pytest.raises(psycopg.errors.UndefinedFunction):
        conn.execute("SELECT * FROM accounts WHERE account_no = 80000000143")


def test_union_lets_each_branch_use_its_own_index(run):
    result = run("04-or-versus-union")
    assert result.before.index_names() == set()
    assert {"accounts_no_ix", "customers_email_ix"} <= result.after.index_names()


def test_union_all_would_repeat_a_row_matching_both_conditions(conn):
    """Why the rewrite uses UNION: one account can match both searches."""
    sql = """
        SELECT account_id FROM accounts WHERE account_no = '00080000000143'
        {} SELECT account_id FROM accounts WHERE customer_id = 786
    """
    once = conn.execute(sql.format("UNION")).fetchall()
    assert len(conn.execute(sql.format("UNION ALL")).fetchall()) == len(once) + 1


def test_bare_partition_key_reads_one_partition(run):
    result = run("05-partition-pruning")
    assert len(scanned_tables(result.before)) == 12
    assert scanned_tables(result.after) == {"txn_part_202506"}


def nodes_of_type(measurement, node_type):
    return [n for n in measurement.nodes() if n["Node Type"] == node_type]


def test_n_plus_one_lookups_are_hidden_from_the_plan(run):
    result = run("06-n-plus-one")
    assert scanned_tables(result.before) == {"accounts"}  # customers is read, but not shown
    assert scanned_tables(result.after) == {"accounts", "customers"}


def test_n_plus_one_runs_one_lookup_per_row(conn):
    case = load_case(ROOT / "06-n-plus-one")
    conn.execute("SET LOCAL track_functions = 'pl'")
    conn.execute(case.setup)
    rows = conn.execute(case.before).fetchall()
    calls = conn.execute(
        "SELECT calls FROM pg_stat_xact_user_functions WHERE funcname = 'customer_name'"
    ).fetchone()[0]
    assert calls == len(rows) > 1000


def test_flat_join_starts_from_the_selective_table(run):
    result = run("07-join-order")
    joined = [n["Actual Rows"] for n in nodes_of_type(result.before, "Hash Join")]
    assert SMALL.transactions in joined  # every transaction is joined before the filter
    assert all(n["Actual Rows"] < 100 for n in result.after.nodes())
    first_scan = next(n for n in result.after.nodes() if "Relation Name" in n)
    assert first_scan["Relation Name"] == "customers"


def test_fresh_statistics_correct_the_estimate_and_the_join(run):
    result = run("08-stale-statistics")
    before = nodes_of_type(result.before, "Nested Loop")[0]
    assert before["Plan Rows"] == 1 and before["Actual Rows"] == 300
    assert nodes_of_type(result.after, "Nested Loop") == []
    for table in ("settlement_sent", "settlement_reply"):
        scan = next(n for n in result.after.nodes() if n.get("Relation Name") == table)
        assert 150 < scan["Plan Rows"] < 600  # 300 rows were loaded for the day


def test_statistics_case_changes_only_the_statistics():
    case = load_case(ROOT / "08-stale-statistics")
    assert case.before == case.after


def test_trigram_index_serves_a_leading_wildcard(run):
    result = run("09-leading-wildcard")
    assert result.before.node_types() == ["Seq Scan"]  # the B-tree exists but is unusable
    assert result.after.index_names() == {"txn_narration_trgm_ix"}


def test_plain_index_is_enough_for_a_prefix_search(conn):
    conn.execute(load_case(ROOT / "09-leading-wildcard").setup)
    plan = conn.execute(
        "EXPLAIN (FORMAT JSON) SELECT txn_id FROM transactions WHERE narration LIKE 'NEFT/482915%'"
    ).fetchone()[0][0]["Plan"]
    assert "txn_narration_prefix_ix" in str(plan)


def test_offset_reads_the_skipped_rows_and_keyset_does_not(run):
    result = run("10-deep-pagination")
    assert nodes_of_type(result.before, "Index Scan")[0]["Actual Rows"] == 20_020
    assert nodes_of_type(result.after, "Index Scan")[0]["Actual Rows"] == 20


def test_keyset_with_tie_breaker_visits_every_row_once(conn):
    """branch_id repeats, so account_id is needed to continue inside a branch."""
    expected = conn.execute(
        "SELECT branch_id, account_id FROM accounts ORDER BY branch_id, account_id"
    ).fetchall()
    page_sql = """
        SELECT branch_id, account_id FROM accounts
        WHERE (branch_id, account_id) > (%s, %s)
        ORDER BY branch_id, account_id LIMIT 250
    """
    seen, last = [], (0, 0)
    while page := conn.execute(page_sql, last).fetchall():
        seen += page
        last = page[-1]
    assert seen == expected
