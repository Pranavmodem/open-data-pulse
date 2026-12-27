"""Score the assistant on 60 labeled questions over a frozen snapshot.

    python -m ask.evals.run --planner reference     the reference SQL; must score 60/60
    python -m ask.evals.run --planner refuse-all    a useless planner; shows the floor
    python -m ask.evals.run --planner live          asks Claude, costs money, saves its replies
    python -m ask.evals.run --planner replay        re-runs the saved replies without a model

`replay --check` fails if the saved replies no longer produce the published scores.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from ask.engine import answer
from ask.evals.grade import grade
from ask.plan import Plan
from ask.warehouse import load

HERE = Path(__file__).parent
RECORDING, RESULTS = HERE / "recording.json", HERE / "results.json"


class Fixed:
    """Replays a list of plans."""

    def __init__(self, plans: list[Plan]):
        self.plans = list(plans)

    def plan(self, question: str) -> Plan:
        return self.plans.pop(0)

    def retry(self, question: str, error: str) -> Plan:
        return self.plans.pop(0) if self.plans else Plan(can_answer=False, refusal="not_in_data", sql=None, evidence_sql=None, text="")


def reference(item: dict) -> Fixed:
    if item["answerable"]:
        plan = Plan(can_answer=True, refusal=None, sql=item["sql"], evidence_sql=item["evidence_sql"],
                    text=item.get("text", "Here is what the snapshots show."))
    else:
        plan = Plan(can_answer=False, refusal=item["refusal"], sql=None, evidence_sql=None,
                    text=item.get("text", "The snapshots don't hold this."))
    return Fixed([plan, plan])


def refuse_all(item: dict) -> Fixed:
    return Fixed([Plan(can_answer=False, refusal="not_in_data", sql=None, evidence_sql=None, text="No.")])


def score(rows: list[dict]) -> dict:
    """Errors are infrastructure failures, so they are reported and never counted as model mistakes."""
    graded = [r for r in rows if r["outcome"] != "error"]
    yes, no = [r for r in graded if r["answerable"]], [r for r in graded if not r["answerable"]]
    right = [r for r in yes if r["outcome"] == "correct"]
    return {
        "questions": len(rows), "errors": len(rows) - len(graded),
        "correct": sum(r["outcome"] == "correct" for r in graded),
        "answers_right": [len(right), len(yes)],
        "refusals_right": [sum(r["outcome"] == "correct" for r in no), len(no)],
        "citations_right": [sum(bool(r["citations"]) for r in right), len(right)],
        "needed_a_retry": sum(r["attempts"] > 1 for r in graded),
        "outcomes": dict(sorted(Counter(r["outcome"] for r in graded).items())),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score the assistant on the labeled questions.")
    parser.add_argument("--planner", choices=("reference", "refuse-all", "live", "replay"), required=True)
    parser.add_argument("--check", action="store_true", help="fail unless the scores match results.json")
    parser.add_argument("--only", nargs="+", metavar="ID", help="run only these questions (never saved)")
    args = parser.parse_args(argv)

    spec = json.loads((HERE / "questions.json").read_text())
    items = [q for q in spec["questions"] if not args.only or q["id"] in args.only]
    warehouse = load(through=date.fromisoformat(spec["through"]))
    recorded = json.loads(RECORDING.read_text())["replies"] if args.planner == "replay" else {}
    replies: dict[str, dict] = {}

    def run(item: dict) -> dict:
        base = {"id": item["id"], "answerable": item["answerable"], "attempts": 1, "citations": None}
        if args.planner == "live":
            import anthropic
            from ask.claude import ClaudePlanner
            planner = ClaudePlanner(warehouse, client=anthropic.Anthropic(timeout=60.0, max_retries=4))
        elif args.planner == "replay":
            planner = Fixed([Plan(**p) for p in recorded[item["id"]]["plans"]])
        else:
            planner = reference(item) if args.planner == "reference" else refuse_all(item)
        try:
            got = answer(item["question"], planner, warehouse)
        except Exception as exc:
            if args.planner != "live":
                raise
            return base | {"outcome": "error", "detail": f"{type(exc).__name__}: {exc}"[:200]}
        if args.planner == "live":
            replies[item["id"]] = {"plans": [p.model_dump() for p in planner.plans], "calls": planner.calls, "usd": round(planner.cost, 5)}
        return base | grade(item, got, warehouse) | {"attempts": got.attempts, "text": got.text}

    with ThreadPoolExecutor(max_workers=4 if args.planner == "live" else 1) as pool:
        rows = list(pool.map(run, items))
    summary = score(rows)
    for r in rows:
        if r["outcome"] != "correct" or r["citations"] is False:
            print(f"{r['id']:20} {r['outcome']}{'' if r['citations'] is not False else ', wrong citations'}  {r.get('detail') or r.get('text', '')[:100]}")
    print(json.dumps(summary, indent=2))

    if args.planner == "live" and not args.only and not summary["errors"]:
        info = _run_info(warehouse)
        RECORDING.write_text(json.dumps(info | {"replies": dict(sorted(replies.items()))}, indent=1, ensure_ascii=False) + "\n")
        RESULTS.write_text(json.dumps(info | {"usd": round(sum(r["usd"] for r in replies.values()), 4), "summary": summary,
                                                 "rows": rows}, indent=1, ensure_ascii=False) + "\n")
        print(f"Saved {RECORDING.name} and {RESULTS.name}")
    if args.check:
        published = json.loads(RESULTS.read_text())["summary"]
        if published != summary:
            print(f"The published scores were {json.dumps(published)}", file=sys.stderr)
            return 1
        print("Scores match results.json")
    return 1 if summary["errors"] else 0


def _run_info(warehouse) -> dict:
    from ask.claude import EFFORT, MODEL, ClaudePlanner
    prompt = ClaudePlanner(warehouse).system
    return {"model": MODEL, "effort": EFFORT, "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}


if __name__ == "__main__":
    sys.exit(main())
