r"""Take the final report screenshots (FE-026) with dummy data only.

Run from the repo root with your project Python:

    .\.venv312\Scripts\python.exe make_screenshots.py            # everything, about 4 minutes
    .\.venv312\Scripts\python.exe make_screenshots.py --set narrow
    .\.venv312\Scripts\python.exe make_screenshots.py --set wide

One-time setup (in the same venv):
    .\.venv312\Scripts\python.exe -m pip install playwright
    .\.venv312\Scripts\python.exe -m playwright install chromium

What it does: starts the app on a spare port, opens it in a hidden browser, uses the dummy nickname
"DemoFox" and the dummy demo messages from Sprint 3, and saves PNG files to docs/screenshots/.
It uses your own .env, so with the real database on (MOCK_DB=false) it writes a few dummy rows
under "DemoFox" and the last step ("wide" set) deletes them again through the app's own
"Delete my data" button. It never types real data. The Resources and Model Results pictures
come from your real helplines.json and docs/results files, which are project data, not user data.

Look at every picture before you commit it: no real names, no real numbers of people.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

NICKNAME = "DemoFox"  # dummy
MESSAGE = "I'm so stressed about my exam deadline."  # dummy (Sprint 3 demo message)
CRISIS = "I feel hopeless and I want to end it all."  # dummy crisis phrase from demo mode

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sys.exit(
        "Playwright is not installed. Run these two lines, then try again:\n"
        f"  {sys.executable} -m pip install playwright\n"
        f"  {sys.executable} -m playwright install chromium"
    )


def wait_for_server(port: int, seconds: int = 90) -> None:
    url = f"http://localhost:{port}/_stcore/health"
    end = time.time() + seconds
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=2) as reply:
                if reply.status == 200:
                    return
        except OSError:
            time.sleep(1)
    sys.exit("The app did not start in time. Run `streamlit run app.py` by hand and check for errors.")


def open_page(browser, port, path, scheme, width, height=1800):
    context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme)
    page = context.new_page()
    page.goto(f"http://localhost:{port}/{path}")
    page.wait_for_timeout(4000)
    return context, page


def choose_nickname(page) -> None:
    box = page.get_by_placeholder("For example: BlueFox")
    if box.count():
        box.first.fill(NICKNAME)
        page.keyboard.press("Enter")
        page.wait_for_timeout(2500)


def send(page, text: str) -> None:
    box = page.get_by_test_id("stChatInputTextArea")
    box.fill(text)
    box.press("Enter")
    page.wait_for_timeout(3500)


SCROLL_TOP = """() => {
  for (const sel of ['[data-testid="stMain"]', 'section.main', '[data-testid="stAppViewContainer"]']) {
    const el = document.querySelector(sel);
    if (el) el.scrollTo(0, 0);
  }
  window.scrollTo(0, 0);
}"""


def save(page, out: Path, name: str, saved: list) -> None:
    page.evaluate(SCROLL_TOP)  # after a chat message the page sits at the bottom; show it from the top
    page.wait_for_timeout(400)
    path = out / name
    page.screenshot(path=str(path))
    saved.append(path.name)
    print("  saved", path.name)


def narrow_set(browser, port, out, saved) -> None:
    # Dark theme, 400 px wide: the hard case for contrast and layout.
    context, page = open_page(browser, port, "Chat", "dark", 400, height=2600)
    choose_nickname(page)
    send(page, MESSAGE)
    save(page, out, "09-chat-reply-dark-400.png", saved)
    context.close()
    context, page = open_page(browser, port, "Mood_Dashboard", "dark", 400)
    choose_nickname(page)
    save(page, out, "10-dashboard-dark-400.png", saved)
    context.close()
    context, page = open_page(browser, port, "Chat", "light", 400, height=2600)
    choose_nickname(page)
    send(page, CRISIS)
    save(page, out, "11-crisis-banner-light-400.png", saved)
    context.close()
    context, page = open_page(browser, port, "Resources", "dark", 400)
    save(page, out, "12-resources-dark-400.png", saved)
    context.close()


def wide_set(browser, port, out, saved) -> None:
    context, page = open_page(browser, port, "", "light", 1100)
    save(page, out, "01-home.png", saved)
    context.close()

    context, page = open_page(browser, port, "Chat", "light", 1100, height=2600)
    choose_nickname(page)
    send(page, MESSAGE)
    save(page, out, "02-chat-reply.png", saved)
    send(page, CRISIS)
    save(page, out, "03-chat-crisis-banner.png", saved)
    context.close()

    context, page = open_page(browser, port, "Mood_Dashboard", "light", 1100, height=2400)
    choose_nickname(page)
    save(page, out, "04-dashboard.png", saved)
    page.get_by_role("button", name="Delete my data").first.click()
    page.wait_for_timeout(1500)
    save(page, out, "05-delete-confirmation.png", saved)
    page.get_by_text("Yes, I want to delete all my saved data.").first.click()
    page.wait_for_timeout(1000)
    page.get_by_role("button", name="Delete everything").first.click()
    page.wait_for_timeout(3000)
    save(page, out, "06-delete-done.png", saved)
    context.close()

    context, page = open_page(browser, port, "Resources", "light", 1100)
    save(page, out, "07-resources.png", saved)
    context.close()
    context, page = open_page(browser, port, "Model_Results", "light", 1100, height=2400)
    save(page, out, "08-model-results.png", saved)
    context.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", choices=["all", "narrow", "wide"], default="all")
    parser.add_argument("--root", default=".", help="repo root (default: the current folder)")
    parser.add_argument("--port", type=int, default=8599)
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not (root / "app.py").exists():
        sys.exit("Run this from the repo root (the folder that contains app.py).")
    out = root / "docs" / "screenshots"
    out.mkdir(parents=True, exist_ok=True)

    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless=true",
         f"--server.port={args.port}", "--browser.gatherUsageStats=false"],
        cwd=str(root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    saved: list = []
    try:
        wait_for_server(args.port)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            if args.set in ("all", "narrow"):
                narrow_set(browser, args.port, out, saved)
            if args.set in ("all", "wide"):
                wide_set(browser, args.port, out, saved)
            browser.close()
    finally:
        server.terminate()
    print(f"\n{len(saved)} pictures saved in {out}")
    print("Open each one and check it before committing: dummy data only.")


if __name__ == "__main__":
    main()
