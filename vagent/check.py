"""agent.py check: are a job's files complete, and is it safe to export as final? Plain code, no Claude.

A final needs every spoken line word for word in claims.json, approved by a person. The code can't tell a claim from a
normal sentence, so it asks for all of them.
"""
import datetime
import hashlib
import json
import re

from agents import editor, visual
from . import client, media, review
from .core import CLIENT, ROOT, AgentError, read_json

TEMPLATE = ROOT / "templates" / "job"
LEGACY_BRIEF = ("brand", "product", "audience", "platform", "length", "formats", "variants")
STATUSES = ("needs review", "approved", "banned")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
TIME = re.compile(r"\d+:\d\d(\.\d+)?-\d+:\d\d(\.\d+)?")
# text about the work, where a banned phrase can be quoted in order to avoid it
NOT_COPY = {"JOB.md", "STATUS.md", "fixes.md", "review.md", "report.md"}
EMPTY = (None, "", [], "...")


def wording_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def blank(x):
    return x in EMPTY or isinstance(x, str) and (not x.strip(" .") or bool(re.fullmatch(r"<.*>", x.strip())))


def missing(thing, keys, where):
    if not isinstance(thing, dict):
        return [f"{where}: should be a set of fields"]
    return [f"{where}: required field '{k}' is missing or empty" for k in keys if blank(thing.get(k))]


def check_brief(p):
    b = p.brief
    if not p.job:
        return [] if p.old else missing(b, LEGACY_BRIEF, "brief.json")
    rows = re.findall(r"^(\w+):(.*)$", (TEMPLATE / "brief.yaml").read_text(encoding="utf-8"), re.M)
    bad = missing(b, [k for k, rest in rows if "optional" not in rest], "brief.yaml")
    if b["brand"] and b["brand"] != p.dir.parent.name:
        bad.append(f"brief.yaml: client is {b['brand']}, but the job is in jobs/{p.dir.parent.name}/")
    if not blank(b.get("edit_path")) and str(b["edit_path"]) not in ("A", "B"):
        bad.append("brief.yaml: edit_path must be A (KapeCut) or B (CapCut)")
    if not blank(b.get("length")) and (type(b["length"]) is not int or b["length"] < 1):
        bad.append("brief.yaml: length must be a whole number of seconds")
    ratios = b["formats"] if isinstance(b["formats"], list) else [b["formats"]]
    return bad + [f"brief.yaml: ratio {r} is not one of {', '.join(media.SIZES)}. Put quotes around it, like \"9:16\"" for r in ratios if r not in media.SIZES]


def check_shotlist(p, rules):
    """The lines, the clips on them, and the edit plan: variants, the order of the lines in each ad."""
    d, f = read_json(p.path("shotlist.json")), "shotlist.json"
    if d is None:
        return []
    bad = missing(d, ["length", "variants", "shots"], f)
    if bad:
        return bad
    for part, keys in (("shots", ["id", "beat", "line"] + ([] if p.old else ["clips"])), ("variants", ["id", "hook", "hook_type", "angle", "shots"])):
        for i, x in enumerate(d[part], 1):
            bad += missing(x, keys, f"{f}: {part} #{i}")
    if bad:
        return bad
    names = [s["id"] for s in d["shots"]], [v["id"] for v in d["variants"]], [c.get("id") for s in d["shots"] for c in visual.clips_of(s)]
    for ids in names:
        bad += [f"{f}: '{x}' can't be a name. Use letters, numbers, - and _" for x in ids if not ID.fullmatch(str(x))]
        bad += [f"{f}: the name '{x}' is used twice" for x in sorted({str(x) for x in ids if ids.count(x) > 1})]
    bad += [f"{f}: edit plan of ad {v['id']} uses line {i}, which isn't in shots" for v in d["variants"] for i in v["shots"] if i not in names[0]]
    for s in [] if p.old else d["shots"]:
        for c in s["clips"]:
            where = f"{f}: clip {c.get('id')}"
            gaps = missing(c, ["id", "kind", "source", "visual"], where)
            bad += gaps
            if gaps:
                continue
            if c["kind"] not in rules["shot_kinds"] or c["source"] not in visual.SOURCES:
                bad.append(f"{where}: kind must be one of {', '.join(rules['shot_kinds'])} and source one of {', '.join(visual.SOURCES)}")
            if c["kind"] in ("talking", "result") and c["source"] != "real":
                bad.append(f"{where}: a {c['kind']} shot must be real footage")
            if c["kind"] == "talking" and c["id"] != f"{s['id']}-talk":
                bad.append(f"{where}: a talking clip must be called {s['id']}-talk")
    return bad


