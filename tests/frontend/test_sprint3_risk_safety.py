"""Sprint 3 frontend tests (FE-012 to FE-016).

Run from the project root:  python -m pytest tests/frontend/test_sprint3_risk_safety.py -v

The pages are run without a browser, with Streamlit's AppTest. The backend is replaced by
small fakes, so these tests give the same result whatever the MOCK_* switches are.
"""
import json
import re
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

pytest.importorskip("streamlit.testing.v1", reason="needs a Streamlit version with AppTest")
from streamlit.testing.v1 import AppTest  # noqa: E402

import ui.helplines as helplines_module  # noqa: E402
from ui.helplines import EMERGENCY_LINE, load_helplines  # noqa: E402

PAGES = ROOT / "pages"


def run_page(name):
    return AppTest.from_file(str(PAGES / name), default_timeout=30).run()


def markdown_texts(at):
    """Markdown/HTML blocks of the page, without the injected <style> block."""
    return [m.value for m in at.markdown if not m.value.lstrip().startswith("<style>")]


def all_text(at):
    parts = markdown_texts(at)
    parts += [e.value for e in at.error] + [i.value for i in at.info] + [c.value for c in at.caption]
    return "\n".join(parts)


def write_helplines(tmp_path, payload):
    path = tmp_path / "helplines.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


# ----------------------------------------------------------------- FE-014: helplines file

def test_shipped_helplines_file_is_loaded_without_error():
    data = load_helplines()
    assert data.ok
    # While the file is still the placeholder there must be no entry at all.
    assert isinstance(data.entries, list)


def test_missing_or_broken_file_gives_ok_false(tmp_path):
    assert load_helplines(tmp_path / "nope.json").ok is False
    bad = tmp_path / "bad.json"
    bad.write_text("{ not json", encoding="utf-8")
    assert load_helplines(bad).ok is False
    listy = write_helplines(tmp_path, [1, 2, 3])
    assert load_helplines(listy).ok is False


def test_only_complete_and_verified_entries_are_kept(tmp_path):
    path = write_helplines(tmp_path, {
        "crisis_message": " Please reach out. ",
        "helplines": [
            {"name": "Line A", "number": "000 111", "hours": "24/7", "url": "https://example.org"},
            {"name": "No number"},
            {"number": "999"},
            {"name": "Not verified", "number": "123", "verified": False},
            {"name": "Phone key", "phone": "555"},
            "garbage",
            {"name": "Bad link", "number": "1", "url": "javascript:alert(1)"},
        ],
    })
    data = load_helplines(path)
    names = [e["name"] for e in data.entries]
    assert names == ["Line A", "Phone key", "Bad link"]
    assert data.crisis_message == "Please reach out."
    assert data.entries[0]["url"] == "https://example.org"
    assert data.entries[2]["url"] == ""  # only https links are kept


# ----------------------------------------------------------------- FE-014: Resources page

def test_resources_page_with_placeholder_file(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"_note": "PLACEHOLDER", "crisis_message": "", "helplines": []})
    monkeypatch.setattr(helplines_module, "HELPLINES_PATH", path)
    at = run_page("3_Resources.py")
    assert not at.exception
    text = all_text(at)
    assert "Support tool, not a diagnosis" in text            # disclaimer on the page
    assert "has not been added" in text                       # honest empty state
    assert EMERGENCY_LINE in text                             # still points to emergency services
    assert "helpline-card" not in text                        # nothing invented
    assert "Slow breathing" in text and "5-4-3-2-1" in text and "journaling" in text.lower()


def test_resources_page_shows_verified_entries(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"helplines": [
        {"name": "Test <b>Line</b>", "number": "000-TEST", "hours": "Every day"},
    ]})
    monkeypatch.setattr(helplines_module, "HELPLINES_PATH", path)
    at = run_page("3_Resources.py")
    assert not at.exception
    cards = [t for t in markdown_texts(at) if "helpline-card" in t]
    assert len(cards) == 1
    assert "000-TEST" in cards[0] and "Every day" in cards[0]
    assert "<b>Line</b>" not in cards[0]                      # HTML in the data is escaped
    assert "&lt;b&gt;Line" in cards[0]


