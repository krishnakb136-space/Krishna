"""Step 4: model backends. All expose generate(prompt) -> str (raw model text)."""
from __future__ import annotations

import json
import logging
import os
import re
import urllib.request
from typing import Protocol

from .config import NO_ANSWER, Settings
from .prompt import extract_notes_block

log = logging.getLogger("faq_builder")


class Backend(Protocol):
    name: str
    model: str

    def generate(self, prompt: str) -> str: ...


def _post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 60) -> dict:
    req = urllib.request.Request(
        url, json.dumps(payload).encode(), {"Content-Type": "application/json", **(headers or {})}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (fixed https/localhost URLs)
        return json.loads(resp.read())


# ------------------------------------------------------------------- mock
_ISSUE = re.compile(r"(?:issue|problem|question)\s*:\s*(.+?)(?=\s*(?:resolution|fix|solution|answer)\s*:|$)", re.I | re.S)
_FIX = re.compile(r"(?:resolution|fix|solution|answer)\s*:\s*(.+)$", re.I | re.S)


def _question_from(issue: str) -> str:
    issue = issue.strip().rstrip(".?! ")
    if not re.search(r"[A-Za-z0-9]", issue):
        return ""                      # placeholder like "..." has no real question in it
    first = issue.split()[0].lower() if issue else ""
    if first in {"how", "what", "why", "can", "where", "when", "which", "is", "does", "do"}:
        return issue + "?"
    return f"What should I do if {issue[0].lower()}{issue[1:]}?"


class MockBackend:
    """Deterministic offline stand-in for an LLM. Understands 'Issue: ... Resolution: ...' notes."""
    name, model = "mock", "rule-based"

    def generate(self, prompt: str) -> str:
        faqs = []
        for line in extract_notes_block(prompt).splitlines():
            m = re.match(r"\[([^\]]+)\]\s*(.*)", line)
            if not m:
                continue
            note_id, text = m.groups()
            issue, fix = _ISSUE.search(text), _FIX.search(text)
            if not issue:
                continue
            q = _question_from(issue.group(1))
            if not q:
                continue
            if fix:
                faqs.append({"question": q, "answer": fix.group(1).strip(), "source_note_ids": [note_id],
                             "confidence": 0.9, "uncertainty": None})
            else:
                faqs.append({"question": q, "answer": NO_ANSWER, "source_note_ids": [note_id],
                             "confidence": 0.2, "uncertainty": "The source note has no resolution."})
        return json.dumps({"faqs": faqs})


# ------------------------------------------------------------------ ollama
class OllamaBackend:
    name = "ollama"

    def __init__(self, s: Settings, host: str | None = None):
        self.model, self.s = s.ollama_model, s
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")

    def generate(self, prompt: str) -> str:
        out = _post_json(
            f"{self.host}/api/generate",
            {"model": self.model, "prompt": prompt, "stream": False, "format": "json",
             "options": {"temperature": self.s.temperature}},
            timeout=self.s.timeout_s,
        )
        return out["response"]


# ------------------------------------------------------------------ gemini
class GeminiBackend:
    name = "gemini"

    def __init__(self, s: Settings):
        self.model, self.s = s.gemini_model, s

    def generate(self, prompt: str) -> str:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        out = _post_json(
            url,
            {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"temperature": self.s.temperature, "responseMimeType": "application/json"}},
            headers={"x-goog-api-key": key},
            timeout=self.s.timeout_s,
        )
        return out["candidates"][0]["content"]["parts"][0]["text"]


def get_backend(name: str, settings: Settings) -> Backend:
    factories = {"mock": lambda: MockBackend(), "ollama": lambda: OllamaBackend(settings),
                 "gemini": lambda: GeminiBackend(settings)}
    if name not in factories:
        raise ValueError(f"Unknown backend '{name}'. Choose from {sorted(factories)}.")
    return factories[name]()


BACKEND_NAMES = ["mock", "ollama", "gemini"]
