# open-data-pulse

[![CI](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml)
[![daily snapshot](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml)
[![MIT license](https://img.shields.io/github/license/Pranavmodem/open-data-pulse)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://docs.python.org/3.12/)

A small data pipeline that takes a daily snapshot of 21 public feeds: AI research and model hubs, agent frameworks, data-engineering tool releases and adoption, platform status, security advisories, and weather, air and hazards in the cities that host the big cloud regions.

A GitHub Actions job runs it every morning. It fetches the feeds in parallel, retries what fails, writes one date-partitioned JSONL file per feed, records a run manifest, and rebuilds this README.

**Last run:** 2026-12-30 23:43 UTC

## Today's digest

### AI and agents

- **arXiv agent papers**: 30 new papers. Newest: [Democratizing AI Safety Training: A Framework for Federated Inference Guardrail Deployed on Language Models](<https://arxiv.org/abs/2612.47121v1>)
- **Hugging Face daily papers**: Top: [GWM-Elysium-v1: Towards Agent-Driven World Models for Real-Time Omni Streaming Interaction](<https://huggingface.co/papers/2612.45408>) (152 upvotes)
- **Hugging Face trending models**: #1: [TelegramMessenger/TinyASR](<https://huggingface.co/TelegramMessenger/TinyASR>) (automatic-speech-recognition, 3.0K likes)
- **Hugging Face trending datasets**: #1: [aimar00/OpenFrontier-10K](<https://huggingface.co/datasets/aimar00/OpenFrontier-10K>) (6.1K downloads)
- **LLM catalog and prices**: 491 models. Newest: MoonshotAI: Kimi K3.2 Flash (1.0M context, $0.3 in / $1.2 out per 1M tokens)
- **New agent and MCP repos**: Top new repo: [context-dot-dev/blood-browser](<https://github.com/context-dot-dev/blood-browser>) (5.5K stars in under a week)
- **Agent framework releases**: Latest: [LangChain langchain-core==1.9.8](<https://github.com/langchain-ai/langchain/releases/tag/langchain-core%3D%3D1.9.8>) (1d ago)
- **AI SDK downloads (npm)**: Most downloaded: `@modelcontextprotocol/sdk` 15.8M, `@anthropic-ai/sdk` 13.2M, `openai` 10.1M

### Data engineering

- **Data tool releases**: Latest: [ClickHouse v26.8.81.5-lts](<https://github.com/ClickHouse/ClickHouse/releases/tag/v26.8.81.5-lts>) (today)
- **Python package downloads**: Yesterday: `pandas` 23.9M, `mcp` 17.2M, `openai` 16.4M, `pyarrow` 13.2M
- **Docker image pulls**: Most pulled since the last run: `library/postgres` (+31.6M)
- **Data engineering articles**: Top: [Batch vs. Streaming: Which Fintech Metrics Need Real-Time Data?](<https://dev.to/ritikd/batch-vs-streaming-which-fintech-metrics-need-real-time-data-4a4g>) (1 reactions)

### Tech pulse

- **Hacker News front page**: Top: [Ask HN: Is requiring Full Disk Access for a coding test normal now?](<https://news.ycombinator.com/item?id=51090202>) (1076 points)
- **Platform status**: Degraded: [GitHub: Partially Degraded Service](<https://www.githubstatus.com>); [Confluent Cloud: Partial System Outage](<https://status.confluent.cloud>); [Cloudflare: Partially Degraded Service](<https://www.cloudflarestatus.com>)
- **Known exploited vulnerabilities**: 15 added in the week to 2026-12-30. Newest: [CVE-2026-94182](<https://nvd.nist.gov/vuln/detail/CVE-2026-94182>) (PaperCut PaperCut NG/MF)
- **Most-read Wikipedia articles**: Most read: [.xxx](<https://en.wikipedia.org/wiki/.xxx>) (433.8K), [Avengers: Doomsday](<https://en.wikipedia.org/wiki/Avengers%3A_Doomsday>) (332.4K), [National Payments Corporation of India](<https://en.wikipedia.org/wiki/National_Payments_Corporation_of_India>) (324.3K)

### World signals

- **Weather in cloud-region cities**: Dallas 18°C / 5°C, overcast. Hottest: São Paulo (sa-east-1) 36°C. Coldest: Columbus, OH (us-east-2) -2°C
- **Air quality in cloud-region cities**: Worst air: Mumbai (AQI 165). Cleanest: Boardman, OR (AQI 23)
- **Earthquakes**: 68 quakes of M2.5+ in 24h. Largest: [M6 50 km WNW of San Antonio de los Cobres, Argentina](<https://earthquake.usgs.gov/earthquakes/eventpage/us7000u9d2>)
- **Natural hazards**: 5 open events: 5 sea and lake ice
- **Exchange rates**: 1 USD = 0.9437 EUR, 0.7875 GBP, 93.68 INR, 162.5 JPY, 19.93 MXN (ECB, 2026-12-30)

## Sources

| Source | What it tracks | Rows | Status |
| --- | --- | ---: | --- |
| [`arxiv_agent_papers`](data/arxiv_agent_papers) | Newest arXiv papers on LLM agents, agentic systems and multi-agent work. [↗](<https://arxiv.org/>) | 30 | ✅ ok |
| [`hf_daily_papers`](data/hf_daily_papers) | Papers the Hugging Face community picked today, with upvotes and linked code. [↗](<https://huggingface.co/papers>) | 50 | ✅ ok |
| [`hf_trending_models`](data/hf_trending_models) | The 30 models trending on the Hugging Face Hub. [↗](<https://huggingface.co/models?sort=trending>) | 30 | ✅ ok |
| [`hf_trending_datasets`](data/hf_trending_datasets) | The 30 datasets trending on the Hugging Face Hub. [↗](<https://huggingface.co/datasets?sort=trending>) | 30 | ✅ ok |
| [`llm_catalog`](data/llm_catalog) | Every model on OpenRouter with context window and price per million tokens; flags new models. [↗](<https://openrouter.ai/models>) | 491 | ✅ ok |
| [`github_agent_repos`](data/github_agent_repos) | Repos created this week under agent and MCP topics on GitHub, ranked by stars. [↗](<https://github.com/topics/ai-agents>) | 30 | ✅ ok |
| [`ai_framework_releases`](data/ai_framework_releases) | Latest release of the main agent, LLM-serving and model frameworks. [↗](<https://github.com/>) | 13 | ✅ ok |
| [`ai_sdk_downloads`](data/ai_sdk_downloads) | Yesterday's npm downloads for the main LLM and agent SDKs. [↗](<https://www.npmjs.com/>) | 11 | ✅ ok |
| [`data_tool_releases`](data/data_tool_releases) | Latest stable release of the core lakehouse, streaming, orchestration and query engines. [↗](<https://github.com/>) | 13 | ✅ ok |
| [`pypi_downloads`](data/pypi_downloads) | Daily, weekly and monthly PyPI downloads for data and AI libraries. [↗](<https://pypistats.org/>) | 16 | ✅ ok |
| [`docker_pulls`](data/docker_pulls) | Total Docker Hub pulls for data-platform images, with the change since the last run. [↗](<https://hub.docker.com/>) | 11 | ✅ ok |
| [`devto_data_engineering`](data/devto_data_engineering) | Today's top dev.to articles tagged dataengineering. [↗](<https://dev.to/t/dataengineering>) | 20 | ✅ ok |
| [`hackernews_front_page`](data/hackernews_front_page) | The 30 stories on the Hacker News front page at snapshot time. [↗](<https://news.ycombinator.com/>) | 30 | ✅ ok |
| [`cloud_status`](data/cloud_status) | Live status and open incidents for the data and AI platforms teams depend on. [↗](<https://www.atlassian.com/software/statuspage>) | 8 | ✅ ok |
| [`cisa_kev`](data/cisa_kev) | The 20 newest entries in CISA's catalog of vulnerabilities exploited in the wild. [↗](<https://www.cisa.gov/known-exploited-vulnerabilities-catalog>) | 20 | ✅ ok |
| [`wikipedia_top_pages`](data/wikipedia_top_pages) | Yesterday's 25 most-viewed English Wikipedia articles, from the Wikimedia pageviews API. [↗](<https://wikimedia.org/api/rest_v1/>) | 25 | ✅ ok |
| [`cloud_region_weather`](data/cloud_region_weather) | Today's forecast for Dallas and the cities behind nine major AWS regions. [↗](<https://open-meteo.com/>) | 10 | ✅ ok |
| [`air_quality`](data/air_quality) | Current US AQI, PM2.5, PM10 and ozone for the same cities. [↗](<https://open-meteo.com/en/docs/air-quality-api>) | 10 | ✅ ok |
| [`earthquakes`](data/earthquakes) | Every magnitude 2.5+ earthquake in the past 24 hours, from the USGS feed. [↗](<https://earthquake.usgs.gov/earthquakes/feed/>) | 68 | ✅ ok |
| [`natural_events`](data/natural_events) | Open wildfires, storms, volcanoes and other events NASA EONET tracked this week. [↗](<https://eonet.gsfc.nasa.gov/>) | 5 | ✅ ok |
| [`fx_rates`](data/fx_rates) | European Central Bank reference rates against the US dollar. [↗](<https://frankfurter.dev/>) | 29 | ✅ ok |

## Pipeline health

Last 14 runs, newest first.

| Date | Sources ok | Rows | Failed |
| --- | ---: | ---: | --- |
| 2026-12-30 | 21/21 | 950 | none |
| 2026-12-29 | 21/21 | 916 | none |
| 2026-12-28 | 21/21 | 920 | none |
| 2026-12-27 | 21/21 | 926 | none |
| 2026-12-26 | 21/21 | 920 | none |
| 2026-12-25 | 21/21 | 911 | none |
| 2026-12-24 | 21/21 | 925 | none |
| 2026-12-23 | 21/21 | 919 | none |
| 2026-12-22 | 21/21 | 913 | none |
| 2026-12-21 | 21/21 | 917 | none |
| 2026-12-20 | 21/21 | 915 | none |
| 2026-12-19 | 21/21 | 924 | none |
| 2026-12-18 | 21/21 | 904 | none |
| 2026-12-17 | 21/21 | 910 | none |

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