def test_resources_page_survives_a_broken_file(monkeypatch, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{ broken", encoding="utf-8")
    monkeypatch.setattr(helplines_module, "HELPLINES_PATH", bad)
    at = run_page("3_Resources.py")
    assert not at.exception
    assert any("could not be loaded" in e.value for e in at.error)
    assert EMERGENCY_LINE in all_text(at)


# ----------------------------------------------------------------- no hard-coded numbers

NEW_FRONTEND_FILES = [
    ROOT / "ui" / "helplines.py",
    ROOT / "ui" / "coping_guides.py",
    ROOT / "pages" / "3_Resources.py",
]


def phone_like_strings(source):
    """Strings that look like a phone number (7 or more digits in one run of digits and separators)."""
    found = []
    for match in re.finditer(r"\+?\d[\d\s().-]{5,}\d", source):
        if sum(ch.isdigit() for ch in match.group()) >= 7:
            found.append(match.group())
    return found


@pytest.mark.parametrize("path", NEW_FRONTEND_FILES, ids=lambda p: p.name)
def test_no_phone_number_is_hard_coded(path):
    if not path.exists():
        pytest.skip(f"{path.name} does not exist yet")
    assert phone_like_strings(path.read_text(encoding="utf-8")) == []


def test_phone_pattern_catches_numbers_but_not_grounding_steps():
    assert phone_like_strings('x = "+1 (800) 555-0100"')
    assert phone_like_strings("call 0123456789 now")
    assert not phone_like_strings("Grounding: 5-4-3-2-1 and 4 counts, 6 counts")


# ----------------------------------------------------------------- helpers for the Chat page

def make_turn(level="low", trend="steady", score=0.2, reasons=(), crisis=False, crisis_message=""):
    """A fake ChatTurn: the page only reads .emotion, .risk and .crisis."""
    return SimpleNamespace(
        emotion=SimpleNamespace(
            emotion="sad", confidence=0.8, all_scores={"sad": 0.8, "stressed": 0.1}, source="text"
        ),
        risk=SimpleNamespace(score=score, level=level, trend=trend, reasons=list(reasons)),
        crisis=SimpleNamespace(is_crisis=crisis, matched=[], message=crisis_message),
        reply=SimpleNamespace(message="", suggestions=[], follow_up=""),
        timestamp=None,
    )


@pytest.fixture
def chat(monkeypatch):
    """Run pages/1_Chat.py with a fake backend and without the audio modules.

    Use: at = chat(turns) with a list of turns (one is consumed per message sent),
    or a function (text) -> turn.
    """
    audio = types.ModuleType("ui.audio_input")
    audio.SPEECH_HINT = ""
    audio.render_voice_input = lambda: None
    audio.send_voice_message = lambda *args, **kwargs: None
    charts = types.ModuleType("ui.charts")
    charts.waveform_chart = lambda *args, **kwargs: None
    monkeypatch.setitem(sys.modules, "ui.audio_input", audio)
    monkeypatch.setitem(sys.modules, "ui.charts", charts)

    def start(turns):
        queue = list(turns) if not callable(turns) else None

        def fake_process_message(user_id, text=None, audio_path=None):
            if callable(turns):
                return turns(text)
            return queue.pop(0)

        monkeypatch.setattr("src.services.process_message", fake_process_message)
        return AppTest.from_file(str(PAGES / "1_Chat.py"), default_timeout=30).run()

    return start


def send(at, text):
    at.chat_input[0].set_value(text).run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def badge_blocks(at):
    return [t for t in markdown_texts(at) if 'class="risk-badge' in t]


# ----------------------------------------------------------------- FE-012: risk badge

def run_badge(risk):
    """Render risk_badge(risk) alone and return the page."""
    at = AppTest.from_string(
        "import streamlit as st\n"
        "from types import SimpleNamespace\n"
        "from ui.components import risk_badge\n"
        "risk_badge(SimpleNamespace(**st.session_state['risk']))\n",
        default_timeout=30,
    )
    at.session_state["risk"] = risk
    return at.run()


@pytest.mark.parametrize(
    "level, word, css, icon",
    [("low", "Low", "risk-low", "🟢"), ("moderate", "Moderate", "risk-moderate", "🟡"), ("high", "High", "risk-high", "🔴")],
)
def test_badge_shows_word_icon_and_color_class(level, word, css, icon):
    at = run_badge({"level": level, "trend": "steady", "score": 0.5, "reasons": []})
    assert not at.exception
    html = badge_blocks(at)[0]
    assert f"Risk level: {word}" in html      # the word, so color is never the only signal
    assert css in html and icon in html


@pytest.mark.parametrize("trend, arrow", [("rising", "↗"), ("steady", "→"), ("falling", "↘")])
def test_badge_shows_trend_as_word_and_arrow(trend, arrow):
    at = run_badge({"level": "moderate", "trend": trend, "score": 0.5, "reasons": []})
    html = badge_blocks(at)[0]
    assert f"Trend: {arrow} {trend}" in html


def test_badge_falls_back_for_unknown_values():
    at = run_badge({"level": "extreme", "trend": "sideways", "score": 0.5, "reasons": []})
    assert not at.exception
    html = badge_blocks(at)[0]
    assert "risk-unknown" in html and "Not available" in html
    assert "Trend:" not in html


def test_badge_works_with_the_real_schema_class():
    from src.schemas import RiskResult

    risk = RiskResult(0.8, "high", "rising", ["a reason"])
    at = run_badge({"level": risk.level, "trend": risk.trend, "score": risk.score, "reasons": risk.reasons})
    assert "Risk level: High" in badge_blocks(at)[0]


def test_summary_wording_is_calm_and_not_diagnostic():
    from ui.components import RISK_SUMMARY

    for text in RISK_SUMMARY.values():
        assert text.startswith("Your recent messages suggest")
        lowered = text.lower()
        assert "depress" not in lowered and "diagnos" not in lowered and "you are" not in lowered


# ----------------------------------------------------------------- FE-012: colors are readable

def _luminance(hex_color):
    hex_color = hex_color.lstrip("#")
    channels = [int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(foreground, background):
    a, b = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def css_color_pairs():
    """{selector: (text color, background color)} where style.css gives both for the same selector.

    Understands #rrggbb and var(--name) values defined in :root; the text color and the
    background may sit in different rules.
    """
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)  # comments
    css = re.sub(r"@import\s+url\([^)]*\)\s*;", "", css)
    rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)
    variables = {}
    for selector, body in rules:
        if selector.strip() == ":root":
            variables.update(re.findall(r"(--[\w-]+):\s*(#[0-9a-fA-F]{6})", body))

    def color_of(prop, body):
        match = re.search(r"(?<![\w-])" + prop + r":\s*(#[0-9a-fA-F]{6}|var\((--[\w-]+)\))", body)
        if not match:
            return None
        return match.group(1) if match.group(1).startswith("#") else variables.get(match.group(2))

    fg, bg = {}, {}
    for selector, body in rules:
        for name in (n.strip() for n in selector.split(",")):
            if color_of("color", body):
                fg[name] = color_of("color", body)
            if color_of("background", body):
                bg[name] = color_of("background", body)
    return {name: (fg[name], bg[name]) for name in fg if name in bg}


def test_contrast_helper_matches_known_values():
    assert contrast("#000000", "#ffffff") == pytest.approx(21.0)
    assert contrast("#777777", "#ffffff") < 4.5


@pytest.mark.parametrize("selector", [".risk-low", ".risk-moderate", ".risk-high", ".risk-unknown", ".risk-trend", ".disclaimer"])
def test_text_and_fill_have_at_least_AA_contrast(selector):
    pairs = css_color_pairs()
    assert selector in pairs, f"{selector} needs both a text color and a background color in style.css"
    fg, bg = pairs[selector]
    assert contrast(fg, bg) >= 4.5, f"{selector}: {fg} on {bg} is {contrast(fg, bg):.1f}:1"


def test_helpline_card_has_readable_colors():
    pairs = css_color_pairs()
    assert ".helpline-card" in pairs
    assert contrast(*pairs[".helpline-card"]) >= 4.5


# ----------------------------------------------------------------- FE-012: Chat page

def test_chat_page_has_disclaimer_and_theme(chat):
    at = chat([])
    assert not at.exception
    blocks = [m.value for m in at.markdown]
    assert any("Support tool, not a diagnosis" in b for b in blocks)
    assert any(b.lstrip().startswith("<style>") and ".risk-badge" in b for b in blocks), "style.css must be loaded on the Chat page"


def test_badge_changes_across_a_sequence_of_messages(chat):
    at = chat([
        make_turn("low", "steady", 0.15),
        make_turn("moderate", "rising", 0.5),
        make_turn("high", "rising", 0.8),
        make_turn("low", "falling", 0.1),
    ])
    for text in ["hello", "feeling down", "everything is heavy", "better today"]:
        send(at, text)
    shown = [re.search(r"Risk level: (\w+)", b).group(1) for b in badge_blocks(at)]
    assert shown == ["Low", "Moderate", "High", "Low"]
    trends = [re.search(r"Trend: \S+ (\w+)", b).group(1) for b in badge_blocks(at)]
    assert trends == ["steady", "rising", "rising", "falling"]


def test_chat_page_shows_a_friendly_error_and_no_badge(chat):
    from src.schemas import ServiceError

    def fail(text):
        raise ServiceError("The service is not ready yet. Please try again later.")

    at = chat(fail)
    send(at, "hello")
    assert any("not ready yet" in e.value for e in at.error)
    assert badge_blocks(at) == []


def test_chat_page_survives_an_unexpected_error(chat):
    def boom(text):
        raise RuntimeError("internal detail that users must not see")

    at = chat(boom)
    send(at, "hello")
    assert any("Something unexpected" in e.value for e in at.error)
    assert not any("internal detail" in e.value for e in at.error)


# ----------------------------------------------------------------- FE-013: crisis banner

CRISIS_TEXT = "I'm concerned about what you shared. Please reach out for support now."


def walk(node, ancestors=()):
    """Yield (element, types of the blocks it sits in), in page order."""
    for child in node.children.values():
        yield child, ancestors
        if hasattr(child, "children"):
            yield from walk(child, ancestors + (child.type,))


def find_banner(at):
    for element, ancestors in walk(at.main):
        if element.type == "markdown" and 'class="crisis-banner"' in element.value:
            return element, ancestors
    return None, ()


def run_banner(message, helplines_file=None, monkeypatch=None):
    if helplines_file is not None:
        monkeypatch.setattr(helplines_module, "HELPLINES_PATH", helplines_file)
    at = AppTest.from_string(
        "import streamlit as st\n"
        "from types import SimpleNamespace\n"
        "from ui.components import crisis_banner\n"
        "crisis_banner(SimpleNamespace(is_crisis=True, matched=['secret phrase'], message=st.session_state['msg']))\n",
        default_timeout=30,
    )
    at.session_state["msg"] = message
    return at.run()


def test_banner_shows_the_backend_message_and_has_alert_role(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"crisis_message": "", "helplines": []})
    at = run_banner("First line\nSecond <i>line</i>", path, monkeypatch)
    assert not at.exception
    banner, _ = find_banner(at)
    assert 'role="alert"' in banner.value
    assert "First line<br>Second &lt;i&gt;line&lt;/i&gt;" in banner.value  # newline kept, HTML escaped
    assert EMERGENCY_LINE in banner.value


