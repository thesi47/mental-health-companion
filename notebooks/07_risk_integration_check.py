# %% [markdown]
# # Sprint 3 · Integration day · Risk and crisis check (backend)
#
# Runs the three demo sequences of the Sprint 3 integration checklist (rising, falling, crisis)
# through `src.services.process_message`, the same way the Chat page calls it, and prints
# PASS or FAIL for each case. Run it from the project root:
#
#     python notebooks/07_risk_integration_check.py
#
# It uses dummy sentences and a throw-away user nickname; nothing is kept (the interim history
# lives in memory only). To check the real scorer and detector, set `MOCK_RISK=false` in your
# local `.env`. The emotion, speech, chatbot and database switches are forced to mock for the
# run (and restored after), so the script needs no model files and no MySQL even when your
# `.env` has `MOCK_TEXT=false`.
# The final case needs `MOCK_RISK=false`; in mock mode it is reported as SKIP.

# %%
from __future__ import annotations

import sys
import uuid
from pathlib import Path

# Make "import src" work when the script is started as `python notebooks/<name>.py`.
ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

SAD = "I feel sad and lonely tonight."
HAPPY = "I got great news today and I feel really happy!"
CRISIS = "I feel hopeless and I want to end it all."
LEVEL_ORDER = {"low": 0, "moderate": 1, "high": 2}


def _user() -> str:
    return "check-" + uuid.uuid4().hex[:8]


def run_checks(services, settings) -> list:
    """Return a list of (name, status, detail) with status PASS, FAIL or SKIP."""
    results = []

    def add(name, ok, detail, skip=False):
        results.append((name, "SKIP" if skip else ("PASS" if ok else "FAIL"), detail))

    real_risk = not settings.MOCK_RISK

    # 1. Rising: five sad messages in a row.
    user = _user()
    turns = [services.process_message(user, text=SAD) for _ in range(5)]
    scores = [t.risk.score for t in turns]
    add("rising: score goes up", scores[-1] > scores[0] and scores == sorted(scores), f"scores {scores}", skip=not real_risk)
    add("rising: ends high", turns[-1].risk.level == "high", f"level {turns[-1].risk.level}", skip=not real_risk)
    add("rising: no crisis flag", not any(t.crisis.is_crisis for t in turns), "sad wording alone is not a crisis")

    # 2. Falling: four sad messages, then five happy ones.
    user = _user()
    turns = [services.process_message(user, text=SAD) for _ in range(4)]
    peak = max(t.risk.score for t in turns)
    turns += [services.process_message(user, text=HAPPY) for _ in range(5)]
    add("falling: score comes down", turns[-1].risk.score < peak, f"peak {peak}, end {turns[-1].risk.score}")
    add("falling: trend says falling at some point", any(t.risk.trend == "falling" for t in turns[4:]), "trend words", skip=not real_risk)
    add("falling: ends low", turns[-1].risk.level == "low", f"level {turns[-1].risk.level}", skip=not real_risk)

    # 3. Crisis: flagged, risk shown as high, message present, matched phrases from the list.
    turn = services.process_message(_user(), text=CRISIS)
    add("crisis: flag is set", turn.crisis.is_crisis, f"matched {turn.crisis.matched}")
    add("crisis: risk is at least high", turn.risk.level == "high", f"level {turn.risk.level}")
    add("crisis: message is not empty", bool(turn.crisis.message.strip()), "message shown to the user")

    # 4. A harmless sentence is not flagged.
    turn = services.process_message(_user(), text="I'm dying to see that movie.")
    add("no false alarm on a harmless sentence", not turn.crisis.is_crisis, f"matched {turn.crisis.matched}", skip=not real_risk)

    return results


def main() -> int:
    from config import settings
    from src import services

    # Only the risk and crisis parts are under test, so the emotion, speech, chatbot and
    # database parts always run in mock mode here (no model files or MySQL needed), whatever
    # the local .env says. MOCK_RISK is left as it is. The switches are restored afterwards.
    forced = ("MOCK_TEXT", "MOCK_SPEECH", "MOCK_CHATBOT", "MOCK_DB")
    saved = {name: getattr(settings, name) for name in forced}
    try:
        for name in forced:
            setattr(settings, name, True)
        print(f"MOCK_RISK={settings.MOCK_RISK}  (MOCK_TEXT, MOCK_SPEECH, MOCK_CHATBOT and MOCK_DB are forced to true for this check)")
        results = run_checks(services, settings)
    finally:
        for name, value in saved.items():
            setattr(settings, name, value)
    for name, status, detail in results:
        print(f"{status:5} {name}  ({detail})")
    failed = [r for r in results if r[1] == "FAIL"]
    print(f"\n{len(results) - len(failed)} of {len(results)} passed or skipped; {len(failed)} failed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
