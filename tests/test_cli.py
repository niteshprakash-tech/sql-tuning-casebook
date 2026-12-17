from pathlib import Path

import psycopg
import pytest

from sql_tuning_casebook.cli import main, select_cases
from sql_tuning_casebook.report import case_title, format_ms, markdown_report, summary_table
from sql_tuning_casebook.runner import Case, CaseError, CaseResult, Measurement, discover_cases

CASES_DIR = Path(__file__).parent.parent / "cases"


def make_result(same_rows=True, notes="# Missing index\n\ntext"):
    case = Case("01-example", "", "SELECT 1", "CREATE INDEX i ON t (a);", "SELECT 2", notes)
    before = Measurement("Seq Scan on t", {"Node Type": "Seq Scan"}, 1234.5, 3800)
    after = Measurement("Index Scan on t", {"Node Type": "Index Scan"}, 0.042, 9)
    return CaseResult(case, before, after, same_rows)


@pytest.mark.parametrize(
    "ms, text", [(1234.5, "1,234 ms"), (14.26, "14.3 ms"), (0.0421, "0.042 ms")]
)
def test_times_keep_useful_precision(ms, text):
    assert format_ms(ms) == text


def test_title_comes_from_notes_or_falls_back_to_the_name():
    assert case_title(make_result().case) == "Missing index"
    assert case_title(make_result(notes="no heading").case) == "01-example"


def test_summary_columns_line_up():
    lines = summary_table([make_result()]).splitlines()
    assert len(lines) == 3
    assert len({len(line) for line in lines}) == 1
    assert "3,800" in lines[2] and lines[2].endswith("yes")


def test_report_holds_both_queries_both_plans_and_the_fix():
    report = markdown_report([make_result()], "PostgreSQL 16")
    for text in ("SELECT 1", "SELECT 2", "Seq Scan on t", "Index Scan on t", "CREATE INDEX i"):
        assert text in report
    assert "## 01-example: Missing index" in report
    assert "Warning" not in report


def test_report_warns_when_the_rows_differ():
    report = markdown_report([make_result(same_rows=False)], "PostgreSQL 16")
    assert "| NO |" in report
    assert "returned different rows" in report


def test_cases_are_selected_by_number_or_name_without_duplicates():
    cases = discover_cases(CASES_DIR)
    chosen = select_cases(cases, ["10", "3", "03", "01-missing-index"])
    assert [c.name[:2] for c in chosen] == ["01", "03", "10"]
    assert len(select_cases(cases, [])) == 10
    with pytest.raises(CaseError, match="unknown case '11'"):
        select_cases(cases, ["11"])


def test_list_shows_every_case(capsys):
    assert main(["list", "--cases", str(CASES_DIR)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 10
    assert lines[0].split(maxsplit=1) == ["01-missing-index", "Missing index"]


def test_missing_case_folder_is_a_clear_error(tmp_path, capsys):
    assert main(["list", "--cases", str(tmp_path)]) == 2
    assert "no cases found" in capsys.readouterr().err


def test_run_prints_a_table_and_writes_the_report(conn, tmp_path, capsys):
    target = tmp_path / "report.md"
    args = ["run", "1", "--cases", str(CASES_DIR), "--repeats", "1", "--report", str(target)]
    assert main(args) == 0
    assert "01-missing-index" in capsys.readouterr().out
    report = target.read_text()
    assert "30,000 transactions" in report
    assert "txn_account_time_ix" in report


def test_run_fails_when_a_fix_changes_the_answer(conn, tmp_path, capsys):
    folder = tmp_path / "01-wrong"
    folder.mkdir()
    for name, text in {
        "setup.sql": "-- none", "fix.sql": "-- none", "notes.md": "# Wrong",
        "before.sql": "SELECT txn_id FROM transactions WHERE txn_id = 1",
        "after.sql": "SELECT txn_id FROM transactions WHERE txn_id = 2",
    }.items():
        (folder / name).write_text(text)
    assert main(["run", "--cases", str(tmp_path), "--repeats", "1"]) == 1
    assert "NO" in capsys.readouterr().out


def test_unreachable_database_is_reported_without_a_traceback(monkeypatch, capsys):
    def refuse():
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr("sql_tuning_casebook.cli.connect", refuse)
    assert main(["run", "--cases", str(CASES_DIR)]) == 2
    assert "connection refused" in capsys.readouterr().err
