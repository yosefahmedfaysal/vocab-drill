# Vocab Drill

Vocab Drill is a responsive vocabulary practice web app for language learners. It combines a Flask and SQLite backend with a browser interface and optional Progressive Web App support.

## Features

- Add, search, practise, and delete vocabulary words.
- Review words with a spaced-repetition schedule based on a 0–5 recall rating.
- Hear a browser text-to-speech pronunciation model and, where supported, check pronunciation with speech recognition.
- Track the number of words in the library, due reviews, and mastered words.
- Optionally generate an eight-word vocabulary set with the OpenAI API.
- Save vocabulary and review schedules in a local SQLite database.
- Keep a browser-local copy for use when the Flask API is temporarily unavailable; offline changes sync when the API is available again.
- Cache the app shell with a service worker for basic offline loading.

## Requirements

- Python 3.10 or newer.
- A current browser. Chrome or Edge provide the broadest support for speech recognition.
- An OpenAI API key only if you want to use AI vocabulary generation.

## Install and run on Windows

Open PowerShell in this folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Then open [http://127.0.0.1:5000](http://127.0.0.1:5000). The app listens on the local computer only. Stop it with `Ctrl+C` in the PowerShell window.

On macOS or Linux, activate the environment with `source .venv/bin/activate`, install with `pip install -r requirements.txt`, and run `python app.py`.

## Optional AI setup

Copy `.env.example` to `.env` and set `OPENAI_API_KEY` to your own key. The key is read by Flask and is never sent to the browser. Keep `.env` private and do not include it in a submission or public repository. Without a key, the rest of the app works and the AI panel reports that setup is needed.

## Share online

The local address `http://127.0.0.1:5000` works only on the computer running the app. To give a friend a working link, deploy this project to a web host. `render.yaml` is included for Render: push the project to a GitHub repository, then create a Blueprint from that repository in Render. Render builds with `requirements-render.txt` and publishes a public `onrender.com` address.

This demo has no accounts, so anyone with the public address can see and change the same vocabulary list. The included free Render setup stores SQLite in temporary storage; entries can be lost when the service restarts or redeploys, and the service can take time to wake after being idle. Use a persistent database and add authentication before keeping class or personal data online.

## Data and implementation notes

- The SQLite database is created as `vocab_drill.db` in the folder where the app is run. Each installation stores its own local practice data.
- Five starter words are added once to a new empty database. Deleting them does not add them again.
- The service worker caches the app shell; browser speech recognition still depends on browser support and microphone permission.
- SQLite is used so the project runs without cloud accounts. This version has no user accounts or multi-device sync and is intended for local demonstration, not collecting personal data.

## Submission checklist

- Demonstrate adding a word, searching the library, completing a review, and checking the dashboard counts.
- Test text-to-speech and speech recognition on the browser and device used for the demonstration; support and recognition accuracy vary.
- If AI generation is enabled, review generated vocabulary for accuracy, level, translation, and example quality.
- Include any user research findings required by the course. The starter project does not contain real student feedback.
- Describe the local-only data model and the lack of authentication when presenting the project’s scope.
