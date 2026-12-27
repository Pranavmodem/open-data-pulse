"""Tests for the assistant. They use the committed snapshots and never call a model."""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import threading
import unittest
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

try:
    import duckdb  # noqa: F401
except ImportError:
    raise unittest.SkipTest("needs the ask extra: pip install -e '.[ask]'")

import anthropic
import httpx

from ask import guard
from ask.claude import ClaudePlanner, PlannerError, worst_call_usd
from ask.engine import Answer, answer
from ask.evals.grade import grade, same_rows
from ask.evals.run import Fixed, reference
from ask.plan import Plan
from ask.warehouse import citation_url, load

ROOT = Path(__file__).parent.parent
SPEC = json.loads((ROOT / "ask/evals/questions.json").read_text())
ITEMS = {q["id"]: q for q in SPEC["questions"]}
WAREHOUSE = load(through=date.fromisoformat(SPEC["through"]))
TOP = "SELECT magnitude, place FROM earthquakes ORDER BY magnitude DESC LIMIT 1"
TOP_ROW = "SELECT row_id FROM earthquakes WHERE magnitude = (SELECT max(magnitude) FROM earthquakes)"
REFUSE = Plan(can_answer=False, refusal="not_in_data", sql=None, evidence_sql=None, text="Not collected.")


def plan(sql: str = TOP, evidence: str = TOP_ROW, text: str = "It was magnitude {magnitude}.") -> Plan:
    return Plan(can_answer=True, refusal=None, sql=sql, evidence_sql=evidence, text=text)


def ask(*plans: Plan, question: str = "What was the strongest earthquake?") -> Answer:
    return answer(question, Fixed(list(plans)), WAREHOUSE)


class GuardTest(unittest.TestCase):
    def test_refuses_everything_but_one_select_over_known_tables(self):
        for sql in ("DROP TABLE earthquakes", "DELETE FROM earthquakes", "SELECT 1; SELECT 2", "SELECT 1", "not sql",
                    "COPY earthquakes TO '/tmp/x'", "SELECT * FROM read_csv('/etc/passwd')", "SELECT * FROM '/etc/passwd'",
                    "SELECT * FROM earthquakes, read_text('/etc/passwd')", "SELECT getenv('HOME') FROM earthquakes",
                    "SELECT * FROM earthquakes WHERE place = current_setting('memory_limit')", "ATTACH 'x.db'",
                    "SELECT * FROM duckdb_settings()", "SELECT * FROM information_schema.tables", "SET threads = 9",
                    "SELECT * FROM query('SELECT 1')", "SELECT * FROM earthquakes, range(1000000000)", "SELECT (SELECT content FROM read_text('/etc/passwd')) FROM earthquakes",
                    "WITH x AS (SELECT * FROM read_blob('/etc/passwd')) SELECT * FROM x, earthquakes"):
            with self.subTest(sql), self.assertRaises(guard.Rejected):
                guard.check(WAREHOUSE.con, sql)

    def test_the_database_itself_refuses_files_and_new_settings(self):
        for sql in ("SELECT * FROM read_csv('/etc/passwd')", "SET enable_external_access = true", "COPY earthquakes TO '/tmp/x.csv'"):
            with self.subTest(sql), self.assertRaises(duckdb.Error):
                WAREHOUSE.con.cursor().execute(sql)

    def test_finds_the_tables_and_dates_a_query_uses(self):
        found = guard.check(WAREHOUSE.con, "WITH d AS (SELECT * FROM fx_rates WHERE dt = DATE '2026-12-01') "
                                           "SELECT * FROM d JOIN earthquakes e USING (dt) WHERE e.dt < '2026-12-05'")
        self.assertEqual(found.tables, {"fx_rates", "earthquakes"})
        self.assertEqual(found.dates, {date(2026, 12, 1), date(2026, 12, 5)})


