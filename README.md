# Alex AI — Moonlight Edition

A lightweight local-first AI companion website for Windows 10. It uses a small Python/FastAPI backend, plain HTML/CSS/JavaScript, and SQLite. No Node.js or database server is needed.

## What works in this version

- Real chat API connections for OpenAI, Google Gemini, and Anthropic Claude.
- Choose the provider and model in the chat screen.
- Conversation history stored locally in `alex.db`.
- Male/female companion artwork and simple theme switching.
- Responsive interface with a moonlit anime-inspired look.
- API keys stay on the Python backend and are never sent to browser JavaScript.

## Setup (Windows 10)

1. Install Python 3.10+ from https://www.python.org/downloads/ . During setup, tick **Add Python to PATH**.
2. Extract the ZIP into a folder you can find, for example `Documents\Alex-AI`.
3. Double-click `install-windows.bat` and wait for installation to finish.
4. Open the `.env` file in Notepad. Paste at least one API key:
   - `OPENAI_API_KEY=...`
   - `GEMINI_API_KEY=...`
   - `ANTHROPIC_API_KEY=...`
5. Save `.env`, then double-click `start-windows.bat`.
6. Your browser opens `http://127.0.0.1:8000`.

You can configure only one provider to start. The other provider choices will show as unavailable until you add their key.

## API keys and costs

Alex AI does not include paid API access. You create API keys with the providers and their own usage charges/limits apply. Never share your `.env` file or API keys. The app binds to `127.0.0.1` so it is only available on your own computer by default.

## Model names

Defaults are in `.env`. Change `OPENAI_MODEL`, `GEMINI_MODEL`, or `ANTHROPIC_MODEL` to a model ID currently enabled for your provider account. Provider model availability can change.

## Troubleshooting

- If Windows says Python is not recognized, reinstall Python and enable **Add Python to PATH**.
- If the browser says it cannot connect, keep the black server window open and check that it says the server is running on port 8000.
- If chat reports a missing API key, check the matching key in `.env`, save it, and restart Alex AI.
- If a model ID is unavailable, replace it with one shown in your provider's API dashboard.
- The local chat database is `alex.db`. Keep it private; it contains your chat history.

## Project structure

- `server.py` — API backend and local SQLite history
- `static/index.html` — website interface
- `static/styles.css` — design
- `static/app.js` — chat and interface logic
- `static/assets/` — companion artwork
- `.env` — your private API keys (created from `.env.example`)
