"""Tiny local server for the studio. Only listens on 127.0.0.1."""
import json
import re
import threading
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from vagent.core import NAME_RE, PROJECTS, ROOT, STOP, AgentError, Project, read_json, save_team, team

OFFICE = ROOT / "office"
_job = {"thread": None, "project": None}
STATIC_TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml",
                ".glb": "model/gltf-binary", ".json": "application/json"}


def _idle_status():
    from vagent.status import stages
    return {"project": None, "state": "idle", "prompt": "", "output": None, "log": [], "decisions": [], "ads": [], "stages": stages()}


def _busy():
    return bool(_job["thread"] and _job["thread"].is_alive())


def _start(job, name):
    """Run a job from the Manager in the background. Progress and errors show up through live_status.json."""
    STOP.on.clear()
    _job["project"] = name

    def work():
        try:
            job()
            if read_json(PROJECTS / name / "status.json", {}).get("state") == "done":
                from vagent.kapecut import open_folder
                open_folder(PROJECTS / name / "renders")
        except Exception as e:
            print(f"{name}: {e}")
    _job["thread"] = threading.Thread(target=work, daemon=True)
    _job["thread"].start()


_cache = {}
CLAUDE_EVENTS = []  # tool calls Claude Code reports through office/hook.py


def _claude_event(body):
    import time
    tool = str(body.get("tool_name", "?"))[:40]
    ti = body.get("tool_input") or {}
    detail = (ti.get("command") or ti.get("file_path") or ti.get("pattern") or ti.get("url")
              or ti.get("description") or ti.get("prompt") or "")
    if tool == "Grep" and ti.get("path"):
        detail = f'"{ti.get("pattern")}" in {ti.get("path")}'
    kind = {"Bash": "bash", "Read": "read", "Grep": "grep", "Glob": "glob", "Edit": "write", "Write": "write",
            "MultiEdit": "write", "WebFetch": "api", "WebSearch": "api"}.get(tool, "tool")
    CLAUDE_EVENTS.append({"t": time.time(), "stage": "claude", "kind": kind, "tool": tool,
                          "detail": str(detail).replace(str(ROOT), "").lstrip("\\/")[:300]})
    del CLAUDE_EVENTS[:-100]


def _usage():
    """Totals from usage.jsonl for the last 7 days and all time."""
    import time
    rows = []
    f = ROOT / "usage.jsonl"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    week_ago = time.time() - 7 * 86400
    def total(rs):
        return {"runs": len(rs), "renders": sum(1 for r in rs if r.get("ok")), "failed": sum(1 for r in rs if not r.get("ok")),
                "video_minutes": round(sum(r.get("video_seconds", 0) for r in rs) / 60, 1),
                "commands": sum(r.get("commands", 0) for r in rs), "files": sum(r.get("reads", 0) + r.get("writes", 0) for r in rs),
                "tts_chars": sum(r.get("tts_chars", 0) for r in rs if r.get("voice_provider") != "edge-tts"), "clips": sum(r.get("higgsfield_clips", 0) for r in rs),
                "claude_calls": sum(r.get("claude_calls", 0) for r in rs)}
    week = [r for r in rows if r.get("time", 0) >= week_ago]
    days = []
    for i in range(6, -1, -1):
        start = time.time() - (i + 1) * 86400
        days.append(sum(1 for r in week if start <= r["time"] < start + 86400))
    return {"week": total(week), "all": total(rows), "per_day": days}


