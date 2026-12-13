"""Reusable interface pieces (frontend only).

Imports nothing from `src` yet. Later sprints import only from
`src.services` and `src.schemas`.
"""
import html
from pathlib import Path

import streamlit as st
from ui_theme import apply_theme, glass_container, theme_toggle

from ui.helplines import EMERGENCY_LINE, load_helplines

ROOT = Path(__file__).resolve().parent.parent
CSS_PATH = ROOT / "assets" / "style.css"
LOGO_PATH = ROOT / "assets" / "logo.png"

APP_NAME = "Mental Health Companion"

DISCLAIMER_TEXT = (
    "This is a support tool, not a diagnosis or a replacement for professional help. "
    "If you are in danger, contact your local emergency services."
)

# Placeholder styling for the emotion card (Sprint 1) and risk badge (Sprint 3).
# Labels follow decisions.md #1 and #2. Risk is always shown as text AND color.
EMOTION_STYLE = {
    "happy": {"emoji": "😊", "color": "#2F7D4F"},
    "sad": {"emoji": "😔", "color": "#3B5B92"},
    "stressed": {"emoji": "😣", "color": "#9A6212"},
    "angry": {"emoji": "😠", "color": "#A33A2F"},
    "depressed": {"emoji": "😞", "color": "#5B4B8A"},
    "neutral": {"emoji": "😐", "color": "#55636B"},
}
RISK_STYLE = {
    "low": {"label": "Low", "css_class": "risk-low", "icon": "🟢"},
    "moderate": {"label": "Moderate", "css_class": "risk-moderate", "icon": "🟡"},
    "high": {"label": "High", "css_class": "risk-high", "icon": "🔴"},
}
# Shown only when the backend sends an empty crisis message and helplines.json has none either.
# Calm wording, no phone numbers.
FALLBACK_CRISIS_TEXT = (
    "I'm really concerned about what you shared, and I'm glad you told me. "
    "You deserve support right now. Please contact your local emergency services, "
    "or reach out to someone you trust who can be with you."
)
# Used when the backend sends a level we do not know: still readable, never a crash.
RISK_UNKNOWN = {"label": "Not available", "css_class": "risk-unknown", "icon": "⚪"}
# Trend is always written as a word as well as an arrow.
TREND_VIEW = {
    "rising": ("↗", "rising"),
    "steady": ("→", "steady"),
    "falling": ("↘", "falling"),
}
# Calm, non-diagnostic wording (sprint-3.md): "suggest", never "you are".
RISK_SUMMARY = {
    "low": "Your recent messages suggest lower stress.",
    "moderate": "Your recent messages suggest some stress.",
    "high": "Your recent messages suggest higher stress. Support options are on the Resources page.",
}


def load_css() -> None:
    """Inject assets/style.css (must run on every page: each page is its own script)."""
    try:
        css = CSS_PATH.read_text(encoding="utf-8")
    except OSError:
        return  # the app still works without the theme
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def disclaimer() -> None:
    """Disclaimer banner. Change the wording here, once, for every page."""
    st.markdown(
        f'<div class="disclaimer" role="note"><strong>Support tool, not a diagnosis.</strong> '
        f"{DISCLAIMER_TEXT}</div>",
        unsafe_allow_html=True,
    )


def setup_page(title: str) -> None:
    """Call first on every page: page config, theme, logo and disclaimer."""
    st.set_page_config(
        page_title=f"{title} · {APP_NAME}",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "💬",
        layout="centered",
    )
apply_theme()
theme_toggle()
    load_css()
    if LOGO_PATH.exists():
        st.sidebar.image(str(LOGO_PATH), width=72)
    disclaimer()


def helpline_cards(data) -> None:
    """Show verified helplines (a HelplineData from ui.helplines) as cards.

    Never invents anything: with no verified entry it says so and points to
    local emergency services.
    """
    if not data.ok:
        st.error(
            "The helpline list could not be loaded right now. " + EMERGENCY_LINE,
            icon="⚠️",
        )
        return
    if not data.entries:
        st.info(
            "The list of verified helplines has not been added to this app yet. "
            + EMERGENCY_LINE
        )
        return
    for entry in data.entries:
        parts = [
            f'<div class="helpline-card"><div class="helpline-name">{html.escape(entry["name"])}</div>',
            f'<div class="helpline-number">{html.escape(entry["number"])}</div>',
        ]
        if entry["hours"]:
            parts.append(f'<div>Hours: {html.escape(entry["hours"])}</div>')
        if entry["region"]:
            parts.append(f'<div>Region: {html.escape(entry["region"])}</div>')
        if entry["description"]:
            parts.append(f'<div>{html.escape(entry["description"])}</div>')
        if entry["url"]:
            safe_url = html.escape(entry["url"], quote=True)
            parts.append(f'<div><a href="{safe_url}" target="_blank" rel="noopener noreferrer">Website</a></div>')
        parts.append("</div>")
        st.markdown("".join(parts), unsafe_allow_html=True)


