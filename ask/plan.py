"""What a planner returns: a query and a sentence with blanks, or a refusal."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Refusal = Literal["not_in_data", "outside_dates", "opinion_or_forecast", "not_a_data_question"]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    can_answer: bool = Field(description="True only if the tables hold what the question asks for.")
    refusal: Optional[Refusal] = Field(description="Why not, when can_answer is false. Otherwise null.")
    sql: Optional[str] = Field(description="One DuckDB SELECT that returns the answer. Null when refusing.")
    evidence_sql: Optional[str] = Field(description="One DuckDB SELECT returning only row_id: the source rows the answer comes from. Null when refusing.")
    text: str = Field(description="One plain sentence. Use {column} blanks for values from sql. When refusing, say what is missing.")
