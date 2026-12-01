# Sylheti-English NLP Analyzer

A Streamlit research prototype for Roman-script Sylheti-English text.

## Features
- Tokenization
- Dictionary-based word-level language identification
- Basic rule-based POS tagging
- Heuristic code-switch boundary detection
- CSV batch analysis
- Editable token-level annotations
- CSV exports and starter lexicon export

## Run locally (Windows PowerShell)

```powershell
& "C:\Users\Asus\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m pip install -r requirements.txt
& "C:\Users\Asus\AppData\Local\Python\pythoncore-3.14-64\python.exe" -m streamlit run app.py
```

If you use a different Python installation, replace the executable path.

## Deploy online
1. Create a GitHub repository.
2. Upload `app.py`, `requirements.txt`, and `README.md`.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Create an app, select the repository and branch, and set the main file path to `app.py`.
5. Deploy.

Do not upload private datasets, passwords, or API keys to a public repository.

## Research limitation
This is a dictionary/rule-based baseline, not a validated Sylheti NLP model. The lexicon is incomplete; `Unknown` means not found in the current lexicon, not necessarily not Sylheti. POS and language labels need human verification.
