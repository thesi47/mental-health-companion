"""Read the verified helplines from config/helplines.json (frontend only).

The file is shared data: the two developers verify every entry together, so this
module only READS it and never edits it. No helpline number is written in the code.

Entry fields understood (the file format is not fixed yet, so this is tolerant):
  name (required), number (required; "phone" is accepted as another name),
  hours, description, region, url (shown only if it starts with https://),
  verified (an entry with "verified": false is skipped).
"""
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
HELPLINES_PATH = ROOT / "config" / "helplines.json"

# No phone numbers here, on purpose.
EMERGENCY_LINE = (
    "If you are in immediate danger, contact your local emergency services "
    "or someone you trust who can be with you right now."
)


@dataclass
class HelplineData:
    entries: List[dict] = field(default_factory=list)
    crisis_message: str = ""
    ok: bool = True  # False when the file is missing or cannot be read


def _text(value) -> str:
    return "" if value is None else str(value).strip()


def _clean_entry(raw):
    """Return a tidy dict for a usable entry, or None to skip it."""
    if not isinstance(raw, dict) or raw.get("verified") is False:
        return None
    name = _text(raw.get("name"))
    number = _text(raw.get("number") or raw.get("phone"))
    if not name or not number:
        return None
    url = _text(raw.get("url"))
    return {
        "name": name,
        "number": number,
        "hours": _text(raw.get("hours")),
        "description": _text(raw.get("description")),
        "region": _text(raw.get("region")),
        "url": url if url.lower().startswith("https://") else "",
    }


def load_helplines(path=None) -> HelplineData:
    """Read the helplines file. Never raises: a bad file gives ok=False and no entries."""
    target = Path(path) if path is not None else HELPLINES_PATH
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return HelplineData(ok=False)
    if not isinstance(data, dict):
        return HelplineData(ok=False)
    raw_entries = data.get("helplines")
    entries = []
    if isinstance(raw_entries, list):
        entries = [e for e in (_clean_entry(r) for r in raw_entries) if e]
    return HelplineData(entries=entries, crisis_message=_text(data.get("crisis_message")))
