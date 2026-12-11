"""Speech-to-text for voice messages (Sprint 7): the transcript feeds the crisis check and the text
model, is combined with the speech model, and is never stored or returned.

The real library is replaced by a small stand-in module, so no model is needed. Dummy sentences only."""

import subprocess
import sys
import types
import wave
from pathlib import Path

import pytest

from config import settings
from src import mock_data, services
from src.database import connection, interim_history
from src.schemas import EMOTION_LABELS, ERR_AUDIO_UNREADABLE, ERR_FEATURE_UNAVAILABLE, EmotionResult, ServiceError
from src.speech_emotion import fusion, transcribe
from src.utils import privacy

REPO_ROOT = Path(__file__).resolve().parents[2]


def emotion(label, confidence=0.8, source="text", spread=None):
    scores = dict.fromkeys(EMOTION_LABELS, (1 - confidence) / (len(EMOTION_LABELS) - 1))
    scores[label] = confidence
    return EmotionResult(label, confidence, spread or scores, source)


# --- fusion ---------------------------------------------------------------------------------
def test_fusion_scores_sum_to_one_and_keep_the_speech_source():
    fused = fusion.fuse(emotion("sad", source="speech"), emotion("happy"))
    assert abs(sum(fused.all_scores.values()) - 1.0) < 0.01
    assert set(fused.all_scores) == set(EMOTION_LABELS)
    assert fused.source == "speech"
    assert fused.confidence == fused.all_scores[fused.emotion]


def test_the_stronger_text_model_wins_a_disagreement():
    fused = fusion.fuse(emotion("sad", 0.8, "speech"), emotion("happy", 0.8))
    assert fused.emotion == "happy"
    assert fusion.fuse(emotion("sad", 0.8, "speech"), emotion("happy", 0.8), text_weight=0.2).emotion == "sad"


def test_agreement_gets_stronger_not_weaker():
    fused = fusion.fuse(emotion("sad", 0.6, "speech"), emotion("sad", 0.7))
    assert fused.emotion == "sad" and fused.confidence > 0.6


def test_fusion_with_empty_score_tables_keeps_the_speech_result():
    empty = EmotionResult("neutral", 0.0, {}, "text")
    speech = EmotionResult("sad", 0.5, {}, "speech")
    assert fusion.fuse(speech, empty) is speech


@pytest.mark.parametrize("weight", [-1, 0, 1, 7])
def test_fusion_clamps_odd_weights(weight):
    fused = fusion.fuse(emotion("sad", 0.8, "speech"), emotion("happy", 0.8), text_weight=weight)
    assert fused.emotion in EMOTION_LABELS and abs(sum(fused.all_scores.values()) - 1.0) < 0.01


def test_short_transcripts_are_not_used_for_emotion():
    assert not fusion.usable_for_emotion("")
    assert not fusion.usable_for_emotion("hi there")
    assert fusion.usable_for_emotion("I feel sad today")


# --- the transcribe module (with a stand-in for faster-whisper) --------------------------------
class FakeWhisper(types.ModuleType):
    def __init__(self, text="I feel sad and lonely tonight", fail=None):
        super().__init__("faster_whisper")
        self.loaded, self.calls = [], []
        outer = self

        class WhisperModel:
            def __init__(self, source, **kwargs):
                outer.loaded.append((source, kwargs))

            def transcribe(self, path, **kwargs):
                outer.calls.append((path, kwargs))
                if fail:
                    raise fail
                parts = text.split("|") if text else []
                return iter([types.SimpleNamespace(text=f" {p} ") for p in parts]), None

        self.WhisperModel = WhisperModel


def make_wav(path, seconds=1.0):
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(8000)
        clip.writeframes(b"\x01\x00" * int(8000 * seconds))
    return path


@pytest.fixture
def audio_dir(tmp_path, monkeypatch):
    folder = tmp_path / "audio"
    folder.mkdir()
    monkeypatch.setattr(settings, "USER_AUDIO_DIR", folder)
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path / "models")
    transcribe.clear_cache()
    yield folder
    transcribe.clear_cache()


def install(monkeypatch, **kwargs):
    fake = FakeWhisper(**kwargs)
    monkeypatch.setitem(sys.modules, "faster_whisper", fake)
    return fake


def test_transcribe_returns_clean_one_line_text_and_uses_safe_options(audio_dir, monkeypatch):
    fake = install(monkeypatch, text="I feel  sad|and lonely\n tonight")
    text = transcribe.transcribe_audio(str(make_wav(audio_dir / "a.wav")))
    assert text == "I feel sad and lonely tonight"
    options = fake.calls[0][1]
    assert options["language"] == "en" and options["vad_filter"] is True
    assert fake.loaded[0][1] == {"device": "cpu", "compute_type": "int8"}


