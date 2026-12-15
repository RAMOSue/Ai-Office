"""Manager: turns the brief into a plan, checks everyone's work, reports back to you and writes the ClickUp text."""
import json
import re

from vagent.core import PROJECTS, read_json, team, TITLES
from vagent.providers import claude, elevenlabs, higgsfield

LENGTHS = (15, 30, 60)
STAGES = ["Trigger", "Exploration", "Evaluation", "Purchase"]
MIX = dict(zip(STAGES, (2, 3, 3, 2)))  # per 10 concepts
STYLES = ["VSL", "UGC", "ANIM", "BROLL", "DEMO", "FOUNDER", "MEME", "STATIC"]
DESTINATIONS = ["OP", "PDP", "ADV", "LIS"]
CHOICES = {"stage": STAGES, "who": ["me now", "future me"], "style": STYLES, "destination": DESTINATIONS, "bucket": ["proven", "new"], "source": ["Carlos", "Thomas"]}
# what the brief can say about a concept. The Strategist may suggest the ones in CARD, marked as a suggestion.
CARD = {"insight": "Customer insight", "stage": "TEEP stage", "who": "Talks to", "emotion": "Emotion", "page": "Landing page", "style": "Style",
        "destination": "Destination", "bucket": "Proven or new"}
FIELDS = ("concept", "title", "source", *CARD, "audience", "offer", "platform", "facts")
OLD_FIELDS = ("product", "audience", "offer", "platform", "facts")
BASE = {"brand": "supplend", "product": "Supplend Nagelverzorgingspen", "market": "Netherlands and Belgium", "language": "Dutch"}
DEFAULT = {"audience": "people over 45 with kalknagels, tired of trying things", "platform": "Meta",
           "offer": "365 dagen geld terug. Product page: 1 pen €19,99, 3 pens €39,98 (2+1), 5 pens €59,97 (3+2). Checked 3 Dec 2026, recheck first"}

BRIEF_SCHEMA = {"type": "object", "additionalProperties": False, "required": [*FIELDS, "length", "variants"], "properties": {
    **{k: {"type": "string", **({"enum": ["", *CHOICES[k]]} if k in CHOICES else {})} for k in FIELDS},
    "length": {"type": "integer", "enum": [0, *LENGTHS]}, "variants": {"type": "integer"}}}
BRIEF_RULES = ("The product is always the Supplend pen. concept = the concept number, like C012, only if they wrote one. title = the idea in a few words. "
               "source = Carlos or Thomas only when the message says the brief or script is theirs. insight = the customer's own words, if given. "
               "stage = TEEP stage. who = me now or future me. page = landing page. bucket = proven or new. facts = extra facts, rules or wishes they gave. "
               "length = the closest of 15, 30 and 60. variants = how many hooks they asked for. Empty string (or 0) for anything they didn't say.")


