import json
import os
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "alex.db"

def load_env():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

load_env()

app = FastAPI(title="Alex AI", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=20000)

class ChatRequest(BaseModel):
    provider: Literal["openai", "gemini", "anthropic"]
    model: str = Field(min_length=1, max_length=120)
    messages: list[Message] = Field(min_length=1, max_length=80)

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        provider TEXT NOT NULL,
        model TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    return con

def post_json(url, payload, headers=None):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json",
        **(headers or {})
    }, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(detail)
            detail = parsed.get("error", {}).get("message") or parsed.get("message") or detail
        except Exception:
            pass
        raise HTTPException(status_code=502, detail=f"Provider error ({exc.code}): {detail[:900]}")
    except urllib.error.URLError as exc:
        raise HTTPException(status_code=502, detail=f"Could not reach the AI provider: {exc.reason}")
    except TimeoutError:
        raise HTTPException(status_code=504, detail="The AI provider took too long to respond.")

def system_prompt():
    return os.getenv("ALEX_SYSTEM_PROMPT", "You are Alex, an intelligent, warm, helpful AI companion. Be natural, honest, and useful.")

def call_openai(model, messages):
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise HTTPException(status_code=400, detail="OpenAI API key is missing. Add OPENAI_API_KEY to your .env file and restart Alex AI.")
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system_prompt()}] +
                    [{"role": m.role, "content": m.content} for m in messages],
        "temperature": 0.7
    }
    result = post_json("https://api.openai.com/v1/chat/completions", payload,
                       {"Authorization": f"Bearer {key}"})
    return result["choices"][0]["message"]["content"]

def call_gemini(model, messages):
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise HTTPException(status_code=400, detail="Gemini API key is missing. Add GEMINI_API_KEY to your .env file and restart Alex AI.")
    contents = []
    for m in messages:
        contents.append({"role": "user" if m.role == "user" else "model",
                         "parts": [{"text": m.content}]})
    url = "https://generativelanguage.googleapis.com/v1beta/models/" + urllib.parse.quote(model, safe="") + ":generateContent?" + urllib.parse.urlencode({"key": key})
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt()}]},
        "contents": contents,
        "generationConfig": {"temperature": 0.7}
    }
    result = post_json(url, payload)
    try:
        return "".join(part.get("text", "") for part in result["candidates"][0]["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="Gemini returned an unexpected response.")

def call_anthropic(model, messages):
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        raise HTTPException(status_code=400, detail="Claude API key is missing. Add ANTHROPIC_API_KEY to your .env file and restart Alex AI.")
    payload = {
        "model": model,
        "max_tokens": 1800,
        "system": system_prompt(),
        "messages": [{"role": m.role, "content": m.content} for m in messages]
    }
    result = post_json("https://api.anthropic.com/v1/messages", payload, {
        "x-api-key": key,
        "anthropic-version": "2023-06-01"
    })
    return "".join(block.get("text", "") for block in result.get("content", []) if block.get("type") == "text")

@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")

@app.get("/api/config")
def config():
    return {
        "providers": {
            "openai": {"ready": bool(os.getenv("OPENAI_API_KEY", "").strip()), "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini")},
            "gemini": {"ready": bool(os.getenv("GEMINI_API_KEY", "").strip()), "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash")},
            "anthropic": {"ready": bool(os.getenv("ANTHROPIC_API_KEY", "").strip()), "model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")}
        }
    }

@app.post("/api/chat")
def chat(body: ChatRequest):
    if len(body.messages) == 0:
        raise HTTPException(status_code=400, detail="Write a message first.")
    if body.provider == "openai":
        answer = call_openai(body.model, body.messages)
    elif body.provider == "gemini":
        answer = call_gemini(body.model, body.messages)
    else:
        answer = call_anthropic(body.model, body.messages)

    with db() as con:
        latest_user = next((m for m in reversed(body.messages) if m.role == "user"), None)
        if latest_user:
            con.execute("INSERT INTO messages(role,content,provider,model) VALUES(?,?,?,?)",
                        ("user", latest_user.content, body.provider, body.model))
        con.execute("INSERT INTO messages(role,content,provider,model) VALUES(?,?,?,?)",
                    ("assistant", answer, body.provider, body.model))
    return {"reply": answer}

@app.get("/api/history")
def history():
    with db() as con:
        rows = con.execute("SELECT role,content,provider,model,created_at FROM messages ORDER BY id DESC LIMIT 100").fetchall()
    return {"messages": [
        {"role": r[0], "content": r[1], "provider": r[2], "model": r[3], "created_at": r[4]}
        for r in reversed(rows)
    ]}
