"""One-click Sprint 1 frontend installer. Run from the repo root:  python apply_sprint1.py
Replaces the Sprint 0 placeholder pages, creates a branch and makes local commits (no push)."""
import subprocess, sys
from pathlib import Path

ROOT = Path.cwd()
if not (ROOT / "app.py").exists() or not (ROOT / "src").is_dir():
    sys.exit("Run this from the repo root (the folder that contains app.py and src/).")

BRANCH = "frontend/FE-005-008-sprint1-ui"
FILES = {
 "ui/session.py": "\"\"\"Session helpers: anonymous user id and chat history (frontend only).\"\"\"\nimport uuid\n\nimport streamlit as st\n\n\ndef get_user_id() -> str:\n    \"\"\"Anonymous random id, created once per browser session (nicknames come in Sprint 5).\"\"\"\n    if \"user_id\" not in st.session_state:\n        st.session_state[\"user_id\"] = \"anon-\" + uuid.uuid4().hex[:12]\n    return st.session_state[\"user_id\"]\n\n\ndef get_messages() -> list:\n    return st.session_state.setdefault(\"messages\", [])\n\n\ndef add_message(role: str, text: str, emotion=None) -> None:\n    \"\"\"role is 'user' or 'bot'. emotion is an EmotionResult (bot messages only).\"\"\"\n    get_messages().append({\"role\": role, \"text\": text, \"emotion\": emotion})\n",
 "ui/cards.py": "\"\"\"Sprint 1 UI pieces: emotion card (FE-006) and error box (FE-007).\"\"\"\nimport math\n\nimport streamlit as st\n\n# Covers every proposed label (decision 1) plus a fallback for unknown labels.\nEMOTION_VIEW = {\n    \"happy\": \"😊\",\n    \"sad\": \"😢\",\n    \"stressed\": \"😣\",\n    \"angry\": \"😠\",\n    \"neutral\": \"😐\",\n}\nDEFAULT_EMOJI = \"💬\"\n\n\ndef _clamp01(value) -> float:\n    try:\n        v = float(value)\n    except (TypeError, ValueError):\n        return 0.0\n    if math.isnan(v):\n        return 0.0\n    return max(0.0, min(1.0, v))\n\n\ndef emotion_card(result) -> None:\n    \"\"\"Show label, emoji, confidence bar and the top 3 scores of an EmotionResult.\"\"\"\n    label = str(getattr(result, \"emotion\", \"\") or \"unknown\")\n    emoji = EMOTION_VIEW.get(label.lower(), DEFAULT_EMOJI)\n    confidence = _clamp01(getattr(result, \"confidence\", 0))\n    scores = getattr(result, \"all_scores\", None) or {}\n\n    with st.container(border=True):\n        st.markdown(f\"#### {emoji} This looks like: **{label.capitalize()}**\")\n        st.progress(confidence, text=f\"Confidence: {confidence:.0%}\")\n        top = sorted(scores.items(), key=lambda kv: _clamp01(kv[1]), reverse=True)[:3]\n        if top:\n            st.caption(\"Other possibilities\")\n            for name, score in top:\n                s = _clamp01(score)\n                st.progress(s, text=f\"{str(name).capitalize()}: {s:.0%}\")\n        st.caption(\"This is an automatic estimate from your words, not a diagnosis.\")\n\n\ndef error_box(message: str) -> None:\n    \"\"\"Friendly error: say what went wrong and how to fix it, no blame.\"\"\"\n    st.error(str(message) or \"Something went wrong. Please try again.\", icon=\"⚠️\")\n",
 "pages/1_Chat.py": "\"\"\"Chat page (FE-005, FE-006, FE-007). Calls only src.services / src.schemas.\"\"\"\nimport logging\n\nimport streamlit as st\n\nfrom src.services import process_message\n\ntry:\n    from src.schemas import ServiceError  # decision 7\nexcept ImportError:  # pragma: no cover\n    from src.services import ServiceError\n\nfrom ui.cards import emotion_card, error_box\nfrom ui.components import disclaimer\nfrom ui.session import add_message, get_messages, get_user_id\n\nlog = logging.getLogger(__name__)\n\ndisclaimer()\nst.title(\"Chat\")\n\ntext = st.chat_input(\"How are you feeling today?\")\nerror = None\n\nif text is not None:\n    if not text.strip():\n        st.warning(\"Please type a message before sending.\")\n    else:\n        add_message(\"user\", text)\n        try:\n            with st.spinner(\"Reading your message…\"):\n                turn = process_message(get_user_id(), text=text)\n            # Risk, crisis and reply are placeholders until Sprints 3-4: not shown.\n            add_message(\"bot\", \"Here's what I picked up from your message.\", emotion=turn.emotion)\n        except ServiceError as e:\n            error = str(e)\n        except Exception:  # the app must never crash\n            log.exception(\"Unexpected error in chat page\")\n            error = \"Something unexpected went wrong. Please try again in a moment.\"\n\nmessages = get_messages()\nif not messages:\n    st.info(\"Say hello to get started. Tell me how you're feeling in a sentence or two.\")\n\nfor m in messages:\n    with st.chat_message(\"user\" if m[\"role\"] == \"user\" else \"assistant\"):\n        st.write(m[\"text\"])\n        if m.get(\"emotion\") is not None:\n            emotion_card(m[\"emotion\"])\n\nif error:\n    error_box(error)\n",
 "ui/results.py": "\"\"\"Loading helpers for the Model Results page (FE-008). Never raises on bad/missing files.\"\"\"\nfrom pathlib import Path\n\nimport pandas as pd\n\nDEFAULT_RESULTS_DIR = Path(__file__).resolve().parents[1] / \"docs\" / \"results\"\nTABLE_COLUMNS = [\"model\", \"accuracy\", \"macro_f1\", \"dataset\", \"date\"]  # decision 9\n\n\ndef load_model_table(filename: str, folder=None):\n    \"\"\"Return a DataFrame with the expected columns, or None if missing/malformed.\"\"\"\n    path = Path(folder or DEFAULT_RESULTS_DIR) / filename\n    try:\n        df = pd.read_csv(path)\n    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):\n        return None\n    if df.empty or not {\"model\", \"accuracy\", \"macro_f1\"}.issubset(df.columns):\n        return None\n    for col in (\"accuracy\", \"macro_f1\"):\n        df[col] = pd.to_numeric(df[col], errors=\"coerce\")\n    df = df.dropna(subset=[\"accuracy\", \"macro_f1\"])\n    return df if not df.empty else None\n\n\ndef load_confusions(folder=None) -> dict:\n    \"\"\"Return {model_name: DataFrame(rows=true, columns=predicted)} for <model>_confusion.csv.\"\"\"\n    out = {}\n    base = Path(folder or DEFAULT_RESULTS_DIR)\n    if not base.is_dir():\n        return out\n    for path in sorted(base.glob(\"*_confusion.csv\")):\n        try:\n            df = pd.read_csv(path, index_col=0)\n            df = df.apply(pd.to_numeric)\n        except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):\n            continue\n        if not df.empty:\n            out[path.name[: -len(\"_confusion.csv\")]] = df\n    return out\n",
 "pages/4_Model_Results.py": "\"\"\"Model Results page (FE-008): metrics tables, bar chart, confusion matrices.\"\"\"\nimport altair as alt\nimport streamlit as st\n\nfrom ui.components import disclaimer\nfrom ui.results import load_confusions, load_model_table\n\ndisclaimer()\nst.title(\"Model Results\")\nst.caption(\"How well the emotion models perform on held-out test data.\")\n\nshown_any = False\nfor title, filename in [(\"Text emotion models\", \"text_models.csv\"),\n                        (\"Speech emotion models\", \"speech_models.csv\")]:\n    df = load_model_table(filename)\n    if df is None:\n        continue\n    shown_any = True\n    st.subheader(title)\n    st.dataframe(df, use_container_width=True, hide_index=True)\n    long = df.melt(id_vars=\"model\", value_vars=[\"accuracy\", \"macro_f1\"],\n                   var_name=\"metric\", value_name=\"score\")\n    chart = (alt.Chart(long).mark_bar().encode(\n        x=alt.X(\"model:N\", title=\"Model\"),\n        xOffset=\"metric:N\",\n        y=alt.Y(\"score:Q\", title=\"Score\", scale=alt.Scale(domain=[0, 1])),\n        color=alt.Color(\"metric:N\", title=\"Metric\"),\n        tooltip=[\"model\", \"metric\", alt.Tooltip(\"score:Q\", format=\".3f\")],\n    ))\n    st.altair_chart(chart, use_container_width=True)\n\nconfusions = load_confusions()\nif confusions:\n    shown_any = True\n    st.subheader(\"Confusion matrices\")\n    st.caption(\"Rows = true emotion, columns = predicted emotion.\")\n    for model, cm in confusions.items():\n        st.markdown(f\"**{model}**\")\n        long = (cm.reset_index().rename(columns={cm.index.name or \"index\": \"true\"})\n                .melt(id_vars=\"true\", var_name=\"predicted\", value_name=\"count\"))\n        base = alt.Chart(long).encode(\n            x=alt.X(\"predicted:N\", title=\"Predicted\"),\n            y=alt.Y(\"true:N\", title=\"True\"))\n        heat = base.mark_rect().encode(\n            color=alt.Color(\"count:Q\", scale=alt.Scale(scheme=\"blues\"), legend=None))\n        text = base.mark_text().encode(text=\"count:Q\")\n        st.altair_chart(heat + text, use_container_width=True)\n\nif not shown_any:\n    st.info(\"Results are not available yet. They will appear here once the backend \"\n            \"exports them to the results folder.\")\n",
 "tests/frontend/test_chat_page.py": "import src.services\nfrom src.schemas import ServiceError\nfrom streamlit.testing.v1 import AppTest\n\nPAGE = \"pages/1_Chat.py\"\n\n\ndef _run():\n    return AppTest.from_file(PAGE, default_timeout=30).run()\n\n\ndef test_page_loads_with_empty_state():\n    at = _run()\n    assert not at.exception\n    assert any(\"get started\" in i.value for i in at.info)\n\n\ndef test_whitespace_only_warns():\n    at = _run()\n    at.chat_input[0].set_value(\"   \").run()\n    assert not at.exception\n    assert len(at.warning) == 1\n\n\ndef test_valid_message_shows_emotion_card():\n    at = _run()\n    at.chat_input[0].set_value(\"I feel down today\").run()\n    assert not at.exception\n    assert any(\"This looks like\" in m.value for m in at.markdown)\n\n\ndef test_service_error_shows_friendly_box(monkeypatch):\n    def boom(*a, **k):\n        raise ServiceError(\"Please type a longer message and try again.\")\n    monkeypatch.setattr(src.services, \"process_message\", boom)\n    at = _run()\n    at.chat_input[0].set_value(\"hello there\").run()\n    assert not at.exception\n    assert any(\"longer message\" in e.value for e in at.error)\n",
 "tests/frontend/test_results.py": "from pathlib import Path\n\nfrom ui.results import load_confusions, load_model_table\n\nFIX = Path(__file__).parent / \"fixtures\"\n\n\ndef test_table_loads():\n    df = load_model_table(\"text_models.csv\", FIX)\n    assert df is not None and len(df) == 2\n\n\ndef test_missing_table_is_none(tmp_path):\n    assert load_model_table(\"text_models.csv\", tmp_path) is None\n\n\ndef test_malformed_table_is_none(tmp_path):\n    (tmp_path / \"text_models.csv\").write_text(\"foo,bar\\n1,2\\n\")\n    assert load_model_table(\"text_models.csv\", tmp_path) is None\n\n\ndef test_confusions_load_and_missing_folder():\n    cms = load_confusions(FIX)\n    assert \"distilbert\" in cms and cms[\"distilbert\"].shape == (3, 3)\n    assert load_confusions(FIX / \"nope\") == {}\n",
 "tests/frontend/fixtures/text_models.csv": "model,accuracy,macro_f1,dataset,date\ntfidf_lr,0.71,0.68,demo-dummy,2026-11-01\ndistilbert,0.84,0.82,demo-dummy,2026-11-02\n",
 "tests/frontend/fixtures/distilbert_confusion.csv": "true,happy,sad,neutral\nhappy,40,3,7\nsad,4,38,8\nneutral,6,5,39\n"
}
CONFTEST = "import sys\nfrom pathlib import Path\n\nsys.path.insert(0, str(Path(__file__).resolve().parents[2]))\n"
GROUPS = [
 [
  "feat(frontend): add session helpers, emotion card and error box",
  [
   "ui/session.py",
   "ui/cards.py"
  ]
 ],
 [
  "feat(frontend): replace chat placeholder with working chat page",
  [
   "pages/1_Chat.py"
  ]
 ],
 [
  "feat(frontend): replace results placeholder with model results page",
  [
   "ui/results.py",
   "pages/4_Model_Results.py"
  ]
 ],
 [
  "test(frontend): add chat page and results tests",
  [
   "tests/frontend/test_chat_page.py",
   "tests/frontend/test_results.py",
   "tests/frontend/fixtures/text_models.csv",
   "tests/frontend/fixtures/distilbert_confusion.csv"
  ]
 ]
]