def parse_brief(text):
    """Reads a brief without Claude: "C012, the pedicure gave up on me, 30s", or labels like stage: Trigger, page: ..."""
    out = {k: "" for k in FIELDS} | {"length": 0, "variants": 0}
    names = {"proof": "facts", "landing page": "page", "teep": "stage", "teep stage": "stage", "hook count": "variants"}
    parts = re.split(r"\b(landing page|teep stage|teep|proof|length|" + "|".join(k for k in FIELDS if k != "concept") + r")\s*[:=]\s*", text, flags=re.I)
    for k, v in zip(parts[1::2], parts[2::2]):
        k, v = names.get(k.lower(), k.lower()), v.strip(" ,.;\n").split("\n")[0]
        v = re.sub(r"([,.;]\s*\d+\s*(s|sec\w*|hooks?|variants?|versions?|ads))+$", "", v, flags=re.I).strip(" ,.;")
        if k in CHOICES:  # "Trigger. Show the nail first" is still Trigger
            v = re.split(r"[.,;]", v)[0].strip()
        if k in out and k != "length" and v:
            out[k] = next((c for c in CHOICES[k] if c.lower() == v.lower()), "") if k in CHOICES else v
    m = re.search(r"\bC\d{3,4}\b", text)
    out["concept"] = m[0] if m else ""
    m = re.search(r"\b(\d{2})\s*[- ]?(?:s|sec|secs|seconds?|seconden)\b", text, re.I) or re.search(r"length\s*[:=]\s*(\d{2})\b", text, re.I)
    if m:
        out["length"] = min(LENGTHS, key=lambda x: abs(x - int(m[1])))
    m = re.search(r"\b(\d{1,2})\s+(?:different\s+)?(?:hooks?|variants?|versions?|ads)\b", text, re.I)
    if m:
        out["variants"] = int(m[1])
    keep = []
    for part in re.split(r"[,;\n]|\s-\s|\.\s", parts[0]):
        part = re.sub(r"(\bconcept:?\s*)?\bC\d{3,4}\b", "", part, flags=re.I).strip(" .-:")
        stage = next((s for s in STAGES if s.lower() == part.lower()), "")
        if stage:
            out["stage"] = out["stage"] or stage
        elif re.fullmatch(r"meta|facebook|instagram|tiktok|reels?", part, re.I):
            out["platform"] = out["platform"] or part
        elif part and not re.fullmatch(r"(\d+\s*(s|sec\w*|hooks?|variants?|versions?|ads))", part, re.I):
            keep.append(part)
    out["title"] = out["title"] or (keep[0][:80] if keep else "")
    if len(keep) > 1 and not out["facts"]:
        out["facts"] = ". ".join(keep[1:])
    return out


def read_brief(p, text):
    if claude.mode(p.demo) == "placeholder" or (re.search(r"\bC\d{3,4}\b", text) and len(text) < 120 and "\n" not in text):  # simple enough to read without Claude
        return parse_brief(text)
    r = p.ask("manager", f"Pull the ad brief out of Runard's message. Copy what it says, don't add to it. {BRIEF_RULES}\n\n<message>\n{text}\n</message>", BRIEF_SCHEMA)
    if r["concept"] and r["concept"].lower() not in text.lower():
        r["concept"] = ""  # a concept number is never made up
    return r


def make_brief(p, text, options=None, parsed=None):
    """First step of a run: brief.json."""
    b = parsed or read_brief(p, text)
    b = {k: str(b.get(k) or "").strip() for k in FIELDS} | {"length": b.get("length") or 0, "variants": b.get("variants") or 0}
    b.update({k: v for k, v in (options or {}).items() if v})
    b["concept"] = b["concept"].upper() if re.fullmatch(r"C\d{3,4}", b["concept"], re.I) else ""
    for k, v in DEFAULT.items():
        b[k] = b[k] or v
    assumed = [] if b["length"] else [f"length: {p.cfg['length']}s"]
    b["length"] = min(LENGTHS, key=lambda x: abs(x - (b["length"] or p.cfg["length"])))
    b["title"] = b["title"] or "Untitled"
    b.update(BASE, request=text, assumed=assumed, variants=max(1, min(10, b["variants"] or p.cfg["variants"])), formats=p.cfg["formats"], demo=p.demo, frame_link="")
    return b


def card(p):
    """The concept's fields: from the brief, else the Strategist's suggestion in strategy.md. {key: (value, suggested)}"""
    b, f = p.brief, p.path("strategy.md")
    text = f.read_text(encoding="utf-8-sig") if f.exists() else ""
    out = {}
    for k, label in CARD.items():
        m = re.search(rf"^- {label}: (.*?)\s*(\(suggestion\))?\s*$", text, re.M)
        out[k] = (b[k], False) if b.get(k) else (m[1], bool(m[2])) if m else ("", False)
    return out


def stage(p):
    return card(p)["stage"][0] or "Exploration"


