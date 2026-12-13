"""Finish frontend Sprint 0 bookkeeping. Run from the repo root:  python finish_sprint0.py

It only EDITS existing files (nothing is deleted) and is safe to run twice:
  1. docs/frontend/sprints/sprint-0.md : ticks FE-001, FE-003, FE-004, Contract approved, FT-001/3/4/5/6
  2. docs/frontend/README.md           : ticks the same items, progress becomes 3 of 26
  3. requirements.txt                  : adds missing packages under the "# frontend" block
FE-002 (wireframes) and FT-002 stay unticked until your drawn wireframes are in docs/frontend/.
"""
import re
import sys
from pathlib import Path

SPRINT = Path("docs/frontend/sprints/sprint-0.md")
README = Path("docs/frontend/README.md")
REQS = Path("requirements.txt")
FRONTEND_PACKAGES = ["streamlit", "pandas", "altair", "pytest"]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:  # keep Windows/Unix line endings
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def replace_all(path, pairs):
    if not path.exists():
        print(f"SKIP  {path} not found (run this from the repo root)")
        return
    text, changed = read(path), 0
    for old, new in pairs:
        if old in text:
            text = text.replace(old, new)
            changed += 1
    write(path, text)
    print(f"OK    {path}: {changed} edit(s) applied")


replace_all(SPRINT, [
    ("[ ] FE-001", "[x] FE-001"),
    ("[ ] FE-003", "[x] FE-003"),
    ("[ ] FE-004", "[x] FE-004"),
    ("[ ] Contract approved", "[x] Contract approved"),
    ("- [ ] **FT-001**", "- [x] **FT-001**"),
    ("- [ ] **FT-003**", "- [x] **FT-003**"),
    ("- [ ] **FT-004**", "- [x] **FT-004**"),
    ("- [ ] **FT-005**", "- [x] **FT-005**"),
    ("- [ ] **FT-006**", "- [x] **FT-006**"),
])

replace_all(README, [
    ("- [ ] FE-001 Streamlit skeleton", "- [x] FE-001 Streamlit skeleton"),
    ("- [ ] FE-003 Theme and assets", "- [x] FE-003 Theme and assets"),
    ("- [ ] FE-004 Disclaimer banner", "- [x] FE-004 Disclaimer banner"),
    ("- [ ] Contract reviewed and approved", "- [x] Contract reviewed and approved"),
    ("**Progress: 0 of 26 planned features done**", "**Progress: 3 of 26 planned features done**"),
])

# requirements.txt: add only what is missing, under "# frontend"
if not REQS.exists():
    print("SKIP  requirements.txt not found (run this from the repo root)")
    sys.exit(0)
text = read(REQS)
eol = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
present = {re.split(r"[<>=!~\[ ;#]", l.strip(), 1)[0].lower() for l in lines if l.strip() and not l.strip().startswith("#")}
missing = [p for p in FRONTEND_PACKAGES if p not in present]
if not missing:
    print("OK    requirements.txt: nothing to add")
else:
    idx = next((i for i, l in enumerate(lines) if l.strip().lower().startswith("# frontend")), None)
    if idx is None:
        lines += ["", "# frontend"] + missing
    else:
        lines[idx + 1:idx + 1] = missing
    write(REQS, eol.join(lines) + eol)
    print(f"OK    requirements.txt: added {', '.join(missing)}")
