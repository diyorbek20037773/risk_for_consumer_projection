"""Uzbek voice-over for the demo video via Gemini TTS (video narration only; the Risk product itself uses no LLM).

  from scripts.tts_gemini import synth
  wav_path = synth("Matn ...")          # cached by text hash; never re-requests unchanged text

Key: env GEMINI_API_KEY, else the file docs/gemini_api.md (content = key only, gitignored).
The key is sent only in the x-goog-api-key header and is never printed or written anywhere else.
Cache: docs/friend_app/final/tts_cache/<sha>.wav (gitignored folder).
"""
import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "docs" / "friend_app" / "final" / "tts_cache"
MODEL = "gemini-3.8-flash-tts"
VOICE = "Charon"
STYLE = "O'zbek tilida, xotirjam, ishonchli va aniq ohangda, o'rtacha tezlikda o'qing"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
CALLS = {"n": 0}


def _key() -> str:
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        f = ROOT / "docs" / "gemini_api.md"
        k = f.read_text(encoding="utf-8").strip() if f.exists() else ""
    if not k:
        raise SystemExit("Gemini key not found (set GEMINI_API_KEY or docs/gemini_api.md)")
    return k


def cache_path(text: str) -> Path:
    h = hashlib.sha256(f"{MODEL}|{VOICE}|{STYLE}|{text}".encode("utf-8")).hexdigest()[:20]
    return CACHE / f"{h}.wav"


def synth(text: str) -> Path:
    out = cache_path(text)
    if out.exists():
        return out
    CACHE.mkdir(parents=True, exist_ok=True)
    body = {"contents": [{"parts": [{"text": f"{STYLE}: {text}"}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
    req = urllib.request.Request(URL, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "x-goog-api-key": _key()})
    for attempt in range(3):
        try:
            CALLS["n"] += 1
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read())
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                wait = 30 * (attempt + 1)
                print(f"  TTS 429 -> waiting {wait}s")
                time.sleep(wait)
                continue
            raise SystemExit(f"TTS failed: HTTP {e.code}") from None
    part = next(p for p in data["candidates"][0]["content"]["parts"] if "inlineData" in p)
    raw = base64.b64decode(part["inlineData"]["data"])
    if raw[:4] != b"RIFF":       # API may also return raw 24 kHz 16-bit mono PCM: wrap it once
        import wave
        tmp = out.with_suffix(".tmp")
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(24000)
            w.writeframes(raw)
        tmp.replace(out)
    else:
        out.write_bytes(raw)
    return out


def duration(wav: Path) -> float:
    import wave
    with wave.open(str(wav), "rb") as w:
        return w.getnframes() / float(w.getframerate())
