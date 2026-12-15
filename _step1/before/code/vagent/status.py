"""Live status reporting. Every stage ("bot") writes here; the AI Office reads it."""
import json
import threading
import time
from pathlib import Path

from .core import ROOT, TITLES, team

# (step, agent, what happens) in order
STEPS = [
    ("plan", "manager", "Turns your brief into a plan"),
    ("strategy", "strategist", "Customer insight, TEEP stage and angle"),
    ("hooks", "hookwriter", "Dutch hooks, mistake first"),
    ("scripts", "scriptwriter", "Dutch scripts with English beside them"),
    ("shots", "visual", "Plans every shot, nail first"),
    ("audio", "audio", "Dutch voice, soft music, pen click"),
    ("clips", "visual", "Collects the clips"),
    ("edit", "editor", "Cuts, captions, exports and KapeCut"),
    ("review", "reviewer", "Runs the Supplend checklist"),
    ("report", "manager", "Tells you what is ready and what needs you"),
]


def stages():
    return [{"id": s, "agent": a, "bot": TITLES[a], "job": j, "state": "idle", "message": "", "progress": 0} for s, a, j in STEPS]


LIVE_FILE = ROOT / "office" / "live_status.json"
USAGE_FILE = ROOT / "usage.jsonl"
_lock = threading.RLock()


class Status:
    def __init__(self, project_dir: Path, prompt: str = ""):
        self.project_dir = Path(project_dir)
        self.file = self.project_dir / "status.json"
        self.data = {
            "project": self.project_dir.name,
            "prompt": prompt,
            "state": "running",  # running | waiting | done | error | stopped
            "started": time.time(),
            "updated": time.time(),
            "output": None,
            "stages": stages(),
            "decisions": [],  # what only the user can settle
            "ads": [],
            "log": [],
            "events": [],  # {t, stage, kind: bash|read|write|glob|api, detail}
        }
        self.active = None
        self.counters = {"commands": 0, "reads": 0, "writes": 0, "api_calls": 0, "tts_chars": 0, "claude_calls": 0, "higgsfield_clips": 0, "video_seconds": 0}
        self._write()

    def _stage(self, sid):
        for s in self.data["stages"]:
            if s["id"] == sid:
                return s
        raise KeyError(sid)

    def log(self, text, sid=None):
        line = f"[{time.strftime('%H:%M:%S')}] " + (f"{team()[self._stage(sid)['agent']]} ({self._stage(sid)['bot']}): " if sid else "") + text
        print(line, flush=True)
        self.data["log"] = (self.data["log"] + [line])[-200:]
        self._write()

    def event(self, kind, detail, sid=None):
        with _lock:
            self._event(kind, detail, sid or self.active)

    def _event(self, kind, detail, sid):
        key = {"bash": "commands", "read": "reads", "glob": "reads", "write": "writes", "api": "api_calls"}.get(kind)
        if key:
            self.counters[key] += 1
        if sid:
            st = self._stage(sid)
            st[kind] = st.get(kind, 0) + 1
        self.data["events"] = (self.data["events"] + [
            {"t": time.time(), "stage": sid, "kind": kind, "detail": str(detail)[:300]}])[-150:]
        self._write()

    def start(self, sid, message="Working..."):
        self.active = sid
        s = self._stage(sid)
        s.update(state="working", message=message, progress=0, started=time.time())
        self.log(message, sid)

    def progress(self, sid, pct, message=None):
        s = self._stage(sid)
        s["progress"] = max(0, min(100, int(pct)))
        if message:
            s["message"] = message
        self._write()

    def done(self, sid, message="Done"):
        s = self._stage(sid)
        s.update(state="done", message=message, progress=100, ended=time.time())
        self.log(message, sid)

    def skip(self, sid, message="Skipped"):
        s = self._stage(sid)
        s.update(state="skipped", message=message, progress=100)
        self.log(message, sid)

    def fail(self, sid, message):
        if sid:
            self._stage(sid).update(state="error", message=message)
        self.data["state"] = "error"
        self.log("ERROR: " + message, sid)
        self.record_usage(ok=False)

    def stopped(self, sid):
        self._stage(sid).update(state="idle", message="Stopped by you")
        self.data["state"] = "stopped"
        self.log("Stopped. Say continue to pick it up again.", sid)
        self.record_usage(ok=False)

    def wait(self, decisions, credit_quote=None):
        """Stop until the user decides."""
        pending = [dict(decision) for decision in decisions]
        if credit_quote and pending:
            pending[-1]["kind"] = "credit_quote"
        self.data.update(state="waiting", decisions=pending)
        if credit_quote:
            self.data["credit_quote"] = credit_quote
        self.log("Waiting for you: " + decisions[-1]["what"])

    def finish(self, output, ads, decisions):
        self.data.update(state="done", output=str(output), ads=ads, decisions=decisions)
        self.log(f"Finished: {output}")
        self.record_usage(ok=True)

    def record_usage(self, ok):
        row = {"time": time.time(), "project": self.data["project"], "ok": ok,
               "run_seconds": round(time.time() - self.data["started"], 1), **self.counters}
        try:
            with open(USAGE_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
        except OSError:
            pass

    def _write(self):
        with _lock:
            self.data["updated"] = time.time()
            text = json.dumps(self.data, indent=2, ensure_ascii=False)
            for f in (self.file, LIVE_FILE):
                try:
                    f.parent.mkdir(parents=True, exist_ok=True)
                    tmp = f.with_suffix(".tmp")
                    tmp.write_text(text, encoding="utf-8")
                    tmp.replace(f)
                except OSError:
                    pass  # status is best-effort; never break a render over it
