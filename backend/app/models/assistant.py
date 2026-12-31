from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from app.models.regulatory import EvaluationResult


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=3, max_length=1200)
    transaction_id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9-]{1,80}$")
    external_consent: bool = False
    kind: Literal["explanation", "complaint"] = "explanation"


class Passage(BaseModel):
    id: str
    text: str
    source_id: str
    title: str
    url: str
    reference: str
    section: str
    effective_from: date
    effective_to: date | None
    verified_on: date
    score: float = 0


class GeneratedParagraph(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=10, max_length=1200)
    passage_id: str
    quote: str = Field(min_length=20, max_length=1800)


class GeneratedAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    paragraphs: list[GeneratedParagraph] = Field(min_length=1, max_length=3)


class AssistantAnswer(BaseModel):
    mode: Literal["local", "gemini", "insufficient_evidence"]
    answer: str
    passages: list[Passage]
    generated: list[GeneratedParagraph] = Field(default_factory=list)
    assessment: EvaluationResult | None = None
    complaint_draft: str | None = None
    generation_error: str | None = None
    external_used: bool = False
    model: str | None = None
    elapsed_ms: int = 0
    effective_on: date
    limitations: list[str]


class AssistantStatus(BaseModel):
    retrieval_ready: bool
    generation_enabled: bool
    key_configured: bool
    model: str
    embedding_model: str
    index_version: str | None = None
    message: str