def check_claims(p, final):
    d, f = read_json(p.path("claims.json")), "claims.json"
    lines = read_json(p.path("shotlist.json"), {}).get("shots", [])
    if d is None:
        return [f"{f} is missing. Every claim has to be listed" + (" and approved before a final export" if final else "")] if final or p.job and lines else []
    rows = d.get("claims") if isinstance(d, dict) else None
    if not isinstance(rows, list):
        return [f"{f}: required field 'claims' is missing"]
    bad, ok = [], set()
    for i, c in enumerate(rows, 1):
        gaps = missing(c, ["claim", "english", "type", "status", "source"], f"{f}: claim #{i}")
        bad += gaps
        if gaps:
            continue
        name = f"\"{c['claim']}\" ({c['english']})"
        if c["status"] not in STATUSES:
            bad.append(f"{f}: {name} has status '{c['status']}'. Use {', '.join(STATUSES)}")
        elif c["status"] == "approved":
            if blank(c.get("approved_by")):
                bad.append(f"{f}: {name} says approved, but approved_by is empty")
            elif c.get("approved_wording_hash") != wording_hash(c["claim"]):
                bad.append(f"{f}: WORDING CHANGED: {name} is not the exact wording {c['approved_by']} approved. Set it back to needs review")
            else:
                ok.add(c["claim"])
        elif final and c["status"] != "banned":
            bad.append(f"FINAL BLOCKED: claim {name} has status '{c['status']}', not 'approved'")
    if final:
        listed = {c.get("claim") for c in rows if isinstance(c, dict)}
        bad += [f"FINAL BLOCKED: spoken line {s.get('id')} \"{s['line']}\" ({s.get('en', '')}) is not word for word in {f}"
                for s in lines if isinstance(s, dict) and s.get("line") and s["line"] not in ok and s["line"] not in listed]
        if not lines:
            bad.append("FINAL BLOCKED: there is no shotlist.json with the spoken lines")
    return bad


def check_footage(p):
    d, f = read_json(p.path("clips.json")), "clips.json"
    if d is None:
        return []
    bad = missing(d, ["clips"], f)
    for i, c in enumerate([] if bad else d["clips"], 1):
        gaps = missing(c, ["file", "duration", "shots"], f"{f}: clip #{i}")
        bad += gaps
        for n, s in enumerate([] if gaps else c["shots"], 1):
            where = f"{f}: {c['file']} shot {n}"
            holes = missing(s, ["in", "out", "frames"], where)
            bad += holes or ([] if 0 <= s["in"] < s["out"] <= c["duration"] + 0.1 else [f"{where}: in and out don't fit the clip"])
        if not gaps and not p.path(c["file"]).exists():
            bad.append(f"{f}: {c['file']} is not there anymore")
    return bad


AI = re.compile(r"\bAI\b|\b(Higgsfield|Kling|HeyGen|ElevenLabs|Nano Banana|Seedance)\b")
HOW = ("camera", "distance", "movement", "takes")


def card_problems(text):
    """What a NEEDED CLIP card lacks. The card ends at the first empty line."""
    head, closed, rest = text.partition("]")
    rest = rest.split("\n\n")[0]
    fields = [x.strip() for x in head.split("|")]
    if not closed:
        return ["the card is cut off, there is no closing ]"]
    fields += [""] * (6 - len(fields))
    n = fields[0].split()[0] if fields[0] else ""
    row = lambda k: (m := re.search(rf"^{k}[^:\n]*:[ \t]*(.*)$", rest, re.M)) and m[1].strip()
    how, where, back, label = row("How to film it") or "", row("Where to source it"), row("Fallback"), row("AI label")
    good = {"number": re.fullmatch(r"#\d+", n), "time": TIME.fullmatch(fields[1]), "what to film": not blank(fields[2]), "format (ratio)": re.search(r"\d+:\d+", fields[3]),
            "light": not blank(fields[4]), "purpose": fields[5].lower().startswith("purpose:") and not blank(fields[5][8:]),
            **{k: re.search(rf"\b{k}:[ \t]*[^;\s]", how, re.I) for k in HOW},
            "Where to source it": not blank(where), "Fallback (numbered, 1. first)": back and re.match(r"1\.\s*\S", back), "AI label": not blank(label)}
    bad = [f"missing {', '.join(k for k, v in good.items() if not v)}"] if not all(good.values()) else []
    if label and AI.search(f"{where} {back}") and not (re.search(r"\blikely\b", label, re.I) and "Runard" in label):
        bad.append("an option uses AI, so the AI label line must say whether a label is likely needed, and that Runard makes the final call")
    return bad


def check_cards(p):
    """NEEDED CLIP cards: 6 parts between the brackets, then how to film it (camera, distance, movement, takes), where to source it, numbered fallbacks and an AI label line."""
    bad = []
    for f in [*sorted(p.dir.glob("*.md")), *sorted(p.dir.glob("pack/*.md"))]:
        for part in f.read_text(encoding="utf-8-sig").split("[NEEDED CLIP")[1:]:
            n = part.split("|")[0].split()
            where = f"{f.relative_to(p.dir).as_posix()}: NEEDED CLIP {n[0] if n else '(no number)'}"
            bad += [f"{where}: {x}" for x in card_problems(part)]
    return bad


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (dict, list)):
        for v in x.values() if isinstance(x, dict) else x:
            yield from strings(v)