def _connections():
    """What AI services and tools are connected. ElevenLabs quota is fetched live (cached 5 min)."""
    import os, shutil, time, urllib.request
    out = []
    from vagent.providers import claude, higgsfield
    how = claude.mode()
    out.append({"name": "Claude", "state": "not connected" if how == "placeholder" else "connected",
                "detail": {"api": "API key set", "cli": "Uses your Claude Code login", "placeholder": "Using templates. Install Claude Code or add ANTHROPIC_API_KEY to .env"}[how],
                "link": "https://claude.ai/settings/usage"})
    key = os.environ.get("ELEVENLABS_API_KEY")
    el = {"name": "ElevenLabs", "state": "not connected", "detail": "Add ELEVENLABS_API_KEY to .env"}
    if key:
        c = _cache.get("el")
        if c and time.time() - c[0] < 300:
            el = c[1]
        else:
            el = {"name": "ElevenLabs", "state": "connected", "detail": "Key set"}
            try:
                req = urllib.request.Request("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": key})
                with urllib.request.urlopen(req, timeout=6) as r:
                    sub = json.loads(r.read())
                el.update(used=sub.get("character_count"), limit=sub.get("character_limit"),
                          tier=sub.get("tier"), resets=sub.get("next_character_count_reset_unix"),
                          detail=f"{sub.get('tier', '')} plan")
            except Exception as e:
                el.update(state="error", detail=f"Key set but check failed: {type(e).__name__}")
            _cache["el"] = (time.time(), el)
    out.append(el)
    out.append({"name": "Higgsfield", "state": "connected" if higgsfield.ready() else "not connected",
                "detail": "Keys set" if higgsfield.ready() else "Run the prompts by hand, or add HF_API_KEY_ID and HF_API_KEY_SECRET to .env to animate approved stills"})
    try:
        import edge_tts  # noqa: F401
        out.append({"name": "Free AI voice", "state": "connected", "detail": "edge-tts installed"})
    except ImportError:
        out.append({"name": "Free AI voice", "state": "not connected", "detail": "pip install edge-tts"})
    out.append({"name": "ffmpeg", "state": "connected" if shutil.which("ffmpeg") else "not found",
                "detail": "Render engine" if shutil.which("ffmpeg") else "winget install Gyan.FFmpeg"})
    from vagent.kapecut import connection
    out.append(connection())
    return out


def _elsewhere(data):
    """Is a terminal working on it?"""
    import time
    from vagent.studio import Lock
    try:
        if time.time() - data.get("updated", 0) < 10:
            return True
        with Lock(Project(data["project"])):
            return False
    except AgentError:
        return True
    except (OSError, KeyError, TypeError):
        return False


