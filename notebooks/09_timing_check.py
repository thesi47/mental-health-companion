# %% [markdown]
# # Sprint 6 · Timing check (backend)
#
# Measures how long `process_message` takes: the first call (models are loaded then) and the
# later calls (models are already in memory), and prints one small table for the README and the
# defense. It uses the switches of your local `.env`, so it measures the real models when
# `MOCK_TEXT=false` (and the real database when `MOCK_DB=false`).
#
#     python notebooks/09_timing_check.py
#
# A throw-away nickname ("timing-xxxxxxxx") is used and its data deleted at the end.
# Goal from the sprint: keep a later text reply well under about 2 seconds.

# %%
from __future__ import annotations

import statistics
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
sys.path.insert(0, str(ROOT))

MESSAGES = [
    "I feel sad and lonely tonight.",
    "Work is stressing me out and I cannot relax.",
    "I got great news today and I feel really happy!",
    "The bus arrives at noon.",
    "I am so angry about how that went.",
]
LATER_CALLS = 10
GOAL_SECONDS = 2.0


def measure(services, user_id: str, calls: int = LATER_CALLS) -> dict:
    """Seconds for the first call and for ``calls`` later calls."""
    started = time.perf_counter()
    services.process_message(user_id, text=MESSAGES[0])
    first = time.perf_counter() - started
    later = []
    for number in range(calls):
        started = time.perf_counter()
        services.process_message(user_id, text=MESSAGES[number % len(MESSAGES)])
        later.append(time.perf_counter() - started)
    return {"first": first, "median": statistics.median(later), "slowest": max(later), "calls": calls}


def main() -> int:
    from config import settings
    from src import services
    from src.schemas import ServiceError

    user_id = "timing-" + uuid.uuid4().hex[:8]
    switches = {n: getattr(settings, n) for n in ("MOCK_TEXT", "MOCK_RISK", "MOCK_CHATBOT", "MOCK_DB")}
    print("switches:", ", ".join(f"{n}={v}" for n, v in switches.items()), " (MOCK_SPEECH not measured)")
    try:
        result = measure(services, user_id)
    except ServiceError as exc:
        print(f"Could not run: {exc}")
        print("Check that the models are downloaded and the database is reachable, or set the MOCK_* switches.")
        return 1
    finally:
        try:
            services.delete_user_data(user_id)
        except ServiceError:
            pass
    print(f"first call (loads models):  {result['first']:.3f} s")
    print(f"later calls, median of {result['calls']}: {result['median']:.3f} s")
    print(f"later calls, slowest:       {result['slowest']:.3f} s")
    ok = result["median"] <= GOAL_SECONDS
    print(f"{'PASS' if ok else 'SLOW'}  later calls {'meet' if ok else 'miss'} the {GOAL_SECONDS:.0f} s goal")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
