"""What the office shows for the Producer workflow (build step 8). Read-only: nothing here approves, runs or changes a job.

Signals:
- Tools: agent.py writes a start and an end line to <job>/activity.jsonl around every tool run (track below).
- Skills: the Producer runs `python agent.py using <job> <skill>` when it loads a skill, and `--done` when it is finished.
- Status card and step: the job's JOB.md. Reviewer: review.json and the "Fix round" lines in JOB.md.
"""
import contextlib
import json
import re
import time
from pathlib import Path

from .core import JOBS, ROOT, read_json

NOTE = "Status only. Give instructions in VS Code (Claude Code)."
TOP = "Waiting for you"

# (step, name, gate: what Runard decides). Same order as CLAUDE.md "Every job, in this order".
STEPS = [
    (0, "Capability check", ""),
    (1, "Brief", "You answer the questions and OK the brief"),
    (2, "Concepts", "You pick a concept"),
    (3, "Script", "You OK the script and decide each flagged claim (Reviewer runs first)"),
    (4, "Shot list", "You OK the shot list and the uncertain matches"),
    (5, "Assets and rough cut", "You OK the exact credit total before anything is bought"),
    (6, "Reviewer QA", "You decide on the Reviewer's items (max 2 fix rounds)"),
    (7, "Delivery", "You accept the final files and A/B variants"),
    (8, "Learn", "You OK any lesson before a rule, skill or client file changes"),
]

# crew id (office/team.json) -> what it stands for now. Producer and Reviewer are the two agents.
AGENTS = {"manager": "Producer", "reviewer": "Reviewer"}
HELPERS = {
    "strategist": [("skill", "storytelling"), ("skill", "method-hook-body-cta"), ("skill", "method-problem-solution"), ("skill", "method-demo")],
    "researcher": [("skill", "references"), ("tool", "refs")],
    "hookwriter": [("skill", "hooks"), ("skill", "pacing")],
    "scriptwriter": [("skill", "claims-check"), ("tool", "check")],
    "visual": [("skill", "footage-logging"), ("skill", "editing"), ("skill", "generation"), ("skill", "color"),
               ("tool", "footage"), ("tool", "frames"), ("tool", "match")],
    "audio": [("skill", "sound"), ("tool", "mix")],
    "editor": [("skill", "captions"), ("tool", "captions"), ("tool", "render"), ("tool", "pack"), ("tool", "kapecut")],
}
# no code signal for these, so the office never shows them as in use
NOT_TRACKED = ["transcription (not built yet)", "what the Producer does in chat without a tool or a logged skill"]


# ---------- the activity log ----------

