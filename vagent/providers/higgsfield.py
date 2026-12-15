"""Higgsfield: animates an approved still with Kling 3.0. Its API has no Nano Banana Pro, so the stills are made in Higgsfield itself.

Every paid request is written to clips/pending.json before it is sent. If the run stops half way,
the next run picks the same request up again instead of paying for a second one.
"""
import os
import time
import uuid

from ..core import STOP, AgentError
from .http import call, call_json

API = "https://api.higgsfield.ai"
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".wav": "audio/wav", ".mp4": "video/mp4"}


def ready():
    return bool(os.environ.get("HF_API_KEY_ID") and os.environ.get("HF_API_KEY_SECRET"))


def _headers():
    return {"Authorization": f"Key {os.environ['HF_API_KEY_ID']}:{os.environ['HF_API_KEY_SECRET']}"}


def estimate(model, body):
    """Price in USD, or None when Higgsfield can't say."""
    try:
        return float(call_json("Higgsfield", f"{API}/estimate/{model}", _headers(), body, timeout=20)["usd"])
    except (AgentError, KeyError, TypeError, ValueError):
        return None


def upload(path):
    """Returns a public URL the models can read."""
    kind = TYPES[path.suffix.lower()]
    u = call_json("Higgsfield", f"{API}/files/generate-upload-url", _headers(), {"content_type": kind}, tries=3)
    call("Higgsfield storage", u["upload_url"], u.get("upload_headers") or {"Content-Type": kind}, data=path.read_bytes(), method="PUT", tries=3)
    return u["public_url"]


def generate(model, make_body, out, sig, pending):
    """Run one request and save the result to out. pending is a dict-like store with save()."""
    job = pending.get(out.name)
    if not job or job["sig"] != sig:
        job = {"sig": sig, "key": str(uuid.uuid4()), "model": model, "body": make_body()}
        pending.put(out.name, job)
    if not job.get("status_url"):
        # same key + same body: a repeat after a lost reply is never charged twice
        r = call_json("Higgsfield", f"{API}/{job['model']}", {**_headers(), "Idempotency-Key": job["key"]}, job["body"], tries=4)
        job["status_url"] = r["status_url"]
        pending.put(out.name, job)
    if not job["status_url"].startswith(API + "/"):
        raise AgentError("Higgsfield returned an unexpected status address, stopping")
    delay, stop = 3.0, time.time() + 1800
    while True:
        STOP.check()  # the request is saved, so continue picks it up without paying again
        r = call_json("Higgsfield", job["status_url"], _headers(), tries=6, timeout=30)
        if r["status"] in ("completed", "failed", "nsfw", "canceled"):
            break
        if time.time() > stop:
            raise AgentError(f"Higgsfield is still working on {out.stem} after 30 minutes. Run continue later, it won't be charged twice.")
        time.sleep(delay)
        delay = min(delay * 1.4, 10)
    if r["status"] != "completed":
        pending.drop(out.name)
        why = "was blocked by content moderation" if r["status"] == "nsfw" else f"{r['status']}: {r.get('error') or 'no reason given'}"
        raise AgentError(f"Higgsfield shot {out.stem} {why} (not charged). Edit its prompt in prompts.json, then run continue.")
    url = (r.get("video") or {}).get("url") or (r.get("images") or [{}])[0].get("url")
    if not url:
        raise AgentError(f"Higgsfield finished {out.stem} but sent no file")
    tmp = out.with_name(out.name + ".part")
    tmp.write_bytes(call("Higgsfield", url, tries=4, timeout=300)[0])
    tmp.replace(out)
    pending.drop(out.name)
