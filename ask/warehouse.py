"""Loads the partitions into an in-memory DuckDB that can't reach files, the network or its own settings."""

from __future__ import annotations

import json
import tempfile
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import duckdb

from ask.catalog import TABLES
from pipeline.sources import SOURCES

REPO_ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/Pranavmodem/open-data-pulse"
BLOB = f"{REPO}/blob/main/data"


@dataclass
class Warehouse:
    con: duckdb.DuckDBPyConnection
    first_day: date
    last_day: date
    missing: dict[str, set[date]] = field(default_factory=dict)  # table -> days without rows
    run_days: frozenset[date] = frozenset()
    schema: str = ""

    @property
    def snapshots(self) -> int:
        return len(self.run_days)


def load(data_dir: Path = REPO_ROOT / "data", through: date | None = None) -> Warehouse:
    """Build the database. `through` ignores later snapshots, which keeps the evaluation fixed."""
    manifests = {}
    for path in sorted((data_dir / "_runs").glob("dt=*/manifest.json")):
        day = date.fromisoformat(path.parent.name[3:])
        if through is None or day <= through:
            manifests[day] = json.loads(path.read_text())
    if not manifests:
        raise FileNotFoundError(f"no run manifests in {data_dir}")
    first, last = min(manifests), max(manifests)
    days = [first + timedelta(days=i) for i in range((last - first).days + 1)]

    con = duckdb.connect(":memory:", config={"threads": 2, "memory_limit": "512MB"})
    con.execute("SET TimeZone = 'UTC'")
    missing = {}
    with tempfile.TemporaryDirectory() as tmp:
        for source in SOURCES:
            missing[source.name] = _load_table(con, data_dir, source.name, days, Path(tmp))
        _load_runs(con, manifests, days, Path(tmp))
    warehouse = Warehouse(con, first, last, missing, frozenset(manifests))
    warehouse.schema = describe(warehouse)
    # From here on, SQL can only read these tables. The lock can't be undone.
    for setting in ("temp_directory = ''", "enable_external_access = false", "autoinstall_known_extensions = false",
                    "autoload_known_extensions = false", "lock_configuration = true"):
        con.execute(f"SET {setting}")
    return warehouse


def _load_table(con, data_dir: Path, name: str, days: list[date], tmp: Path) -> set[date]:
    """Copy one table in, giving every row the id of its line in the repo. Returns the days without rows."""
    out, empty = tmp / f"{name}.jsonl", set()
    with out.open("w") as sink:
        for day in days:
            path = data_dir / name / f"dt={day}" / "data.jsonl"
            if not path.exists():
                empty.add(day)
                continue
            for number, line in enumerate(path.read_text().splitlines(), 1):
                sink.write(json.dumps({"dt": str(day), "row_id": f"{name}/{day}/{number}", **json.loads(line)}) + "\n")
    con.execute(f"CREATE TABLE {name} AS SELECT * REPLACE (dt::DATE AS dt) "
                f"FROM read_json_auto('{out}', format='newline_delimited', sample_size=-1)")
    return empty


def _load_runs(con, manifests: dict, days: list[date], tmp: Path) -> None:
    out = tmp / "runs.jsonl"
    with out.open("w") as sink:
        for day in days:
            results = {r["source"]: r for r in manifests.get(day, {}).get("results", [])}
            for source in SOURCES:
                r = results.get(source.name, {"status": "missing", "rows": 0})
                sink.write(json.dumps({"dt": str(day), "row_id": f"runs/{day}/{source.name}", "source": source.name,
                                       "status": r["status"], "rows": r["rows"]}) + "\n")
    con.execute(f"CREATE TABLE runs AS SELECT * REPLACE (dt::DATE AS dt) FROM read_json_auto('{out}', sample_size=-1)")


def describe(warehouse: Warehouse) -> str:
    """The table descriptions the model gets. Same data in, same text out, so the prompt can be cached."""
    parts = []
    for name, text in TABLES.items():
        columns = ", ".join(f"{c} {t}" for c, t, *_ in warehouse.con.execute(f"DESCRIBE {name}").fetchall())
        gaps = sorted(warehouse.missing.get(name, ()))
        note = f" No rows on: {', '.join(map(str, gaps))}." if gaps else ""
        parts.append(f"{name}: {text}{note}\n  columns: {columns}{_values(warehouse.con, name)}")
    return "\n\n".join(parts)


# Short, closed lists of values, so the model knows what is tracked and what isn't.
CLOSED = {
    "ai_framework_releases": "tool", "ai_sdk_downloads": "package", "data_tool_releases": "tool", "pypi_downloads": "package",
    "docker_pulls": "image", "cloud_status": "provider", "cloud_region_weather": "city", "air_quality": "city",
    "natural_events": "category", "fx_rates": "currency",
}


def _values(con, name: str) -> str:
    if name not in CLOSED:
        return ""
    column = CLOSED[name]
    values = [v for (v,) in con.execute(f"SELECT DISTINCT {column} FROM {name} ORDER BY 1").fetchall()]
    return f"\n  every {column}: {', '.join(values)}"


def citation_url(row_id: str, run_days: frozenset[date]) -> str:
    """Link a row id to the exact line it came from."""
    table, day, where = row_id.split("/", 2)
    if table == "runs":
        if date.fromisoformat(day) not in run_days:
            return f"{REPO}/tree/main/data/_runs"  # nothing ran, so there is no file: show the gap in the folder
        return f"{BLOB}/_runs/dt={day}/manifest.json"
    return f"{BLOB}/{table}/dt={day}/data.jsonl#L{where}"
