"""
Nakshatra — Vedic Astrology backend.

Responsibilities:
- Serve the static frontend (the React app your teammate built).
- Expose POST /api/reading, which takes the already-computed birth chart
  placements from the browser and asks an LLM for a Jyotish-style reading.
- Keep the OpenAI API key on the server only — it is never sent to the
  browser and never appears in frontend code or version control.
- Stream the model's reply back to the browser token-by-token so the UI can
  render it progressively instead of waiting for the whole thing.
"""

import json
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-5-mini")
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Nakshatra Vedic Astrology API")

# CORS is only needed if you ever host the frontend on a different origin
# than the backend (e.g. during local development with a separate dev
# server). When the backend serves the frontend itself (as it does here),
# this is not strictly required, but it's harmless to leave on.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------------

class ReadingRequest(BaseModel):
    name: str
    dob: str
    tob: str
    tz: str
    place: str
    placementsText: str
    nakshatraName: str
    nakshatraPada: int
    nakshatraLord: str


def build_prompt(req: ReadingRequest) -> str:
    return f"""You are a knowledgeable, warm Vedic (Jyotish) astrologer. A birth chart has already been precisely calculated below using sidereal (Lahiri ayanamsa) positions and whole-sign houses. Use ONLY these exact placements as ground truth — do not invent or alter any placement.

Person: {req.name}
Born: {req.dob} at {req.tob} (UTC offset {req.tz}), in {req.place}

Moon Nakshatra: {req.nakshatraName} (Pada {req.nakshatraPada}), ruled by {req.nakshatraLord}

Chart placements (sign and house for each, whole-sign house system):
{req.placementsText}

Write a reading in Markdown using "## " headings exactly in this order:
## Your Nakshatra
## Planets & Houses
## Love Life
## Career
## Success & Path Ahead

In "Your Nakshatra", explain the personality and life themes of their Moon nakshatra and pada specifically (not generic moon-sign content).
In "Planets & Houses", reference the actual signs/houses given above for Lagna, Sun, Moon and at least three other planets, explaining what each placement means.
Ground "Love Life" and "Career" in the relevant houses/planets from the chart above (e.g. 7th house and its occupant/lord for love, 10th house and its occupant/lord for career) rather than generic statements.
Tone: personal, warm, grounded, specific to this exact chart — avoid fortune-cookie phrasing. Use **bold** sparingly for key terms. About 380-450 words total. No preamble, no closing signature, no headings besides the five listed."""


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health():
    """Simple endpoint to confirm the server (and API key) are configured."""
    return {"status": "ok", "api_key_configured": bool(OPENAI_API_KEY)}


@app.post("/api/reading")
async def get_reading(req: ReadingRequest):
    if not OPENAI_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Server misconfigured: OPENAI_API_KEY environment variable is not set.",
        )

    prompt = build_prompt(req)

    async def token_stream():
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": OPENAI_MODEL,
            "stream": True,
            "messages": [
                {"role": "system", "content": "You are a knowledgeable, warm Vedic (Jyotish) astrologer."},
                {"role": "user", "content": prompt},
            ],
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream(
                "POST", OPENAI_API_URL, headers=headers, json=payload
            ) as resp:
                if resp.status_code != 200:
                    error_body = await resp.aread()
                    yield f"\n\n[Error contacting the model: {resp.status_code} {error_body.decode(errors='ignore')}]"
                    return

                async for line in resp.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data_str = line[len("data:"):].strip()
                    if data_str == "[DONE]" or not data_str:
                        continue
                    try:
                        event = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue

                    choices = event.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta", {})
                    text = delta.get("content")
                    if text:
                        yield text

    return StreamingResponse(token_stream(), media_type="text/plain; charset=utf-8")


# ---------------------------------------------------------------------------
# Static frontend (must be mounted last so /api/* routes above take priority)
# ---------------------------------------------------------------------------

if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
