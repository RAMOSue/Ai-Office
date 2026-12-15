"""Performance Reviewer: scores each ad, runs the Supplend checklist before you see it, and logs results for the next run."""
import json
import re
import time

from agents.manager import brief_text, card, stage
from vagent import media
from vagent.core import RESULTS, AgentError, read_json, results_summary, write_json
from vagent.providers import claude

N, S, B = {"type": "integer"}, {"type": "string"}, {"type": "boolean"}
L = {"type": "array", "items": S}
AD = {"type": "object", "additionalProperties": False, "required": ["id", "hook", "pacing", "cta", "fix", "humor", "offer_first", "hook_fits", "broken_claims", "unsure_claims", "dutch", "page_fits"],
      "properties": {"id": S, "hook": N, "pacing": N, "cta": N, "fix": S, "humor": B, "offer_first": B, "hook_fits": B, "broken_claims": L, "unsure_claims": L, "dutch": L, "page_fits": B}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["ads"], "properties": {"ads": {"type": "array", "items": AD}}}
# never allowed, whoever wrote it (brand/claims.md)
BANNED = re.compile(r"gene(es|ze)\w*|99[.,]7|94\s?%|bologna|klinisch\w*|dood(t|en)\b[^.?!]*schimmel|schimmel[^.?!]*\bdood(t|en)?\b|(binnen|in|na) (\d+|een|twee|drie|vier|zes) (dagen|weken)\b[^.?!]*(weg|resultaat|schimmelvrij)"
                    r"|(weg|resultaat|schimmelvrij)[^.?!]*(binnen|in|na) (\d+|een|twee|drie|vier|zes) (dagen|weken)\b", re.I)
TYPO = re.compile(r"\b(tea-?tree-?olie|tea-tree olie|thea tree|tee tree|tea three|aloe vera|kalk nagels?|nagel verzorgings\w*)\b", re.I)
OFFER = re.compile(r"€|korting|gratis|actie|aanbieding|\beuro\b|\d\s?%", re.I)
CTA = re.compile(r"\b(klik|tik|bekijk|kijk|lees|doe|ontdek|bestel|probeer|vraag|kies|link|test|keuzehulp|geld terug)\b", re.I)
PASS, FAIL, LOOK = "pass", "fail", "needs a human look"
EYES = {"nail": "Nail visible in the first 3 seconds, ideally the first frame", "pen": "Pen 2.0 clicked and brushed on the nail", "voice": "Voice sounds human",
        "safe": "Nail, pen and captions inside the 4:5 safe area"}
POINTS = {"nail": EYES["nail"], "pen": EYES["pen"], "hook": "Hook names a mistake, or the brief asks for something else", "tone": "No humor, and no offer at the start", "voice": EYES["voice"],
          "shots": "Every shot 3 seconds or shorter", "safe": EYES["safe"], "dutch": "Dutch spelling checked", "claims": "Every claim allowed by claims.md",
          "stage": "TEEP stage named and landing page matches", "ratios": "Both ratios exported"}


def measure(p):
    d, au, idx = (read_json(p.path(f)) for f in ("shotlist.json", "audio/manifest.json", "renders/index.json"))
    shots, length, out = {s["id"]: s for s in d["shots"]}, d["length"], []
    made = {v["id"]: v for v in idx["variants"]}
    for v in d["variants"]:
        lines = [au["lines"][i]["seconds"] for i in v["shots"]]
        words = sum(len(shots[i]["line"].split()) for i in v["shots"])
        out.append({"id": v["id"], "hook_seconds": round(lines[0], 1), "longest_shot": max((c["seconds"] for c in made[v["id"]].get("cuts", [])), default=0), "seconds": round(made[v["id"]]["seconds"], 1),
                    "target": length, "words_per_second": round(words / sum(lines), 1), "cta": " ".join(shots[i]["line"] for i in v["shots"] if shots[i]["beat"] == "CTA"),
                    "script": [shots[i]["line"] for i in v["shots"]], "hook_type": v["hook_type"]})
    return out


