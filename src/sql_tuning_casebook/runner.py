"""Run a case folder and measure the query before and after the fix."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import psycopg

FILES = ("setup.sql", "before.sql", "fix.sql", "after.sql", "notes.md")


class CaseError(Exception):
    """A case folder is incomplete or not runnable."""


@dataclass(frozen=True)
class Case:
    name: str
    setup: str
    before: str
    fix: str
    after: str
    notes: str


@dataclass(frozen=True)
class Measurement:
    """One query's plan and cost figures."""

    plan_text: str
    plan: dict  # root node of the JSON plan
    median_ms: float
    buffers: int  # 8 kB shared-buffer pages touched, cached or read

    def nodes(self) -> Iterator[dict]:
        """Yield every node in the plan tree, parents first."""
        stack = [self.plan]
        while stack:
            node = stack.pop()
            yield node
            stack.extend(reversed(node.get("Plans", [])))

    def node_types(self) -> list[str]:
        return [node["Node Type"] for node in self.nodes()]

    def index_names(self) -> set[str]:
        return {node["Index Name"] for node in self.nodes() if "Index Name" in node}


@dataclass(frozen=True)
class CaseResult:
    case: Case
    before: Measurement
    after: Measurement
    same_rows: bool  # the tuned query must still give the same answer


def _single_statement(sql: str, where: str) -> str:
    """Return sql without its final semicolon; reject anything but one statement.

    EXPLAIN only covers the first statement, so a second one would run unmeasured.
    """
    # Blank out string literals and comments, so a ';' inside them is ignored.
    bare = re.sub(
        r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/",
        lambda m: " " * len(m.group()),
        sql,
        flags=re.DOTALL,
    ).rstrip()
    if bare.endswith(";"):
        bare = bare[:-1]
    if not bare.strip():
        raise CaseError(f"{where}: no SQL statement found")
    if ";" in bare:
        raise CaseError(f"{where}: expected exactly one SQL statement")
    return sql[: len(bare)].strip()


def load_case(folder: Path) -> Case:
    missing = [name for name in FILES if not (folder / name).is_file()]
    if missing:
        raise CaseError(f"{folder.name}: missing {', '.join(missing)}")
    setup, before, fix, after, notes = (
        (folder / name).read_text(encoding="utf-8") for name in FILES
    )
    return Case(
        name=folder.name,
        setup=setup,
        before=_single_statement(before, f"{folder.name}/before.sql"),
        fix=fix,
        after=_single_statement(after, f"{folder.name}/after.sql"),
        notes=notes,
    )


def discover_cases(root: Path) -> list[Case]:
    """Load every NN-name folder under root, in number order."""
    return [load_case(p) for p in sorted(root.glob("[0-9][0-9]-*")) if p.is_dir()]


def measure(conn: psycopg.Connection, sql: str, repeats: int = 5) -> Measurement:
    """EXPLAIN ANALYZE a query several times and keep the median time.

    The text plan is taken first; it also warms the cache, so the timed runs
    compare plans rather than disk speed.
    """
    if repeats < 1:
        raise ValueError("repeats must be at least 1")
    text = conn.execute(f"EXPLAIN (ANALYZE, BUFFERS) {sql}").fetchall()
    times = []
    for _ in range(repeats):
        row = conn.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}").fetchone()
        output = row[0][0]
        times.append(output["Execution Time"])
    root = output["Plan"]
    return Measurement(
        plan_text="\n".join(line for (line,) in text),
        plan=root,
        median_ms=median(times),
        buffers=root["Shared Hit Blocks"] + root["Shared Read Blocks"],
    )


def run_case(conn: psycopg.Connection, case: Case, repeats: int = 5) -> CaseResult:
    """Run setup, before, fix and after, then roll everything back.

    DDL is transactional in PostgreSQL, so the rollback also removes indexes and
    tables the case created, and each case starts from the same base data.
    (Oracle commits on DDL; there each case would need its own clean-up script.)
    """
    with conn.transaction(force_rollback=True):
        # Serial, uncompiled plans are easier to read and vary less by machine.
        conn.execute("SET LOCAL max_parallel_workers_per_gather = 0")
        conn.execute("SET LOCAL jit = off")
        conn.execute(case.setup)
        before = measure(conn, case.before, repeats)
        rows_before = Counter(conn.execute(case.before).fetchall())
        conn.execute(case.fix)
        after = measure(conn, case.after, repeats)
        rows_after = Counter(conn.execute(case.after).fetchall())
    return CaseResult(case, before, after, same_rows=rows_before == rows_after)
