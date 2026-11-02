"""Sprint 0 checks: every page boots and shows the disclaimer; frontend import rules hold."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PAGES = ["app.py"] + [f"pages/{p.name}" for p in sorted((ROOT / "pages").glob("*.py"))]
FRONTEND_FILES = [ROOT / "app.py", *(ROOT / "pages").glob("*.py"), *(ROOT / "ui").glob("*.py")]
FORBIDDEN = ("tensorflow", "transformers", "librosa", "torch", "sqlalchemy", "mysql", "sklearn")


def test_four_pages_exist():
    names = sorted(p.name for p in (ROOT / "pages").glob("*.py"))
    assert names == ["1_Chat.py", "2_Mood_Dashboard.py", "3_Resources.py", "4_Model_Results.py"]


@pytest.mark.parametrize("page", PAGES)
def test_page_boots_with_disclaimer(page):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / page), default_timeout=20).run()
    assert not at.exception
    assert any("not a diagnosis" in m.value for m in at.markdown)


@pytest.mark.parametrize("path", FRONTEND_FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_frontend_imports_only_allowed_modules(path):
    source = path.read_text(encoding="utf-8")
    for lib in FORBIDDEN:
        assert not re.search(rf"^\s*(import|from)\s+{lib}\b", source, re.M), f"{lib} in {path.name}"
    for mod in re.findall(r"^\s*(?:from|import)\s+(src[\w.]*)", source, re.M):
        assert mod in ("src.services", "src.schemas"), f"{mod} in {path.name}"
