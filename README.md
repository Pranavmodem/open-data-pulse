# open-data-pulse

[![CI](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/ci.yml)
[![daily snapshot](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml/badge.svg)](https://github.com/Pranavmodem/open-data-pulse/actions/workflows/daily.yml)
[![MIT license](https://img.shields.io/github/license/Pranavmodem/open-data-pulse)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue)](https://docs.python.org/3.12/)

A small data pipeline that takes a daily snapshot of 21 public feeds: AI research and model hubs, agent frameworks, data-engineering tool releases and adoption, platform status, security advisories, and weather, air and hazards in the cities that host the big cloud regions.

A GitHub Actions job runs it every morning. It fetches the feeds in parallel, retries what fails, writes one date-partitioned JSONL file per feed, records a run manifest, and rebuilds this README.

**Last run:** 2026-12-09 00:08 UTC

## Today's digest

### AI and agents

- **arXiv agent papers**: 30 new papers. Newest: [MedNav: Navigating Guideline Graphs for Evidence-Grounded Surgical Procedure Coding](<https://arxiv.org/abs/2612.11687v1>)
- **Hugging Face daily papers**: Top: [Seoul Drive Model: Turning Real-World Streets into Programmable Driving Worlds](<https://huggingface.co/papers/2612.11222>) (105 upvotes)
- **Hugging Face trending models**: #1: [Qwen/Qwen4-35B-A3B](<https://huggingface.co/Qwen/Qwen4-35B-A3B>) (image-text-to-text, 7.0K likes)
- **Hugging Face trending datasets**: #1: [Vyber07/cyber-security](<https://huggingface.co/datasets/Vyber07/cyber-security>) (147.3K downloads)
- **LLM catalog and prices**: 476 models, 9 new since the last run: Google: Nano Banana 3, Meta: Muse Ember 1.1 (free), Amazon Ergo (TEE) and 6 more
- **New agent and MCP repos**: Top new repo: [wrong-nebula/sculta](<https://github.com/wrong-nebula/sculta>) (14.0K stars in under a week)
- **Agent framework releases**: Latest: [Pydantic AI v2.80.0](<https://github.com/pydantic/pydantic-ai/releases/tag/v2.80.0>) (today)
- **AI SDK downloads (npm)**: Most downloaded: `@modelcontextprotocol/sdk` 15.9M, `@anthropic-ai/sdk` 12.9M, `openai` 10.7M

### Data engineering

- **Data tool releases**: Latest: [ClickHouse v26.9.50.8-stable](<https://github.com/ClickHouse/ClickHouse/releases/tag/v26.9.50.8-stable>) (1d ago)
- **Python package downloads**: Yesterday: `pandas` 28.4M, `openai` 15.9M, `mcp` 15.7M, `pyarrow` 15.0M
- **Docker image pulls**: Most pulled since the last run: `library/postgres` (+29.9M)
- **Data engineering articles**: Top: [Four things I learned building a data pipeline on Jobber's CSV exports](<https://dev.to/rene_renehaase_0d007d98f/four-things-i-learned-building-a-data-pipeline-on-jobbers-csv-exports-5cgf>) (1 reactions)

### Tech pulse

- **Hacker News front page**: Top: [Tell HN: Ten years ago I asked HN for help](<https://news.ycombinator.com/item?id=50805617>) (1402 points)
- **Platform status**: Degraded: [Cloudflare: Partially Degraded Service](<https://www.cloudflarestatus.com>)
- **Known exploited vulnerabilities**: 5 added in the week to 2026-12-07. Newest: [CVE-2026-145693](<https://nvd.nist.gov/vuln/detail/CVE-2026-145693>) (Microsoft Exchange Server)
- **Most-read Wikipedia articles**: Most read: [Killing of Jacky Jie Cai Liang](<https://en.wikipedia.org/wiki/Killing_of_Jacky_Jie_Cai_Liang>) (164.7K), [Eetha](<https://en.wikipedia.org/wiki/Eetha>) (160.3K), [Ramayana (2026 film)](<https://en.wikipedia.org/wiki/Ramayana_%282026_film%29>) (146.0K)

### World signals

- **Weather in cloud-region cities**: Dallas 15°C / 2°C, overcast. Hottest: Mumbai (ap-south-1) 33°C. Coldest: Columbus, OH (us-east-2) -3°C
- **Air quality in cloud-region cities**: Worst air: São Paulo (AQI 119). Cleanest: Dublin (AQI 27)
- **Earthquakes**: 35 quakes of M2.5+ in 24h. Largest: [M5.4 262 km SE of Attu Station, Alaska](<https://earthquake.usgs.gov/earthquakes/eventpage/us6000uh2w>)
- **Natural hazards**: 11 open events: 7 sea and lake ice, 3 severe storms, 1 wildfires
- **Exchange rates**: 1 USD = 0.922 EUR, 0.7698 GBP, 92.54 INR, 160.7 JPY, 19.9 MXN (ECB, 2026-12-08)

## Sources

`✅ ok` means every item was fetched, `⚠️ partial` that some items failed (so the row count is short and the digest says why), `⚪ no rows` that the feed had nothing today, and `❌ failed` that nothing came back at all.

| Source | What it tracks | Rows | Status |
| --- | --- | ---: | --- |
| [`arxiv_agent_papers`](data/arxiv_agent_papers) | Newest arXiv papers on LLM agents, agentic systems and multi-agent work. [↗](<https://arxiv.org/>) | 30 | ✅ ok |
| [`hf_daily_papers`](data/hf_daily_papers) | Papers the Hugging Face community picked today, with upvotes and linked code. [↗](<https://huggingface.co/papers>) | 50 | ✅ ok |
| [`hf_trending_models`](data/hf_trending_models) | The 30 models trending on the Hugging Face Hub. [↗](<https://huggingface.co/models?sort=trending>) | 30 | ✅ ok |
| [`hf_trending_datasets`](data/hf_trending_datasets) | The 30 datasets trending on the Hugging Face Hub. [↗](<https://huggingface.co/datasets?sort=trending>) | 30 | ✅ ok |
| [`llm_catalog`](data/llm_catalog) | Every model on OpenRouter with context window and price per million tokens; flags new models. [↗](<https://openrouter.ai/models>) | 476 | ✅ ok |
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
| [`earthquakes`](data/earthquakes) | Every magnitude 2.5+ earthquake in the past 24 hours, from the USGS feed. [↗](<https://earthquake.usgs.gov/earthquakes/feed/>) | 35 | ✅ ok |
| [`natural_events`](data/natural_events) | Open wildfires, storms, volcanoes and other events NASA EONET tracked this week. [↗](<https://eonet.gsfc.nasa.gov/>) | 11 | ✅ ok |
| [`fx_rates`](data/fx_rates) | European Central Bank reference rates against the US dollar. [↗](<https://frankfurter.dev/>) | 29 | ✅ ok |

## Pipeline health

Last 14 runs, newest first.

| Date | Sources ok | Rows | Problems |
| --- | ---: | ---: | --- |
| 2026-12-09 | 21/21 | 908 | none |
| 2026-12-08 | 21/21 | 918 | none |
| 2026-12-06 | 21/21 | 911 | none |
| 2026-12-05 | 21/21 | 909 | none |
| 2026-12-04 | 21/21 | 938 | none |
| 2026-12-03 | 20/21 | 906 | none |
| 2026-12-02 | 19/21 | 869 | `arxiv_agent_papers`, `natural_events` |
| 2026-12-01 | 21/21 | 1,004 | none |
| 2026-11-29 | 21/21 | 916 | none |
| 2026-11-28 | 21/21 | 928 | none |
| 2026-11-27 | 21/21 | 890 | none |
| 2026-11-26 | 21/21 | 913 | none |
| 2026-11-25 | 21/21 | 910 | none |
| 2026-11-24 | 21/21 | 926 | none |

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
- **A short list is never silent.** A feed built from many items (repos, packages, status pages) fetches each one separately: one dead item does not sink the source, but it is recorded, the source is marked `partial`, and the README names the item that failed. The digest says "1 of 9 items failed" instead of letting an eight-row snapshot read as complete.
- **Idempotent partitions.** Output goes to `data/<source>/dt=<YYYY-MM-DD>/data.jsonl`. Re-running a day overwrites that day's file, and removes it when the rerun returns no rows, so a snapshot never keeps rows the latest run did not fetch.
- **Change detection.** A source can read its previous partition. The LLM catalog flags models that weren't there on the last run, and Docker pulls report the change since the last run.
- **Run manifests.** `data/_runs/dt=<YYYY-MM-DD>/manifest.json` records the status, row count, duration and any error for every source, plus the individual items that failed inside a `partial` one.
- **One pass over the template.** Feed text is escaped and substituted once, so a title that happens to look like a template placeholder is rendered as text rather than expanded into the page.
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