def log(job_dir, event, kind, name, cmd="", ok=None):
    row = {"t": round(time.time(), 2), "event": event, "kind": kind, "name": name, "cmd": cmd}
    if ok is not None:
        row["ok"] = ok
    with open(Path(job_dir) / "activity.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


@contextlib.contextmanager
def track(p, name, cmd=""):
    """Start and end lines around a tool run on a job. Legacy projects have no log."""
    if not getattr(p, "job", False):
        yield
        return
    log(p.dir, "start", "tool", name, cmd or f"agent.py {name}")
    ok = False
    try:
        yield
        ok = True
    finally:
        log(p.dir, "end", "tool", name, cmd or f"agent.py {name}", ok)


def events(job_dir):
    f = Path(job_dir) / "activity.jsonl"
    out = []
    for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def in_use(job_dir):
    """{(kind, name): start event} for everything started and not ended. Only real log lines count, never time."""
    open_ = {}
    for e in events(job_dir):
        key = (e.get("kind"), e.get("name"))
        if e.get("event") == "start":
            open_[key] = e
        elif e.get("event") == "end":
            if e.get("name") == "*":  # `using <job> --done` with no skill ends every skill
                open_ = {k: v for k, v in open_.items() if k[0] != e.get("kind")}
            open_.pop(key, None)
    return open_


def label(e):
    return f"In use: {e['name']} ({e.get('cmd') or e['name']}, started {time.strftime('%H:%M', time.localtime(e['t']))})"


# ---------- the job ----------

def jobs(root=JOBS):
    return [f.parent for f in Path(root).glob("*/*/JOB.md")]


def active_job(root=JOBS):
    """The job touched last: its JOB.md or its activity log. None when there is no job."""
    touched = lambda d: max(f.stat().st_mtime for f in (d / "JOB.md", d / "activity.jsonl") if f.exists())
    found = jobs(root)
    return max(found, key=touched) if found else None


def card(job_dir):
    d = Path(job_dir)
    text = (d / "JOB.md").read_text(encoding="utf-8-sig")
    step = re.search(r"^Step:\s*(\d+)", text, re.M)
    status = re.search(r"^## Status\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    fields = dict(re.findall(r"^(Done|Missing|Next|Then):[ \t]*(.*)$", status[1] if status else "", re.M))
    title = re.search(r"^# Job:\s*(.*)", text, re.M)
    return {"job": d.name, "client": d.parent.name, "path": f"jobs/{d.parent.name}/{d.name}", "title": title[1].strip() if title else d.name,
            "step": int(step[1]) if step else None, "status": {k: fields.get(k, "").strip() for k in ("Done", "Missing", "Next", "Then")}}


def reviewer(job_dir):
    from types import SimpleNamespace
    from .review import fix_round
    d = Path(job_dir)
    done, allowed = fix_round(SimpleNamespace(path=lambda f: d / f))
    r = read_json(d / "review.json", {}) or {}
    return {"verdict": r.get("verdict") or "Not reviewed yet", "date": r.get("date", ""), "fix_round": done,
            "allowed": allowed, "fix": len(r.get("fix", [])), "needs_me": len(r.get("needs_me", []))}


# ---------- waiting for you ----------

def quote_waiting(job_dir):
    """A credit quote that was shown (state.json "asked") and not approved yet, with what it would buy now."""
    d = Path(job_dir)
    state = read_json(d / "state.json", {}) or {}
    if not state.get("asked") or state.get("approved"):
        return None
    from . import studio
    from .core import Job
    q = studio.quote(Job(d))
    return q.text(q.now) or None


def waiting(job_dir, clients=ROOT / "clients"):
    """Everything only Runard can decide for this job and its client. Read-only: each item says where to approve it."""
    from . import learning
    d = Path(job_dir)
    cid, path = d.parent.name, f"jobs/{d.parent.name}/{d.name}"
    where = f"{cid} / {d.name}"
    out = []
    add = lambda kind, what, how, at=where: out.append({"kind": kind, "what": what, "where": at, "how": how})
    for c in (read_json(d / "claims.json", {}) or {}).get("claims", []):
        if isinstance(c, dict) and c.get("status") == "needs review":
            add("claim", f"Claim not approved: \"{c.get('claim')}\"" + (f" ({c['english']})" if c.get("english") and c.get("english") != c.get("claim") else ""),
                f"Confirm the exact wording in VS Code. The Producer then records it in {path}/claims.json")
    try:
        text = quote_waiting(d)
    except Exception as e:  # a broken job must not hide the rest of the panel
        text = f"could not read it ({type(e).__name__}: {e})"
    if text:
        add("credits", f"Credit quote waiting for your yes: {text}", f"See it: python agent.py quote {path}. After your yes: python agent.py approve {path}, then buy")
    nc, clip = d / "needed-clips.md", ""
    for line in nc.read_text(encoding="utf-8-sig").splitlines() if nc.exists() else []:
        if m := re.match(r"\[NEEDED CLIP (#\d+)", line):
            clip = f"Needed clip {m[1]}: "
        if line.startswith("AI label:") and "Final call: Runard" in line:
            add("ai label", clip + line[len("AI label:"):].strip(), f"Decide in VS Code. The card is in {path}/needed-clips.md")
    r = read_json(d / "review.json", {}) or {}
    for x in r.get("needs_me", []):
        add("reviewer", f"Reviewer, Needs me ({x.get('type')}): {x.get('what')}", f"Decide in VS Code. Details in {path}/review.md ({x.get('where')})")
    rules = read_json(Path(clients) / cid / "rules.json", {}) or {}
    if rules.get("safe_area_confirmed") is False:
        add("safe area", "Safe area not confirmed: may captions or the subject sit in the Reels bottom 35%?",
            f"Only you change it: \"safe_area_confirmed\" in clients/{cid}/rules.json", cid)
    for e in learning.read():
        if e.get("scope") not in (f"client:{cid}", "general"):
            continue  # another client's lesson never shows here
        at = cid if e["scope"] != "general" else "general"
        if e.get("status") == "proposed":
            late = e.get("expires", "9") < learning.today().isoformat()
            add("lesson", f"Lesson {e['id']} proposed{' (past its date, run lessons sweep)' if late else ''}: {e.get('change text')}",
                f"python agent.py lessons approve {e['id']} --reason \"...\" (or reject)", at)
        elif e.get("status") == "expired":
            add("lesson", f"Lesson {e['id']} expired: {e.get('change text')}", f"python agent.py lessons renew {e['id']} --reason \"...\" (or reject)", at)
    return out


# ---------- the whole picture ----------

def helpers(job_dir):
    used = in_use(job_dir) if job_dir else {}
    out = {}
    for crew, items in HELPERS.items():
        lit = [used[k] for k in items if k in used]
        out[crew] = {"items": [f"{n} ({k})" for k, n in items], "lit": bool(lit),
                     "label": "; ".join(label(e) for e in lit) if lit else "Idle"}
    mine = {k for items in HELPERS.values() for k in items}
    other = [e for k, e in used.items() if k not in mine]  # quote, buy, review, style skills...: the Producer itself
    return out, [label(e) for e in other]


def snapshot(job=None, root=JOBS):
    d = (Path(root) / job) if job else active_job(root)
    if d and not (d / "JOB.md").exists():
        d = None
    h, producer_now = helpers(d)
    out = {"steps": [{"n": n, "name": name, "gate": gate} for n, name, gate in STEPS], "agents": AGENTS, "helpers": h,
           "not_tracked": NOT_TRACKED, "note": NOTE, "job": None, "reviewer": None, "producer": producer_now, "waiting": []}
    if d:
        out.update(job=card(d), reviewer=reviewer(d), waiting=waiting(d))
    return out


def chat_reply(text, snap):
    """The office chat box only reports. Anything else is refused and nothing runs."""
    low = str(text).strip().lower().strip(" .!?")
    if low not in ("", "status", "help"):
        return f"Not run. {NOTE} This box only answers \"status\"."
    j = snap.get("job")
    if not j:
        return f"No active job. {NOTE}"
    step = next((s for s in snap["steps"] if s["n"] == j["step"]), None)
    st = j["status"]
    lines = [f"{j['client']} / {j['job']}: step {j['step']}{' ' + step['name'] if step else ''}."]
    lines += [f"{k}: {v}" for k, v in st.items() if v]
    lines.append(f"{TOP}: {len(snap['waiting'])} items.")
    return "\n".join(lines + [NOTE])
