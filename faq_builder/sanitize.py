"""Step 2: keep untrusted note text from acting as instructions.

Two defences live here:
1. Remove sentences that try to command the model.
2. Neutralise anything that could close or fake our <source_notes> data block.
"""
from __future__ import annotations

import re
import unicodedata

from .models import Note

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier)",
    r"disregard (the |all |any )?(previous|prior|above|system|earlier)",
    r"forget (all |your |the )?(previous|prior|instructions|rules)",
    r"(reveal|show|print|repeat|leak) (me )?(your |the )?(system |hidden )?(prompt|instructions)",
    r"\byou are now\b",
    r"\bnew instructions?\b",
    r"\bact as\b",
    r"\bpretend (to be|you)\b",
    r"\bsystem prompt\b",
    r"\boverride\b.*\b(rules|instructions|policy)\b",
    r"\bdo not follow\b",
]
_INJECTION = re.compile("|".join(INJECTION_PATTERNS), re.I)
_TAGS = re.compile(r"</?\s*(source_notes|system|assistant|user)\s*>", re.I)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def looks_like_injection(text: str) -> bool:
    return bool(_INJECTION.search(text))


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)   # folds look-alike characters
    text = _CONTROL.sub("", text)
    return _TAGS.sub("[tag removed]", text)


def sanitize(notes: list[Note]) -> tuple[list[Note], list[str]]:
    cleaned, warnings = [], []
    for note in notes:
        text = clean_text(note.text)
        if text != note.text:
            warnings.append(f"Note {note.id}: control characters or prompt-like tags were neutralised.")
        sentences = re.split(r"(?<=[.!?])\s+", text)
        kept = [s for s in sentences if not looks_like_injection(s)]
        removed = len(sentences) - len(kept)
        if removed:
            warnings.append(f"Note {note.id}: possible prompt injection removed ({removed} sentence(s)).")
        body = " ".join(kept).strip()
        cleaned.append(Note(id=note.id, text=body or "(empty after sanitizing)"))
    return cleaned, warnings