def texts(p):
    """(file, text) for everything people wrote or that ends up in the ad."""
    yield from (("brief", t) for t in strings(p.brief))
    for f in ("shotlist.json", "prompts.json", "clips.json", "refs.json"):
        yield from ((f, t) for t in strings(read_json(p.path(f), {})))
    claims = read_json(p.path("claims.json"), {})
    for c in claims.get("claims", []) if isinstance(claims, dict) else []:
        if isinstance(c, dict) and c.get("status") != "banned":
            yield from (("claims.json", t) for t in strings(c))
    for f in sorted(x for k in ("*.md", "*.txt", "pack/*.md", "pack/*.txt") for x in p.dir.glob(k)):
        yield from ((f.relative_to(p.dir).as_posix(), t) for t in f.read_text(encoding="utf-8-sig").splitlines())
    for f in sorted(x for k in ("captions/*.srt", "pack/*.srt", "renders/*/*.srt") for x in p.dir.glob(k)):  # a phrase can run over several captions
        yield f.relative_to(p.dir).as_posix(), " ".join(t for t in f.read_text(encoding="utf-8-sig").splitlines() if t and "-->" not in t and not t.isdigit())
    for d in sorted(p.dir.glob("renders/*/")):  # captions changed in KapeCut
        scenes = sorted(d.glob("scene-*.html"), key=lambda f: (len(f.name), f.name))
        found = [re.search(r"const CAPTIONS = (\[.*\]) //", f.read_text(encoding="utf-8")) for f in scenes]
        said = [t for m in found if m for t in strings(json.loads(m[1]))]
        yield f"renders/{d.name} (KapeCut)", " ".join(t for i, t in enumerate(said) if not i or t != said[i - 1])


def check_banned(p, c):
    """The client's banned patterns, the banned rows of its claims.md, and the banned rows of claims.json."""
    f = c.dir / "claims.md"
    words = [m[1] for row in (f.read_text(encoding="utf-8-sig").splitlines() if f.exists() else []) if "| banned |" in row and (m := re.match(r'\| "([^"]+)"', row))]
    mine = read_json(p.path("claims.json"), {})
    words += [x["claim"] for x in (mine.get("claims") or [] if isinstance(mine, dict) else []) if isinstance(x, dict) and x.get("status") == "banned" and not blank(x.get("claim"))]
    pattern = re.compile("|".join([*c.rules.get("banned_patterns", []), *map(re.escape, words)]) or r"(?!)", re.I)
    return list(dict.fromkeys(f"BANNED CLAIM in {where}: \"{m[0]}\"" for where, t in texts(p) if where not in NOT_COPY | {"refs.json"} for m in pattern.finditer(t)))


def check_leak(p, c):
    """Names and products of other clients."""
    bad = []
    for d in sorted(x for x in client.CLIENTS.iterdir() if x.is_dir() and x.name != c.id):
        r = read_json(d / "rules.json", {})
        terms = {d.name, r.get("name"), r.get("brief", {}).get("product"), *(f.stem for f in d.glob("products/*.md"))} - {None, ""}
        pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(t).replace(r"\-", "[- ]") for t in sorted(terms, key=len, reverse=True)) + r")(?!\w)", re.I)
        bad += [f"CLIENT LEAK in {where}: \"{m[0]}\" belongs to client {d.name}" for where, t in texts(p) if where not in NOT_COPY for m in pattern.finditer(t)]
    return list(dict.fromkeys(bad))


def is_final(p):
    """Delivery has started (Step 7 or 8 in JOB.md), or the last render was a final one."""
    f = p.path("JOB.md")
    return bool(re.search(r"^Step:\s*[78]\b", f.read_text(encoding="utf-8-sig"), re.M) if f.exists() else None) or bool(read_json(p.path("renders/index.json"), {}).get("final"))


def client_of(p):
    name = p.brief.get("brand") if p.job else CLIENT.id
    if blank(name) or not ID.fullmatch(str(name)) or not (client.CLIENTS / name / "rules.json").exists():
        raise AgentError(f"brief.yaml: required field 'client' is missing or empty, or there is no clients/{name or '<client>'}/rules.json")
    return client.load(name)


def files_ok(p):
    """The part every tool needs before it builds something."""
    bad = check_brief(p) + check_shotlist(p, client_of(p).rules)
    if bad or not p.path("shotlist.json").exists():
        raise AgentError("\n  ".join(bad) or f"{p.name} has no shotlist.json yet")


def problems(p, final=False):
    """(failures, notes)"""
    c = client_of(p)
    final = final or is_final(p)
    plan = check_shotlist(p, c.rules)
    bad = check_brief(p) + plan + check_claims(p, final) + check_footage(p) + check_cards(p) + check_banned(p, c) + check_leak(p, c) + (review.check(p) if p.job else [])
    if not plan and p.path("renders/index.json").exists():
        bad += editor.check(p)
    notes = visual.check_shots(p) if not plan and p.path("shotlist.json").exists() and c.id == CLIENT.id else []
    if final and p.job and not p.path("review.json").exists():
        notes.append("Not independently reviewed: there is no review.json")
    today = datetime.date.today().isoformat()
    notes += [f"Reference {r['file']} expired on {r['expires']}" for r in read_json(p.path("refs.json"), {}).get("refs", []) if r.get("expires", today) < today]
    return bad, notes
