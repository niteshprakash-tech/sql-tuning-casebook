"""Command line: casebook load, casebook list, casebook run."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import psycopg

from .data import FULL, SMALL, load
from .db import connect
from .report import case_title, markdown_report, summary_table
from .runner import Case, CaseError, discover_cases, run_case


def select_cases(cases: Sequence[Case], wanted: Sequence[str]) -> list[Case]:
    """Pick cases by number ("3" or "03") or by folder name; no choice means all."""
    if not wanted:
        return list(cases)
    by_key = {case.name: case for case in cases}
    by_key |= {str(int(case.name[:2])): case for case in cases}
    chosen = {}
    for text in wanted:
        key = str(int(text)) if text.isdecimal() else text
        if key not in by_key:
            raise CaseError(f"unknown case '{text}' (try: casebook list)")
        chosen[by_key[key].name] = by_key[key]
    return [chosen[name] for name in sorted(chosen)]


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="casebook", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    load_cmd = commands.add_parser("load", help="replace the casebook schema with fresh data")
    load_cmd.add_argument("--small", action="store_true", help="a tenth of the rows")

    list_cmd = commands.add_parser("list", help="show the available cases")
    run_cmd = commands.add_parser("run", help="measure cases before and after the fix")
    for command in (list_cmd, run_cmd):
        command.add_argument(
            "--cases", type=Path, default=Path("cases"), metavar="DIR",
            help="folder that holds the cases (default: ./cases)",
        )
    run_cmd.add_argument("case", nargs="*", help="case number or name (default: all)")
    run_cmd.add_argument("--repeats", type=_positive, default=5, help="timed runs per query")
    run_cmd.add_argument("--report", type=Path, metavar="FILE", help="also write Markdown")
    return parser


def _load(small: bool) -> int:
    scale = SMALL if small else FULL
    with connect() as conn:
        load(conn, scale)
    print(f"Loaded {scale.transactions:,} transactions on {scale.accounts:,} accounts")
    return 0


def _run(cases: Sequence[Case], repeats: int, report: Path | None) -> int:
    results = []
    with connect() as conn:
        for case in cases:
            print(f"running {case.name} ...", file=sys.stderr)
            results.append(run_case(conn, case, repeats))
        version = conn.info.parameter_status("server_version").split()[0]
        count = conn.execute("SELECT count(*) FROM transactions").fetchone()[0]
    print(summary_table(results))
    if report:
        database = f"PostgreSQL {version} with {count:,} transactions"
        report.write_text(markdown_report(results, database), encoding="utf-8")
        print(f"\nReport written to {report}")
    # A faster query with a different answer is a failure, not a fix.
    return 0 if all(result.same_rows for result in results) else 1


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "load":
            return _load(args.small)
        cases = discover_cases(args.cases)
        if not cases:
            raise CaseError(f"no cases found in '{args.cases}' (use --cases DIR)")
        if args.command == "list":
            for case in cases:
                print(f"{case.name:<26}{case_title(case)}")
            return 0
        return _run(select_cases(cases, args.case), args.repeats, args.report)
    except CaseError as exc:
        message = str(exc)
    except psycopg.errors.UndefinedTable:
        message = "base tables not found; run 'casebook load' first"
    except psycopg.OperationalError as exc:
        message = f"database error: {exc}"
    print(f"casebook: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
