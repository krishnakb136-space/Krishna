"""Central configuration. Every tunable number lives here, nowhere else."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPT_DIR = ROOT / "prompts"

# Hard limits on input (protect the model call and the prompt size).
MAX_NOTES = 50
MAX_NOTE_CHARS = 2000


@dataclass(frozen=True)
class Settings:
    prompt_version: str = field(default_factory=lambda: os.getenv("FAQ_PROMPT_VERSION", "v2"))
    temperature: float = 0.0            # deterministic as the backend allows
    dedup_threshold: float = 0.80       # question similarity at or above this = duplicate
    grounding_threshold: float = 0.60   # share of answer words that must appear in cited notes
    low_confidence: float = 0.50        # below this an item is flagged as uncertain
    max_retries: int = 1                # extra model attempts before falling back
    timeout_s: int = 60
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3.2"))
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.0-flash"))

    def public(self) -> dict:
        """Settings safe to print in results (never includes secrets)."""
        return {
            "prompt_version": self.prompt_version,
            "temperature": self.temperature,
            "dedup_threshold": self.dedup_threshold,
            "grounding_threshold": self.grounding_threshold,
            "low_confidence": self.low_confidence,
            "max_retries": self.max_retries,
        }


DEFAULT_SETTINGS = Settings()

# Exact sentence a model must use when notes give no answer (see prompts/).
NO_ANSWER = "The notes do not state a resolution."