def review(p, feedback=""):
    if p.old:
        raise AgentError("This ad is from before the Supplend rebuild and can't be reviewed again")
    m, b, c = measure(p), p.brief, card(p)
    if claude.mode(p.demo) == "placeholder":
        ads, note = [], "Scored by simple timing rules. Claude judges the writing once it is connected."
        for x in m:
            hook = 8 if x["hook_seconds"] <= 4 else 6 if x["hook_seconds"] <= 5 else 4
            pacing = 8 - (x["seconds"] > x["target"] * 1.15) * 2 - (not 1.8 <= x["words_per_second"] <= 3)
            cta = 8 if CTA.search(x["cta"]) else 5
            low = min((hook, "Shorten the hook to 4 seconds."), (pacing, "Trim the script or slow the voice down."), (cta, "End on one clear next step."))
            ads.append({"id": x["id"], "hook": hook, "pacing": pacing, "cta": cta, "fix": low[1] if low[0] < 8 else "Timing looks good."})
    else:
        note = "Scored by Claude from the script and the timing. It's a judgement, not a sales forecast."
        ads = p.ask("reviewer", f"<brief>\n{brief_text(p)}\n</brief>\n\n<concept>\n{json.dumps({k: v[0] for k, v in c.items()}, ensure_ascii=False)}\n</concept>\n\n"
                    f"<ads>\n{json.dumps(m, ensure_ascii=False, indent=1)}\n</ads>\n\n<past_results>\n{results_summary() or 'none yet'}\n</past_results>\n\n"
                    "Score every ad and check its words. offer_first = it opens with a price or deal. hook_fits = the hook names a mistake, or the brief asks for another kind. "
                    "broken_claims = lines that break claims.md, quoted with the reason in English. unsure_claims = lines Carlos should confirm, quoted with a short reason in English. "
                    "dutch = spelling or grammar mistakes and doubtful words, each with your suggestion. page_fits = the landing page fits the stage and the story. Use empty lists when there is nothing.", SCHEMA)["ads"]
    write_json(p.path("review.json"), {"ads": ads, "note": note})
    by = {a["id"]: a for a in ads}
    p.write("review.md", f"# Review: {b['concept'] or 'no concept number'} - {b['title']}\n\n{note}\n\n| Ad | Hook | Pacing | CTA | Hook length | Total | Best fix |\n|---|---|---|---|---|---|---|\n" + "\n".join(
        f"| {x['id']} | {a['hook']} | {a['pacing']} | {a['cta']} | {x['hook_seconds']}s | {x['seconds']}s | {a['fix'].replace('|', '/')} |" for x in m if (a := by.get(x["id"]))))
    for a in ads:
        if min(a["hook"], a["pacing"], a["cta"]) < 6:
            p.decide("reviewer", f"Ad {a['id']} scored low (hook {a['hook']}, pacing {a['pacing']}, CTA {a['cta']}). {a['fix']}", "Fix it in hooks.md or scripts.md, or run it anyway")
    for v in read_json(p.path("renders/index.json"))["variants"]:
        p.progress(80, f"Contact sheet for ad {v['id']}")
        film = v["files"].get("9:16") or next(iter(v["files"].values()))
        media.contact_sheet(p, p.path(v["dir"], film), [0] + [x["at"] + x["seconds"] / 2 for x in v["cuts"]], p.path(v["dir"], "contact.png"))
    rows = write_qa(p)
    unsure = sorted({x for a in ads for x in a.get("unsure_claims", [])})
    if unsure:
        p.decide("reviewer", f"For Carlos, are these claims OK? {' / '.join(unsure[:4])}", "Change the line in scripts.md or hooks.md if he says no, then continue")
    bad = [f"{ad}: {POINTS[k]} ({why})" for ad, pts in rows.items() for k, (r, why) in pts.items() if r == FAIL and k not in EYES]
    if bad:
        p.decide("reviewer", f"The checklist has {len(bad)} failed point{'s' * (len(bad) > 1)}. First: ad {bad[0]}", "See qa.md in the ad's folder")
    looks = sum(r == LOOK for pts in rows.values() for r, _ in pts.values())
    return f"Checklist: {sum(r == PASS for q in rows.values() for r, _ in q.values())} pass, {sum(r == FAIL for q in rows.values() for r, _ in q.values())} fail, {looks} need a human look"


