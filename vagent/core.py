"""Shared basics: paths, settings, errors, project context."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time
from pathlib import Path

from . import client

ROOT = Path(__file__).resolve().parent.parent
PROJECTS = ROOT / "projects"
JOBS = ROOT / "jobs"  # jobs/<client>/<job>/
AGENTS = ROOT / "agents"
TEAM_FILE = ROOT / "office" / "team.json"
RESULTS = ROOT / "results.jsonl"
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\- ]{0,59}$")

# agent id -> default name. Renamed in the office (or office/team.json).
CREW = {"manager": "Ruru", "strategist": "Jeru", "hookwriter": "Cutie", "scriptwriter": "Mochi",
        "visual": "Rujay", "audio": "JB", "editor": "Kuma", "reviewer": "Olli"}
TITLES = {"manager": "Manager", "strategist": "Strategist", "hookwriter": "Hook Writer", "scriptwriter": "Scriptwriter",
          "visual": "Visual Director", "audio": "Audio Producer", "editor": "Editor", "reviewer": "Performance Reviewer"}
# office-only characters: they live in the AI Office but never take a pipeline step
EXTRA = {"researcher": "Researcher", "lover": "Lover", "webdev": "Web Dev"}

# the client's own settings (language, look, limits) are in clients/<id>/rules.json. config.json wins over both
DEFAULTS = {
    "fps": 30, "variants": 3,
    "claude_model": "claude-opus-5-5", "claude_effort": "medium", "manager_checks": ["scripts"], "research": False,
    "elevenlabs_model": "eleven_v4", "elevenlabs_music_model": "music_v2_5",
    "sfx_volume": 1.0, "loudness": -14,
    "higgsfield_video_model": "kling-video/v3.0/std/image-to-video", "higgsfield_parallel": 3,
    "credits": {"still": 2, "clip": 7.5, "voice_second": 23, "music": 900},
}
# ad projects from before the Supplend rebuild keep the look they were made with
OLD = {"formats": ["9:16", "1:1", "16:9"], "free_voice": "en-US-AvaMultilingualNeural", "free_voice_rate": "+8%", "music_volume": 0.22, "sfx_volume": 0.5,
       "caption_words": 3, "caption_size": 80, "max_shot": 999}

# shortcut: one client per process, read at start. Load it per project when a second client runs next to this one
CLIENT = client.load(json.loads((ROOT / "config.json").read_text(encoding="utf-8")).get("client", "supplend") if (ROOT / "config.json").exists() else "supplend")
RULES, NAME, LANG, BOSS = CLIENT.rules, CLIENT.rules["name"], CLIENT.rules["brief"]["language"], CLIENT.rules["approver"]
MAX_SHOT = RULES["settings"]["max_shot"]
# client file that goes into each agent's system prompt. Claude runs without CLAUDE.md or skills here, so this is all it knows.
KNOWS = RULES["knows"]


def brand(agent):
    return "\n\n".join(f'<brand file="{f}.md">\n{CLIENT.text(f)}\n</brand>' for f in KNOWS[agent])


class AgentError(Exception):
    pass


class Stopped(AgentError):
    """You pressed Stop."""


class Stopper:
    """Stops a run inside this program, including the Claude call it is waiting for."""

    def __init__(self):
        self.on, self.procs = threading.Event(), set()

    def check(self):
        if self.on.is_set():
            raise Stopped("Stopped by you")

    def stop(self):
        self.on.set()
        for x in list(self.procs):
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(x.pid), "/T", "/F"], capture_output=True)
            else:
                x.kill()


STOP = Stopper()


def load_env():
    """Read API keys from .env (KEY=value lines). An empty value means no key."""
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = (x.strip() for x in line.split("=", 1))
                if v.strip("\"'"):
                    os.environ.setdefault(k, v.strip("\"'"))


def config():
    cfg = {**DEFAULTS, **client.load(CLIENT.id).rules["settings"]}
    f = ROOT / "config.json"
    if f.exists():
        cfg.update(json.loads(f.read_text(encoding="utf-8")))
    return cfg


def team(extra=False):
    """Names of the crew. extra=True adds the office-only characters (Researcher, Lover, Web Dev)."""
    known = {**CREW, **EXTRA} if extra else CREW
    names = dict(known)
    saved = read_json(TEAM_FILE, {})
    names.update({k: v for k, v in saved.items() if k in known and isinstance(v, str) and v.strip()})
    return names


def save_team(changes):
    names = team(extra=True)
    for k, v in changes.items():
        v = re.sub(r"\s+", " ", str(v)).strip()[:20]
        if k not in CREW and k not in EXTRA:
            raise AgentError(f"No agent called {k}")
        names[k] = v or {**CREW, **EXTRA}[k]  # an empty name goes back to the default
    write_json(TEAM_FILE, names)
    return names


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return default
    except ValueError as e:
        raise AgentError(f"{Path(path).name} is not valid JSON ({e}). Fix it, or delete it to have it made again.")


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def digest(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else json.dumps(p, sort_keys=True, ensure_ascii=False).encode())
        h.update(b"\0")
    return h.hexdigest()[:20]


def file_digest(path):
    try:
        return digest(Path(path).read_bytes()) if path else None
    except (FileNotFoundError, IsADirectoryError, PermissionError):
        return None


def drop_ours(folder, job):
    """You replaced one of our files under another extension: remove ours so there is no doubt which one counts."""
    old = job["entry"]
    if old.get("hash") and old["file"] != job["mine"].name and file_digest(folder / old["file"]) == old["hash"]:
        (folder / old["file"]).unlink()


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40].strip("-") or "ad"
    name, n = s, 2
    while (PROJECTS / name).exists():
        name, n = f"{s}-{n}", n + 1
    return name


def spec(agent):
    """agents/<agent>.md: a header with inputs, outputs and handoff, then the system prompt. {{x}} is filled in from the client's rules.json."""
    text = (AGENTS / f"{agent}.md").read_text(encoding="utf-8")
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n(.*)", text, re.S)
    if not m:
        raise AgentError(f"agents/{agent}.md needs its --- header ---")
    meta = dict(line.split(":", 1) for line in m[1].splitlines() if ":" in line)
    rules = client.load(CLIENT.id).rules
    prompt = re.sub(r"\{\{(\w+)\}\}", lambda x: {**rules, **rules["agent_rules"][agent]}[x[1]], m[2].strip())
    return {k.strip(): v.strip() for k, v in meta.items()}, prompt + "\n\n" + brand(agent)