def mix(p=None):
    """How the live concepts so far are spread. One line for people, also read by the Strategist."""
    seen = {}
    from vagent.core import Project
    for d in sorted(PROJECTS.iterdir()) if PROJECTS.exists() else []:
        b = read_json(d / "brief.json", {}) if (d / "brief.json").exists() else {}
        if b.get("brand") and not b.get("demo") and not (p and d.name == p.name):
            c = card(Project(d.name))
            seen[b.get("concept") or d.name] = (c["stage"][0], c["bucket"][0])
    n = len(seen)
    count = lambda i, v: sum(x[i] == v for x in seen.values())
    return (f"{n} other live concept{'s' * (n != 1)} so far: " + ", ".join(f"{count(0, s)} {s}" for s in STAGES) + f" (plan per 10: {', '.join(f'{v} {k}' for k, v in MIX.items())}). "
            f"{count(1, 'proven')} proven, {count(1, 'new')} new (plan: 70/30).")


def plan(p, feedback=""):
    b, n = p.brief, team()
    has = lambda ok, yes, no: yes if ok and not p.demo else no
    if p.old:
        return f"{b['length']}s ad from before the Supplend rebuild"
    p.write("plan.md", f"""# Plan: {b['concept'] or 'no concept number'} - {b['title']}

- Brief from: {b['source'] or 'Runard'}
""" + "\n".join(f"- {label}: {b[k] or 'not given, the Strategist suggests one'}" for k, label in CARD.items()) + f"""
- Audience: {b['audience']}
- Offer: {b['offer']}
- Platform: {b['platform']}, {b['market']}, in {b['language']}
- Length: {b['length']}s, {b['variants']} hooks on one body
- Formats: {', '.join(b['formats'])}
- Extra facts and wishes: {b['facts'] or 'none'}
- I assumed: {', '.join(b['assumed']) or 'nothing'}

## Who does what
1. {n['strategist']} (Strategist): strategy.md
2. {n['hookwriter']} (Hook Writer): hooks.md
3. {n['scriptwriter']} (Scriptwriter): scripts.md, Dutch with English beside it
4. {n['visual']} (Visual Director): shots.md, shotlist.json and prompts.json
5. You: make and approve the AI stills, drop in real footage, OK the credits. Over the limit, Carlos decides.
6. {n['audio']} (Audio Producer): Dutch voice, soft music, pen click
7. {n['visual']}: the clips
8. {n['editor']} (Editor): captions, mix, exports, KapeCut
9. {n['reviewer']} (Performance Reviewer): qa.md and scores

## Tools this run
- Writing: {'Claude' if claude.mode(p.demo) != 'placeholder' else 'templates (no Claude)'}
- Voice: {has(elevenlabs.ready() and p.cfg['elevenlabs_voice_id'], 'ElevenLabs', 'free Dutch stand-in voice')}
- Animating approved stills: {has(higgsfield.ready(), 'Higgsfield Kling 3.0', 'by hand in Higgsfield')}""")
    return f"{b['length']}s {b['platform']} ad, {b['variants']} hooks on one body"


def ai_check(p, agent, files):
    """A second look by Claude at written work. Returns a list of problems."""
    b = p.brief
    files = (["hooks.md"] if agent == "scriptwriter" else []) + files
    work = "\n\n".join(f"<{f}>\n{p.path(f).read_text(encoding='utf-8')}\n</{f}>" for f in files)
    r = p.ask("manager", f"Check this work from the {TITLES[agent]} against the brief and the brand rules.\n\n<brief>\n{brief_text(p)}\n</brief>\n\n{work}\n\n"
              "ok = good enough to use. feedback = what to change, empty when ok. Only send back real problems in the writing. How many hooks are ticked, how many ads there are, "
              "the hooks next to a script, the fixed layout of the files and the list of shots are already settled. carlos = one thing only Carlos can decide, such as a claim you are unsure about, in one short sentence. "
              "Empty when there is nothing new. Suggestions and a missing concept number are already flagged."
              + (f" This brief came from {b['source']}: if the brief itself breaks a rule, name that in carlos and don't ask for it to be rewritten." if b["source"] else ""),
              {"type": "object", "additionalProperties": False, "required": ["ok", "feedback", "carlos"],
               "properties": {"ok": {"type": "boolean"}, "feedback": {"type": "string"}, "carlos": {"type": "string"}}})
    p.for_carlos = r["carlos"].strip()
    return [] if r["ok"] else [r["feedback"]]


