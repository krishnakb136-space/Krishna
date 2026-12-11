import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture
def sample():
    def _load(name: str) -> str:
        return (SAMPLES / f"{name}.json").read_text(encoding="utf-8")
    return _load
