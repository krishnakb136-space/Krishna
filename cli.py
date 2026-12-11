"""Command-line interface. Exit codes: 0 ok, 1 partial (read warnings), 2 error."""
from __future__ import annotations

import argparse
import csv
import io
import json
import logging
import sys
from dataclasses import replace
from pathlib import Path

from .backends import BACKEND_NAMES
from .config import DEFAULT_SETTINGS
from .models import FAQResult
from .pipeline import run

EXIT = {"ok": 0, "partial": 1, "error": 2}


def to_jsonl(result: FAQResult) -> str:
    return "\n".join(json.dumps(f.model_dump(), ensure_ascii=False) for f in result.faqs)


def to_csv(result: FAQResult) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["question", "answer", "source_note_ids", "confidence", "uncertainty"])
    for f in result.faqs:
        w.writerow([f.question, f.answer, ";".join(f.source_note_ids), f.confidence, f.uncertainty or ""])
    return buf.getvalue()


def render(result: FAQResult, fmt: str) -> str:
    if fmt == "jsonl":
        return to_jsonl(result)
    if fmt == "csv":
        return to_csv(result)
    return result.model_dump_json(indent=2)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="faq-builder", description="Convert support notes into FAQ Q&A pairs.")
    p.add_argument("--input", "-i", required=True, help="JSON file of support notes")
    p.add_argument("--backend", "-b", choices=BACKEND_NAMES, default="mock")
    p.add_argument("--format", "-f", choices=["json", "jsonl", "csv"], default="json",
                   help="json = full result; jsonl/csv = the FAQ dataset only")
    p.add_argument("--prompt-version", help="prompt file version (default from settings)")
    p.add_argument("--out", "-o", help="write to this file instead of stdout")
    p.add_argument("--verbose", "-v", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s", stream=sys.stderr)
    settings = DEFAULT_SETTINGS
    if args.prompt_version:
        settings = replace(settings, prompt_version=args.prompt_version)
    try:
        raw = Path(args.input).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(json.dumps({"status": "error", "errors": [f"Cannot read input file: {exc}"]}, indent=2))
        return EXIT["error"]
    result = run(raw, args.backend, settings)
    text = render(result, args.format)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    if args.format != "json" and result.status != "ok":     # keep warnings visible when not printing JSON
        for line in result.errors + result.warnings:
            print(f"[{result.status}] {line}", file=sys.stderr)
    return EXIT[result.status]


if __name__ == "__main__":
    sys.exit(main())
