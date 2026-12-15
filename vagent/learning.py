"""Learning loop. Every proposed lesson lands in learning/inbox.md first. Only `lessons approve`, run after Runard's yes,
writes one into clients/<id>/lessons.md (client scope) or a general skill (general scope), with a backup and a CHANGELOG line."""
import datetime as dt
import json
import re
import shutil
from pathlib import Path

from vagent import client
from vagent.core import AgentError, read_json

ROOT = Path(__file__).resolve().parent.parent
LIFE = {"lesson": 365, "spec": 182, "trend": 30}  # days until it must be renewed or retired
DEFAULTS = {"min_impressions": 1000, "min_gap": 0.2}  # shortcut: code defaults, untested; a client's rules.json "learning" wins
FIELDS = ("status", "added", "expires", "kind", "scope", "source", "key", "results", "lowest spend", "min spend", "strength",
          "evidence", "change file", "change text", "decided", "reason")
HEAD = """# Lessons inbox
Every proposed lesson lands here first. Nothing here is a rule yet.
Only `python agent.py lessons approve <id> --reason "..."`, run after Runard's yes, writes one into a client's `lessons.md` or a general skill, and adds a line to `CHANGELOG.md`.
Strength is counted by the code, never by opinion: weak signal = 1 result, pattern = 2 to 3, rule candidate = 4 or more, each above the client's minimum spend.
Status: proposed, approved, rejected, expired, retired. Nothing is deleted.
"""
CHANGES = "# Changelog\nEvery change to a client file or skill that came from a lesson. Written by `python agent.py lessons`. Newest last.\n\n| Date | Lesson | Action | File | Reason | By |\n|---|---|---|---|---|---|\n"
LESSON_ROW = re.compile(r"^\| (L\d+) \| ([\d-]+) \| ([\d-]+) \| (\w+) \|", re.M)
SKILL_LESSON = re.compile(r"^- (L\d+) \((\w+) ([\d-]+), expires ([\d-]+)\): ", re.M)


def today():
    return dt.date.today()


def later(days, start=None):
    return ((start or today()) + dt.timedelta(days=days)).isoformat()


def rel(f):
    return Path(f).resolve().relative_to(ROOT.resolve()).as_posix()


# ---------- the inbox file ----------

def inbox_file():
    return ROOT / "learning" / "inbox.md"


def read():
    f = inbox_file()
    text = f.read_text(encoding="utf-8-sig") if f.exists() else HEAD
    out = []
    for lid, body in re.findall(r"^## (L\d+)\n(.*?)(?=^## L\d+\n|\Z)", text, re.M | re.S):
        e, last = {"id": lid, "evidence": []}, None
        for line in body.splitlines():
            if line.startswith("  - ") and last == "evidence":
                e["evidence"].append(line[4:])
            elif m := re.match(r"- ([a-z ]+):(.*)", line):
                last = m[1]
                if last != "evidence":
                    e[last] = m[2].strip()
        out.append(e)
    return out


def write(entries):
    blocks = []
    for e in entries:
        lines = [f"## {e['id']}"]
        for k in FIELDS:
            if k == "evidence":
                lines += ["- evidence:", *(f"  - {x}" for x in e["evidence"])]
            else:
                lines.append(f"- {k}: {e.get(k, '')}".rstrip())
        blocks.append("\n".join(lines))
    inbox_file().parent.mkdir(exist_ok=True)
    inbox_file().write_text(HEAD + "\n" + "\n\n".join(blocks) + ("\n" if blocks else ""), encoding="utf-8")


def find(entries, lid):
    e = next((x for x in entries if x["id"].upper() == lid.upper()), None)
    if not e:
        raise AgentError(f"No lesson {lid} in learning/inbox.md")
    return e


def strength(results, lowest_spend, min_spend):
    """Counted, not judged. One result is always a weak signal."""
    if results >= 4 and lowest_spend >= min_spend > 0:
        return "rule candidate"
    return "pattern" if results >= 2 else "weak signal"