def results_summary():
    """Past client results, newest last, for the agents that learn from them."""
    if not RESULTS.exists():
        return ""
    rows = [json.loads(x) for x in RESULTS.read_text(encoding="utf-8").splitlines() if x.strip()]
    return "\n".join(f"- {r['project']} {r['variant']} [{r.get('hook_type', '?')}] \"{r.get('hook', '')}\" = {r.get('label', 'no label')}: "
                     + ", ".join(f"{k} {v}" for k, v in r["metrics"].items()) + (f". {r['note']}" if r.get("note") else "")
                     for r in rows[-40:])


class Project:
    """One ad. Everything the agents need: folder, brief, settings, status, Claude."""
    job = False

    def __init__(self, name, status=None, demo=False, folder=None):
        if not NAME_RE.match(name):
            raise AgentError("Project names can use letters, numbers, spaces, - and _")
        self.name, self.dir, self.st, self.cfg = name, folder or PROJECTS / name, status, config()
        self.demo = demo
        self.decisions = []
        self.before, self.fresh, self.may_spend = None, False, False  # the old shot list, whether to ignore it, your OK on credits
        self.old = bool(read_json(self.path("brief.json"), {"brand": 1}).get("brand") is None)  # made before the Supplend rebuild
        if self.old:
            self.cfg.update(OLD)

    def path(self, *p):
        return self.dir.joinpath(*p)

    @property
    def brief(self):
        b = read_json(self.path("brief.json"))
        if not b:
            raise AgentError(f"{self.name} has no brief.json, so it is not an ad project")
        return b

    def read(self, name):
        f = self.path(name)
        if not f.exists():
            raise AgentError(f"{name} is missing. Run: python agent.py continue {self.name}")
        self.report("read", f"{self.name}/{name}")
        return f.read_text(encoding="utf-8-sig")

    def write(self, name, text):
        f = self.path(name)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text.rstrip() + "\n", encoding="utf-8")
        self.report("write", f"{self.name}/{name}")

    def write_json(self, name, data):
        write_json(self.path(name), data)
        self.report("write", f"{self.name}/{name}")

    def backup(self, name):
        f = self.path(name)
        if f.is_file():
            d = self.path(".history")
            d.mkdir(exist_ok=True)
            shutil.copy2(f, d / f"{time.strftime('%Y%m%d-%H%M%S')}-{f.name}")

    def asset(self, kind, exts):
        """A file you put in assets/, like click.wav or music.mp3."""
        for d in (self.path("assets"), *([] if self.old else [CLIENT.assets])):  # the client's assets are shared by every ad
            f = next((f for f in sorted(d.glob(f"{kind}*")) if f.suffix.lower() in exts), None) if d.exists() else None
            if f:
                return f

    def report(self, kind, detail):
        if self.st:
            self.st.event(kind, detail)

    def progress(self, pct, message):
        STOP.check()
        if self.st:
            self.st.progress(self.st.active, pct, message)

    def count(self, key, n=1):
        if self.st:
            self.st.counters[key] = self.st.counters.get(key, 0) + n

    def decide(self, agent, what, how=""):
        """Something only the user can settle."""
        d = {"agent": agent, "what": what, "how": how}
        if d not in self.decisions:
            self.decisions.append(d)

    def ask(self, agent, task, schema=None, web=False):
        """Ask Claude as one of the agents."""
        from .providers import claude
        return claude.ask(self, agent, task, schema, web)


