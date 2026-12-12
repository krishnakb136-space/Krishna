"""Step 5: never trust model output. Parse, check shape, check sources, check grounding."""
from __future__ import annotations

import json
import re

from pydantic import ValidationError

from .config import NO_ANSWER, Settings
from .models import FAQItem, Rejection
from .sanitize import looks_like_injection

STOPWORDS = frozenset(
    "the a an and or to of in on for with is are was were be been it this that from by at as your you our "
    "we can will not no yes if then than into about have has had do does did their there they them please "
    "can't cannot should would could may might".split()
)


def parse_model_output(text: str) -> list[dict]:
    """Extract the `faqs` list. Tolerates ```json fences; raises ValueError otherwise."""
    text = re.sub(r"^\s*```(?:json)?|```\s*$", "", text.strip(), flags=re.M).strip()
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("faqs"), list):
        raise ValueError('Model output must be a JSON object with a "faqs" list.')
    return data["faqs"]


def content_words(text: str) -> set[str]:
    words = (w for w in re.findall(r"[a-z0-9']+", text.lower()) if len(w) > 2 and w not in STOPWORDS)
    return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in words}  # crude plural folding


def grounding_score(item: FAQItem, notes: dict[str, str]) -> float:
    """Share of the answer's content words that appear in the notes it cites."""
    source: set[str] = set()
    for note_id in item.source_note_ids:
        source |= content_words(notes.get(note_id, ""))
    answer = content_words(item.answer)
    return 1.0 if not answer else len(answer & source) / len(answer)


def validate_items(raw_items: list[dict], notes: dict[str, str], s: Settings):
    accepted: list[FAQItem] = []
    rejected: list[Rejection] = []
    warnings: list[str] = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            rejected.append(Rejection(item={"value": str(raw)[:200]}, reason="schema: item is not an object"))
            continue
        try:
            item = FAQItem.model_validate(raw)
        except ValidationError as e:
            first = e.errors()[0]
            where = ".".join(str(p) for p in first["loc"])
            rejected.append(Rejection(item=raw, reason=f"schema: {where}: {first['msg']}"))
            continue
        unknown = [i for i in item.source_note_ids if i not in notes]
        if unknown:
            rejected.append(Rejection(item=raw, reason=f"unknown source note ids: {unknown}"))
            continue
        if looks_like_injection(item.answer) or looks_like_injection(item.question):
            rejected.append(Rejection(item=raw, reason="output contains instruction-like text"))
            continue
        # An explicit "no answer" is honest, so it skips grounding; anything else must be supported.
        if item.answer != NO_ANSWER:
            score = grounding_score(item, notes)
            if score < s.grounding_threshold:
                rejected.append(Rejection(item=raw, reason=f"unsupported facts (grounding {score:.2f} < {s.grounding_threshold})"))
                continue
        if item.confidence < s.low_confidence:
            if not item.uncertainty:
                item.uncertainty = "Low confidence; reason not given by the model."
            warnings.append(f"Low confidence ({item.confidence}) for: {item.question}")
        accepted.append(item)
    return accepted, rejected, warnings
