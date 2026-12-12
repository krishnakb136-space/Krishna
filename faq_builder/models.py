"""Data contracts. These Pydantic models ARE the input/output contract."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from .config import MAX_NOTE_CHARS, MAX_NOTES


class Note(BaseModel):
    id: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_.\-]+$")
    text: str = Field(min_length=1, max_length=MAX_NOTE_CHARS)


class NotesInput(BaseModel):
    notes: list[Note] = Field(min_length=1, max_length=MAX_NOTES)

    @field_validator("notes")
    @classmethod
    def ids_unique(cls, notes: list[Note]) -> list[Note]:
        ids = [n.id for n in notes]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate note ids: {dupes}")
        return notes


class FAQItem(BaseModel):
    question: str = Field(min_length=5, max_length=300)
    answer: str = Field(min_length=3, max_length=1500)
    source_note_ids: list[str] = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)
    uncertainty: str | None = None

    @field_validator("question", "answer")
    @classmethod
    def strip(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("question")
    @classmethod
    def end_with_question_mark(cls, v: str) -> str:
        return v if v.endswith("?") else v + "?"


class Rejection(BaseModel):
    item: dict[str, Any]
    reason: str


class FAQResult(BaseModel):
    """The single output contract. `status` is ok, partial or error."""
    status: Literal["ok", "partial", "error"]
    backend: str
    settings: dict[str, Any]
    fallback_used: bool = False
    faqs: list[FAQItem] = []
    merged: list[Rejection] = []     # duplicates folded into another item
    rejected: list[Rejection] = []   # items that failed validation
    warnings: list[str] = []
    errors: list[str] = []
    stats: dict[str, int] = {}
