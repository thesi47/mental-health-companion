"""Supportive, rule-based reply generator (BE-022) with follow-up logic (BE-024).

``get_reply(user_id, emotion, risk)`` is the real version of the contract function. It builds a
``BotReply`` from:

* a message chosen by (emotion, risk level), with several variants so replies do not repeat;
* three coping tips from ``suggestions.py`` (four at high risk);
* a follow-up question, or an empty string when staying quiet is kinder (BE-024).

Variation is deterministic: the variant is picked from a seed made of the user id and the
number of earlier check-ins, so a conversation does not repeat itself, and tests can pass a
fixed seed to ``build_reply``. Nothing is stored here and no raw text is ever seen: the reply
depends only on the emotion label, confidence, source, risk level and trend.

Tone rules: supportive, non-diagnostic, non-harmful. This is a support tool, not therapy.
No numbers, no medical claims. No LLM and no Streamlit code. A crisis flag is handled by
``get_crisis_reply``, which ``services.process_message`` uses instead of the normal reply.
"""

from __future__ import annotations

import random
import zlib

from src.chatbot import suggestions
from src.database import interim_history
from src.schemas import BotReply, EmotionResult, RiskResult

LOW_CONFIDENCE = 0.55  # below this, the reply admits it may have misread the message
HEAVY_EMOTIONS = ("sad", "stressed", "angry")
HISTORY_DAYS = 2  # how far back the follow-up logic looks
STREAK_NEEDED = 3  # heavy check-ins in a row (this one included) that trigger a later check-in

# Messages by (emotion, risk level): three variants each. Plain, warm, no advice in the message
# itself (advice lives in the tips) and no claims about what the person "has".
MESSAGES: dict[str, dict[str, tuple[str, ...]]] = {
    "happy": {
        "low": (
            "That's lovely to hear. It sounds like things are feeling lighter right now.",
            "I'm glad you shared that. Moments like this are worth noticing.",
            "That sounds like a good moment. Thank you for telling me.",
        ),
        "moderate": (
            "It's good to hear some brightness, even if other things are still on your mind.",
            "I'm glad part of today feels good. It's okay if other feelings sit alongside it.",
            "That's nice to hear. Good moments count, even on busy or mixed days.",
        ),
        "high": (
            "I'm glad something feels good, and I'd also like to know how you're doing overall.",
            "It's nice to hear a bright moment. It's also okay if things still feel heavy underneath.",
            "Thank you for sharing the good part. I'm here for the harder parts too.",
        ),
    },
    "sad": {
        "low": (
            "I'm sorry things feel a little down. Thank you for telling me.",
            "That sounds like a quiet, low moment. It's okay to feel this way.",
            "Thanks for sharing that. Feeling sad now and then is part of being human.",
        ),
        "moderate": (
            "I'm sorry things feel heavy right now. Thank you for telling me. It's okay to feel this way.",
            "That sounds hard, and I'm glad you said it out loud. You don't have to carry it alone.",
            "I hear that things are difficult at the moment. Your feelings make sense.",
        ),
        "high": (
            "I'm really sorry it feels this heavy. I'm glad you told me, and you matter.",
            "That sounds very painful, and I'm here with you. You don't have to go through it alone.",
            "Thank you for trusting me with this. What you're feeling is real, and support is within reach.",
        ),
    },
    "stressed": {
        "low": (
            "That sounds like a bit of pressure. Let's take it one step at a time.",
            "Thanks for telling me. A little stress is understandable when a lot is going on.",
            "It sounds like your mind is busy. Taking a pause can help.",
        ),
        "moderate": (
            "That sounds like a lot to carry. Let's take it one step at a time.",
            "I can hear how much is on your plate. It makes sense that it feels like too much.",
            "That sounds stressful, and it's okay to feel stretched right now.",
        ),
        "high": (
            "That sounds like a huge amount of pressure, and I'm glad you told me. You aren't alone in this.",
            "It sounds overwhelming right now. Slowing down for a moment is okay.",
            "I'm sorry it feels this intense. Thank you for saying it. Support is available.",
        ),
    },
    "angry": {
        "low": (
            "It sounds like something really annoyed you. That's a fair reaction.",
            "Thanks for telling me. Feeling irritated is normal.",
            "That sounds frustrating. It's okay to feel that way.",
        ),
        "moderate": (
            "It makes sense to feel frustrated. Your feelings are valid.",
            "That sounds really upsetting, and it's okay to be angry about it.",
            "I hear how strongly you feel. Taking a moment before reacting can help.",
        ),
        "high": (
            "I can hear how intense this is, and your feelings matter. I'm glad you told me.",
            "That sounds like a lot of anger and hurt at once. You don't have to hold it by yourself.",
            "Thank you for sharing something this strong. Support is within reach.",
        ),
    },
    "neutral": {
        "low": (
            "Thanks for checking in. I'm here whenever you want to talk.",
            "Good to hear from you. Nothing needs to be big for us to talk.",
            "Thanks for sharing. I'm here if anything is on your mind.",
        ),
        "moderate": (
            "Thanks for checking in. Even when things feel flat, it's good to take a moment for yourself.",
            "I'm here. Sometimes it's hard to put a feeling into words, and that's okay.",
            "Thank you for telling me. If something feels off, you can share it at your own pace.",
        ),
        "high": (
            "Thank you for checking in. I'd like to hear more about how you're really doing.",
            "I'm here with you. If words are hard to find, a few simple ones are enough.",
            "Thanks for reaching out. Take your time, there's no rush.",
        ),
    },
}

HEDGE_LOW_CONFIDENCE = "I may be misreading this, so tell me if I'm off."
HEDGE_SPEECH = "I only get a rough sense from your voice, so tell me if I'm off."

