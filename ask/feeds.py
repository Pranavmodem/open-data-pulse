"""One headline, one number and one daily series per feed, for the front page. All of it comes from the tables."""

from __future__ import annotations

from ask.engine import _json
from ask.warehouse import Warehouse
from pipeline.sources import SOURCES

# feed: (what the chart shows, unit, daily value, that day's headline, a prepared question about it)
FEEDS = {
    "arxiv_agent_papers": ("new papers per day", "", "count(*) FILTER (first_day = dt)", "title ORDER BY published_at DESC", "arxiv-category"),
    "hf_daily_papers": ("most upvotes", "", "max(upvotes)", "title ORDER BY upvotes DESC", "paper-upvotes"),
    "hf_trending_models": ("top trending score", "", "max(trending_score)", "model_id ORDER BY rank", None),
    "hf_trending_datasets": ("top trending score", "", "max(trending_score)", "dataset_id ORDER BY rank", None),
    "llm_catalog": ("models listed", "", "count(*)", "name ORDER BY created_at DESC", "dearest-model"),
    "github_agent_repos": ("most stars", "", "max(stars)", "repo ORDER BY stars DESC", "repo-stars"),
    "ai_framework_releases": ("released in the last week", "", "count(*) FILTER (days_since_release <= 7)", "tool || ' ' || version ORDER BY published_at DESC", None),
    "ai_sdk_downloads": ("downloads per day", "", "sum(downloads)", "package ORDER BY downloads DESC", "npm-top"),
    "data_tool_releases": ("released in the last week", "", "count(*) FILTER (days_since_release <= 7)", "tool || ' ' || version ORDER BY published_at DESC", "tool-stalest"),
    "pypi_downloads": ("downloads per day", "", "sum(last_day)", "package ORDER BY last_day DESC", "pypi-top"),
    "docker_pulls": ("pulls since the last run", "", "sum(pulls_since_last_run)", "image ORDER BY pulls_since_last_run DESC", "postgres-growth"),
    "devto_data_engineering": ("most reactions", "", "max(reactions)", "title ORDER BY reactions DESC, published_at DESC", "devto-articles"),
    "hackernews_front_page": ("top story's points", "", "max(points)", "title ORDER BY points DESC", "hn-top-story"),
    "cloud_status": ("open incidents", "", "sum(open_incidents)", "string_agg(provider, ', ' ORDER BY open_incidents DESC) FILTER (open_incidents > 0)", "status-worst"),
    "cisa_kev": ("added that day", "", "count(*) FILTER (date_added = dt)", "vendor || ' ' || product ORDER BY date_added DESC, cve_id DESC", "kev-vendor"),
    "wikipedia_top_pages": ("top article's views", "", "max(views)", "article ORDER BY rank", "wiki-top"),
    "cloud_region_weather": ("Dallas high", "°C", "max(temp_max_c) FILTER (city = 'Dallas')", "'Dallas: ' || conditions ORDER BY city <> 'Dallas'", "dallas-hottest"),
    "air_quality": ("worst city's AQI", "", "max(us_aqi)", "city ORDER BY us_aqi DESC", "aqi-worst"),
    "earthquakes": ("strongest", "", "max(magnitude)", "place ORDER BY magnitude DESC", "quake-strongest"),
    "natural_events": ("open events", "", "count(DISTINCT event_id)", "title ORDER BY last_seen DESC, event_id", "events-by-category"),
    "fx_rates": ("euros per dollar", "", "max(rate) FILTER (currency = 'EUR')", "'1 USD = ' || rate || ' EUR' ORDER BY currency <> 'EUR'", "eur-latest"),
}


def overview(warehouse: Warehouse, questions: dict[str, dict]) -> list[dict]:
    """The front page tiles, in the pipeline's own order."""
    con, days = warehouse.con.cursor(), [str(d) for (d,) in warehouse.con.cursor().execute("SELECT DISTINCT dt FROM runs ORDER BY dt").fetchall()]
    status = {}
    for source, day, state, rows in con.execute("SELECT source, dt, status, rows FROM runs").fetchall():
        status.setdefault(source, {})[str(day)] = [state, rows]
    out = []
    for source in SOURCES:
        label, unit, value, headline, question = FEEDS[source.name]
        table = source.name
        if "first_day" in value:  # arXiv lists the same paper for days, so count it once
            table = "(SELECT *, min(dt) OVER (PARTITION BY split_part(arxiv_id, 'v', 1)) AS first_day FROM arxiv_agent_papers)"
        series = {str(d): v for d, v in con.execute(f"SELECT dt, {value} FROM {table} GROUP BY dt").fetchall()}
        if " FILTER " in headline:
            sql = f"SELECT dt, {headline} FROM {source.name} GROUP BY dt"
        else:
            text, order = headline.split(" ORDER BY ", 1)
            sql = f"SELECT dt, {text} FROM {source.name} QUALIFY row_number() OVER (PARTITION BY dt ORDER BY {order}) = 1"
        headlines = {str(d): text or "Nothing to report" for d, text in con.execute(sql).fetchall()}
        out.append({
            "name": source.name, "title": source.title, "category": source.category, "about": source.description,
            "label": label, "unit": unit, "headlines": [headlines.get(d, "") for d in days],
            "series": [_json(series.get(d)) for d in days], "status": [status[source.name][d] for d in days],
            "question": questions[question]["question"] if question else None,
        })
    return out
