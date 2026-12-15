"""ElevenLabs: voiceover with word timings, and music."""
import base64
import os

from ..core import RULES
from .http import call, call_json

API = "https://api.elevenlabs.io/v1"


def ready():
    return bool(os.environ.get("ELEVENLABS_API_KEY"))


def _headers():
    return {"xi-api-key": os.environ["ELEVENLABS_API_KEY"]}


def voice(text, voice_id, model, out):
    """Saves an mp3 in the client's language. Returns [[word, start, end], ...] in seconds."""
    body = {"text": text, "model_id": model}
    if "multilingual_v2" not in model:  # that one refuses a language code
        body["language_code"] = RULES["language_code"]
    r = call_json("ElevenLabs", f"{API}/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128", _headers(), body)
    out.write_bytes(base64.b64decode(r["audio_base64"]))
    a = r.get("alignment") or {}
    words, cur = [], None
    for ch, s, e in zip(a.get("characters", []), a.get("character_start_times_seconds", []), a.get("character_end_times_seconds", [])):
        if ch.isspace():
            cur = None
        elif cur is None:
            cur = [ch, s, e]
            words.append(cur)
        else:
            cur[0] += ch
            cur[2] = e
    return words


def music(prompt, seconds, model, out):
    body = {"prompt": prompt, "music_length_ms": int(max(3, min(600, seconds)) * 1000), "model_id": model, "force_instrumental": True}
    out.write_bytes(call("ElevenLabs", f"{API}/music", _headers(), body, timeout=400)[0])