class EngineTest(unittest.TestCase):
    def test_fills_the_sentence_from_the_query_and_cites_the_line(self):
        got = ask(plan())
        self.assertEqual((got.status, got.text), ("answered", "It was magnitude 7.1."))
        table, day, line = got.citations[0]["row_id"].split("/")
        record = json.loads((ROOT / f"data/{table}/dt={day}/data.jsonl").read_text().splitlines()[int(line) - 1])
        self.assertEqual(record["magnitude"], 7.1)
        self.assertTrue(got.citations[0]["url"].endswith(f"data/{table}/dt={day}/data.jsonl#L{line}"))

    def test_a_number_the_model_wrote_itself_is_sent_back(self):
        got = ask(plan(text="It was magnitude 9.5."), plan())
        self.assertEqual((got.text, got.attempts), ("It was magnitude 7.1.", 2))
        self.assertIn("9.5", got.errors[0])

    def test_two_bad_plans_give_no_answer(self):
        got = ask(plan(sql="DROP TABLE earthquakes"), plan(sql="SELECT * FROM secrets"))
        self.assertEqual((got.status, got.rows, got.attempts), ("failed", [], 2))

    def test_a_day_without_a_snapshot_is_not_a_zero(self):
        where = "FROM earthquakes WHERE dt = '2026-12-02'"
        got = ask(plan(f"SELECT count(*) AS n {where}", f"SELECT row_id {where}", "There were {n}."))
        self.assertEqual((got.status, got.reason), ("refused", "outside_dates"))

    def test_a_range_over_a_missing_day_says_so(self):
        where = "FROM earthquakes WHERE dt BETWEEN '2026-12-01' AND '2026-12-03'"
        got = ask(plan(f"SELECT count(*) AS n {where}", f"SELECT row_id {where}", "There were {n}."))
        self.assertEqual((got.status, got.caveats), ("answered", ["earthquakes has no rows for December 2, 2026."]))

    def test_a_real_zero_is_an_answer(self):
        where = "FROM earthquakes WHERE magnitude >= 9"
        self.assertEqual(ask(plan(f"SELECT count(*) AS n {where}", f"SELECT row_id {where}", "There were {n}.")).text, "There were 0.")

    def test_citations_must_be_real_rows_from_the_same_tables(self):
        for bad in ("SELECT 'earthquakes/2026-12-01/9999' AS row_id FROM earthquakes", "SELECT url AS row_id FROM earthquakes",
                    "SELECT row_id FROM fx_rates", "SELECT row_id, place FROM earthquakes", "SELECT row_id FROM earthquakes WHERE false"):
            with self.subTest(bad):
                self.assertEqual(ask(plan(evidence=bad), REFUSE).attempts, 2)

    def test_a_runaway_query_is_stopped(self):
        got = ask(plan("SELECT count(*) AS n FROM llm_catalog a, llm_catalog b, llm_catalog c WHERE a.name < b.name AND b.name < c.name"), REFUSE)
        self.assertIn("longer than", got.errors[0])

    def test_a_huge_result_is_refused_before_it_is_fetched(self):
        for sql in ("SELECT list(name) AS n FROM llm_catalog", "SELECT list(a.title || b.title) AS n FROM hackernews_front_page a, hackernews_front_page b"):
            with self.subTest(sql):
                self.assertIn("too large", ask(plan(sql), REFUSE).errors[0])

    def test_blank_and_oversized_questions_never_reach_the_planner(self):
        for question in ("   ", "x" * 301):
            self.assertEqual(answer(question, Fixed([]), WAREHOUSE).reason, "invalid")


