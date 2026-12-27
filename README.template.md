# open-data-pulse

[![CI](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml)
[![daily snapshot](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml)
[![MIT license](https://img.shields.io/github/license/Pranavmodem/open-data-pulse)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://docs.python.org/3.12/)

A small data pipeline that takes a daily snapshot of {{source_count}} public feeds: AI research and model hubs, agent frameworks, data-engineering tool releases and adoption, platform status, security advisories, and weather, air and hazards in the cities that host the big cloud regions.

A GitHub Actions job runs it every morning. It fetches the feeds in parallel, retries what fails, writes one date-partitioned JSONL file per feed, records a run manifest, and rebuilds this README.

**Last run:** {{updated}}

## Today's digest

{{digest}}

## Sources

{{status}}

## Pipeline health

{{health}}

## How it works

```mermaid
flowchart LR
  cron["daily.yml<br/>13:17 UTC"] --> sources

  subgraph sources [Sources]
    direction TB
    ai["AI and agents"]
    de["Data engineering"]
    tech["Tech pulse"]
    world["World signals"]
    %% Keep the category order stable in the layout.
    ai ~~~ de ~~~ tech ~~~ world
  end

  sources --> pool["thread pool, 6 workers<br/>urllib, retry with backoff"]
  pool --> parts["data/&lt;source&gt;/dt=&lt;date&gt;/data.jsonl"]
  pool --> manifest["data/_runs/dt=&lt;date&gt;/manifest.json"]
  manifest --> digest["README digest"]
  parts -.-> duck["DuckDB"]
  parts --> commit["commit data/ and README.md"]
  digest --> commit
```

- **One class per feed.** Each source in [`pipeline/sources/`](pipeline/sources) sets its metadata and implements `fetch()`, which returns rows, and `highlight()`, which writes its line in the digest.
- **Failures stay contained.** Sources run in a thread pool, and HTTP calls retry with backoff. A source that still errors is marked `failed` in the manifest while the rest carry on. The job only fails when fewer than half the sources succeed.
- **Idempotent partitions.** Output goes to `data/<source>/dt=<YYYY-MM-DD>/data.jsonl`. Re-running a day overwrites that day's file, so reruns never duplicate rows.
- **Dates follow the schedule.** GitHub can start a scheduled job hours late, even past midnight UTC. A late run keeps the date it was scheduled for, so it never replaces another day's data.
- **Change detection.** A source can read its previous partition. The LLM catalog flags models that weren't there on the last run, and Docker pulls report the change since the last run.
- **Run manifests.** `data/_runs/dt=<YYYY-MM-DD>/manifest.json` records the status, row count, duration and any error for every source.
- **No dependencies.** The pipeline uses the Python standard library only.

## Query the data

The layout is Hive-style, so [DuckDB](https://duckdb.org/) reads it in place:

```sql
-- Largest earthquakes across every snapshot
SELECT dt, magnitude, place
FROM read_json_auto('data/earthquakes/*/data.jsonl', hive_partitioning = true)
ORDER BY magnitude DESC
LIMIT 10;

-- Models added to the LLM catalog, by day
SELECT dt, count(*) AS new_models, list(name) AS names
FROM read_json_auto('data/llm_catalog/*/data.jsonl', hive_partitioning = true)
WHERE is_new
GROUP BY dt
ORDER BY dt DESC;

-- Daily PyPI downloads for the data stack
SELECT dt, package, last_day
FROM read_json_auto('data/pypi_downloads/*/data.jsonl', hive_partitioning = true)
WHERE package IN ('pyspark', 'polars', 'duckdb')
ORDER BY dt, package;
```

## Ask it a question

[`ask/`](ask) answers plain-English questions about the snapshots. It shows the SQL it ran and links to the exact lines in `data/` the answer came from. When the data can't answer, it says so.

**[Try it in your browser](https://pranavmodem.github.io/open-data-pulse/).** That copy is plain files, rebuilt after every daily run. It answers prepared questions only and never calls Claude. Run it yourself to ask your own.

```mermaid
flowchart LR
  q["question"] --> plan["Claude writes SQL<br/>and a sentence with blanks"]
  schema["table descriptions<br/>no feed text"] --> plan
  plan --> guard{"checks on the<br/>parsed SQL"}
  guard -->|"rejected: one retry"| plan
  guard --> db[("DuckDB<br/>no files, no network")]
  db --> fill["fill the blanks<br/>from the result"]
  db --> cite["link the source rows"]
  fill --> answer
  cite --> answer
  plan -->|"can't be answered"| refuse["refusal"]
```

- **The model never sees the data.** It gets the question and the table descriptions, so text in a feed can't instruct it. Results never go back to it either.
- **Numbers come from the query.** The model leaves blanks and code fills them in. A sentence that states a number of its own is rejected.
- **A missing day is not a zero.** A question about a day without a snapshot is refused in code, whatever the model wrote.
- **Only reads.** The SQL must parse as one `SELECT` over known tables with known functions, and the database has no access to files, the network or its own settings.

```bash
pip install -e ".[ask]"
uvicorn ask.app:app --port 8000
```

The page shows all 21 feeds beside the question box, and one slider replays every day. Without a Claude API credential it answers only prepared questions, using queries written in advance. `python -m ask.page site` writes that version to a folder as plain files. Set `ANTHROPIC_API_KEY` to ask your own. `ASK_DAILY_USD` caps the daily spend (default 2) and `ASK_MODEL` picks the model. Behind a proxy, set `ASK_TRUSTED_PROXIES` to how many there are, or all visitors share one rate limit.

**How well it works:** Claude Opus 5.6 got all 60 test questions right in one run on December 27, 2026, for $0.31. It answered 40 with the right sources and refused the 20 the data can't answer. The test is small and its questions are clear ones, drafted with Claude's help and not yet reviewed by a person, so expect mistakes on vaguer questions. [`ask/evals`](ask/evals) has every question and answer.

**Limits:** it answers one question at a time, with no follow-ups. It knows titles, not the text of papers or articles. The spending cap and rate limit live in memory, so they reset when the server restarts.

## Run it locally

```bash
pip install -e .                            # optional; adds the open-data-pulse command
open-data-pulse                             # same entry point as python -m pipeline.run
python -m pipeline.run                      # every source, today's date
python -m pipeline.run --only earthquakes   # one source
python -m unittest discover tests
```

It needs Python 3.11 or newer. Set `GITHUB_TOKEN` for higher GitHub API limits. Spark, Kafka and Flink publish tags instead of GitHub releases, and looking those up needs the token.

## Add a source

Subclass `Source` in the matching module under [`pipeline/sources/`](pipeline/sources), implement `fetch()` and `highlight()`, and add an instance to that module's `SOURCES` list.

## Data and licenses

The code is MIT licensed. Each dataset belongs to its publisher and keeps its own terms: arXiv, Hugging Face, OpenRouter, GitHub, npm, PyPI Stats, Docker Hub, DEV, Hacker News (via Algolia), each platform's status page, CISA, Wikimedia, Open-Meteo, USGS, NASA EONET, and the European Central Bank (via Frankfurter). The Sources table links to each one.
