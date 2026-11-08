# Models

Trained models are too big for GitHub and are **not committed** (see `.gitignore`).
The backend developer uploads each model and records the download link here.

| Model | Sprint | Path after download | Download link | Metrics (accuracy / F1) |
|-------|--------|---------------------|---------------|-------------------------|
| Text baseline (TF-IDF + Logistic Regression) | 1 | `models/text_emotion/baseline/` | _TBD (upload `model.joblib`, 2.2 MB, and add the link)_ | accuracy 0.748 / macro-F1 0.671 (GoEmotions test split) |
| Text DistilBERT | 1 | `models/text_emotion/distilbert/` | _TBD (upload `distilbert.zip`, about 250 MB, and add the link)_ | accuracy 0.783 / macro-F1 0.731 (GoEmotions test split) |
| Speech emotion (CNN or LSTM) | 2 | `models/speech_emotion/` | _TBD_ | _TBD_ |

Frontend developer: download the files into the paths above on integration day, then set the matching `MOCK_*` switch to `false` in your local `.env`.