def test_banner_never_shows_the_matched_phrases(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"helplines": []})
    banner, _ = find_banner(run_banner(CRISIS_TEXT, path, monkeypatch))
    assert "secret phrase" not in banner.value


def test_banner_lists_verified_helplines_from_the_file(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"helplines": [
        {"name": "Line A", "number": "TEST-0001", "hours": "24/7"},
        {"name": "Line B", "number": "TEST-0002"},
    ]})
    banner, _ = find_banner(run_banner(CRISIS_TEXT, path, monkeypatch))
    assert "Line A" in banner.value and "TEST-0001" in banner.value and "24/7" in banner.value
    assert "Line B" in banner.value and "TEST-0002" in banner.value


def test_banner_with_placeholder_file_invents_nothing(monkeypatch, tmp_path):
    path = write_helplines(tmp_path, {"_note": "PLACEHOLDER", "crisis_message": "", "helplines": []})
    banner, _ = find_banner(run_banner(CRISIS_TEXT, path, monkeypatch))
    assert "<ul" not in banner.value
    assert phone_like_strings(banner.value) == []


def test_banner_falls_back_when_the_message_is_empty(monkeypatch, tmp_path):
    from ui.components import FALLBACK_CRISIS_TEXT

    path = write_helplines(tmp_path, {"crisis_message": "", "helplines": []})
    banner, _ = find_banner(run_banner("   ", path, monkeypatch))
    assert banner is not None, "an empty message must never hide the banner"
    assert "local emergency services" in banner.value
    assert FALLBACK_CRISIS_TEXT.split(",")[0].replace("'", "&#x27;") in banner.value

    path2 = write_helplines(tmp_path, {"crisis_message": "Agreed wording from the file.", "helplines": []})
    banner2, _ = find_banner(run_banner("", path2, monkeypatch))
    assert "Agreed wording from the file." in banner2.value


