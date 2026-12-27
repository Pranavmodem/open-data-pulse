"""The web page and its API.

    uvicorn ask.app:app --port 8000

Without a Claude API credential the page still runs: it shows the example questions
with their prepared reference queries, and says so.
"""

from __future__ import annotations

import json
import os
import time
from collections import OrderedDict, defaultdict, deque
from pathlib import Path
from threading import BoundedSemaphore, Lock
from typing import Callable

import anthropic
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ask.claude import ClaudePlanner, PlannerError, worst_call_usd
from ask.engine import MAX_QUESTION, answer
from ask.evals.run import RESULTS, reference
from ask.feeds import overview
from ask.warehouse import Warehouse, load

HERE = Path(__file__).parent
EXAMPLES = ("quake-strongest", "aqi-average-top3", "status-worst", "no-snapshot-day", "polars-or-pandas")
BUSY = "Other questions are being answered right now. Try again in a few seconds."
OPENING = "events-by-category"  # shown when the page loads, without calling the model


class Question(BaseModel):
    question: str = Field(max_length=MAX_QUESTION * 2)


def create_app(warehouse: Warehouse | None = None, make_planner: Callable[[Warehouse], object] | None = None,
               daily_usd: float = 2.0, per_minute: int = 6, at_once: int = 3, trusted_proxies: int = 0) -> FastAPI:
    warehouse = warehouse or load()
    questions = {q["id"]: q for q in json.loads((HERE / "evals/questions.json").read_text())["questions"]}
    prepared = {_key(q["question"]): q for q in questions.values()}
    feeds = overview(warehouse, questions)
    opening = answer(questions[OPENING]["question"], reference(questions[OPENING]), warehouse).as_dict() | {"source": "reference"}
    answers: OrderedDict[str, dict] = OrderedDict()
    recent: dict[str, deque] = defaultdict(deque)
    spent = {"day": "", "usd": 0.0, "running": 0}
    lock, slots = Lock(), BoundedSemaphore(at_once)
    reserve = 2 * worst_call_usd()  # a question makes at most two calls
    app = FastAPI(title="Ask open-data-pulse", docs_url=None, redoc_url=None)

    @app.get("/api/meta")
    def meta() -> dict:
        results = json.loads(RESULTS.read_text()) if RESULTS.exists() else None
        return {
            "live": make_planner is not None,
            "first_day": str(warehouse.first_day), "last_day": str(warehouse.last_day),
            "snapshots": warehouse.snapshots, "rows": sum(rows for f in feeds for _, rows in f["status"]),
            "feeds": feeds, "opening": opening, "prepared": [q["question"] for q in questions.values()],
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
            if key not in prepared:
                raise HTTPException(503, "Live questions are switched off on this copy. Start typing to pick one of the prepared ones.")
            return _remember(key, answer(body.question, reference(prepared[key]), warehouse).as_dict() | {"source": "reference"})
        if not slots.acquire(blocking=False):
            raise HTTPException(503, BUSY)
        try:
            _start(_visitor(request))
            planner = None
            try:
                planner = make_planner(warehouse)
                result = answer(body.question, planner, warehouse).as_dict() | {"source": "model"}
            except (anthropic.APIError, PlannerError):
                raise HTTPException(502, "The model couldn't be reached. Try again in a minute.") from None
            finally:
                with lock:  # swap the reservation for the real cost
                    spent["running"] -= 1
                    spent["usd"] += planner.cost if planner else 0.0
        finally:
            slots.release()
        return _remember(key, result) if result["status"] != "failed" else result

    def _remember(key: str, result: dict) -> dict:
        with lock:
            answers[key] = result
            while len(answers) > 500:
                answers.popitem(last=False)
        return result

    def _visitor(request: Request) -> str:
        """Who is asking. X-Forwarded-For can be forged on the left, so count in from the right."""
        hops = [h.strip() for h in ",".join(request.headers.getlist("x-forwarded-for")).split(",") if h.strip()]
        if trusted_proxies and len(hops) >= trusted_proxies:
            return hops[-trusted_proxies]
        return request.client.host if request.client else "unknown"

    def _start(visitor: str) -> None:
        """Check both limits and set the money aside in one step. Both reset when the server restarts."""
        now, today = time.monotonic(), time.strftime("%F", time.gmtime())
        with lock:
            if spent["day"] != today:
                spent.update(day=today, usd=0.0)  # questions still running keep their reservations
            if spent["usd"] + reserve > daily_usd:
                raise HTTPException(503, "Today's budget for live questions is used up. The examples still work.")
            if spent["usd"] + (spent["running"] + 1) * reserve > daily_usd:
                raise HTTPException(503, BUSY)
            times = recent[visitor]
            while times and now - times[0] > 60:
                times.popleft()
            if len(times) >= per_minute:
                raise HTTPException(429, "That's a lot of questions. Wait a minute and try again.")
            times.append(now)
            spent["running"] += 1
            for name in [n for n, t in recent.items() if now - t[-1] > 60]:
                del recent[name]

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
    return create_app(make_planner=ClaudePlanner if _has_credential() else None, daily_usd=float(os.environ.get("ASK_DAILY_USD", "2")),
                      trusted_proxies=int(os.environ.get("ASK_TRUSTED_PROXIES", "0")))
