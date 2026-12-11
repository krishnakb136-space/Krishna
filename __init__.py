"""FAQ Dataset Builder: turns approved support notes into deduplicated Q&A pairs."""
from .config import DEFAULT_SETTINGS, Settings
from .models import FAQItem, FAQResult
from .pipeline import run

__all__ = ["run", "FAQItem", "FAQResult", "Settings", "DEFAULT_SETTINGS"]
__version__ = "1.0.0"
