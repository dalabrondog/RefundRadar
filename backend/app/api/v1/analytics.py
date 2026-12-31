from typing import Annotated, Literal
from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse
from pydantic import Field
from app.models.analytics import Metadata, Period, Summary, Trend, Category, Ranking, Comparison


class PublicMetadata(Metadata):
    source_hashes: dict[str, str] = Field(default_factory=dict, exclude=True)
    processed_sha256: str
    license_text: str


Year = Annotated[int, Query(ge=2018, le=2100)]
Quarter = Annotated[int, Query(ge=1, le=4)]
Metric = Literal["count", "value_inr", "average_inr"]


def create_analytics_router(service):
    router = APIRouter(prefix="/analytics", tags=["PhonePe public aggregate analytics"])

    @router.get("/metadata", response_model=PublicMetadata)
    def metadata():
        data = service.dataset.metadata
        return PublicMetadata(**data.model_dump(), processed_sha256=service.processed_sha256, license_text=(service.folder / "LICENSE").read_text(encoding="utf-8"))

    @router.get("/periods", response_model=list[Period])
    def periods():
        return service.dataset.metadata.periods

    @router.get("/license", response_class=PlainTextResponse)
    def license_text():
        service.dataset
        return (service.folder / "LICENSE").read_text(encoding="utf-8")

    @router.get("/summary", response_model=Summary)
    def summary(year: Year, quarter: Quarter, state: str | None = None):
        return service.summary(year, quarter, state)

    @router.get("/trends", response_model=list[Trend])
    def trends(year: Year, quarter: Quarter, state: str | None = None):
        return service.trends(year, quarter, state)

    @router.get("/categories", response_model=list[Category])
    def categories(year: Year, quarter: Quarter, state: str | None = None):
        return service.categories(year, quarter, state)

    @router.get("/states", response_model=list[Ranking])
    def states(year: Year, quarter: Quarter, metric: Metric = "count"):
        return service.rankings(year, quarter, metric=metric)

    @router.get("/districts", response_model=list[Ranking])
    def districts(year: Year, quarter: Quarter, state: str, metric: Metric = "count"):
        return service.rankings(year, quarter, state, metric)

    @router.get("/compare", response_model=Comparison)
    def compare(year: Year, quarter: Quarter, states: Annotated[list[str], Query(min_length=2, max_length=5)], metric: Metric = "count"):
        # Validate each requested region independently and avoid duplicate weights.
        from app.services.errors import DomainError
        if len(set(states)) != len(states):
            raise DomainError("duplicate_regions", "Choose distinct states for comparison.", 422)
        rows = service.rankings(year, quarter, metric=metric)
        for state in states:
            if state not in {region.id for region in service.dataset.metadata.states}:
                raise DomainError("region_unavailable", "Comparison requires published state/UT identifiers, not the national aggregate.", 404)
            service.validate(year, quarter, state)
        return Comparison(period=Period(year=year, quarter=quarter, id=f"{year}-Q{quarter}"), rows=[r for r in rows if r.id in states])

    return router
