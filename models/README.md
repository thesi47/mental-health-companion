# Models

Trained models are too big for GitHub and are **not committed** (see `.gitignore`).
The backend developer uploads each model and records the download link here.

| Model | Sprint | Path after download | Download link | Metrics (accuracy / F1) |
|-------|--------|---------------------|---------------|-------------------------|
| Text baseline (TF-IDF + Logistic Regression) | 1 | `models/text_emotion/baseline/model.joblib` (download the Drive file `tfidf_logreg_model.joblib` and save it under this name) | https://drive.google.com/file/d/11MvDqBCjYIJY7t2ak0vTSUZZOLAcQ8V_/view?usp=sharing | accuracy 0.748 / macro-F1 0.671 (GoEmotions test split) |
| Text DistilBERT | 1 | `models/text_emotion/distilbert/` | https://drive.google.com/file/d/1b2vRrqfMMU89TsnqhJJXaklMHzhxmg7M/view?usp=sharing (`distilbert.zip`, about 240 MB: unzip it in the project root so the files land in `models/text_emotion/distilbert/`) | accuracy 0.783 / macro-F1 0.731 (GoEmotions test split) |
| Speech emotion (1D CNN) | 2 | `models/speech_emotion/` (two files: `model.keras` and `meta.json`; keep both in this folder) | _TBD: add the Drive link after the Colab run_ | _TBD: see `docs/results/speech_models.csv` after BE-014_ |

Frontend developer: download the files into the paths above on integration day, then set the matching `MOCK_*` switch to `false` in your local `.env`.
