# open-data-pulse

[![CI](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml)
[![daily snapshot](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml)
[![MIT license](https://img.shields.io/github/license/Pranavmodem/open-data-pulse)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://docs.python.org/3.12/)

A small data pipeline that takes a daily snapshot of 21 public feeds: AI research and model hubs, agent frameworks, data-engineering tool releases and adoption, platform status, security advisories, and weather, air and hazards in the cities that host the big cloud regions.

A GitHub Actions job runs it every morning. It fetches the feeds in parallel, retries what fails, writes one date-partitioned JSONL file per feed, records a run manifest, and rebuilds this README.

**Last run:** 2026-12-22 19:56 UTC

## Today's digest

### AI and agents

- **arXiv agent papers**: 30 new papers. Newest: [LLM Agents Can Beat Commercial EDA Tool from Scratch](<https://arxiv.org/abs/2612.35488v1>)
- **Hugging Face daily papers**: Top: [Self-Managing Agent Teams Achieve Collective Intelligence](<https://huggingface.co/papers/2612.34628>) (173 upvotes)
- **Hugging Face trending models**: #1: [mistralai/NemoChonk-Nano-95B-A7B-Preview](<https://huggingface.co/mistralai/NemoChonk-Nano-95B-A7B-Preview>) (image-text-to-text, 2.4K likes)
- **Hugging Face trending datasets**: #1: [maurienne-ai/annas\_archive\_index\_2026-02-08\_parquet](<https://huggingface.co/datasets/maurienne-ai/annas_archive_index_2026-02-08_parquet>) (5.5K downloads)
- **LLM catalog and prices**: 488 models, 4 new since the last run: Anthropic: Claude Opus 5.6 (batch), Anthropic: Claude Sonnet 5.6 (batch), ScaleDown: Toolcall Fast and 1 more
- **New agent and MCP repos**: Top new repo: [walidboulanouar/freefall](<https://github.com/walidboulanouar/freefall>) (40.0K stars in under a week)
- **Agent framework releases**: Latest: [LangGraph 1.3.6](<https://github.com/langchain-ai/langgraph/releases/tag/1.3.6>) (today)
- **AI SDK downloads (npm)**: Most downloaded: `@modelcontextprotocol/sdk` 15.8M, `@anthropic-ai/sdk` 12.5M, `openai` 9.9M

### Data engineering

- **Data tool releases**: Latest: [ClickHouse v26.8.73.10-lts](<https://github.com/ClickHouse/ClickHouse/releases/tag/v26.8.73.10-lts>) (today)
- **Python package downloads**: Yesterday: `pandas` 24.8M, `mcp` 15.3M, `openai` 14.8M, `pyarrow` 13.8M
- **Docker image pulls**: Most pulled since the last run: `library/postgres` (+30.2M)
- **Data engineering articles**: Top: [5 Data Traps in FMCSA MOTUS APIs (And How to Handle Them)](<https://dev.to/nisslow/5-data-traps-in-fmcsa-motus-apis-and-how-to-handle-them-4lmp>) (1 reactions)

### Tech pulse

- **Hacker News front page**: Top: [“I can't give you that tokenizer”](<https://news.ycombinator.com/item?id=50999227>) (2777 points)
- **Platform status**: Degraded: [Confluent Cloud: Partial System Outage](<https://status.confluent.cloud>); [Cloudflare: Partially Degraded Service](<https://www.cloudflarestatus.com>)
- **Known exploited vulnerabilities**: 20 added in the week to 2026-12-22. Newest: [CVE-2026-145459](<https://nvd.nist.gov/vuln/detail/CVE-2026-145459>) (Apple iOS and iPadOS)
- **Most-read Wikipedia articles**: Most read: [Avengers: Doomsday](<https://en.wikipedia.org/wiki/Avengers%3A_Doomsday>) (879.7K), [Frankie Valli](<https://en.wikipedia.org/wiki/Frankie_Valli>) (633.8K), [Lance Henriksen](<https://en.wikipedia.org/wiki/Lance_Henriksen>) (323.5K)

### World signals

- **Weather in cloud-region cities**: Dallas 21°C / 14°C, drizzle. Hottest: São Paulo (sa-east-1) 33°C. Coldest: Boardman, OR (us-west-2) -2°C
- **Air quality in cloud-region cities**: Worst air: São Paulo (AQI 163). Cleanest: Dublin (AQI 26)
- **Earthquakes**: 28 quakes of M2.5+ in 24h. Largest: [M5.5 54 km W of Atka, Alaska](<https://earthquake.usgs.gov/earthquakes/eventpage/us7000u7qu>)
- **Natural hazards**: 11 open events: 5 wildfires, 5 sea and lake ice, 1 severe storms
- **Exchange rates**: 1 USD = 0.9355 EUR, 0.7821 GBP, 92.8 INR, 161.7 JPY, 20.03 MXN (ECB, 2026-12-22)

## Sources

| Source | What it tracks | Rows | Status |
| --- | --- | ---: | --- |
| [`arxiv_agent_papers`](data/arxiv_agent_papers) | Newest arXiv papers on LLM agents, agentic systems and multi-agent work. [↗](<https://arxiv.org/>) | 30 | ✅ ok |
| [`hf_daily_papers`](data/hf_daily_papers) | Papers the Hugging Face community picked today, with upvotes and linked code. [↗](<https://huggingface.co/papers>) | 50 | ✅ ok |
| [`hf_trending_models`](data/hf_trending_models) | The 30 models trending on the Hugging Face Hub. [↗](<https://huggingface.co/models?sort=trending>) | 30 | ✅ ok |
| [`hf_trending_datasets`](data/hf_trending_datasets) | The 30 datasets trending on the Hugging Face Hub. [↗](<https://huggingface.co/datasets?sort=trending>) | 30 | ✅ ok |
| [`llm_catalog`](data/llm_catalog) | Every model on OpenRouter with context window and price per million tokens; flags new models. [↗](<https://openrouter.ai/models>) | 488 | ✅ ok |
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
| [`earthquakes`](data/earthquakes) | Every magnitude 2.5+ earthquake in the past 24 hours, from the USGS feed. [↗](<https://earthquake.usgs.gov/earthquakes/feed/>) | 28 | ✅ ok |
| [`natural_events`](data/natural_events) | Open wildfires, storms, volcanoes and other events NASA EONET tracked this week. [↗](<https://eonet.gsfc.nasa.gov/>) | 11 | ✅ ok |
| [`fx_rates`](data/fx_rates) | European Central Bank reference rates against the US dollar. [↗](<https://frankfurter.dev/>) | 29 | ✅ ok |

## Pipeline health

Last 14 runs, newest first.

| Date | Sources ok | Rows | Failed |
| --- | ---: | ---: | --- |
| 2026-12-22 | 21/21 | 913 | none |
| 2026-12-21 | 21/21 | 917 | none |
| 2026-12-20 | 21/21 | 915 | none |
| 2026-12-19 | 21/21 | 924 | none |
| 2026-12-18 | 21/21 | 904 | none |
| 2026-12-17 | 21/21 | 910 | none |
| 2026-12-16 | 21/21 | 914 | none |
| 2026-12-15 | 21/21 | 900 | none |
| 2026-12-14 | 21/21 | 911 | none |
| 2026-12-13 | 21/21 | 915 | none |
| 2026-12-12 | 21/21 | 895 | none |
| 2026-12-11 | 21/21 | 911 | none |
| 2026-12-10 | 21/21 | 914 | none |
| 2026-12-09 | 21/21 | 908 | none |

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
- **Change detection.** A source can read its previous partition. The LLM catalog flags models that weren't there on the last run, and Docker pulls report the change since the last run.
- **Run manifests.** `data/_runs/dt=<YYYY-MM-DD>/manifest.json` records the status, row count, duration and any error for every source.
- **No dependencies.** Python standard library only.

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
