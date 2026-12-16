# %% [markdown]
# # Local language model · Speed check (backend)
#
# Measures how fast a small language model answers on THIS computer, through Ollama, so the
# team can choose the model for the chatbot. Nothing is sent over the internet: the script talks
# to Ollama on `localhost`. The prompts are made-up sentences.
#
# One-time setup (needs the internet only for the downloads):
#   1. Install Ollama (ollama.com) and start it.
#   2. Download the candidates:   ollama pull llama3.2:3b     and     ollama pull gemma3:1b
#
# Run it from the project root, with the computer plugged in and other programs closed:
#
#     python notebooks/11_llm_speed_check.py
#     python notebooks/11_llm_speed_check.py llama3.2:3b qwen3:4b      (your own list of models)
#
# It prints, for each model: the load time (first call only), the speed in tokens per second,
# the time a typical 80-token reply would take, and one sample reply to read. Goal: a speed of
# at least 8 tokens per second (about 10 seconds for a reply). Paste the output to the team.

# %%
from __future__ import annotations

import json
import statistics
import sys
import urllib.error
import urllib.request

HOST = "http://localhost:11434"
DEFAULT_MODELS = ("llama3.2:3b", "gemma3:1b")
GOAL_TOKENS_PER_SECOND = 8.0
TYPICAL_REPLY_TOKENS = 80
MAX_TOKENS = 100
TIMEOUT_SECONDS = 180  # the first call also loads the model

SYSTEM = (
    "You are a gentle, supportive companion in a student wellbeing app. Reply in 2 to 4 short "
    "sentences. Mention one specific thing the person said and ask one gentle question. "
    "Do not diagnose, do not give medical advice, do not include numbers or links."
)
PROMPTS = (
    "I'm so stressed about my exam deadline and I can't focus.",
    "I had a nice walk today but I still feel a bit lonely.",
    "My friend cancelled on me again and I'm tired of it.",
)


def _request(path: str, payload: dict | None = None, host: str = HOST) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        host + path, data=data, headers={"Content-Type": "application/json"}, method="POST" if data else "GET"
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return json.loads(response.read().decode("utf-8"))


def installed_models(host: str = HOST) -> list[str]:
    return [item["name"] for item in _request("/api/tags", host=host).get("models", [])]


def generate(model: str, prompt: str, host: str = HOST) -> dict:
    return _request(
        "/api/generate",
        {
            "model": model,
            "system": SYSTEM,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.6, "num_predict": MAX_TOKENS},
        },
        host=host,
    )


def tokens_per_second(result: dict) -> float:
    seconds = result.get("eval_duration", 0) / 1e9
    return result.get("eval_count", 0) / seconds if seconds > 0 else 0.0


def measure(model: str, host: str = HOST) -> dict:
    """Run the sample prompts on one model; the first call includes loading the model."""
    results = [generate(model, prompt, host) for prompt in PROMPTS]
    speeds = [tokens_per_second(r) for r in results]
    speed = statistics.median(speeds)
    return {
        "model": model,
        "load_seconds": results[0].get("load_duration", 0) / 1e9,
        "tokens_per_second": speed,
        "typical_reply_seconds": TYPICAL_REPLY_TOKENS / speed if speed > 0 else float("inf"),
        "sample": (results[0].get("response") or "").strip(),
    }


def main(argv: list[str], host: str = HOST) -> int:
    models = argv[1:] or list(DEFAULT_MODELS)
    try:
        available = installed_models(host)
    except (urllib.error.URLError, OSError, ValueError):
        print("Could not reach Ollama on localhost. Is it installed and running? (ollama.com)")
        return 1
    failed = False
    for model in models:
        if model not in available and not any(name.split(":")[0] == model for name in available if ":" not in model):
            print(f"{model}: not downloaded. Run:  ollama pull {model}")
            failed = True
            continue
        try:
            result = measure(model, host)
        except (urllib.error.URLError, OSError, ValueError) as error:
            print(f"{model}: failed ({type(error).__name__}: {error})")
            failed = True
            continue
        ok = result["tokens_per_second"] >= GOAL_TOKENS_PER_SECOND
        print(f"\n{model}")
        print(f"  load time (first call):  {result['load_seconds']:.1f} s")
        print(f"  speed:                   {result['tokens_per_second']:.1f} tokens/s  {'PASS' if ok else 'SLOW'} (goal {GOAL_TOKENS_PER_SECOND:.0f})")
        print(f"  typical {TYPICAL_REPLY_TOKENS}-token reply:  {result['typical_reply_seconds']:.1f} s")
        print(f"  sample reply:            {result['sample']}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