def strength_text(e):
    n, low, need = int(e["results"]), float(e["lowest spend"] or 0), float(e["min spend"] or 0)
    s = strength(n, low, need)
    return f"{s} ({n} result{'s' * (n != 1)}; pattern = 2 to 3, rule candidate = 4+ each above €{need:g} spend)"


def propose(scope, source, kind, key, evidence, spend, min_spend, change_file, change_text):
    """Add a lesson to the inbox, or add the evidence to an open proposal with the same key. Returns (entry, new?)."""
    entries = read()
    same = next((e for e in entries if e["status"] == "proposed" and e["key"] == key and e["scope"] == scope), None)
    if same:
        if evidence in same["evidence"]:
            return same, False
        same["evidence"].append(evidence)
        same["results"] = str(int(same["results"]) + 1)
        same["lowest spend"] = f"{min(float(same['lowest spend'] or 0), spend):g}"
        same["strength"] = strength_text(same)
        write(entries)
        return same, False
    n = max([int(e["id"][1:]) for e in entries] + [0]) + 1
    e = {"id": f"L{n:03d}", "status": "proposed", "added": today().isoformat(), "expires": later(LIFE[kind]), "kind": kind, "scope": scope,
         "source": source, "key": key, "results": "1", "lowest spend": f"{spend:g}", "min spend": f"{min_spend:g}", "evidence": [evidence],
         "change file": change_file, "change text": change_text, "decided": "", "reason": ""}
    e["strength"] = strength_text(e)
    write(entries + [e])
    return e, True


def show(e):
    return "\n".join([f"## {e['id']}", *(f"- {k}: {e.get(k, '')}" if k != "evidence" else "- evidence:\n" + "\n".join(f"  - {x}" for x in e["evidence"]) for k in FIELDS)])


# ---------- from a result ----------

def pct(metrics, name, top, bottom):
    """A rate in %, typed directly (hook_rate=31%) or from two counts (views_3s / impressions)."""
    if name in metrics:
        v = client_number(metrics[name])
        return v * 100 if v <= 1 and "%" not in str(metrics[name]) else v
    if metrics.get(top) and metrics.get(bottom) and client_number(metrics[bottom]):
        return 100 * client_number(metrics[top]) / client_number(metrics[bottom])
    return None


def client_number(x):
    from agents.reviewer import number
    return number(x, True)


ALIASES = {"3s_views": "views_3s", "3s": "views_3s", "video_3s_views": "views_3s", "impr": "impressions", "thruplay": "thruplays", "hook": "hook_rate", "hold": "hold_rate"}


def facts(row):
    m = {ALIASES.get(k, k): v for k, v in row["metrics"].items()}
    return {"spend": client_number(m["spend"]) if "spend" in m else None, "impressions": client_number(m["impressions"]) if "impressions" in m else None,
            "hook_rate": pct(m, "hook_rate", "views_3s", "impressions"), "hold_rate": pct(m, "hold_rate", "thruplays", "views_3s")}


def differs(a, b):
    """What two ads of one job differ in: hook, opening visual, body."""
    out = ["hook"] if a.get("hook") != b.get("hook") else []
    sa, sb = a.get("shots", []), b.get("shots", [])
    if sa[:1] != sb[:1] and not out:
        out.append("opening visual")
    if sa[1:] != sb[1:]:
        out.append("body")
    return out


def thin(ad, f, metric, t):
    """What is missing before this ad's numbers can teach anything."""
    why = []
    if f["spend"] is None or f["spend"] < t["min_spend"]:
        why.append(f"needs €{t['min_spend']:g}+ spend" + (f" (ad {ad} has €{f['spend']:g})" if f["spend"] is not None else f" (add spend= for ad {ad})"))
    if f["impressions"] is None or f["impressions"] < t["min_impressions"]:
        why.append(f"needs {t['min_impressions']:,.0f}+ impressions" + (f" (ad {ad} has {f['impressions']:,.0f})" if f["impressions"] is not None else f" (add impressions= for ad {ad})"))
    if metric == "hook_rate" and f["hook_rate"] is None:
        why.append(f"add 3s views and impressions for hook rate (views_3s= impressions=, or hook_rate=) for ad {ad}")
    if metric == "hold_rate" and f["hold_rate"] is None:
        why.append(f"add thruplays and 3s views for hold rate (thruplays= views_3s=, or hold_rate=) for ad {ad}")
    return why


