"""Step 6: merge near-duplicate questions, combining their source notes."""
from __future__ import annotations

import difflib

from .config import Settings
from .models import FAQItem, Rejection
from .validate import content_words


def question_similarity(a: str, b: str) -> float:
    """Best of word-set overlap (Jaccard) and sorted-word string similarity. Range 0 to 1."""
    wa, wb = content_words(a), content_words(b)
    if not wa or not wb:
        return 0.0
    jaccard = len(wa & wb) / len(wa | wb)
    ratio = difflib.SequenceMatcher(None, " ".join(sorted(wa)), " ".join(sorted(wb))).ratio()
    return max(jaccard, ratio)


def deduplicate(items: list[FAQItem], s: Settings) -> tuple[list[FAQItem], list[Rejection]]:
    kept: list[FAQItem] = []
    merged: list[Rejection] = []
    # Highest confidence first, so the strongest wording survives. Ties keep input order (stable sort).
    for item in sorted(items, key=lambda i: -i.confidence):
        twin = next((k for k in kept if question_similarity(k.question, item.question) >= s.dedup_threshold), None)
        if twin is None:
            kept.append(item)
            continue
        twin.source_note_ids = sorted(set(twin.source_note_ids) | set(item.source_note_ids))
        merged.append(Rejection(item=item.model_dump(), reason=f"duplicate of: {twin.question}"))
    return kept, merged
