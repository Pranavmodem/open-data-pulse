"""The web page and its API.

    uvicorn ask.app:app --port 8000

Without a Claude API credential the page still runs: it shows the example questions
with their hand-written reference queries, and says so.
"""

from __future__ import annotations

import json
import os
import time
from collections import OrderedDict, defaultdict, deque
from pathlib import Path
from threading import Lock
from typing import Callable

import anthropic
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ask.claude import ClaudePlanner, PlannerError
from ask.engine import MAX_QUESTION, answer
from ask.evals.run import RESULTS, reference
from ask.warehouse import Warehouse, load

HERE = Path(__file__).parent
EXAMPLES = ("quake-strongest", "postgres-growth", "status-worst", "events-by-category", "no-snapshot-day", "polars-or-pandas")


class Question(BaseModel):
    question: str = Field(max_length=MAX_QUESTION * 2)


def create_app(warehouse: Warehouse | None = None, make_planner: Callable[[Warehouse], object] | None = None,
               daily_usd: float = 2.0, per_minute: int = 6) -> FastAPI:
    warehouse = warehouse or load()
    questions = {q["id"]: q for q in json.loads((HERE / "evals/questions.json").read_text())["questions"]}
    examples = {_key(questions[i]["question"]): questions[i] for i in EXAMPLES}
    answers: OrderedDict[str, dict] = OrderedDict()
    recent: dict[str, deque] = defaultdict(deque)
    spent = {"day": "", "usd": 0.0}
    lock = Lock()
    app = FastAPI(title="Ask open-data-pulse", docs_url=None, redoc_url=None)

    @app.get("/api/meta")
    def meta() -> dict:
        results = json.loads(RESULTS.read_text()) if RESULTS.exists() else None
        return {
            "live": make_planner is not None,
            "first_day": str(warehouse.first_day), "last_day": str(warehouse.last_day),
            "snapshots": warehouse.snapshots,
            "examples": [questions[i]["question"] for i in EXAMPLES],
            "scores": results and {k: results[k] for k in ("model", "effort", "ran_at", "summary")},
        }

    @app.post("/api/ask")
    def ask(body: Question, request: Request) -> dict:
        key = _key(body.question)
        with lock:
            if key in answers:
                answers.move_to_end(key)
                return answers[key]
        if make_planner is None:
            if key not in examples:
                raise HTTPException(503, "Live questions are switched off here. Try one of the examples.")
            return _remember(key, answer(body.question, reference(examples[key]), warehouse).as_dict() | {"source": "reference"})
        _limit(request.client.host if request.client else "unknown")
        planner = make_planner(warehouse)
        try:
            result = answer(body.question, planner, warehouse).as_dict() | {"source": "model"}
        except (anthropic.APIError, PlannerError):
            raise HTTPException(502, "The model couldn't be reached. Try again in a minute.") from None
        finally:
            with lock:
                spent["usd"] += getattr(planner, "cost", 0.0)
        return _remember(key, result) if result["status"] != "failed" else result

    def _remember(key: str, result: dict) -> dict:
        with lock:
            answers[key] = result
            while len(answers) > 500:
                answers.popitem(last=False)
        return result

    def _limit(visitor: str) -> None:
        """Per-visitor rate limit, then a daily spending cap. Both reset when the server restarts."""
        now, today = time.monotonic(), time.strftime("%F", time.gmtime())
        with lock:
            if spent["day"] != today:
                spent.update(day=today, usd=0.0)
            if spent["usd"] >= daily_usd:
                raise HTTPException(503, "Today's budget for live questions is used up. The examples still work.")
            times = recent[visitor]
            while times and now - times[0] > 60:
                times.popleft()
            if len(times) >= per_minute:
                raise HTTPException(429, "That's a lot of questions. Wait a minute and try again.")
            times.append(now)
            if len(recent) > 10_000:
                recent.clear()

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(HERE / "static/index.html")

    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    return app


def _key(question: str) -> str:
    return " ".join(question.split()).casefold()


def _has_credential() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get("ANTHROPIC_PROFILE"))


def __getattr__(name: str):
    """Build the app only when a server asks for it, so importing this module stays cheap."""
    if name != "app":
        raise AttributeError(name)
    return create_app(make_planner=ClaudePlanner if _has_credential() else None, daily_usd=float(os.environ.get("ASK_DAILY_USD", "2")))