def thresholds(rules):
    """Minimum impressions, gap and spend for a lesson: the client's rules.json "learning" wins over DEFAULTS."""
    return {**DEFAULTS, **rules.get("learning", {}), "min_spend": float(rules["result_labels"]["loser_spend"])}


def from_result(p, row):
    """After a result is logged: compare with the sibling ads and propose a lesson, or say exactly what is missing."""
    if not p.job:
        return ["No lesson: lessons come only from jobs in jobs/<client>/<job>/, not from legacy projects."]
    cid = p.dir.parent.name
    rules = client.load(cid).rules
    t = thresholds(rules)
    ads = {v["id"].upper(): v for v in read_json(p.path("shotlist.json"), {"variants": []})["variants"]}
    me = row["variant"].upper()
    last = {}
    for line in p.path("results.jsonl").read_text(encoding="utf-8").splitlines() if p.path("results.jsonl").exists() else []:
        r = json.loads(line)
        last[r["variant"].upper()] = r
    clean = {k: d for k in ads if k != me and k in last and len(d := differs(ads[me], ads[k])) == 1}
    if not clean:
        others = [k for k in ads if k != me and len(differs(ads[me], ads[k])) == 1]
        why = [f"no sibling to compare: log a result for ad {' or '.join(others)} (differs from {me} in one thing only)" if others
               else f"no sibling ad in this job differs from {me} in one thing only"]
        return no_lesson(me, why)
    other = sorted(clean)[0]
    thing = clean[other][0]
    metric = "hook_rate" if thing in ("hook", "opening visual") else "hold_rate"
    mine, theirs = facts(row), facts(last[other])
    why = thin(me, mine, metric, t) + thin(other, theirs, metric, t)
    if why:
        return no_lesson(me, why)
    a, b = mine[metric], theirs[metric]
    if abs(a - b) / max(a, b) < t["min_gap"]:
        return no_lesson(me, [f"no clear difference: {metric.replace('_', ' ')} {a:.1f}% vs {b:.1f}% (needs {t['min_gap']:.0%} apart)"])
    (w, wf), (lo, lf) = sorted([(me, a), (other, b)], key=lambda x: -x[1])
    W, L = ads[w], ads[lo]
    name = metric.replace("_", " ")
    if thing == "hook" and W.get("hook_type") != L.get("hook_type"):
        key, what = f"{metric}|hook_type|{W['hook_type']}>{L['hook_type']}", f"{W['hook_type']} hooks"
        text = f"{W['hook_type'].capitalize()} hooks kept more viewers than {L['hook_type']} hooks ({name} {wf:.0f}% vs {lf:.0f}%). Test {W['hook_type']} hooks before {L['hook_type']} hooks, and keep testing."
    else:
        key = f"{metric}|{thing}|{W.get('hook') if thing == 'hook' else W['shots'][0]}>{L.get('hook') if thing == 'hook' else L['shots'][0]}"
        what = f"the {thing} of ad {w}"
        text = f"The {thing} of ad {w} kept more viewers than the {thing} of ad {lo} ({name} {wf:.0f}% vs {lf:.0f}%). Try it first in the next test."
    test = " TEST DATA." if "test" in (row.get("note", "") + last[other].get("note", "")).lower() else ""
    side = lambda ad, f: (f"ad {ad} \"{ads[ad].get('hook', '')}\" ({ads[ad].get('hook_type', '')}): {name} {f[metric]:.1f}%, "
                          f"spend €{f['spend']:g}, {f['impressions']:,.0f} impressions" + (f", hold rate {f['hold_rate']:.1f}%" if f["hold_rate"] is not None and metric != "hold_rate" else ""))
    ev = (f"{today().isoformat()}, {rel(p.dir)}, ad {w} vs {lo} (differ in the {thing} only).{test} "
          f"{side(w, mine if w == me else theirs)}; {side(lo, mine if lo == me else theirs)}. Sample: 1 comparison.")
    e, new = propose(f"client:{cid}", "results", "lesson", key, ev, min(mine["spend"], theirs["spend"]), t["min_spend"],
                     f"clients/{cid}/lessons.md", text)
    head = f"Proposed lesson {e['id']} in learning/inbox.md" if new else f"Added this result to {e['id']} in learning/inbox.md"
    return [f"{head} ({what}, {e['strength']}). Nothing changes until Runard approves it:", show(e)]