def brief_text(p):
    b = p.brief
    d = {k: b.get(k) for k in (*(OLD_FIELDS if p.old else FIELDS), "length")}
    if not p.old:
        d["message"] = b["request"]
        c = card(p)
        d["suggested_by_strategist"] = {k: v for k, (v, s) in c.items() if s}
    return json.dumps(d, ensure_ascii=False, indent=1)


def report(p, feedback=""):
    """The end of a run: what got made, what needs you."""
    b, n = p.brief, team()
    idx, review = read_json(p.path("renders/index.json"), {"variants": []}), read_json(p.path("review.json"), {"ads": []})
    score = {a["id"]: a for a in review["ads"]}
    if p.old:
        return f"{len(idx['variants'])} ads ready to review"
    c = card(p)
    if not b["concept"]:
        p.decide("manager", "This ad has no concept number. Ask Carlos for it.", "Add it to concept in brief.json, then continue")
    guess = [f"{CARD[k]}: {v}" for k, (v, s) in c.items() if s]
    if guess:
        p.decide("strategist", f"These are suggestions, Carlos decides: {'; '.join(guess)}", "Put the right ones in brief.json, then continue")
    if p.demo and b["source"]:
        p.decide("manager", f"This is a free demo, so the words are examples, not {b['source']}'s hooks and script.", f"For {b['source']}'s own words: python agent.py continue {p.name} --live (uses Claude)")
    if not p.cfg["clickup_editor"]:
        p.decide("manager", "What is your Editor code in ClickUp? (Pav is PAV, Christian is CHR)", "Put it in config.json under clickup_editor")
    lines = [f"# Report: {b['concept'] or 'no concept number'} - {b['title']}", "", mix(p), ""]
    for v in idx["variants"]:
        s = score.get(v["id"], {})
        lines += [f"## {v['id']}: {v['hook']}", *([f"- English: {v['en']}"] if v.get("en") else []),
                  f"- Hook type: {v['hook_type']}, {v['seconds']:.1f}s" + (" (has placeholders)" if v["placeholders"] else ""),
                  f"- Score: hook {s.get('hook', '?')}, pacing {s.get('pacing', '?')}, CTA {s.get('cta', '?')}. {s.get('fix', '')}",
                  f"- Checklist: {v['dir']}/qa.md", f"- Review in KapeCut: open the folder {v['dir']}", ""]
    lines += ["## Your call"] + ([f"- {d['what']} Talk to: {n[d['agent']]} ({TITLES[d['agent']]}) through {n['manager']}. {d['how']}" for d in p.decisions] or ["- Nothing. Ready to review."])
    p.write("report.md", "\n".join(lines))
    clickup(p, idx["variants"], c)
    k = len(p.decisions)
    return f"{len(idx['variants'])} ads ready to review" + (f", {k} thing{'s' * (k > 1)} for you to decide" if k else "")


def clickup(p, ads, c):
    """Text to copy into ClickUp. Nothing is posted."""
    b = p.brief
    tag = lambda k: (c[k][0] or "?") + (" (suggestion, check with Carlos)" if c[k][1] else "")
    strategist = {"Thomas": "THO", "Carlos": "CAR"}.get(b["source"], p.cfg["clickup_strategist"])
    p.write("clickup.md", "\n".join([
        "Copy this into ClickUp, board ACE - Netherlands. Nothing is posted for you.", "", "## Card name", f"{b['concept'] or 'C??? (ask Carlos)'} - {b['title']}", "", "## Fields",
        f"- Editor: {p.cfg['clickup_editor'] or '? (your code, not confirmed)'}", f"- Strategist: {strategist}", f"- Style: {tag('style')}", f"- Destination: {tag('destination')}",
        f"- Final Frame link: {b.get('frame_link', '')}", "- Status: Review (ready to schedule only when it is final and approved)", "", "## Hooks",
        *[f"{v['id']}. {v['hook']}" + (f"  ({v['en']})" if v.get("en") else "") for v in ads], "", "## About",
        f"- TEEP stage: {tag('stage')}", f"- Landing page: {tag('page')}", f"- Formats: {', '.join(b['formats'])}"]))