def git(*a, check=True):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    if check and r.returncode:
        sys.exit("git " + " ".join(a) + " failed:\n" + r.stderr)
    return r.stdout.strip()

if git("status", "--porcelain", "--", "pages", "ui", "tests/frontend"):
    sys.exit("You have uncommitted changes in pages/, ui/ or tests/frontend/. Commit or stash them first.")
cur = git("branch", "--show-current")
if cur != BRANCH:
    if git("branch", "--list", BRANCH):
        sys.exit("Branch %s already exists. Delete it or switch: git checkout %s" % (BRANCH, BRANCH))
    git("checkout", "-b", BRANCH)
    print("Created branch", BRANCH)

(ROOT / "ui").mkdir(exist_ok=True)
for rel, text in FILES.items():
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
conf = ROOT / "tests/frontend/conftest.py"
if not conf.exists():
    conf.write_text(CONFTEST, encoding="utf-8", newline="\n")
    GROUPS[-1][1].append("tests/frontend/conftest.py")
for rel in ("ui/__init__.py",):
    pass

for msg, fs in GROUPS:
    git("add", "--", *fs)
    if git("diff", "--cached", "--name-only"):
        git("commit", "-m", msg)
        print("Committed:", msg)
print("\nDone. Now run:  streamlit run app.py   (then  git push -u origin %s )" % BRANCH)