def points(p, v, m, a, marks):
    """{point: (result, why)} for one ad. The code and Claude never pass what only eyes or ears can judge."""
    script, st, c = " ".join(m["script"]), stage(p), card(p)
    clips, voice = read_json(p.path("clips/manifest.json"), {}), read_json(p.path("audio/manifest.json"))["lines"]
    d = {x["id"]: x for x in read_json(p.path("shotlist.json"))["variants"]}[v["id"]]
    fake = lambda kind: [x for x in v["cuts"] if x["kind"] in kind and clips[x["id"]]["provider"] == "placeholder"]
    live = "fix" in a and "humor" in a
    pens, first = [x for x in v["cuts"] if x["kind"] == "pen"], v["cuts"][0]
    out = {}
    out["nail"] = (FAIL, "the first shot is a placeholder") if clips[first["id"]]["provider"] == "placeholder" else (LOOK, f"planned as {first['kind']}, look at contact.png")
    out["pen"] = (PASS, "not needed in a Trigger ad") if st == "Trigger" else (FAIL, "no pen shot planned") if not pens else (
        FAIL, "the pen shots are placeholders") if len(fake(["pen"])) == len(pens) else (LOOK, "is it Pen 2.0, clicked and brushed? Check the label frame by frame")
    out["hook"] = (PASS, "mistake hook") if v["hook_type"] == "mistake" and a.get("hook_fits", True) else (PASS, f"given in the brief ({v['hook_type']})") if v.get("given") else (
        PASS, "Trigger ads open on a moment") if st == "Trigger" else (LOOK, f"this is a {v['hook_type']} hook")
    out["tone"] = (FAIL, "opens with the offer") if OFFER.search(m["script"][0]) or a.get("offer_first") else (FAIL, "Claude reads humor in it") if a.get("humor") else (
        PASS, "checked by Claude") if live else (LOOK, "no offer at the start. Humor was not checked in demo mode")
    kinds = {voice[i]["provider"] for i in d["shots"]}
    out["voice"] = (FAIL, "free stand-in voice") if kinds & {"free voice", "silent"} else (LOOK, f"listen to it ({', '.join(sorted(kinds))})")
    long, again = max(x["seconds"] for x in v["cuts"]), sorted({x["id"] for x in v["cuts"] if x["again"]})
    out["shots"] = (PASS if long <= 3.01 else FAIL, f"longest is {long:.1f}s" + (f". Used twice, closer up: {', '.join(again)}" if again else ""))
    out["safe"] = (LOOK, "captions are inside. Check nail and pen against the yellow lines in contact.png")
    doubt = TYPO.findall(script) + a.get("dutch", [])
    out["dutch"] = (LOOK, "doubtful: " + "; ".join(doubt)) if doubt else (PASS, "checked by Claude, no doubtful words") if live else (LOOK, "not checked in demo mode")
    banned = [x[0] for x in BANNED.finditer(script)]
    out["claims"] = (FAIL, "; ".join([f"not allowed: \"{x}\"" for x in banned] + a.get("broken_claims", []))) if banned or a.get("broken_claims") else (
        LOOK, "ask Carlos: " + "; ".join(a["unsure_claims"])) if a.get("unsure_claims") else (PASS, "checked by Claude and the banned list") if live else (LOOK, "only the banned list was checked in demo mode")
    guess = [k for k in ("stage", "page") if c[k][1]]
    text = f"{c['stage'][0] or 'no stage'}, {c['page'][0] or 'no page'}"
    out["stage"] = (FAIL, text) if not c["stage"][0] or not c["page"][0] else (FAIL, f"{text}: Claude says the page doesn't match") if a.get("page_fits") is False else (
        LOOK, f"{text}: suggested, Carlos decides") if guess else (PASS if live else LOOK, text)
    sizes = {f: media.video_info(p.path(v["dir"], x))[:2] for f, x in v["files"].items()}
    out["ratios"] = (PASS if all(sizes.get(f) == media.SIZES[f] for f in ("9:16", "4:5")) else FAIL, ", ".join(f"{f} {w}x{h}" for f, (w, h) in sizes.items()))
    for k, x in marks.items():  # someone looked at this exact version
        if x["hash"] == v["hash"]:
            out[k] = (x["result"], f"{x['by']} checked it on {x['date']}" + (f": {x['note']}" if x["note"] else ""))
    return out


