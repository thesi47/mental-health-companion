"""Make the project root importable so tests can `import config` and `import src`."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


import pytest


@pytest.fixture(autouse=True)
def _mock_switches_on(monkeypatch):
    """A developer's local .env may turn real features on; the tests must not depend on it.

    Every switch starts as ``true`` here; a test that needs a real feature sets it to ``false``
    itself (the database tests also point ``DB_BACKEND`` at a throwaway SQLite file).
    """
    from config import settings

    for name in ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB", "MOCK_TRANSCRIBE"):
        monkeypatch.setattr(settings, name, True)
