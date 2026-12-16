"""The Ollama speed-check script, tested against a tiny fake local server (no model needed)."""

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "notebooks" / "11_llm_speed_check.py"


def load():
    spec = importlib.util.spec_from_file_location("llm_speed_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def server():
    state = {"models": ["fast:3b"], "tokens": 100, "seconds": 10.0, "calls": []}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, body):
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send({"models": [{"name": name} for name in state["models"]]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["calls"].append(body)
            self._send({"response": " A gentle reply. ", "eval_count": state["tokens"],
                        "eval_duration": int(state["seconds"] * 1e9), "load_duration": int(2e9)})

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    state["host"] = f"http://127.0.0.1:{httpd.server_port}"
    yield state
    httpd.shutdown()


def test_a_fast_model_passes_and_is_reported(server, capsys):
    module = load()
    assert module.main(["x", "fast:3b"], host=server["host"]) == 0
    out = capsys.readouterr().out
    assert "10.0 tokens/s  PASS" in out and "load time" in out and "A gentle reply." in out
    assert len(server["calls"]) == len(module.PROMPTS)
    assert all(call["stream"] is False and call["options"]["num_predict"] == module.MAX_TOKENS for call in server["calls"])


def test_a_slow_model_is_flagged(server, capsys):
    server["tokens"], server["seconds"] = 40, 10.0  # 4 tokens/s
    assert load().main(["x", "fast:3b"], host=server["host"]) == 0
    assert "SLOW" in capsys.readouterr().out


def test_a_model_that_is_not_downloaded_says_how_to_get_it(server, capsys):
    assert load().main(["x", "missing:7b"], host=server["host"]) == 1
    assert "ollama pull missing:7b" in capsys.readouterr().out
    assert server["calls"] == []


def test_ollama_not_running_is_explained_not_a_traceback(capsys):
    assert load().main(["x"], host="http://127.0.0.1:9") == 1
    assert "Could not reach Ollama" in capsys.readouterr().out


def test_the_prompts_are_dummy_text_and_the_script_only_talks_to_localhost():
    module = load()
    assert module.HOST.startswith("http://localhost")
    assert all("@" not in p and "http" not in p for p in module.PROMPTS)
