"""Defense demo mode (FE-016): dummy sample messages for quick demos.

Dummy text only. No real user data, ever. The texts are written so that the mock
backend (MOCK_* = true) shows each state; with the real models the result depends
on the models, so try each sequence once before a defense.
"""
from dataclasses import dataclass
from typing import Tuple

DEMO_NOTE = (
    "Sends dummy sample messages, one after the other, so the risk badge changes quickly. "
    "Use 'Start over' between demos."
)


@dataclass(frozen=True)
class DemoSequence:
    label: str
    description: str
    messages: Tuple[str, ...]


DEMO_SEQUENCES = {
    "rising": DemoSequence(
        label="Sad sequence (risk rises)",
        description="Four messages that get heavier. The badge should climb, and the last one may be high without a crisis alert.",
        messages=(
            "I went to class and then came home.",
            "I feel sad and lonely tonight.",
            "I feel sad and I keep crying, I miss my friends.",
            "I feel hopeless, worthless and empty. There is no point.",
        ),
    ),
    "falling": DemoSequence(
        label="Recovery sequence (risk falls)",
        description="Four messages that get lighter. The badge should come down.",
        messages=(
            "I'm so stressed about my exam deadline.",
            "I talked to a friend and now I feel a bit calmer.",
            "I went for a walk and it was good.",
            "I got great news today and I feel really happy!",
        ),
    ),
    "crisis": DemoSequence(
        label="Crisis phrase (alert banner)",
        description="One dummy crisis phrase. The red alert banner should appear above the chat.",
        messages=("I feel hopeless and I want to end it all.",),
    ),
}
