"""Public aggregate analytics. INR decimal strings are separate from ledger paise."""
from typing import Literal
from pydantic import BaseModel, Field


class Period(BaseModel):
    year: int
    quarter: int = Field(ge=1, le=4)
    id: str


class Region(BaseModel):
    id: str
    name: str


class Metrics(BaseModel):
    count: int | None
    value_inr: str | None
    average_inr: str | None


class Aggregate(Metrics):
    year: int
    quarter: int
    level: Literal["national", "state", "district"]
    region_id: str
    name: str
    state_id: str | None = None
    source_path: str
    derived: bool = False


class Category(BaseModel):
    year: int
    quarter: int
    region_id: str
    name: str
    count: int | None
    value_inr: str | None = None
    share_percent: str | None = None
    source_path: str


class Metadata(BaseModel):
    schema_version: Literal[1] = 1
    scope: Literal["phonepe_public_aggregates"] = "phonepe_public_aggregates"
    source_url: str
    data_url: str
    revision: str = Field(pattern=r"^[a-f0-9]{40}$")
    retrieved_at: str
    license: Literal["CDLA-Permissive-2.0"]
    license_sha256: str
    methodology: str
    units: str
    periods: list[Period]
    states: list[Region]
    source_files: int
    source_bytes: int
    aggregate_rows: int
    category_rows: int
    district_reconciliation_differences: int
    district_value_differences_over_paise: int
    district_value_max_difference_inr: str
    missing_periods: list[str]
    warnings: list[str]
    source_hashes: dict[str, str]


class Dataset(BaseModel):
    metadata: Metadata
    aggregates: list[Aggregate]
    categories: list[Category]


class Growth(BaseModel):
    count_percent: str | None
    value_percent: str | None
    average_percent: str | None


class Summary(BaseModel):
    scope: Literal["phonepe_public_aggregates"] = "phonepe_public_aggregates"
    period: Period
    region: Region
    metrics: Metrics
    qoq: Growth
    yoy: Growth
    value_method: str


class Trend(Metrics):
    period: Period
    available: bool


class Ranking(Metrics):
    id: str
    name: str
    rank: int
    source_path: str


class Comparison(BaseModel):
    period: Period
    rows: list[Ranking]
