"""Question in, checked and cited answer out. All the rules live here, so they hold for any planner."""

from __future__ import annotations

import re
import threading
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

import duckdb

from ask import guard
from ask.plan import Plan
from ask.warehouse import Warehouse, citation_url

MAX_ROWS = 100
MAX_CITATIONS = 10
QUERY_SECONDS = 5
MAX_RESULT_CHARS = 100_000
MAX_EVIDENCE_ROWS = 50_000
MAX_EVIDENCE_CHARS = 5_000_000
MAX_QUESTION = 300
TOO_LARGE = "The result is too large. Return fewer rows and only the columns the question needs."

_BLANK = re.compile(r"\{(\w+)\}")
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


class Planner(Protocol):
    def plan(self, question: str) -> Plan: ...
    def retry(self, question: str, error: str) -> Plan: ...


@dataclass
class Answer:
    question: str
    status: str  # answered | refused | failed
    text: str
    reason: str | None = None  # why it was refused
    sql: str | None = None
    columns: list[str] = field(default_factory=list)
    rows: list[list] = field(default_factory=list)
    truncated: bool = False
    show_table: bool = False  # the sentence introduces the result instead of stating it
    citations: list[dict] = field(default_factory=list)
    cited_rows: int = 0  # how many source rows matched, of which `citations` shows the first few
    caveats: list[str] = field(default_factory=list)
    attempts: int = 1
    errors: list[str] = field(default_factory=list)
    cited_ids: list[str] = field(default_factory=list, repr=False)  # all of them, for the evaluation

    def as_dict(self) -> dict:
        out = asdict(self)
        del out["cited_ids"]
        return out


def answer(question: str, planner: Planner, warehouse: Warehouse) -> Answer:
    """Ask the planner, check its work, and give it one chance to fix a mistake."""
    question = " ".join(question.split())
    if not question or len(question) > MAX_QUESTION:
        return Answer(question[:MAX_QUESTION], "refused", f"Ask one question of up to {MAX_QUESTION} characters.", "invalid")
    plan, errors = planner.plan(question), []
    for attempt in (1, 2):
        try:
            result = execute(question, plan, warehouse)
            result.attempts, result.errors = attempt, errors
            return result
        except guard.Rejected as exc:
            errors.append(str(exc))
        if attempt == 1:
            plan = planner.retry(question, errors[-1])
    return Answer(question, "failed", "I couldn't write a query for this that passes the checks, so there is no answer to show.",
                  sql=plan.sql, attempts=2, errors=errors)


def execute(question: str, plan: Plan, warehouse: Warehouse) -> Answer:
    """Run one plan. Raises guard.Rejected with a message the planner can act on."""
    if not plan.can_answer:
        return Answer(question, "refused", _plain(plan.text) or "The snapshots don't hold this.", plan.refusal or "not_in_data")
    if not plan.sql or not plan.evidence_sql:
        raise guard.Rejected("An answer needs both sql and evidence_sql.")
    checked, evidence = guard.check(warehouse.con, plan.sql), guard.check(warehouse.con, plan.evidence_sql)

    # A day without a snapshot must never look like a count of zero.
    if gap := _only_uncovered(checked, warehouse):
        return Answer(question, "refused", gap, "outside_dates", sql=checked.sql)

    columns, rows = _run(warehouse.con, checked.sql, MAX_ROWS + 1)
    ids = _evidence(warehouse.con, evidence, checked)
    if not ids and any(value not in (None, 0) for row in rows for value in row):
        raise guard.Rejected("evidence_sql returned no rows, but the answer isn't empty. Select the row_id of the rows the answer comes from.")
    text = _fill(plan.text, question, columns, rows) if rows else "No rows in the snapshots match this."
    return Answer(question, "answered", text, sql=checked.sql, columns=columns,
                  rows=[[_json(v) for v in row] for row in rows[:MAX_ROWS]], truncated=len(rows) > MAX_ROWS,
                  show_table=len(rows) > 1 or bool(rows) and not _BLANK.search(plan.text),
                  citations=[{"row_id": i, "url": citation_url(i, warehouse.run_days)} for i in ids[:MAX_CITATIONS]], cited_rows=len(ids),
                  caveats=_caveats(checked, warehouse), cited_ids=ids)