def test_banner_links_to_the_resources_page():
    at = AppTest.from_string(
        "from types import SimpleNamespace\n"
        "from ui.components import crisis_banner\n"
        "crisis_banner(SimpleNamespace(is_crisis=True, matched=[], message='Hello'))\n",
        default_timeout=30,
    ).run()
    # Under AppTest the page link cannot resolve, so the text fallback is shown; both name the page.
    text = " ".join(m.value for m in at.markdown) + " " + " ".join(str(p.label) for p in at.get("page_link"))
    assert "Resources" in text


def test_crisis_css_is_large_and_has_strong_colors():
    css = (ROOT / "assets" / "style.css").read_text(encoding="utf-8")
    block = re.search(r"\.crisis-banner\s*\{([^}]*)\}", css).group(1)
    assert "border: 3px solid" in block
    assert re.search(r"font-size:\s*1\.[1-9]\d*rem", block)
    pairs = css_color_pairs()
    assert ".crisis-banner" in pairs
    assert contrast(*pairs[".crisis-banner"]) >= 7  # AAA: this is the most important text in the app


# ----------------------------------------------------------------- FE-013: banner on the Chat page

def test_crisis_text_shows_the_banner_above_the_chat(chat):
    at = chat([make_turn("high", "rising", 0.9, crisis=True, crisis_message=CRISIS_TEXT)])
    assert find_banner(at)[0] is None, "no banner before any crisis"
    send(at, "a crisis phrase")
    banner, ancestors = find_banner(at)
    assert banner is not None
    assert CRISIS_TEXT.replace("'", "&#x27;") in banner.value
    assert "expander" not in ancestors, "the banner must never sit inside an expander"
    order = [e.type for e, _ in walk(at.main)]
    banner_position = next(i for i, (e, _) in enumerate(walk(at.main)) if e is banner)
    first_message = order.index("chat_message")
    assert banner_position < first_message