def risk_badge(risk) -> None:
    """Risk indicator for a RiskResult: icon + the word + color, plus the trend as a word.

    Color is never the only signal. Unknown levels or trends fall back safely.
    """
    level = str(getattr(risk, "level", "") or "").strip().lower()
    style = RISK_STYLE.get(level, RISK_UNKNOWN)
    trend = TREND_VIEW.get(str(getattr(risk, "trend", "") or "").strip().lower())
    parts = [
        '<div class="risk-line">',
        f'<span class="risk-badge {style["css_class"]}">{style["icon"]} Risk level: {style["label"]}</span>',
    ]
    if trend:
        parts.append(f'<span class="risk-trend">Trend: {trend[0]} {trend[1]}</span>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)
    summary = RISK_SUMMARY.get(level)
    if summary:
        st.caption(summary)


def _resources_link() -> None:
    """Link to the Resources page; falls back to plain text if the link cannot be made."""
    try:
        st.page_link("pages/3_Resources.py", label="Open the Resources page for helplines and calming ideas", icon="💬")
    except Exception:  # old Streamlit without page_link, or the page is not found
        st.markdown("Open the **Resources** page from the sidebar for helplines and calming ideas.")


def crisis_banner(crisis, helplines=None) -> None:
    """Prominent banner for a CrisisResult with is_crisis true. Never put it in an expander.

    Main text: crisis.message (agreed wording). If that is empty, the crisis_message from
    config/helplines.json, then a calm built-in text. Verified helplines from
    config/helplines.json are listed; nothing is invented. Matched phrases are not shown.
    `helplines` is only for tests; by default the file is read.
    """
    data = load_helplines() if helplines is None else helplines
    message = str(getattr(crisis, "message", "") or "").strip() or data.crisis_message or FALLBACK_CRISIS_TEXT
    body = html.escape(message).replace("\n", "<br>")
    parts = [
        '<div class="crisis-banner" role="alert">',
        '<p class="crisis-title">⚠️ Support is available right now</p>',
        f"<p>{body}</p>",
    ]
    if data.entries:
        items = []
        for entry in data.entries:
            line = f'<strong>{html.escape(entry["name"])}</strong>: {html.escape(entry["number"])}'
            if entry["hours"]:
                line += f' ({html.escape(entry["hours"])})'
            items.append(f"<li>{line}</li>")
        parts.append('<ul class="crisis-lines">' + "".join(items) + "</ul>")
    parts.append(f"<p><strong>{html.escape(EMERGENCY_LINE)}</strong></p></div>")
    st.markdown("".join(parts), unsafe_allow_html=True)
    _resources_link()


def why_panel(risk) -> None:
    """Expander "Why this score?" that lists RiskResult.reasons (FE-015)."""
    reasons = getattr(risk, "reasons", None) or []
    if isinstance(reasons, str):
        reasons = [reasons]
    reasons = [str(r).strip() for r in reasons if str(r).strip()]
    try:
        score = max(0.0, min(1.0, float(getattr(risk, "score", None))))
    except (TypeError, ValueError):
        score = None
    with st.expander("Why this score?"):
        if reasons:
            st.markdown("\n".join(f"- {r}" for r in reasons))
        else:
            st.write("No details are available for this score.")
        if score is not None:
            st.caption(f"Score: {score:.2f} on a scale from 0 to 1.")
        st.caption("This is an automatic estimate from your recent messages, not a diagnosis.")


# --- Coping tips (FE-018) --------------------------------------------------------------
MAX_TIPS = 5  # a reply with more tips than this stays readable on a narrow screen


def _clean_tips(tips) -> list:
    """Keep only non-empty text tips, in order, at most MAX_TIPS. Never raises."""
    if isinstance(tips, str):
        tips = [tips]
    if not isinstance(tips, (list, tuple)):
        return []
    cleaned = []
    for tip in tips:
        text = "" if tip is None else str(tip).strip()
        if text:
            cleaned.append(text)
    return cleaned[:MAX_TIPS]


def tip_cards(tips, expanded: bool = True) -> None:
    """Show the coping tips of a BotReply as small cards (FE-018).

    The latest reply shows them open; older replies tuck them into an expander so a long
    chat stays short. The text comes from the backend and is shown as sent ($ is escaped so
    it is never read as a formula). Nothing is shown when there are no usable tips.
    """
    items = _clean_tips(tips)
    if not items:
        return

    def draw() -> None:
        for tip in items:
            with glass_container():
                st.markdown("💡 " + tip.replace("$", "\\$"))

    if expanded:
        st.caption("Small things you could try")
        draw()
    else:
        with st.expander("Tips from this reply"):
            draw()


# --- Follow-up question and quick replies (FE-019) -------------------------------------
# Fixed, gentle sentences. Tapping one sends it as the user's next message through the normal
# backend call, so it is handled (and never stored as raw text) like anything typed.
QUICK_REPLIES = (
    "I'd like to talk about it.",
    "I'm not sure how I feel.",
    "I feel a little better now.",
    "I need a quiet moment.",
)


def follow_up_question(text) -> None:
    """The backend's follow-up question, shown under the newest reply. Blank text shows nothing."""
    question = "" if text is None else str(text).strip()
    if question:
        st.markdown("**" + question.replace("$", "\\$") + "**")


def quick_replies(on_pick) -> None:
    """One full-width button per quick reply. `on_pick(text)` runs when one is tapped."""
    st.caption("Or tap a quick reply")
    for index, label in enumerate(QUICK_REPLIES):
        st.button(label, key=f"quick_reply_{index}", on_click=on_pick, args=(label,), width="stretch")
