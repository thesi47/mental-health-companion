# Fresh-clone test on a second machine (Sprint 6)

Goal: someone who never saw the project can start it by following `docs/frontend/README.md` exactly.
Do it on a different laptop (or a new folder and a new virtual environment on yours). Fix anything that does not work.

## 1. Mock mode first (needs no models and no database)
```powershell
cd $HOME\Desktop
git clone https://github.com/thesi47/mental-health-companion fresh-test
cd fresh-test
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```
If PowerShell refuses to run `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process Bypass` first.

- [ ] The install finishes without errors (note the Python version: `python --version`).
- [ ] Home, Chat, Mood Dashboard, Resources and Model Results all open; each shows the disclaimer.
- [ ] A text message works; the dashboard shows data; Delete my data works.
- [ ] Browser window at 400 px wide and at 200% zoom: nothing is cut off, the crisis banner is still easy to see.

## 2. Write down the Streamlit version
```powershell
pip show streamlit
```
The code needs a recent Streamlit (it uses `width="stretch"`). `requirements.txt` has no version, so a laptop with an
older install breaks. Ask Shawon to agree, then in the frontend block write `streamlit>=<the version you just saw>` and
open a small PR. Do not pin the backend block.

## 3. Real mode (all MOCK_* = false) for the final demo
Follow the backend README: the model files from the link in `models/README.md`, the extra libraries Shawon lists,
MySQL running, and the DB values in the local `.env` only. Then repeat the demo script.

- [ ] Every sequence in `demo-script.md` runs on this machine.
- [ ] Anything that failed is written down as a GitHub Issue (label `integration`) or fixed in the README.