def _concept(name):
    """Concept number, TEEP stage and credits used, for the panel."""
    from agents.manager import card
    from vagent.spend import spent
    try:
        p = Project(name)
        b = p.brief
        if p.old:
            return None
        st, guess = card(p)["stage"]
        return {"number": b["concept"], "title": b["title"], "stage": st, "suggested": guess, "higgsfield": spent(p), "elevenlabs": spent(p, "elevenlabs")}
    except (AgentError, TypeError, OSError, KeyError):
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _ours(self, require_origin=False):
        """Allow local use or same-origin traffic on SSO-protected Vercel domains."""
        host_header = self.headers.get("Host") or ""
        try:
            host = urlparse(f"//{host_header}").hostname or ""
        except ValueError:
            return False

        origin = self.headers.get("Origin")
        if host in ("127.0.0.1", "localhost"):
            if not origin:
                return True
            try:
                return urlparse(origin).netloc.lower() == host_header.lower()
            except ValueError:
                return False

        import os
        vercel_hosts = set()
        for key in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL", "VERCEL_BRANCH_URL"):
            value = os.environ.get(key, "").strip()
            if value:
                candidate = urlparse(f"//{value}").hostname or ""
                if candidate.endswith(".vercel.app"):
                    vercel_hosts.add(candidate)
        if host not in vercel_hosts:
            return False
        if not origin:
            return not require_origin

        try:
            parsed_origin = urlparse(origin)
            return (
                parsed_origin.scheme == "https"
                and parsed_origin.hostname == host
                and parsed_origin.port in (None, 443)
                and not parsed_origin.path
                and not parsed_origin.params
                and not parsed_origin.query
                and not parsed_origin.fragment
            )
        except ValueError:
            return False

    def do_GET(self):
        if not self._ours():
            return self._send(403, {"error": "not allowed"})
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self._send(200, (OFFICE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if u.path == "/api/status":
            name = parse_qs(u.query).get("project", [""])[0]
            if name:
                if not NAME_RE.match(name) or not (PROJECTS / name / "brief.json").is_file():
                    return self._send(404, {"error": f"No project {name}"})
                data = read_json(PROJECTS / name / "status.json", {})
                if not data:
                    data = _idle_status()
                data["project"] = name
                data["busy"] = _busy() and _job.get("project") == name
                if data.get("state") == "running" and not data["busy"] and not _elsewhere(data):
                    data["state"] = "stopped"
                data["concept"] = _concept(name)
                data["claude_events"] = CLAUDE_EVENTS[-60:] if _job.get("project") == name else []
                if data.get("state") == "waiting" and data.get("credit_quote"):
                    from vagent import studio
                    project = Project(name)
                    data["credit_quote"]["stale"] = (
                        read_json(project.path("state.json"), {}).get("asked") != studio.approval(project)
                    )
                return self._send(200, data)
            f = OFFICE / "live_status.json"
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                data = _idle_status()
            data["busy"] = _busy()
            if data.get("state") == "running" and not data["busy"] and not _elsewhere(data):
                data["state"] = "stopped"  # left over from a run that was closed
            data["concept"] = _concept(data.get("project"))
            data["claude_events"] = CLAUDE_EVENTS[-60:]
            return self._send(200, data)
        if u.path == "/api/office":
            from vagent import office
            job = parse_qs(u.query).get("job", [""])[0]
            if job and not re.match(r"^[\w\-]+/[\w\-]+$", job):
                return self._send(400, {"error": "bad job"})
            return self._send(200, office.snapshot(job or None))
        if u.path == "/api/usage":
            return self._send(200, _usage())
        if u.path == "/api/connections":
            return self._send(200, _connections())
        if u.path == "/api/projects":
            from vagent.studio import ads_list
            return self._send(200, ads_list())
        if u.path == "/api/team":
            return self._send(200, team(extra=True))
        if u.path == "/api/video":
            q = parse_qs(u.query)
            name, file = q.get("project", [""])[0], q.get("file", [""])[0]
            if not NAME_RE.match(name) or not re.match(r"^renders/[\w\-]+/[\w\-]+\.mp4$", file):
                return self._send(400, {"error": "bad name"})
            f = PROJECTS / name / file
            if not f.is_file():
                return self._send(404, {"error": "not found"})
            return self._send(200, f.read_bytes(), "video/mp4")
        # static files inside office/ (the 3D studio, vendored three.js)
        f = (OFFICE / u.path.lstrip("/")).resolve()
        if OFFICE.resolve() in f.parents and f.is_file() and f.suffix in STATIC_TYPES:
            return self._send(200, f.read_bytes(), STATIC_TYPES[f.suffix])
        self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        if not self._ours(require_origin=True):
            return self._send(403, {"error": "not allowed"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            return self._send(400, {"error": "bad json"})
        if u.path == "/api/hook":
            _claude_event(body)
            return self._send(200, {"ok": True})
        if not isinstance(body, dict):
            return self._send(400, {"error": "bad json"})
        try:
            return self._post(u.path, body)
        except AgentError as e:
            return self._send(400, {"error": str(e)})

    def _post(self, path, body):
        from vagent import studio
        if path == "/api/team":
            return self._send(200, save_team(body))
        if path == "/api/stop":
            was = _busy()
            if was or STOP.procs:  # a run, or a chat answer Claude is still writing
                STOP.stop()
            return self._send(200, {"stopped": was})
        if path == "/api/demo":
            if _busy():
                return self._send(409, {"error": "The team is already working"})
            name = studio.start("The pedicure gave up on me, 15s, 2 hooks", demo=True)
            _start(lambda: studio.run(name), name)
            return self._send(200, {"project": name})
        name = str(body.get("project", "")).strip()
        if path == "/api/spend/decline":
            if not NAME_RE.match(name) or not (PROJECTS / name / "brief.json").is_file():
                return self._send(404, {"error": f"No project {name}"})
            return self._send(200, {"reply": studio.decline_quote(name)})
        if path == "/api/chat":
            from vagent import office  # status only (step 8): it answers, it never runs, approves or starts anything
            return self._send(200, {"reply": office.chat_reply(str(body.get("text", ""))[:4000], office.snapshot()), "status_only": True})
        if path == "/api/open":
            if not NAME_RE.match(name) or not (PROJECTS / name).is_dir():
                return self._send(404, {"error": f"No project {name}"})
            from vagent.kapecut import open_folder, start_app
            ad = next((v for v in read_json(Project(name).path("renders/index.json"), {"variants": []})["variants"] if v["id"] == body.get("ad")), None)
            open_folder(PROJECTS / name / ad["dir"] if ad else PROJECTS / name)
            start_app()
            return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})


def serve(port=8765, open_browser=True):
    url = f"http://127.0.0.1:{port}"
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"EditR Studio running at {url}  (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("Office closed.")
