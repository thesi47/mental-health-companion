"""Coping suggestion bank (BE-023).

Short, practical, self-contained tips, grouped by emotion and by kind (breathing, grounding,
journaling, break, movement, connect, rest, gratitude, planning). The frontend shows each tip
as a card, so every tip must make sense on its own and stay short.

Rules for everything in this file:
* supportive and non-diagnostic: no medical claims, no medication advice, no diagnosis;
* no phone numbers (helplines come from the verified file, never from here);
* nothing that sounds dismissive ("just calm down") or pushy ("you must");
* tips are only suggestions: they are offered, never demanded.

``pick_suggestions`` chooses three tips with different kinds, so one reply never gives
three breathing exercises. It takes a ``random.Random`` so tests can fix the outcome.
No Streamlit code, no heavy imports.
"""

from __future__ import annotations

import random

# (kind, tip) pairs per emotion. Keep each tip under about 110 characters.
TIPS: dict[str, tuple[tuple[str, str], ...]] = {
    "happy": (
        ("gratitude", "Write down one thing you're grateful for today."),
        ("connect", "Share the good news with someone you care about."),
        ("journaling", "Jot down what helped you feel this way, so you can come back to it."),
        ("movement", "Celebrate with something small, like a walk or your favorite music."),
        ("grounding", "Take a moment to notice what feels good right now."),
        ("planning", "Think of one small thing that could carry this feeling into tomorrow."),
    ),
    "sad": (
        ("breathing", "Try a few slow breaths: in for 4 counts, out for 6."),
        ("movement", "A short walk or some fresh air can ease a heavy moment."),
        ("connect", "Reach out to a friend or family member you trust, even with a short message."),
        ("journaling", "Write a few lines about how you feel. It doesn't have to make sense."),
        ("rest", "Be gentle with yourself: rest, water or a warm drink are all fine for today."),
        ("grounding", "Look around and name 3 things you can see and 2 you can hear."),
        ("break", "Give yourself permission to do less today. One small task is enough."),
    ),
    "stressed": (
        ("breathing", "Try slow breathing: in for 4 counts, out for 6, a few times."),
        ("planning", "Write down what's weighing on you, then pick one small thing to do first."),
        ("break", "Take a short break away from screens, even for five minutes."),
        ("grounding", "Try 5-4-3-2-1: name 5 things you see, 4 you feel, 3 you hear, 2 you smell, 1 you taste."),
        ("movement", "Stretch your shoulders and neck, or walk around the room for a minute."),
        ("connect", "Tell someone you trust what's on your plate. Saying it out loud can lighten it."),
        ("journaling", "List everything on your mind, then circle the one thing that matters most today."),
    ),
    "angry": (
        ("break", "Step away for a few minutes before you respond to the situation."),
        ("breathing", "Try slow breathing: in for 4 counts, out for 6, until your body settles a little."),
        ("movement", "A brisk walk or some stretching can help release the tension."),
        ("journaling", "Put your thoughts in a note you don't have to send."),
        ("grounding", "Press your feet into the floor and notice 3 things you can feel right now."),
        ("connect", "Talk it through with someone you trust who can listen without judging."),
        ("rest", "Drink some water and give yourself a quiet minute."),
    ),
    "neutral": (
        ("grounding", "Take a moment to notice how your body feels right now."),
        ("movement", "A short stretch or a glass of water can be a nice reset."),
        ("planning", "Jot down one thing you want to do today."),
        ("gratitude", "Think of one small thing that went okay today."),
        ("connect", "Send a quick hello to someone you haven't spoken to in a while."),
        ("breathing", "Take three slow breaths, just to check in with yourself."),
        ("journaling", "Write one sentence about how your day has been so far."),
    ),
}

# Added to every reply at high risk. Same wording as the mock reply so the demo stays the same.
TRUSTED_PERSON_TIP = "If things feel too heavy, please talk to someone you trust or a professional soon."

# Tips for a crisis flag: calm, short, no numbers, nothing about methods.
CRISIS_TIPS: tuple[str, ...] = (
    "If you are in immediate danger, please contact your local emergency services now.",
    "If you can, move to a place where other people are near you, or ask someone to come to you.",
    "Reach out to a person you trust and tell them you are having a very hard time.",
    "Take slow breaths while you wait for help: in for 4 counts, out for 6.",
)

# Emotions that are about a heavy moment: at moderate or high risk they always get a "connect" tip.
HEAVY_EMOTIONS = ("sad", "stressed", "angry")
TIP_COUNT = 3


def pick_suggestions(emotion: str, level: str, rng: random.Random, count: int = TIP_COUNT) -> list[str]:
    """Choose ``count`` tips of different kinds for an emotion and a risk level.

    An unknown emotion uses the neutral tips. At moderate or high risk a heavy emotion always
    gets one "connect" tip, and at high risk the trusted-person tip is added last (so a high-risk
    reply has ``count + 1`` tips). The same ``rng`` state always gives the same tips.
    """
    pool = list(TIPS.get(emotion, TIPS["neutral"]))
    rng.shuffle(pool)
    chosen: list[tuple[str, str]] = []

    if emotion in HEAVY_EMOTIONS and level in ("moderate", "high"):
        connect = next((item for item in pool if item[0] == "connect"), None)
        if connect:
            chosen.append(connect)
            pool.remove(connect)

    used_kinds = {kind for kind, _ in chosen}
    for kind, tip in pool:
        if len(chosen) >= count:
            break
        if kind not in used_kinds:
            chosen.append((kind, tip))
            used_kinds.add(kind)
    for item in pool:  # only needed if a bank is ever too small to give distinct kinds
        if len(chosen) >= count:
            break
        if item not in chosen:
            chosen.append(item)

    tips = [tip for _, tip in chosen]
    if level == "high":
        tips.append(TRUSTED_PERSON_TIP)
    return tips


def all_tips() -> list[str]:
    """Every tip text in this file (used by the tone tests)."""
    return [tip for items in TIPS.values() for _, tip in items] + [TRUSTED_PERSON_TIP, *CRISIS_TIPS]
