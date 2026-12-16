import pytest

from sql_tuning_casebook.runner import CaseError, discover_cases, load_case, measure, run_case

SLOW = "SELECT txn_id, amount FROM transactions WHERE account_id = 42;"


def write_case(root, name="01-example", **overrides):
    content = {
        "setup": "-- base data is enough",
        "before": SLOW,
        "fix": "CREATE INDEX txn_account_ix ON transactions (account_id);",
        "after": SLOW,
    } | overrides
    folder = root / name
    folder.mkdir()
    for part, sql in content.items():
        (folder / f"{part}.sql").write_text(sql)
    (folder / "notes.md").write_text("# Example\n")
    return folder


def test_missing_file_is_named_in_the_error(tmp_path):
    folder = write_case(tmp_path)
    (folder / "fix.sql").unlink()
    with pytest.raises(CaseError, match="01-example: missing fix.sql"):
        load_case(folder)


def test_query_must_be_a_single_statement(tmp_path):
    with pytest.raises(CaseError, match="exactly one"):
        load_case(write_case(tmp_path, "01-two", before="SELECT 1; SELECT 2;"))
    with pytest.raises(CaseError, match="no SQL"):
        load_case(write_case(tmp_path, "02-none", after="-- nothing here;"))


def test_semicolons_in_literals_and_comments_are_allowed(tmp_path):
    sql = "-- first; second\nSELECT 'a;b''c;' AS v; -- done;"
    case = load_case(write_case(tmp_path, before=sql))
    assert case.before == "-- first; second\nSELECT 'a;b''c;' AS v"


def test_cases_are_discovered_in_number_order(tmp_path):
    write_case(tmp_path, "10-last")
    write_case(tmp_path, "02-second")
    (tmp_path / "README.md").write_text("ignored")
    assert [case.name for case in discover_cases(tmp_path)] == ["02-second", "10-last"]


def test_run_case_captures_plan_change_and_lower_cost(conn, tmp_path):
    result = run_case(conn, load_case(write_case(tmp_path)), repeats=1)
    assert result.before.node_types() == ["Seq Scan"]
    assert result.after.index_names() == {"txn_account_ix"}
    assert result.after.buffers < result.before.buffers / 5
    assert result.before.median_ms > 0
    assert "Buffers:" in result.before.plan_text
    assert result.same_rows


def test_run_case_rolls_back_so_cases_do_not_affect_each_other(conn, tmp_path):
    run_case(conn, load_case(write_case(tmp_path)), repeats=1)
    assert conn.execute("SELECT to_regclass('txn_account_ix')").fetchone() == (None,)


def test_a_rewrite_that_changes_the_answer_is_detected(conn, tmp_path):
    wrong = "SELECT txn_id, amount FROM transactions WHERE account_id = 43"
    result = run_case(conn, load_case(write_case(tmp_path, after=wrong)), repeats=1)
    assert not result.same_rows


def test_measure_needs_at_least_one_repeat(conn):
    with pytest.raises(ValueError):
        measure(conn, "SELECT 1", repeats=0)
