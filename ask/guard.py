"""Decides whether a piece of SQL may run. Works on DuckDB's own parse tree, not on the text."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date

from ask.catalog import TABLES


class Rejected(ValueError):
    """The SQL, or the sentence built on it, broke a rule. The message goes back to the model."""


@dataclass
class Checked:
    sql: str
    tables: set[str] = field(default_factory=set)
    dates: set[date] = field(default_factory=set)  # every date written in the SQL


TABLE_FUNCTIONS = {"unnest"}  # range and generate_series can invent millions of rows
FUNCTIONS = set("""
abs any_value arg_max arg_max_null arg_min arg_min_null array_agg array_length array_to_string avg bool_and bool_or ceil ceiling
coalesce concat concat_ws contains corr count count_if count_star countif date_add date_diff date_part date_sub date_trunc datediff
datepart datetrunc day dayname dayofmonth dayofweek dayofyear dense_rank epoch extract first first_value floor
greatest hour ifnull isodow lag last last_value lead least left len length list list_agg list_aggregate list_any_value list_contains
list_count list_distinct list_filter list_has list_has_any list_sort list_transform list_unique ln log log10 lower ltrim make_date max
max_by mean median min min_by minute mod mode month monthname nullif percent_rank position power quantile quantile_cont quantile_disc
quarter rank regexp_extract regexp_full_match regexp_matches regexp_replace replace right round row row_number rtrim second sign
split split_part sqrt starts_with stddev stddev_pop stddev_samp strftime string_agg strip_accents strlen strptime struct_pack
struct_extract substr substring suffix sum trim try_strptime unnest upper var_pop var_samp week weekday weekofyear year yearweek
prefix ends_with list_value array_value list_extract array_extract cume_dist ntile approx_count_distinct histogram error_on_null
""".split())
_ISO = re.compile(r"(\d{4}-\d{2}-\d{2})")


def check(con, sql: str) -> Checked:
    """Allow one SELECT over the known tables with known functions. Raise Rejected for anything else."""
    tree = json.loads(con.cursor().execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()[0])
    if tree.get("error"):
        raise Rejected(f"Only a single SELECT statement is allowed. DuckDB says: {tree.get('error_message', 'syntax error')}")
    if len(tree["statements"]) != 1:
        raise Rejected("Write exactly one statement.")
    nodes = list(_walk(tree))
    ctes = {entry["key"].lower() for n in nodes if isinstance(n.get("cte_map"), dict) for entry in n["cte_map"].get("map", [])}
    found = Checked(sql.strip().rstrip(";"))
    for node in nodes:
        kind = node.get("type")
        if kind == "BASE_TABLE":
            name = node["table_name"].lower()
            if node.get("schema_name") or node.get("catalog_name") or (name not in TABLES and name not in ctes):
                raise Rejected(f"There is no table called {node['table_name']!r}.")
            if name in TABLES:
                found.tables.add(name)
        elif kind == "TABLE_FUNCTION":
            name = node["function"]["function_name"].lower()
            if name not in TABLE_FUNCTIONS:
                raise Rejected(f"The table function {name!r} isn't allowed.")
        elif node.get("class") in ("FUNCTION", "WINDOW") and not node.get("is_operator"):
            name = (node.get("function_name") or "").lower()
            if name and name not in FUNCTIONS:
                raise Rejected(f"The function {name!r} isn't allowed.")
        value = node.get("text") if node.get("kind") else None
        if isinstance(value, str) and (match := _ISO.match(value)):
            try:
                found.dates.add(date.fromisoformat(match[1]))
            except ValueError:
                raise Rejected(f"{match[1]} is not a real date.") from None
    if not found.tables:
        raise Rejected("Query at least one of the listed tables.")
    return found


def _walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)
