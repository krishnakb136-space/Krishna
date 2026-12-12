"""The pipeline: validate -> sanitize -> prompt -> model -> validate -> dedup -> result."""
from __future__ import annotations

import logging

from .backends import get_backend
from .config import DEFAULT_SETTINGS, Settings
from .dedup import deduplicate
from .ingest import parse_input
from .models import FAQResult
from .prompt import build_prompt
from .sanitize import sanitize
from .validate import parse_model_output, validate_items

log = logging.getLogger("faq_builder")


def _call_model(backend, prompt: str, s: Settings) -> tuple[list[dict] | None, list[str]]:
    """Try the model, retrying on failure. Returns (raw items or None, warnings)."""
    warnings = []
    for attempt in range(1, s.max_retries + 2):
        try:
            return parse_model_output(backend.generate(prompt)), warnings
        except Exception as exc:  # network error, bad JSON, wrong shape: all handled the same way
            msg = f"Model attempt {attempt} failed ({type(exc).__name__}: {exc})."
            log.warning(msg)
            warnings.append(msg)
    return None, warnings


def run(raw_input: str, backend: str = "mock", settings: Settings = DEFAULT_SETTINGS) -> FAQResult:
    base = {"backend": backend, "settings": settings.public()}

    parsed, errors = parse_input(raw_input)
    if errors:
        return FAQResult(status="error", errors=errors, **base)

    try:
        model = get_backend(backend, settings)
        notes, warnings = sanitize(parsed.notes)
        prompt = build_prompt(notes, settings.prompt_version)
    except (ValueError, FileNotFoundError) as exc:   # unknown backend or prompt version
        return FAQResult(status="error", errors=[str(exc)], **base)
    base["settings"] = {**base["settings"], "model": model.model}
    note_text = {n.id: n.text for n in notes}

    raw_items, call_warnings = _call_model(model, prompt, settings)
    warnings += call_warnings
    fallback = False
    if raw_items is None:
        fallback = True
        warnings.append("Model unavailable or unusable: fell back to rule-based extraction (lower quality).")
        raw_items, _ = _call_model(get_backend("mock", settings), prompt, settings)
        raw_items = raw_items or []

    accepted, rejected, item_warnings = validate_items(raw_items, note_text, settings)
    faqs, merged = deduplicate(accepted, settings)
    warnings += item_warnings
    stats = {"notes_in": len(parsed.notes), "model_items": len(raw_items), "faqs_out": len(faqs),
             "merged": len(merged), "rejected": len(rejected)}
    log.info("pipeline done: %s", stats)

    if not faqs:
        return FAQResult(status="error", errors=["No valid FAQ items were produced."], merged=merged,
                         rejected=rejected, warnings=warnings, fallback_used=fallback, stats=stats, **base)
    status = "partial" if (rejected or warnings or fallback) else "ok"
    return FAQResult(status=status, faqs=faqs, merged=merged, rejected=rejected, warnings=warnings,
                     fallback_used=fallback, stats=stats, **base)