def _run(con, sql: str, limit: int, max_chars: int = MAX_RESULT_CHARS) -> tuple[list[str], list[tuple]]:
    """Run checked SQL with limits on time and size. DuckDB measures the result before Python fetches it."""
    cursor = con.cursor()
    timer = threading.Timer(QUERY_SECONDS, cursor.interrupt)
    timer.start()
    try:
        (size,) = cursor.execute(f"SELECT sum(strlen(to_json(t)::VARCHAR)) FROM (SELECT * FROM (\n{sql}\n) LIMIT {limit}) t").fetchone()
        if size and size > max_chars:
            raise guard.Rejected(TOO_LARGE)
        cursor.execute(sql)
        return [d[0] for d in cursor.description], cursor.fetchmany(limit)
    except duckdb.InterruptException:
        raise guard.Rejected(f"The query took longer than {QUERY_SECONDS} seconds. Write a simpler one.") from None
    except duckdb.OutOfMemoryException:
        raise guard.Rejected(TOO_LARGE) from None
    except duckdb.Error as exc:
        raise guard.Rejected(f"DuckDB couldn't run the query: {str(exc)[:300]}") from None
    finally:
        timer.cancel()
        cursor.close()


def _evidence(con, evidence: guard.Checked, checked: guard.Checked) -> list[str]:
    """The row ids behind the answer. They must be real rows from the tables the answer used."""
    if stray := evidence.tables - checked.tables:
        raise guard.Rejected(f"evidence_sql reads {', '.join(sorted(stray))}, which sql doesn't use.")
    columns, rows = _run(con, evidence.sql, MAX_EVIDENCE_ROWS, MAX_EVIDENCE_CHARS)
    if columns != ["row_id"]:
        raise guard.Rejected("evidence_sql must return exactly one column, row_id.")
    ids = list(dict.fromkeys(row[0] for row in rows))
    for table in {str(i).split("/")[0] for i in ids}:
        if table not in evidence.tables:
            raise guard.Rejected("evidence_sql must return row_id values from the tables, not made-up ones.")
        real = {r[0] for r in con.cursor().execute(f"SELECT row_id FROM {table}").fetchall()}
        if any(i not in real for i in ids if i.startswith(f"{table}/")):
            raise guard.Rejected("evidence_sql returned a row_id that doesn't exist. Select row_id unchanged.")
    return ids


def _fill(template: str, question: str, columns: list[str], rows: list[tuple]) -> str:
    """Put query results into the sentence. The sentence may not state a number of its own."""
    unknown = [name for name in _BLANK.findall(template) if name not in columns]
    if unknown:
        raise guard.Rejected(f"The text uses {{{unknown[0]}}}, but sql returns: {', '.join(columns)}.")
    allowed = set(_NUMBER.findall(question))
    if loose := [n for n in _NUMBER.findall(_BLANK.sub("", template)) if n not in allowed]:
        raise guard.Rejected(f"The text states {loose[0]} directly. Return it from sql and refer to it as {{column}}.")
    if len(rows) > 1 and _BLANK.search(template):
        raise guard.Rejected("sql returns several rows, so the text can't use {column}. Introduce the table instead.")
    first = dict(zip(columns, rows[0]))
    return _plain(_BLANK.sub(lambda m: _show(first[m[1]]), template))


def _only_uncovered(checked: guard.Checked, warehouse: Warehouse) -> str | None:
    """A message when every date in the SQL is one we hold no rows for."""
    tables = checked.tables - {"runs"}
    if not checked.dates or not tables:
        return None
    gaps = set.union(*(warehouse.missing.get(t, set()) for t in tables))
    if all(d in gaps or not warehouse.first_day <= d <= warehouse.last_day for d in checked.dates):
        inside = sorted(d for d in checked.dates if d in gaps)
        if inside:
            return f"There is no snapshot of this for {_day(inside[0])}, so I can't say."
        if max(checked.dates) < warehouse.first_day or min(checked.dates) > warehouse.last_day:
            return f"The snapshots only cover {_day(warehouse.first_day)} to {_day(warehouse.last_day)}."
    return None


def _caveats(checked: guard.Checked, warehouse: Warehouse) -> list[str]:
    low = min(checked.dates, default=warehouse.first_day)
    high = max(checked.dates, default=warehouse.last_day)
    out = []
    for table in sorted(checked.tables - {"runs"}):
        gaps = sorted(d for d in warehouse.missing.get(table, ()) if min(low, high) <= d <= max(low, high))
        if gaps and low != high:
            out.append(f"{table} has no rows for {', '.join(_day(d) for d in gaps)}.")
    return out


def _day(d: date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def _show(value) -> str:
    if value is None:
        return "unknown"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, datetime):
        return f"{_day(value.date())} at {value:%H:%M} UTC"
    if isinstance(value, date):
        return _day(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, (float, Decimal)):
        return f"{float(value):,.4f}".rstrip("0").rstrip(".")
    if isinstance(value, (list, tuple)):
        return ", ".join(map(_show, value)) or "none"
    return str(value)


def _plain(text: str) -> str:
    return " ".join(text.split())


def _json(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (list, tuple)):
        return [_json(v) for v in value]
    return value