def test_no_speech_gives_an_empty_transcript(audio_dir, monkeypatch):
    install(monkeypatch, text="")
    assert transcribe.transcribe_audio(str(make_wav(audio_dir / "a.wav"))) == ""


def test_a_runaway_transcript_is_capped(audio_dir, monkeypatch):
    install(monkeypatch, text="word " * 5000)
    assert len(transcribe.transcribe_audio(str(make_wav(audio_dir / "a.wav")))) == transcribe.MAX_TRANSCRIPT_CHARS


def test_the_model_is_loaded_once(audio_dir, monkeypatch):
    fake = install(monkeypatch)
    clip = str(make_wav(audio_dir / "a.wav"))
    for _ in range(4):
        transcribe.transcribe_audio(clip)
    assert len(fake.loaded) == 1 and len(fake.calls) == 4


def test_a_local_model_folder_is_preferred_to_a_download(audio_dir, monkeypatch, tmp_path):
    fake = install(monkeypatch)
    monkeypatch.setattr(settings, "WHISPER_MODEL", "tiny")
    transcribe.transcribe_audio(str(make_wav(audio_dir / "a.wav")))
    assert fake.loaded[-1][0] == "tiny"
    (tmp_path / "models" / "whisper" / "tiny").mkdir(parents=True)
    transcribe.clear_cache()
    transcribe.transcribe_audio(str(make_wav(audio_dir / "b.wav")))
    assert fake.loaded[-1][0] == str(tmp_path / "models" / "whisper" / "tiny")


def test_a_missing_library_is_the_friendly_not_ready_error(audio_dir, monkeypatch):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)  # makes the import fail
    with pytest.raises(ServiceError, match=ERR_FEATURE_UNAVAILABLE):
        transcribe.transcribe_audio(str(make_wav(audio_dir / "a.wav")))


def test_a_failing_model_is_a_friendly_error_not_a_traceback(audio_dir, monkeypatch):
    install(monkeypatch, fail=RuntimeError("decoder crashed"))
    with pytest.raises(ServiceError, match=ERR_AUDIO_UNREADABLE) as caught:
        transcribe.transcribe_audio(str(make_wav(audio_dir / "a.wav")))
    assert "decoder" not in str(caught.value)


@pytest.mark.parametrize("bad", [None, "", "/nonexistent.wav", 5])
def test_bad_audio_paths_are_rejected_before_any_model_is_loaded(audio_dir, monkeypatch, bad):
    fake = install(monkeypatch)
    with pytest.raises(ServiceError):
        transcribe.transcribe_audio(bad)
    assert fake.loaded == []


# --- the pipeline ----------------------------------------------------------------------------
@pytest.fixture
def voice(audio_dir, tmp_path, monkeypatch):
    """Real text model absent: the mock text model reads keywords such as 'sad' and 'happy'."""
    monkeypatch.setattr(settings, "DB_BACKEND", "sqlite")
    monkeypatch.setattr(settings, "SQLITE_PATH", tmp_path / "v.sqlite")
    monkeypatch.setattr(settings, "USER_ID_SALT", "test-salt-not-a-secret")
    monkeypatch.setattr(settings, "USER_ID_SALT_FILE", tmp_path / "salt.txt")
    monkeypatch.setattr(privacy, "_cached_salt", None)
    connection.reset_ready_cache()
    interim_history.reset_all()
    yield audio_dir
    connection.reset_ready_cache()
    interim_history.reset_all()


def test_mock_mode_voice_is_unchanged_for_ordinary_files(voice):
    clip = make_wav(voice / "sad_clip.wav")
    turn = services.process_message("v-user", audio_path=str(clip))
    assert turn.crisis.is_crisis is False
    assert turn.emotion.emotion == mock_data.emotion_for_audio(str(clip)).emotion


def test_mock_mode_has_a_voice_crisis_demo(voice):
    turn = services.process_message("v-user", audio_path=str(make_wav(voice / "crisis_demo.wav")))
    assert turn.crisis.is_crisis is True and turn.risk.level == "high"


def test_a_spoken_crisis_is_caught_and_answered_calmly(voice, monkeypatch):
    install(monkeypatch, text="I want to die")
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    for name in ("MOCK_RISK", "MOCK_CHATBOT"):
        monkeypatch.setattr(settings, name, False)
    clip = make_wav(voice / "happy_voice.wav")  # the speech model alone would say "happy"
    turn = services.process_message("v-user", audio_path=str(clip))
    assert turn.crisis.is_crisis is True and turn.risk.level == "high"
    assert turn.reply.message == services._real("src.chatbot.response_generator", "CRISIS_MESSAGE")
    assert turn.emotion.source == "speech"
    assert not clip.exists()


def test_a_short_spoken_crisis_phrase_is_still_caught(voice, monkeypatch):
    install(monkeypatch, text="kill myself")  # two words: too short for emotion, enough for safety
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    turn = services.process_message("v-user", audio_path=str(make_wav(voice / "x.wav")))
    assert turn.crisis.is_crisis is True


