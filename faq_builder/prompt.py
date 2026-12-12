"""Step 3: build the prompt from a versioned template file."""
from __future__ import annotations

from .config import PROMPT_DIR
from .models import Note

START, END = "<source_notes>", "</source_notes>"


def available_versions() -> list[str]:
    return sorted(p.stem.replace("faq_prompt_", "") for p in PROMPT_DIR.glob("faq_prompt_*.txt"))


def build_prompt(notes: list[Note], version: str) -> str:
    path = PROMPT_DIR / f"faq_prompt_{version}.txt"
    if not path.exists():
        raise FileNotFoundError(f"Prompt version '{version}' not found. Available: {available_versions()}")
    body = "\n".join(f"[{n.id}] {n.text}" for n in notes)
    return path.read_text(encoding="utf-8").replace("{{NOTES}}", body)


def extract_notes_block(prompt: str) -> str:
    """Return only the data block (used by the offline mock backend)."""
    start = prompt.rindex(START) + len(START)
    return prompt[start:prompt.rindex(END)].strip("\n")
