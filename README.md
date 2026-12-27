# HK Vedic Astrology Engine V4

## Features
- Existing V3 calculations: D1, D9, D7, D10, D12, planetary positions and Vimshottari dasha tables.
- Offline Hindi Q&A helper based on transparent rules. It is **not** a generative AI model and needs no API key.
- Hindi report export as Markdown and PDF (PDF creation downloads a Devanagari font at runtime; Markdown remains available as fallback).
- Browser-native Hindi text-to-speech for reading the report or an answer aloud. Voice input/transcription is not included.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Upload/replace `app.py`, `requirements.txt`, `README.md`, `.gitignore`, and `LICENSE-NOTICE.txt` in your GitHub repository. Streamlit Community Cloud will rebuild after commit.

## Privacy
Avoid entering full names or other identifying details on a public app. The app does not intentionally save chart inputs to a database; Streamlit session state is temporary.

## Important
Astrology is a traditional belief system and is not scientifically validated as a way to predict events. Do not use it as the sole basis for important decisions. This project is educational software, not professional advice.