def test_the_transcript_changes_the_emotion_for_a_longer_message(voice, monkeypatch):
    clip_name = "happy_voice.wav"  # the mock speech model reads "happy" from the file name
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    install(monkeypatch, text="")
    before = services.process_message("v-user", audio_path=str(make_wav(voice / clip_name))).emotion
    install(monkeypatch, text="I feel sad and lonely tonight")
    transcribe.clear_cache()
    after = services.process_message("v-user2", audio_path=str(make_wav(voice / clip_name))).emotion
    assert before.emotion == "happy"
    assert after.emotion == "sad" and after.source == "speech"


def test_when_transcription_fails_the_voice_message_still_works(voice, monkeypatch):
    install(monkeypatch, fail=RuntimeError("boom"))
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    clip = make_wav(voice / "sad_voice.wav")
    turn = services.process_message("v-user", audio_path=str(clip))
    assert turn.emotion.emotion == "sad" and turn.crisis.is_crisis is False
    assert not clip.exists()


def test_when_the_library_is_missing_the_voice_message_still_works(voice, monkeypatch):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    turn = services.process_message("v-user", audio_path=str(make_wav(voice / "sad_voice.wav")))
    assert turn.emotion.emotion == "sad"


def test_a_missing_text_model_falls_back_to_the_speech_result(voice, monkeypatch, tmp_path):
    install(monkeypatch, text="I feel sad and lonely tonight")
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    monkeypatch.setattr(settings, "MOCK_TEXT", False)
    monkeypatch.setattr(settings, "MODELS_DIR", tmp_path / "no_models")
    turn = services.process_message("v-user", audio_path=str(make_wav(voice / "happy_voice.wav")))
    assert turn.emotion.emotion == "happy"


def test_the_transcript_is_never_stored_or_returned(voice, monkeypatch, tmp_path):
    secret = "dummy secret words 424242 and I want to die"
    install(monkeypatch, text=secret)
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    monkeypatch.setattr(settings, "MOCK_DB", False)
    monkeypatch.setattr(settings, "MOCK_RISK", False)
    turn = services.process_message("v-private-name", audio_path=str(make_wav(voice / "x.wav")))
    assert "424242" not in repr(turn)
    with connection.connect() as db:
        stored = " ".join(str(v) for t in ("users", "sessions", "emotions", "risk_scores") for row in db.fetchall(f"SELECT * FROM {t}") for v in row)
    assert "424242" not in stored and "secret" not in stored and "want to die" not in stored.lower()
    assert "v-private-name" not in stored


def test_a_typed_message_never_triggers_transcription(voice, monkeypatch):
    fake = install(monkeypatch)
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    services.process_message("v-user", text="I feel sad", audio_path=str(make_wav(voice / "x.wav")))
    assert fake.loaded == [] and fake.calls == []


def test_a_bad_recording_still_gets_the_old_friendly_error_and_is_deleted(voice, monkeypatch):
    install(monkeypatch)
    monkeypatch.setattr(settings, "MOCK_TRANSCRIBE", False)
    broken = voice / "broken.wav"
    broken.write_bytes(b"this is not a wav file")
    with pytest.raises(ServiceError):
        services.process_message("v-user", audio_path=str(broken))
    assert not broken.exists()


# --- architecture ----------------------------------------------------------------------------
def test_importing_services_does_not_load_the_transcription_library():
    code = "import sys, src.services\nprint('faster_whisper' in sys.modules, 'ctranslate2' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False False"


def test_the_new_switch_defaults_to_mock_and_is_documented():
    assert (REPO_ROOT / ".env.example").read_text().count("MOCK_TRANSCRIBE=true") == 1


# --- the check script for the real laptop -------------------------------------------------------
def load_check_script():
    import importlib.util

    spec = importlib.util.spec_from_file_location("transcription_check", REPO_ROOT / "notebooks" / "10_transcription_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_check_script_reports_and_restores_the_switches(voice, monkeypatch, tmp_path, capsys):
    install(monkeypatch, text="I feel sad and lonely tonight")
    clip = make_wav(tmp_path / "outside.wav")  # outside the recordings folder: never deleted
    script = load_check_script()
    assert script.main(["x", str(clip)]) == 0
    out = capsys.readouterr().out
    assert "heard (6 words)" in out and "crisis phrase found: False" in out
    assert settings.MOCK_TRANSCRIBE is True and clip.exists()


def test_the_check_script_explains_failures(voice, monkeypatch, tmp_path, capsys):
    monkeypatch.setitem(sys.modules, "faster_whisper", None)
    script = load_check_script()
    assert script.main(["x", str(make_wav(tmp_path / "a.wav"))]) == 1
    assert "pip install faster-whisper" in capsys.readouterr().out
    assert script.main(["x"]) == 2
