"""Step 1: read and validate raw input. Never raises; returns errors instead."""
from __future__ import annotations

import json

from pydantic import ValidationError

from .models import NotesInput


def parse_input(raw: str) -> tuple[NotesInput | None, list[str]]:
    if not isinstance(raw, str) or not raw.strip():
        return None, ["Input is empty."]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        return None, [f"Input is not valid JSON: {e.msg} (line {e.lineno}, column {e.colno})."]
    try:
        return NotesInput.model_validate(data), []
    except ValidationError as e:
        problems = []
        for err in e.errors()[:5]:
            where = ".".join(str(p) for p in err["loc"]) or "input"
            problems.append(f"{where}: {err['msg']}")
        return None, ["Input does not match the schema: " + "; ".join(problems)]
