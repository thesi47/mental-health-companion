"""Reusable interface pieces (frontend only).

Imports nothing from `src` yet. Later sprints import only from
`src.services` and `src.schemas`.
"""
import html
from pathlib import Path

import streamlit as st

from ui.helplines import EMERGENCY_LINE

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