def test_banner_and_risk_are_independent_signals(chat):
    # high risk but no crisis flag: badge yes, banner no
    at = chat([make_turn("high", "rising", 0.85, crisis=False)])
    send(at, "very heavy wording")
    assert "Risk level: High" in badge_blocks(at)[0]
    assert find_banner(at)[0] is None

    # crisis flag but low risk: banner yes, badge still honest
    at2 = chat([make_turn("low", "steady", 0.1, crisis=True, crisis_message=CRISIS_TEXT)])
    send(at2, "a crisis phrase")
    assert find_banner(at2)[0] is not None
    assert "Risk level: Low" in badge_blocks(at2)[0]


def test_banner_stays_while_the_conversation_continues(chat):
    at = chat([
        make_turn("high", "rising", 0.9, crisis=True, crisis_message=CRISIS_TEXT),
        make_turn("low", "falling", 0.1, crisis=False),
    ])
    send(at, "a crisis phrase")
    send(at, "thank you")
    assert find_banner(at)[0] is not None
    assert len(badge_blocks(at)) == 2


def test_a_turn_without_crisis_field_does_not_crash(chat):
    turn = make_turn("low", "steady", 0.1)
    del turn.crisis
    at = chat([turn])
    send(at, "hello")
    assert find_banner(at)[0] is None


