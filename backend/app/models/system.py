from typing import Literal
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str


class InfoResponse(BaseModel):
    name: str
    version: str
    environment: str
    phase: int = 12
    synthetic_data_only: bool = Field(default=True, description="Individual workspace/payment records are synthetic. Public analytics contains separately scoped published aggregates.")
    public_analytics: bool = True


class StorageResponse(BaseModel):
    mode: str
    available: bool
    project: str | None = None
    endpoint: str | None = None
    workspace: str | None = None
    persistence: str
    message: str
