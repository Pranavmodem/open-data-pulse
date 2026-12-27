"""Grades answers against reference SQL run on the same frozen snapshot. No model is involved in grading."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from ask.engine import Answer
from ask.warehouse import Warehouse

TOLERANCE = 0.005  # accepts sensible rounding, such as 0.935 for 0.93502


def grade(item: dict, got: Answer, warehouse: Warehouse) -> dict:
    """outcome is 'correct' or says what went wrong. citations is only judged when the answer is right."""
    if not item["answerable"]:
        ok = got.status == "refused"
        return {"outcome": "correct" if ok else "answered_unanswerable" if got.status == "answered" else "failed",
                "refusal_matches": got.reason == item["refusal"] if ok else None, "citations": None}
    if got.status != "answered":
        return {"outcome": "wrong_refusal" if got.status == "refused" else "failed", "refusal_matches": None, "citations": None}
    references = [_fetch(warehouse, sql) for sql in [item["sql"], *item.get("accept", [])]]
    if not any(same_rows(reference, got.rows) for reference in references):
        return {"outcome": "wrong_answer", "refusal_matches": None, "citations": None}
    allowed = {row[0] for row in _fetch(warehouse, item["evidence_sql"])}
    return {"outcome": "correct", "refusal_matches": None, "citations": bool(got.cited_ids) and set(got.cited_ids) <= allowed}


def same_rows(reference: list, got: list) -> bool:
    """Same rows in any order. Extra columns are fine; a missing or extra row is not."""
    reference, got = _unique(reference), _unique(got)
    if len(reference) != len(got):
        return False
    left = list(got)
    for want in reference:
        match = next((row for row in left if _covers(row, want)), None)
        if match is None:
            return False
        left.remove(match)
    return True


def _covers(row: tuple, want: tuple) -> bool:
    left = list(row)
    for value in want:
        match = next((i for i, other in enumerate(left) if _equal(value, other)), None)
        if match is None:
            return False
        left.pop(match)
    return True


def _equal(a, b) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= TOLERANCE * max(abs(a), abs(b)) if a != int(a) or b != int(b) else a == b
    return a == b


def _unique(rows) -> list[tuple]:
    return list(dict.fromkeys(tuple(_normal(v) for v in row) for row in rows))


def _normal(value):
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float, Decimal)):
        return float(value)
    if isinstance(value, (datetime, date)):
        value = value.isoformat()
    if isinstance(value, (list, tuple)):
        return tuple(_normal(v) for v in value)
    text = " ".join(str(value).split()).casefold()
    return text[:10] if len(text) > 10 and text[4:5] == "-" and text[10:11] == "t" else text  # a timestamp counts as its day


def _fetch(warehouse: Warehouse, sql: str) -> list[tuple]:
    return warehouse.con.cursor().execute(sql).fetchall()