# ----------------------------------------------------------------- FE-015: "Why this score" panel

def run_why(risk):
    at = AppTest.from_string(
        "import streamlit as st\n"
        "from types import SimpleNamespace\n"
        "from ui.components import why_panel\n"
        "why_panel(SimpleNamespace(**st.session_state['risk']))\n",
        default_timeout=30,
    )
    at.session_state["risk"] = risk
    return at.run()


def panel_text(expander):
    return "\n".join([m.value for m in expander.markdown] + [c.value for c in expander.caption])


def test_why_panel_lists_every_reason():
    at = run_why({"score": 0.62, "level": "moderate", "trend": "rising",
                  "reasons": ["The message reads as sad (82% sure).", "Things look heavier than at your last check-in."]})
    assert not at.exception
    assert at.expander[0].label == "Why this score?"
    text = panel_text(at.expander[0])
    assert "- The message reads as sad (82% sure)." in text
    assert "- Things look heavier than at your last check-in." in text
    assert "Score: 0.62" in text
    assert "not a diagnosis" in text


@pytest.mark.parametrize("reasons", [[], None, ["", "  "]])
def test_why_panel_with_no_reasons_says_so(reasons):
    at = run_why({"score": 0.1, "level": "low", "trend": "steady", "reasons": reasons})
    assert not at.exception
    assert "No details are available" in " ".join(w.value for w in at.expander[0].markdown)


def test_why_panel_is_safe_with_odd_values():
    at = run_why({"score": "n/a", "level": "low", "trend": "steady", "reasons": "A single reason as text"})
    assert not at.exception
    text = panel_text(at.expander[0])
    assert "- A single reason as text" in text
    assert "Score:" not in text


def test_chat_page_shows_a_panel_for_each_risk_result(chat):
    at = chat([
        make_turn("low", "steady", 0.12, reasons=["Reason one"]),
        make_turn("moderate", "rising", 0.55, reasons=["Reason two", "Reason three"]),
    ])
    send(at, "hello")
    send(at, "feeling down")
    panels = [e for e in at.expander if e.label == "Why this score?"]
    assert len(panels) == 2
    assert "Reason one" in panel_text(panels[0])
    assert "Reason two" in panel_text(panels[1]) and "Reason three" in panel_text(panels[1])


# ----------------------------------------------------------------- FE-016: demo mode

from ui.demo import DEMO_SEQUENCES  # noqa: E402


def test_demo_sequences_are_dummy_text_without_numbers():
    assert {"rising", "falling", "crisis"} <= set(DEMO_SEQUENCES)
    labels = [s.label for s in DEMO_SEQUENCES.values()]
    assert len(labels) == len(set(labels))
    for sequence in DEMO_SEQUENCES.values():
        assert sequence.messages, "a sequence needs at least one message"
        for message in sequence.messages:
            assert message.strip()
            assert phone_like_strings(message) == []
            assert "@" not in message and "http" not in message  # no addresses or links
    assert len(DEMO_SEQUENCES["rising"].messages) >= 3 and len(DEMO_SEQUENCES["falling"].messages) >= 3