# Follow-up questions (short enough for a quick-reply button).
FOLLOW_UPS: dict[str, tuple[str, ...]] = {
    "happy": ("What made today feel good?", "What would you like to hold on to from today?"),
    "sad": (
        "Would you like to tell me more about what's been on your mind?",
        "What has been the hardest part of today?",
    ),
    "stressed": ("What feels most urgent right now?", "Is there one small thing we could start with?"),
    "angry": (
        "What happened that made you feel this way?",
        "What would help you feel a little calmer right now?",
    ),
    "neutral": ("How has your day been so far?", "Is there anything on your mind you'd like to talk about?"),
}
FOLLOW_UP_TRUSTED = "Would it help to reach out to someone you trust today?"
FOLLOW_UP_CHECK_IN = "Would a short break and a check-in again later today feel okay?"
FOLLOW_UP_FALLING = "What do you think has helped the most?"
FOLLOW_UP_CRISIS = "Is there someone you trust who could be with you right now?"

# Reply for a crisis flag (used by services.process_message). The banner and the helpline list are
# the frontend's job and the banner text is CrisisResult.message; this only keeps the chat calm.
CRISIS_MESSAGE = (
    "I'm really glad you told me, and I'm taking it seriously. You don't have to go through this alone. "
    "Please look at the support options shown here and reach out to someone right now."
)


def _seed(user_id: str, turn_number: int) -> int:
    return zlib.crc32(f"{user_id}:{turn_number}".encode("utf-8"))


def _clean(emotion: EmotionResult, risk: RiskResult) -> tuple[str, str, str, float]:
    """Safe values: unknown labels fall back to neutral and unknown levels to moderate."""
    label = emotion.emotion if emotion.emotion in MESSAGES else "neutral"
    level = risk.level if risk.level in ("low", "moderate", "high") else "moderate"
    source = emotion.source if emotion.source in ("text", "speech") else "text"
    try:
        confidence = float(emotion.confidence)
    except (TypeError, ValueError):
        confidence = 0.0
    if confidence != confidence:  # NaN
        confidence = 0.0
    return label, level, source, min(1.0, max(0.0, confidence))


def choose_follow_up(
    label: str,
    level: str,
    trend: str,
    recent_emotions: list,
    turn_number: int,
    rng: random.Random,
) -> str:
    """Decide what to ask next (BE-024). Returns "" when staying quiet is kinder.

    ``recent_emotions`` are the emotion labels of the user's earlier check-ins in the last
    ``HISTORY_DAYS`` days, oldest first (this message is not in the list yet).

    Rules, first match wins:
    1. high risk: ask whether they could reach out to someone they trust;
    2. a heavy emotion again and again (this one plus at least ``STREAK_NEEDED - 1`` of the last
       three): suggest a pause and a later check-in instead of probing more;
    3. the score is falling and the level is not high: ask what has helped;
    4. a calm moment (happy or neutral, low risk): stay quiet on every third check-in so the chat
       does not feel like an interview;
    5. otherwise ask one question for this emotion.
    """
    if level == "high":
        return FOLLOW_UP_TRUSTED
    last_three = recent_emotions[-3:]
    if label in HEAVY_EMOTIONS and 1 + sum(1 for e in last_three if e in HEAVY_EMOTIONS) >= STREAK_NEEDED:
        return FOLLOW_UP_CHECK_IN
    if trend == "falling":
        return FOLLOW_UP_FALLING
    if label in ("happy", "neutral") and level == "low" and turn_number % 3 == 2:
        return ""
    return rng.choice(FOLLOW_UPS[label])


def build_reply(
    emotion: EmotionResult,
    risk: RiskResult,
    recent_emotions: list | None = None,
    turn_number: int = 0,
    seed: int = 0,
) -> BotReply:
    """Pure function behind ``get_reply``: the same inputs and seed always give the same reply."""
    label, level, source, confidence = _clean(emotion, risk)
    rng = random.Random(seed)

    message = rng.choice(MESSAGES[label][level])
    if source == "speech":
        message = f"{HEDGE_SPEECH} {message}"
    elif confidence < LOW_CONFIDENCE:
        message = f"{HEDGE_LOW_CONFIDENCE} {message}"

    tips = suggestions.pick_suggestions(label, level, rng)
    trend = risk.trend if risk.trend in ("rising", "steady", "falling") else "steady"
    follow_up = choose_follow_up(label, level, trend, list(recent_emotions or []), turn_number, rng)
    return BotReply(message, tips, follow_up)


def get_reply(user_id: str, emotion: EmotionResult, risk: RiskResult) -> BotReply:
    """Real ``get_reply``: reads the user's recent emotions (never their text) to vary and to follow up."""
    all_records = interim_history.records(user_id)
    recent = interim_history.records(user_id, days=HISTORY_DAYS)
    return build_reply(
        emotion,
        risk,
        [r.emotion for r in recent],
        turn_number=len(all_records),
        seed=_seed(user_id, len(all_records)),
    )


def get_crisis_reply() -> BotReply:
    """Calm reply for a crisis flag: short message, safe tips, one gentle question. No numbers."""
    return BotReply(CRISIS_MESSAGE, list(suggestions.CRISIS_TIPS), FOLLOW_UP_CRISIS)


def all_texts() -> list[str]:
    """Every message and question in this file (used by the tone tests)."""
    texts = [m for levels in MESSAGES.values() for variants in levels.values() for m in variants]
    texts += [HEDGE_LOW_CONFIDENCE, HEDGE_SPEECH, CRISIS_MESSAGE]
    texts += [q for questions in FOLLOW_UPS.values() for q in questions]
    texts += [FOLLOW_UP_TRUSTED, FOLLOW_UP_CHECK_IN, FOLLOW_UP_FALLING, FOLLOW_UP_CRISIS]
    return texts