def write_qa(p):
    """renders/<ad>/qa.md for every ad. Returns {ad: points}."""
    ads, marks = {a["id"]: a for a in read_json(p.path("review.json"), {"ads": []})["ads"]}, read_json(p.path("qa.json"), {})
    m, out = {x["id"]: x for x in measure(p)}, {}
    for v in read_json(p.path("renders/index.json"))["variants"]:
        r = out[v["id"]] = points(p, v, m[v["id"]], ads.get(v["id"], {}), marks.get(v["id"], {}))
        p.write(f"{v['dir']}/qa.md", "\n".join([
            f"# Checklist: {p.brief['concept'] or 'no concept number'}, ad {v['id']}", f"{v['hook']}" + (f" ({v['en']})" if v.get("en") else ""), "", "| Point | Result | Why |", "|---|---|---|",
            *[f"| {POINTS[k]} | **{res}** | {why.replace('|', '/')} |" for k, (res, why) in ((k, r[k]) for k in POINTS)], "",
            "Frames with the 4:5 area: contact.png", f"After you looked or listened: python agent.py qa {p.name} {v['id']} nail=pass pen=pass voice=pass safe=pass"]))
    return out


def mark(p, ad, results, by="Runard", note=""):
    """Record what someone saw or heard. It only counts for this version of the ad."""
    v = next((x for x in read_json(p.path("renders/index.json"), {"variants": []})["variants"] if x["id"] == ad.upper()), None)
    if not v or p.old:
        raise AgentError(f"{p.name} has no ad {ad} with a checklist")
    wrong = [f"{k}={r}" for k, r in results.items() if k not in POINTS or r not in (PASS, FAIL)]
    if wrong or not results:
        raise AgentError(f"Use pass or fail with one of these: {', '.join(POINTS)}. For example: nail=pass voice=fail")
    d = read_json(p.path("qa.json"), {})
    for k, r in results.items():
        d.setdefault(v["id"], {})[k] = {"result": r, "by": by, "note": note, "date": time.strftime("%Y-%m-%d"), "hash": v["hash"]}
    write_json(p.path("qa.json"), d)
    return write_qa(p)[v["id"]]


def number(text, big=False):
    """2000, 2,000, 2.000 and €2.000,50. big: a single dot or comma before three digits means thousands."""
    t = re.sub(r"[^\d.,]", "", str(text))
    if big and re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        t = re.sub(r"[.,]", "", t)
    elif "." in t and "," in t:
        last = max(t.rfind("."), t.rfind(","))
        t = re.sub(r"[.,]", "", t[:last]) + "." + t[last + 1:]
    try:
        return float(t.replace(",", "."))
    except ValueError:
        raise AgentError(f"I can't read the number {text}")


def label(metrics):
    """Winner, mid or loser by the audit's rules, with Meta ROAS."""
    if "spend" not in metrics or "roas" not in metrics:
        return "not enough spend yet" if "spend" in metrics and number(metrics["spend"], True) < 500 else "no label (needs spend and roas)"
    spend, roas = number(metrics["spend"], True), number(metrics["roas"])
    if spend >= 2000 and roas >= 1.5:
        return "winner" if roas >= 2 else "mid"
    return "loser" if spend >= 500 and roas < 1.5 else "not enough spend yet"


def log_result(p, variant, metrics, note=""):
    """Save how an ad did. The Strategist, Hook Writer and Reviewer read this on the next run."""
    v = next((x for x in read_json(p.path("renders/index.json"), {"variants": []})["variants"] if x["id"] == variant.upper()), None)
    if not v:
        raise AgentError(f"{p.name} has no ad {variant}")
    if not metrics and not note:
        raise AgentError("Give the numbers, like spend=2400 roas=2.1")
    metrics = {k.lower(): x for k, x in metrics.items()}
    row = {"time": time.time(), "project": p.name, "concept": p.brief.get("concept", ""), "variant": v["id"], "hook": v["hook"], "hook_type": v["hook_type"],
           "stage": "" if p.old else stage(p), "metrics": metrics, "label": label(metrics), "note": note}
    with open(RESULTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row
