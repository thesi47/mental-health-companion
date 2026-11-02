"""Reusable interface pieces (frontend only).

Imports nothing from `src` yet. Later sprints import only from
`src.services` and `src.schemas`.
"""
from pathlib import Path

import streamlit as st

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
    "low": {"label": "Low", "css_class": "risk-low"},
    "moderate": {"label": "Moderate", "css_class": "risk-moderate"},
    "high": {"label": "High", "css_class": "risk-high"},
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