class Job(Project):
    """A Producer job in jobs/<client>/<job>/. Same files as a project, but the brief is brief.yaml."""
    job = True

    def __init__(self, folder):
        super().__init__(folder.name, folder=folder)
        self.demo = bool(self.brief.get("demo"))

    @property
    def brief(self):
        import yaml
        try:
            b = yaml.safe_load(self.path("brief.yaml").read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            raise AgentError(f"{self.dir} has no brief.yaml, so it is not a job")
        except yaml.YAMLError as e:
            raise AgentError(f"brief.yaml is not valid YAML: {e}")
        if not isinstance(b, dict):
            raise AgentError("brief.yaml is empty or not a list of fields")
        return {**b, "brand": b.get("client"), "formats": b.get("ratios") or [], "concept": b.get("concept") or "", "title": b.get("title") or self.name}


def open_work(ref, any_client=False):
    """A project name, projects/<name> or jobs/<client>/<job>. The tools use one client's rules per run, so another client's job is refused."""
    if NAME_RE.match(str(ref)):
        return Project(str(ref))
    d, jobs = (ROOT / ref).resolve(), JOBS.resolve()
    if d.parent == PROJECTS.resolve():
        return Project(d.name)
    if d.parent.parent != jobs or not d.is_dir():  # spending is added up per client folder, so a job can't live anywhere else
        raise AgentError(f"No job or project at {ref}. Use jobs/<client>/<job> or a name from projects/")
    p = Job(d)
    if not any_client and not p.brief["brand"] == d.parent.name == CLIENT.id:
        raise AgentError(f"This job is for {p.brief['brand'] or 'no client'} in jobs/{d.parent.name}/, but config.json is set to {CLIENT.id}. Nothing was made")
    return p
