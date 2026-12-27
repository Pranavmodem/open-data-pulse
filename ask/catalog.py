"""What each table holds, in the words the model reads.

Descriptions come from the pipeline's own source metadata. NOTES adds what the
column names don't say: what one row is, and what trips people up.
"""

from __future__ import annotations

from pipeline.sources import SOURCES

# One row is one <item> in one daily snapshot, so the same item repeats across dt.
NOTES = {
    "arxiv_agent_papers": "One row per paper per snapshot. No abstracts. arxiv_id ends in a version, such as 2612.41450v1.",
    "hf_daily_papers": "One row per paper per snapshot. No abstracts. paper_id is an arXiv id without the version. upvotes grow over time.",
    "hf_trending_models": "One row per model per snapshot, rank 1 to 30.",
    "hf_trending_datasets": "One row per dataset per snapshot, rank 1 to 30.",
    "llm_catalog": "One row per model per snapshot. Prices are US dollars per million tokens. is_new marks a model absent from the previous snapshot.",
    "github_agent_repos": "One row per repo per snapshot, only repos created in the week before it. stars grow over time.",
    "ai_framework_releases": "One row per tool per snapshot: its latest stable release at that time.",
    "ai_sdk_downloads": "One row per npm package per snapshot. downloads covers the single day in the day column.",
    "data_tool_releases": "One row per tool per snapshot: its latest stable release at that time.",
    "pypi_downloads": "One row per Python package per snapshot. last_day, last_week and last_month are download counts for those periods.",
    "docker_pulls": "One row per image per snapshot. pull_count is the all-time total. pulls_since_last_run is the change since the previous snapshot.",
    "devto_data_engineering": "One row per article per snapshot. reactions and comments grow over time.",
    "hackernews_front_page": "One row per story per snapshot, rank 1 to 30. points and comments are as of the snapshot.",
    "cloud_status": "One row per provider per snapshot. indicator is 'none' when nothing is wrong. incident_titles lists open incidents, without causes.",
    "cisa_kev": "One row per CVE per snapshot, only the 20 newest, so most CVEs repeat across snapshots. ransomware_use is 'Known' or 'Unknown'.",
    "wikipedia_top_pages": "One row per article per snapshot, rank 1 to 25. views covers the single day in the day column, usually the day before dt.",
    "cloud_region_weather": "One row per city per snapshot: that day's forecast. Temperatures are Celsius.",
    "air_quality": "One row per city per snapshot, measured once. us_aqi: higher is worse.",
    "earthquakes": "One row per quake per snapshot, magnitude 2.5 and up. Snapshots cover 24 hours and can overlap, so count distinct quake_id.",
    "natural_events": "One row per event per snapshot. Events stay open for days, so count distinct event_id.",
    "fx_rates": "One row per currency per snapshot. rate is how many units of currency one US dollar buys. No weekend rates: date is the last published day.",
}

RUNS = ("runs", "One row per feed per day in the covered period, from the run manifests. status is 'ok', 'empty', 'failed', or "
                "'missing' when no run happened that day. rows is how many rows were saved. This table has no row_id evidence to cite "
                "beyond its own rows.")

TABLES = {s.name: f"{s.description} {NOTES[s.name]}" for s in SOURCES} | {RUNS[0]: RUNS[1]}