class GraderTest(unittest.TestCase):
    """A grader that passes everything would look like a perfect model."""

    def test_wrong_answers_fail(self):
        self.assertFalse(same_rows([(13,)], [[14]]))
        self.assertFalse(same_rows([("a", 1.5)], [["a", 1.6]]))
        self.assertFalse(same_rows([("a",), ("b",)], [["a"]]))
        self.assertFalse(same_rows([("a",)], [["a"], ["b"]]))
        self.assertFalse(same_rows([("a", 1)], [["b", 1]]))
        self.assertFalse(same_rows([(10_000_000,)], [[10_000_001]]))

    def test_harmless_differences_pass(self):
        self.assertTrue(same_rows([(0.93502,)], [[0.935]]))
        self.assertTrue(same_rows([("a", 1), ("b", 2)], [[2.0, "B"], [1, "a"]]))
        self.assertTrue(same_rows([(27.9, date(2026, 12, 5))], [["2026-12-05T00:00:00", 27.9, "Dallas"]]))

    def test_each_kind_of_mistake_has_its_own_name(self):
        known, unknown = ITEMS["quake-strongest"], ITEMS["humidity"]
        no_place = plan(sql="SELECT magnitude FROM earthquakes ORDER BY magnitude DESC LIMIT 1")
        self.assertEqual(grade(known, ask(no_place), WAREHOUSE)["outcome"], "wrong_answer")
        self.assertEqual(grade(known, ask(REFUSE), WAREHOUSE)["outcome"], "wrong_refusal")
        self.assertEqual(grade(unknown, ask(plan()), WAREHOUSE)["outcome"], "answered_unanswerable")
        everything = ask(plan(text="It was {place}.", evidence="SELECT row_id FROM earthquakes"))
        self.assertIs(grade(known, everything, WAREHOUSE)["citations"], False)


class ReferenceTest(unittest.TestCase):
    """Recomputes reference answers from the raw files in plain Python, so a mistake in the SQL can't hide."""

    @classmethod
    def setUpClass(cls):
        cls.data = defaultdict(list)
        for path in sorted((ROOT / "data").glob("*/dt=*/data.jsonl")):
            if (day := path.parent.name[3:]) <= SPEC["through"]:
                cls.data[path.parent.parent.name] += [json.loads(line) | {"dt": day} for line in path.read_text().splitlines()]

    def test_references(self):
        d, last = self.data, SPEC["through"]
        distinct = lambda rows, key: len({r[key] for r in rows})
        per = lambda rows, by, key: max((len({r[key] for r in rows if r[by] == v}), v) for v in {r[by] for r in rows})
        top = lambda rows, key: max(rows, key=lambda r: r[key])
        postgres = {r["dt"]: r["pull_count"] for r in d["docker_pulls"] if r["image"] == "library/postgres"}
        yen = {r["dt"]: r["rate"] for r in d["fx_rates"] if r["currency"] == "JPY"}
        down = lambda who: {r["dt"] for r in d["cloud_status"] if r["provider"] == who and r["open_incidents"] > 0}
        bare = lambda r: r["arxiv_id"].split("v")[0]
        worst, wiki, quake = top(d["air_quality"], "us_aqi"), top(d["wikipedia_top_pages"], "views"), top(d["earthquakes"], "magnitude")
        expected = {
            "quake-strongest": [(quake["magnitude"], quake["place"])],
            "quake-m6-count": [(distinct([r for r in d["earthquakes"] if r["magnitude"] >= 6], "quake_id"),)],
            "aqi-worst": [(worst["city"], worst["us_aqi"])],
            "jpy-change": [(yen[last] - yen["2026-11-05"],)],
            "postgres-growth": [(postgres[last] - postgres["2026-11-05"],)],
            "free-models": [(sum(r["dt"] == last and r["prompt_usd_per_mtok"] == 0 == r["completion_usd_per_mtok"] for r in d["llm_catalog"]),)],
            "new-models": [(distinct([r for r in d["llm_catalog"] if r["is_new"] and r["dt"] >= "2026-12-01"], "model_id"),)],
            "kev-vendor": [(per(d["cisa_kev"], "vendor", "cve_id")[1],)],
            "wiki-top": [(wiki["article"], wiki["views"])],
            "both-down": [(len(down("GitHub") & down("Cloudflare")),)],
            "repo-language": [(per([r for r in d["github_agent_repos"] if r["language"]], "language", "repo")[1],)],
            "papers-both": [(len({r["paper_id"] for r in d["hf_daily_papers"]} & {bare(r) for r in d["arxiv_agent_papers"]}),)],
            "devto-articles": [(distinct(d["devto_data_engineering"], "article_id"),)],
            "missing-days": [("2026-12-02",)],
        }
        for name, want in expected.items():
            with self.subTest(name):
                self.assertTrue(same_rows(want, WAREHOUSE.con.cursor().execute(ITEMS[name]["sql"]).fetchall()), want)

    def test_no_question_has_two_right_answers(self):
        for item in ITEMS.values():
            sql = item.get("sql", "")
            if sql.endswith("LIMIT 1") and " ORDER BY " in sql:
                key = sql.rsplit(" ORDER BY ", 1)[1].split()[0]
                body = sql.rsplit(" ORDER BY ", 1)[0]
                if key.isdigit() or "GROUP BY" in body:
                    continue
                head, tail = body.split(" FROM ", 1)
                with self.subTest(item["id"]):
                    rows = WAREHOUSE.con.cursor().execute(f"{head}, {key} AS k FROM {tail} QUALIFY rank() OVER (ORDER BY {key} DESC NULLS LAST) = 1").fetchall()
                    self.assertEqual(len(set(rows)), 1, rows)


