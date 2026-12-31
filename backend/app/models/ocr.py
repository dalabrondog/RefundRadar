from typing import Literal
from pydantic import BaseModel, Field, StrictInt

Strategy = Literal["auto", "original", "contrast", "threshold"]


class OCRStatus(BaseModel):
    available: bool
    version: str | None
    message: str


class ExtractedField(BaseModel):
    value: str | StrictInt | None = None
    state: Literal["present", "missing", "ambiguous", "low_confidence"] = "missing"
    confidence: float | None = Field(default=None, ge=0, le=100)
    candidates: list[str | StrictInt] = Field(default_factory=list)
    note: str = "Not found. Enter and verify manually."


class OCRFields(BaseModel):
    amount_paise: ExtractedField = Field(default_factory=ExtractedField)
    currency: ExtractedField = Field(default_factory=ExtractedField)
    reference: ExtractedField = Field(default_factory=ExtractedField)
    method: ExtractedField = Field(default_factory=ExtractedField)
    merchant: ExtractedField = Field(default_factory=ExtractedField)
    date: ExtractedField = Field(default_factory=ExtractedField)
    time: ExtractedField = Field(default_factory=ExtractedField)
    payment_status: ExtractedField = Field(default_factory=ExtractedField)


class OCRLine(BaseModel):
    text: str
    confidence: float = Field(ge=0, le=100)


class OCRAttempt(BaseModel):
    strategy: str
    mean_confidence: float
    recognized_words: int
    fields_found: int
    duration_ms: int


class OCRResult(BaseModel):
    text: str
    lines: list[OCRLine]
    fields: OCRFields
    mean_confidence: float
    duration_ms: int
    image_format: str
    width: int
    height: int
    selected_strategy: str
    attempts: list[OCRAttempt]
    warnings: list[str]
    requires_review: Literal[True] = True
    persisted: Literal[False] = False
