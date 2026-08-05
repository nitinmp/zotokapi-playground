"""Load WhatsApp template definitions from the templates/ directory."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"


def list_templates() -> list[str]:
    """Return available transaction type keys (e.g. invoice, credit_note)."""
    return sorted(p.stem for p in TEMPLATES_DIR.glob("*.json"))


def load_template(transaction_type: str) -> dict[str, Any]:
    """Load a template definition JSON file by transaction type."""
    path = TEMPLATES_DIR / f"{transaction_type}.json"
    if not path.is_file():
        available = ", ".join(list_templates()) or "(none)"
        raise FileNotFoundError(
            f"Unknown transaction type '{transaction_type}'. Available: {available}"
        )
    return json.loads(path.read_text())