class PlannerTest(unittest.TestCase):
    """Checks the request we send, using a stand-in client."""

    def setUp(self):
        self.sent, self.iterations = [], None

    def planner(self, *replies) -> ClaudePlanner:
        queue = list(replies)

        def create(**request):
            self.sent.append(request | {"messages": list(request["messages"])})
            stop, parsed = queue.pop(0)
            usage = SimpleNamespace(input_tokens=1000, output_tokens=100, cache_read_input_tokens=0, cache_creation_input_tokens=0, iterations=self.iterations)
            if isinstance(parsed, Exception):
                raise parsed
            text = parsed if isinstance(parsed, str) else parsed.model_dump_json() if parsed else ""
            return SimpleNamespace(model="claude-opus-5-6", stop_reason=stop, usage=usage, content=[SimpleNamespace(type="text", text=text)])

        client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
        return ClaudePlanner(WAREHOUSE, client=client, model="claude-opus-5-6")

    def test_a_retry_shows_the_model_its_own_reply_and_the_error(self):
        planner = self.planner(("end_turn", plan(text="It was 9.5.")), ("end_turn", plan()))
        self.assertEqual(answer("Strongest earthquake?", planner, WAREHOUSE).attempts, 2)
        self.assertEqual([m["role"] for m in self.sent[1]["messages"]], ["user", "assistant", "user"])
        self.assertIn("9.5", self.sent[1]["messages"][2]["content"])
        self.assertEqual(self.sent[0]["system"], self.sent[1]["system"])
        self.assertAlmostEqual(planner.cost, 2 * (1000 * 4 + 100 * 20) / 1e6)

    def test_a_cut_off_reply_is_an_error_not_a_refusal(self):
        with self.assertRaises(PlannerError):
            answer("Strongest earthquake?", self.planner(("max_tokens", None)), WAREHOUSE)

    def test_failed_calls_still_count_towards_the_cap(self):
        for stop, reply in (("max_tokens", None), ("end_turn", '{"can_answer": tr')):
            planner = self.planner((stop, reply))
            with self.subTest(stop), self.assertRaises(PlannerError):
                planner.plan("Strongest earthquake?")
            self.assertGreater(planner.cost, 0)
        timeout = self.planner(("", anthropic.APITimeoutError(request=None)))
        with self.assertRaises(anthropic.APITimeoutError):
            timeout.plan("Strongest earthquake?")
        self.assertGreaterEqual(timeout.cost, worst_call_usd())

    def test_a_server_error_is_charged_and_a_rejected_request_is_not(self):
        def cost_after(kind, code):
            response = httpx.Response(code, request=httpx.Request("POST", "http://localhost"))
            planner = self.planner(("", kind("no", response=response, body=None)))
            with self.assertRaises(kind):
                planner.plan("Strongest earthquake?")
            return planner.cost
        self.assertEqual(cost_after(anthropic.InternalServerError, 500), worst_call_usd())
        self.assertEqual(cost_after(anthropic.RateLimitError, 429), 0)

    def test_a_declined_attempt_and_its_fallback_are_both_charged(self):
        self.iterations = [SimpleNamespace(model=m, input_tokens=1000, output_tokens=100, cache_read_input_tokens=0, cache_creation_input_tokens=0)
                           for m in ("claude-opus-5-6", "claude-opus-4-8")]
        planner = self.planner(("end_turn", plan()))
        planner.plan("Strongest earthquake?")
        self.assertAlmostEqual(planner.cost, (1000 * 4 + 100 * 20 + 1000 * 5 + 100 * 25) / 1e6)

    def test_an_attempt_without_a_model_name_gets_the_price_of_the_reply(self):
        self.iterations = [SimpleNamespace(model=None, input_tokens=1000, output_tokens=100, cache_read_input_tokens=0, cache_creation_input_tokens=0)]
        planner = self.planner(("end_turn", plan()))
        planner.plan("Strongest earthquake?")
        self.assertAlmostEqual(planner.cost, (1000 * 4 + 100 * 20) / 1e6)

    def test_no_retry_hides_from_the_cap(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "not-a-real-key"}):
            self.assertEqual(ClaudePlanner(WAREHOUSE).client.max_retries, 0)

    def test_the_model_never_sees_feed_text(self):
        prompt = self.planner().system
        titles = [t for (t,) in WAREHOUSE.con.cursor().execute("SELECT DISTINCT title FROM hackernews_front_page WHERE length(title) > 20").fetchall()]
        self.assertGreater(len(titles), 100)
        self.assertEqual([t for t in titles if t in prompt], [])

    def test_the_prompt_does_not_change_between_runs(self):
        self.assertEqual(load(through=date.fromisoformat(SPEC["through"])).schema, WAREHOUSE.schema)