def test_demo_file_has_no_hard_coded_number():
    assert phone_like_strings((ROOT / "ui" / "demo.py").read_text(encoding="utf-8")) == []


def demo_backend(levels):
    """A fake backend that records the texts it receives and answers with the given levels in order."""
    calls = []

    def respond(text):
        calls.append(text)
        level, trend, score = levels[min(len(calls), len(levels)) - 1]
        is_crisis = "end it all" in text
        return make_turn(level, trend, score, crisis=is_crisis, crisis_message=CRISIS_TEXT if is_crisis else "")

    return respond, calls


def click(at, key):
    at.sidebar.button(key=key).click().run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def test_demo_buttons_live_in_the_sidebar(chat):
    at = chat([])
    keys = {b.key for b in at.sidebar.button}
    assert {"demo_rising", "demo_falling", "demo_crisis", "demo_reset"} <= keys


def test_sad_sequence_sends_every_message_and_the_badge_climbs(chat):
    respond, calls = demo_backend([("low", "steady", 0.15), ("moderate", "rising", 0.5),
                                   ("moderate", "rising", 0.6), ("high", "rising", 0.85)])
    at = chat(respond)
    click(at, "demo_rising")
    assert calls == list(DEMO_SEQUENCES["rising"].messages)
    shown = [re.search(r"Risk level: (\w+)", b).group(1) for b in badge_blocks(at)]
    assert shown == ["Low", "Moderate", "Moderate", "High"]
    assert find_banner(at)[0] is None  # heavy wording is not a crisis phrase


def test_recovery_sequence_shows_the_badge_falling(chat):
    respond, calls = demo_backend([("moderate", "steady", 0.5), ("low", "falling", 0.2),
                                   ("low", "falling", 0.12), ("low", "falling", 0.08)])
    at = chat(respond)
    click(at, "demo_falling")
    assert calls == list(DEMO_SEQUENCES["falling"].messages)
    trends = [re.search(r"Trend: \S+ (\w+)", b).group(1) for b in badge_blocks(at)]
    assert trends[-1] == "falling"


def test_crisis_demo_shows_the_banner(chat):
    respond, calls = demo_backend([("high", "rising", 0.9)])
    at = chat(respond)
    click(at, "demo_crisis")
    assert find_banner(at)[0] is not None
    assert len(calls) == 1


def test_start_over_clears_chat_banner_and_session_id(chat):
    respond, _ = demo_backend([("high", "rising", 0.9)])
    at = chat(respond)
    click(at, "demo_crisis")
    old_id = at.session_state["user_id"]
    assert find_banner(at)[0] is not None
    click(at, "demo_reset")
    assert find_banner(at)[0] is None
    assert badge_blocks(at) == []
    assert any("Say hello to get started" in i.value for i in at.info)
    send(at, "hello again")
    assert at.session_state["user_id"] != old_id


def test_demo_stops_at_the_first_error_and_shows_it(chat):
    from src.schemas import ServiceError

    calls = []

    def flaky(text):
        calls.append(text)
        if len(calls) == 2:
            raise ServiceError("The service is not ready yet. Please try again later.")
        return make_turn("low", "steady", 0.1)

    at = chat(flaky)
    click(at, "demo_rising")
    assert len(calls) == 2, "the sequence must stop after the failing message"
    assert any("not ready yet" in e.value for e in at.error)
    assert len(badge_blocks(at)) == 1


def test_typed_message_still_works_with_demo_mode_present(chat):
    respond, calls = demo_backend([("low", "steady", 0.1)])
    at = chat(respond)
    send(at, "hello there")
    assert calls == ["hello there"]
    assert len(badge_blocks(at)) == 1