def no_lesson(ad, why):
    return [f"No lesson proposed for ad {ad}. The result is too thin or can't be compared:", *(f"- {x}" for x in why),
            "Logged in JOB.md and results.jsonl only."]


# ---------- decisions ----------

def general_skill(f):
    """A general skill's SKILL.md, or None. Skills named after a client are that client's."""
    f = Path(f).resolve()
    skills = (ROOT / ".claude" / "skills").resolve()
    clients = {d.name for d in (ROOT / "clients").iterdir() if d.is_dir()}
    ok = f.name == "SKILL.md" and f.parent.parent == skills and f.parent.name not in clients and f.exists()
    return f if ok else None


def client_names():
    out = set()
    for d in (ROOT / "clients").iterdir():
        if (d / "rules.json").exists():
            r = json.loads((d / "rules.json").read_text(encoding="utf-8-sig"))
            out |= {r.get("id", d.name), r.get("name", d.name), r.get("approver", "")}
    return {x for x in out if x}


def leak_check(text):
    found = client.leaks(text) + [n for n in client_names() if re.search(rf"\b{re.escape(n)}\b", text, re.I)]
    if found:
        raise AgentError(f"Refused: a general lesson may not name a client, person or claim. Found: {', '.join(sorted(set(found)))}")


def backup(f):
    d = ROOT / "learning" / "backups"
    d.mkdir(parents=True, exist_ok=True)
    if f.exists():
        shutil.copy2(f, d / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{rel(f).replace('/', '_')}")


def changelog(lid, action, f, reason):
    c = ROOT / "CHANGELOG.md"
    text = c.read_text(encoding="utf-8") if c.exists() else CHANGES
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    line = f"| {today().isoformat()} | {lid} | {action} | {f} | {cell(reason)} | Runard |"
    c.write_text(text.rstrip("\n") + "\n" + line + "\n", encoding="utf-8")
    return line


def need_reason(reason):
    if not (reason or "").strip():
        raise AgentError('Give Runard\'s reason: --reason "..."')


def target(e, general, to):
    """Where an approved lesson may go. Client scope: only that client's lessons.md. General: only a general skill, and only when Runard said so."""
    scope = e["scope"]
    if scope.startswith("client:") and not general:
        cid = scope.split(":", 1)[1]
        want = (ROOT / "clients" / cid / "lessons.md").resolve()
        f = (ROOT / (to or e["change file"])).resolve()
        if f != want:
            raise AgentError(f"Refused: {e['id']} is for {scope}, so it can only go into clients/{cid}/lessons.md. "
                             "To make it general, Runard must say so: add --general and --to .claude/skills/<skill>/SKILL.md (the text may not name a client)")
        return f, scope
    f = general_skill(ROOT / (to or e["change file"]))
    if not f:
        raise AgentError("Refused: a general lesson goes only into a general skill: --to .claude/skills/<skill>/SKILL.md")
    leak_check(e["change text"])
    return f, "general"


def approve(lid, reason, general=False, to=None):
    need_reason(reason)
    entries = read()
    e = find(entries, lid)
    if e["status"] != "proposed":
        raise AgentError(f"{e['id']} is {e['status']}. Only a proposed lesson can be approved" + (" (renew it first)" if e["status"] == "expired" else ""))
    f, scope = target(e, general, to)
    backup(f)
    expires = later(LIFE[e.get("kind") or "lesson"])
    text = f.read_text(encoding="utf-8-sig") if f.exists() else ""
    if scope == "general":
        line = f"- {e['id']} (approved {today().isoformat()}, expires {expires}): {e['change text']}"
        text = text.rstrip("\n") + ("\n\n## Lessons\n" if "\n## Lessons\n" not in text else "\n") + line + "\n"
    else:
        cell = lambda s: s.replace("|", "/")
        row = f"| {e['id']} | {today().isoformat()} | {expires} | approved | {cell(e['change text'])} | {cell(e['strength'])}. {cell(' / '.join(e['evidence']))} |"
        text = text.rstrip("\n") + "\n" + row + "\n"
    f.write_text(text, encoding="utf-8")
    e.update(status="approved", scope=scope, expires=expires, decided=today().isoformat(), reason=reason, **{"change file": rel(f)})
    write(entries)
    return [f"Approved {e['id']} into {rel(f)} (backup in learning/backups/).", changelog(e["id"], "approved", rel(f), reason)]


def reject(lid, reason):
    need_reason(reason)
    entries = read()
    e = find(entries, lid)
    if e["status"] not in ("proposed", "expired"):
        raise AgentError(f"{e['id']} is {e['status']}. Use retire for an approved lesson")
    e.update(status="rejected", decided=today().isoformat(), reason=reason)
    write(entries)
    return [f"Rejected {e['id']}. It stays in the inbox as rejected; no client file or skill changed."]


def edit_target(e, change):
    """Change the status or expiry of an approved lesson where it lives, with a backup."""
    f = ROOT / e["change file"]
    backup(f)
    text = f.read_text(encoding="utf-8")
    if f.name == "lessons.md":
        new = re.sub(rf"^\| {e['id']} \| ([\d-]+) \| ([\d-]+) \| (\w+) \|", lambda m: change("row", m), text, flags=re.M)
    else:
        new = re.sub(rf"^- {e['id']} \((\w+) ([\d-]+), expires ([\d-]+)\): ", lambda m: change("skill", m), text, flags=re.M)
    if new == text:
        raise AgentError(f"Couldn't find {e['id']} in {e['change file']}. Nothing changed")
    f.write_text(new, encoding="utf-8")


def retire(lid, reason):
    need_reason(reason)
    entries = read()
    e = find(entries, lid)
    if e["status"] != "approved":
        raise AgentError(f"{e['id']} is {e['status']}. Only an approved lesson can be retired")
    d = today().isoformat()
    edit_target(e, lambda kind, m: f"| {e['id']} | {m[1]} | {m[2]} | retired |" if kind == "row" else f"- {e['id']} (retired {d}, expires {m[3]}): ")
    e.update(status="retired", decided=d, reason=reason)
    write(entries)
    return [f"Retired {e['id']} in {e['change file']}. The text stays, marked retired.", changelog(e["id"], "retired", e["change file"], reason)]


def renew(lid, reason):
    """Runard checked it still holds: a new expiry date. An expired proposal goes back to proposed."""
    need_reason(reason)
    entries = read()
    e = find(entries, lid)
    new = later(LIFE[e.get("kind") or "lesson"])
    if e["status"] == "expired":
        e.update(status="proposed", expires=new, reason=reason)
        write(entries)
        return [f"{e['id']} is proposed again, expires {new}."]
    if e["status"] != "approved":
        raise AgentError(f"{e['id']} is {e['status']}. Only approved or expired lessons can be renewed")
    edit_target(e, lambda kind, m: f"| {e['id']} | {m[1]} | {new} | {m[3]} |" if kind == "row" else f"- {e['id']} ({m[1]} {m[2]}, expires {new}): ")
    e.update(expires=new, reason=reason)
    write(entries)
    return [f"Renewed {e['id']} until {new} in {e['change file']}.", changelog(e["id"], f"renewed to {new}", e["change file"], reason)]


def add(scope, source, kind, evidence, text, to=None):
    """A lesson from feedback or research. It waits in the inbox like any other."""
    if source not in ("feedback", "results", "research") or kind not in LIFE:
        raise AgentError(f"source is feedback, results or research; kind is {', '.join(LIFE)}")
    if scope.startswith("client:"):
        cid = scope.split(":", 1)[1]
        if not (ROOT / "clients" / cid / "rules.json").exists():
            raise AgentError(f"No client folder clients/{cid}/")
        to, spend = f"clients/{cid}/lessons.md", float(client.load(cid).rules["result_labels"]["loser_spend"])
    elif scope == "general":
        if not to or not general_skill(ROOT / to):
            raise AgentError("A general lesson needs --to .claude/skills/<skill>/SKILL.md")
        leak_check(text + " " + evidence)
        spend = 0
    else:
        raise AgentError("scope is client:<id> or general")
    e, _ = propose(scope, source, kind, f"{source}|{text}", f"{today().isoformat()}, {evidence}", 0, spend, to, text)
    return [f"Proposed {e['id']} in learning/inbox.md. Nothing changes until Runard approves it:", show(e)]


# ---------- what applies, and what is old ----------

def applies(client_id, clients=None):
    """The lessons one job may use: its own client's approved ones and approved general ones. Never another client's."""
    out = [f"{x['id']} (client, expires {x['expires']}): {x['text']}" for x in client.lessons(client_id, clients or ROOT / "clients")]
    return out + [f"{e['id']} (general, in {e['change file']}, expires {e['expires']}): {e['change text']}" for e in read() if e["status"] == "approved" and e["scope"] == "general"]


def sweep():
    """Proposals past expiry become 'expired' in the inbox. Approved lessons and skills past their date are listed to renew or retire. Nothing is deleted."""
    now, out = today().isoformat(), []
    entries = read()
    for e in entries:
        if e["status"] == "proposed" and e["expires"] and e["expires"] < now:
            e["status"] = "expired"
            out.append(f"EXPIRED in inbox: {e['id']} (expired {e['expires']}). Renew or reject it: lessons renew|reject {e['id']} --reason \"...\"")
    write(entries)
    for f in sorted((ROOT / "clients").glob("*/lessons.md")):
        for lid, _, exp, status in LESSON_ROW.findall(f.read_text(encoding="utf-8")):
            if status == "approved" and exp < now:
                out.append(f"NEEDS RENEW OR RETIRE: {lid} in {rel(f)} expired {exp}")
    for f in sorted((ROOT / ".claude" / "skills").glob("*/**/*.md")):
        text = f.read_text(encoding="utf-8")
        for lid, status, _, exp in SKILL_LESSON.findall(text):
            if status == "approved" and exp < now:
                out.append(f"NEEDS RENEW OR RETIRE: {lid} in {rel(f)} expired {exp}")
        if (m := re.search(r"Review by: (\d{4}-\d\d-\d\d)", text)) and m[1] < now:
            out.append(f"NEEDS REVIEW: {rel(f)} was due for review on {m[1]}. Recheck its facts, then update the date")
    return out or ["Nothing has expired."]


def listing():
    entries, now = read(), today().isoformat()
    if not entries:
        return ["The inbox is empty."]
    out = []
    for e in entries:
        flag = " EXPIRED, run lessons sweep" if e["status"] == "proposed" and e["expires"] < now else ""
        out.append(f"{e['id']} [{e['status']}{flag}] {e['scope']}, {e['source']}, {e['strength'].split(' (')[0]}, expires {e['expires']}: {e['change text']}")
    return out