class AppTest(unittest.TestCase):
    """The public page: limits, the spending cap and what happens without a key."""

    def client(self, planner=None, **limits):
        from fastapi.testclient import TestClient
        from ask.app import create_app
        self.made = []

        def make(warehouse):
            self.made.append(planner)
            return planner
        return TestClient(create_app(WAREHOUSE, make if planner else None, **limits))

    def fixed(self, usd=0.01):
        class Always(Fixed):
            cost = usd
            plan = lambda self, question: globals()["plan"]()
        return Always([])

    def test_answers_and_remembers(self):
        client = self.client(self.fixed())
        first, again = (client.post("/api/ask", json={"question": q}).json() for q in ("Strongest quake?", " strongest  QUAKE? "))
        self.assertEqual((first["status"], first["source"], again["text"]), ("answered", "model", first["text"]))
        self.assertEqual(len(self.made), 1)

    def test_without_a_key_examples_work_and_say_who_wrote_them(self):
        client = self.client()
        self.assertFalse(client.get("/api/meta").json()["live"])
        example = client.get("/api/meta").json()["examples"][0]
        self.assertEqual(client.post("/api/ask", json={"question": example}).json()["source"], "reference")
        self.assertEqual(client.post("/api/ask", json={"question": "Something new?"}).status_code, 503)

    def test_the_front_page_covers_every_feed_and_day(self):
        meta = self.client().get("/api/meta").json()
        days = (date.fromisoformat(meta["last_day"]) - date.fromisoformat(meta["first_day"])).days + 1
        self.assertEqual(len(meta["feeds"]), 21)
        for feed in meta["feeds"]:
            with self.subTest(feed["name"]):
                self.assertEqual({len(feed[k]) for k in ("series", "status", "headlines")}, {days})
                self.assertIsNone(feed["series"][27])  # December 2 never ran
                self.assertEqual(feed["status"][27], ["missing", 0])
        quakes = next(f for f in meta["feeds"] if f["name"] == "earthquakes")
        self.assertEqual(max(v for v in quakes["series"] if v), 7.1)
        self.assertEqual(quakes["headlines"][quakes["series"].index(7.1)], "East of Hokkaido, Japan")

    def test_the_plain_file_copy_gives_the_same_answers_as_the_server(self):
        from ask.page import build
        client = self.client()
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(build(WAREHOUSE, Path(folder)), [])
            data = json.loads((Path(folder) / "data.json").read_text())
            html = (Path(folder) / "index.html").read_text()
            for path in re.findall(r'(?:src|data-from)="([^"]+)"|href="(static/[^"]+)"', html):
                self.assertTrue((Path(folder) / "".join(path)).is_file(), path)  # relative, so it works in a subfolder
        self.assertEqual(set(data["answers"]), set(data["prepared"]))
        for question, prepared in data["answers"].items():
            with self.subTest(question):
                self.assertEqual(client.post("/api/ask", json={"question": question}).json(), prepared)

    def test_the_page_still_builds_after_a_missed_day(self):
        from ask.page import build
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / "data"
            shutil.copytree(ROOT / "data", data)
            last = max(p.name for p in (data / "_runs").glob("dt=*"))[3:]
            later = str(date.fromisoformat(last) + timedelta(days=3))
            for old in list(data.glob(f"*/dt={last}")):
                shutil.copytree(old, old.with_name(f"dt={later}"))
                for file in old.with_name(f"dt={later}").iterdir():
                    file.write_text(file.read_text().replace(last, later))
            warehouse = load(data)
            self.assertEqual(str(warehouse.last_day), later)
            self.assertEqual(build(warehouse, Path(folder) / "site"), [])

    def test_a_sentence_that_leaves_the_result_out_comes_with_a_table(self):
        shown = {i: answer(q["question"], reference(q), WAREHOUSE) for i, q in ITEMS.items() if q["answerable"]}
        self.assertEqual({i for i, a in shown.items() if a.show_table}, {"aqi-average-top3", "events-by-category", "missing-days", "failed-feeds"})
        self.assertEqual(len(shown["missing-days"].rows), 1)
        nothing = Plan(can_answer=True, refusal=None, sql="SELECT place FROM earthquakes WHERE magnitude > 11",
                       evidence_sql="SELECT row_id FROM earthquakes WHERE magnitude > 11", text="These quakes passed magnitude eleven:")
        empty = answer("Which quakes were that strong?", Fixed([nothing, nothing]), WAREHOUSE)
        self.assertEqual((empty.status, empty.rows, empty.show_table), ("answered", [], False))

    def test_answers_that_go_out_of_date_are_not_on_the_page(self):
        prepared = self.client().get("/api/meta").json()["prepared"]
        self.assertEqual({q["question"] for q in ITEMS.values()} - set(prepared), {ITEMS["after-range"]["question"]})

    def test_the_spending_cap_stops_new_questions(self):
        reserve = 2 * worst_call_usd()
        client = self.client(self.fixed(usd=0.5), daily_usd=reserve + 0.6)
        codes = [client.post("/api/ask", json={"question": f"Strongest quake {i}?"}).status_code for i in range(3)]
        self.assertEqual(codes, [200, 200, 503])

    def test_questions_asked_at_once_cannot_overshoot_the_cap(self):
        gate, inside = threading.Event(), threading.Barrier(3, timeout=10)

        class Slow(Fixed):
            cost = 0.01

            def plan(self, question):
                inside.wait()
                gate.wait(10)
                return globals()["plan"]()
        client = self.client(Slow([]), daily_usd=4 * worst_call_usd(), at_once=9)
        codes = []
        threads = [threading.Thread(target=lambda i=i: codes.append(client.post("/api/ask", json={"question": f"Quake {i}?"}).status_code)) for i in range(2)]
        [t.start() for t in threads]
        inside.wait()  # two are running and have reserved the whole cap
        self.assertEqual(client.post("/api/ask", json={"question": "One more?"}).status_code, 503)
        gate.set()
        [t.join() for t in threads]
        self.assertEqual(codes, [200, 200])

    def test_a_question_running_past_midnight_does_not_add_budget(self):
        reserve, today = 2 * worst_call_usd(), ["2027-01-01"]
        gate, inside = threading.Event(), threading.Event()

        class Slow(Fixed):
            cost = 0.6 * reserve

            def plan(self, question):
                inside.set()
                gate.wait(10)
                return globals()["plan"]()
        client = self.client(Slow([]), daily_usd=1.5 * reserve)
        post = lambda q: client.post("/api/ask", json={"question": q}).status_code
        with mock.patch("ask.app.time.strftime", lambda *_: today[0]):
            first = threading.Thread(target=post, args=("Quake before midnight?",))
            first.start()
            inside.wait(10)
            today[0] = "2027-01-02"
            during = post("Quake after midnight?")
            gate.set()
            first.join()
            self.assertEqual((during, post("And another?")), (503, 503))

    def test_a_planner_that_fails_to_start_gives_its_reservation_back(self):
        from fastapi.testclient import TestClient
        from ask.app import create_app

        def broken(warehouse):
            raise PlannerError("no")
        client = TestClient(create_app(WAREHOUSE, broken, daily_usd=3 * worst_call_usd()))
        self.assertEqual([client.post("/api/ask", json={"question": f"Quake {i}?"}).status_code for i in range(3)], [502] * 3)

    def test_an_address_split_over_two_headers_does_not_reset_the_limit(self):
        client = self.client(self.fixed(), per_minute=1, trusted_proxies=1)
        codes = [client.post("/api/ask", json={"question": f"Quake {i}?"},
                             headers=[("X-Forwarded-For", f"10.0.0.{i}"), ("X-Forwarded-For", "203.0.113.7")]).status_code for i in range(2)]
        self.assertEqual(codes, [200, 429])

    def test_a_forged_address_does_not_reset_the_limit(self):
        client = self.client(self.fixed(), per_minute=1, trusted_proxies=1)
        codes = [client.post("/api/ask", json={"question": f"Quake {i}?"}, headers={"X-Forwarded-For": f"10.0.0.{i}, 203.0.113.7"}).status_code for i in range(2)]
        self.assertEqual(codes, [200, 429])

    def test_one_visitor_cannot_use_it_all_up(self):
        client = self.client(self.fixed(), per_minute=2)
        self.assertEqual([client.post("/api/ask", json={"question": f"Quake {i}?"}).status_code for i in range(3)], [200, 200, 429])


class CitationTest(unittest.TestCase):
    def test_links_to_the_exact_line(self):
        ran = frozenset({date(2026, 12, 1)})
        self.assertTrue(citation_url("fx_rates/2026-12-01/3", ran).endswith("/data/fx_rates/dt=2026-12-01/data.jsonl#L3"))
        self.assertTrue(citation_url("runs/2026-12-01/fx_rates", ran).endswith("/data/_runs/dt=2026-12-01/manifest.json"))

    def test_every_prepared_answer_links_to_something_that_exists(self):
        for item in ITEMS.values():
            for source in answer(item["question"], reference(item), WAREHOUSE).citations:
                path, _, line = source["url"].split("/main/")[1].partition("#L")
                with self.subTest(source["row_id"]):
                    self.assertTrue((ROOT / path).exists())
                    self.assertLessEqual(int(line or 0), len((ROOT / path).read_text().splitlines()) if line else 0)


if __name__ == "__main__":
    unittest.main()
