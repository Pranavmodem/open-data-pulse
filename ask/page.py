"""What the page shows, and a copy of it as plain files that needs no server.

    python -m ask.page site

The copy answers the prepared questions only. Nothing in it calls a model.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from ask.engine import answer
from ask.evals.run import RESULTS, reference
from ask.feeds import overview
from ask.warehouse import Warehouse, load

HERE = Path(__file__).parent
EXAMPLES = ("quake-strongest", "aqi-average-top3", "status-worst", "no-snapshot-day", "polars-or-pandas")
OPENING = "events-by-category"  # shown when the page loads, without calling the model


def questions() -> dict[str, dict]:
    """The prepared questions. The ones whose answer changes as snapshots are added stay in the test set only."""
    spec = json.loads((HERE / "evals/questions.json").read_text())
    return {q["id"]: q for q in spec["questions"] if not q.get("frozen_only")}


def prepared_answer(item: dict, warehouse: Warehouse) -> dict:
    return answer(item["question"], reference(item), warehouse).as_dict() | {"source": "reference"}


def page_data(warehouse: Warehouse, live: bool = False) -> dict:
    items, results = questions(), json.loads(RESULTS.read_text()) if RESULTS.exists() else None
    feeds = overview(warehouse, items)
    return {
        "live": live,
        "first_day": str(warehouse.first_day), "last_day": str(warehouse.last_day),
        "snapshots": warehouse.snapshots, "rows": sum(rows for f in feeds for _, rows in f["status"]),
        "feeds": feeds, "opening": prepared_answer(items[OPENING], warehouse),
        "prepared": [q["question"] for q in items.values()],
        "examples": [items[i]["question"] for i in EXAMPLES],
        "scores": results and {k: results[k] for k in ("model", "effort", "ran_at", "summary")},
    }


def build(warehouse: Warehouse, to: Path) -> list[str]:
    """Write the page to a folder. Returns the questions left out because new data broke their answer."""
    data = page_data(warehouse)
    answers = {q["question"]: prepared_answer(q, warehouse) for q in questions().values()}
    broken = [q for q, a in answers.items() if a["status"] == "failed"]
    if data["opening"]["question"] in broken or len(broken) > len(answers) // 10:
        raise RuntimeError(f"too many prepared answers failed: {broken}")
    data["answers"] = {q: a for q, a in answers.items() if q not in broken}
    data["prepared"], data["examples"] = ([q for q in data[k] if q not in broken] for k in ("prepared", "examples"))

    html = (HERE / "static/index.html").read_text()
    if html.count('data-from="api/meta"') != 1:
        raise RuntimeError("index.html no longer says where its data comes from")
    shutil.copytree(HERE / "static", to / "static", dirs_exist_ok=True, ignore=shutil.ignore_patterns("index.html"))
    (to / "index.html").write_text(html.replace('data-from="api/meta"', 'data-from="data.json"'))
    (to / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False))
    return broken


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m ask.page FOLDER")
    target, warehouse = Path(sys.argv[1]), load()
    left_out = build(warehouse, target)
    print(f"Wrote {target} with {len(questions()) - len(left_out)} answers, up to {warehouse.last_day}")
    for question in left_out:
        print(("::warning::" if os.environ.get("GITHUB_ACTIONS") else "") + f"Left out, its answer failed: {question}")
