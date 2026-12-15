"""agent.py review: saves the Reviewer's reply as review.json and review.md, after checking its shape. No Claude calls.

The Reviewer reads the job's files and answers with one JSON object. This file only checks and stores it: it never
changes a verdict or approves anything. The fix-round count lives in JOB.md ("Fix round: N").
"""
import datetime
import json
import re

from .core import AgentError, read_json, write_json

VERDICTS = ("Pass", "Fix", "Needs me")
TYPES = ("claim", "brand", "compliance", "leak", "safe area", "native check", "ai label", "craft")
KINDS = ("likely claim", "likely ordinary")
LIMIT = 2  # fix rounds before Runard decides
PROMISE = re.compile(r"\b(will (sell|convert|go viral)|sure to (sell|win)|guaranteed? (sales|results|to (sell|win|convert)))\b", re.I)


def fix_round(p):
    """(rounds done, rounds allowed) from JOB.md. Runard can allow more with a line "Fix rounds allowed: N"."""
    f = p.path("JOB.md")
    t = f.read_text(encoding="utf-8-sig") if f.exists() else ""
    done, allowed = (re.search(rf"^{k}:\s*(\d+)", t, re.M) for k in ("Fix round", "Fix rounds allowed"))
    return int(done[1]) if done else 0, int(allowed[1]) if allowed else LIMIT


def over_limit(p):
    done, allowed = fix_round(p)
    return f"Fix round {done} is over the limit of {allowed}. Stop: ask Runard, with the open items in review.md" if done > allowed else ""


def problems(d):
    """What is wrong with a reply's shape. Empty = it can be saved."""
    if not isinstance(d, dict):
        return ["the reply is not one JSON object"]
    bad = [f"'{k}' is missing" for k in ("verdict", "ads", "fix", "needs_me", "lines", "leak_check", "couldnt_check") if k not in d]
    if bad:
        return bad
    if d["verdict"] not in VERDICTS:
        bad.append(f"verdict must be one of {', '.join(VERDICTS)}")
    for i, a in enumerate(d["ads"] if isinstance(d["ads"], list) else [None], 1):
        s = a.get("scores", {}) if isinstance(a, dict) else {}
        if not isinstance(a, dict) or not a.get("id") or not a.get("top_fix"):
            bad.append(f"ad #{i} needs an id and a top_fix")
        bad += [f"ad #{i}: score {k} must be a whole number from 1 to 10" for k in ("hook", "pacing", "cta") if type(s.get(k)) is not int or not 1 <= s[k] <= 10]
    if not d["ads"]:
        bad.append("there are no ads")
    for part, keys in (("fix", ("type", "what", "where", "change")), ("needs_me", ("type", "what", "where", "why"))):
        for i, x in enumerate(d[part] if isinstance(d[part], list) else [None], 1):
            if not isinstance(x, dict) or any(not str(x.get(k) or "").strip() for k in keys):
                bad.append(f"{part} #{i} needs {', '.join(keys)}")
            elif x["type"] not in TYPES:
                bad.append(f"{part} #{i}: type must be one of {', '.join(TYPES)}")
    for i, x in enumerate(d["lines"] if isinstance(d["lines"], list) else [None], 1):
        if not isinstance(x, dict) or not x.get("text") or not x.get("where") or x.get("kind") not in KINDS:
            bad.append(f"lines #{i} needs text, where and a kind: {' or '.join(KINDS)}")
    if not isinstance(d["couldnt_check"], list) or not d["couldnt_check"]:
        bad.append("couldnt_check must list what could not be checked")
    if isinstance(d["fix"], list) and isinstance(d["needs_me"], list):
        should = "Needs me" if d["needs_me"] else "Fix" if d["fix"] else "Pass"
        if d["verdict"] in VERDICTS and d["verdict"] != should:
            bad.append(f"verdict is {d['verdict']}, but the lists say {should}")
    if any(k in d for k in ("approved", "approve")) or any(isinstance(x, dict) and x.get("status") == "approved" for x in d["lines"] or []):
        bad.append("the Reviewer never approves anything")
    if PROMISE.search(json.dumps(d)):
        bad.append("the Reviewer never promises results or sales")
    return bad


def parse(text):
    """The JSON object in the reply, also inside a ```json fence."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    try:
        return json.loads(m[1] if m else text[text.find("{"):text.rfind("}") + 1])
    except (ValueError, TypeError) as e:
        raise AgentError(f"The Reviewer's reply has no readable JSON: {e}")


def md(d):
    item = lambda x, last: f"- **{x['type']}** {x['what']} ({x['where']}). {last}"
    out = [f"# Review: {d['verdict']}", f"Fix round {d['round']}, {d['date']}. Independent Reviewer. Nothing here is approved: Runard approves.", ""]
    for a in d["ads"]:
        s = a["scores"]
        out += [f"## Ad {a['id']}: hook {s['hook']}, pacing {s['pacing']}, CTA {s['cta']}", f"**TOP FIX: {a['top_fix']}**", ""]
    out += ["## Fix", *([item(x, f"Change: {x['change']}") for x in d["fix"]] or ["- none"]), ""]
    out += ["## Needs me", *([item(x, f"Why: {x['why']}") for x in d["needs_me"]] or ["- none"]), ""]
    out += ["## Lines sorted", "Every line still needs Runard's OK. Likely ordinary lines may be OK'd as one batch.",
            *[f"- {x['kind']}: \"{x['text']}\"" + (f" ({x['en']})" if x.get("en") else "") + f", {x['where']}" for x in d["lines"]], ""]
    out += ["## Other-client check", str(d["leak_check"]), "", "## Couldn't check", *[f"- {x}" for x in d["couldnt_check"]], ""]
    return "\n".join(out)


def save(p, text):
    d = parse(text)
    bad = problems(d)
    if bad:
        raise AgentError("The Reviewer's reply was not saved:\n  " + "\n  ".join(bad))
    d = {**d, "round": fix_round(p)[0], "date": datetime.date.today().isoformat()}
    write_json(p.path("review.json"), d)
    p.write("review.md", md(d))
    stop = over_limit(p)
    return [f"Saved review.json and review.md: {d['verdict']}, {len(d['fix'])} to fix, {len(d['needs_me'])} for Runard, fix round {d['round']}"] + ([f"STOP: {stop}"] if stop else [])


def check(p):
    """For agent.py check: the round limit and a saved review that lost its shape."""
    d = read_json(p.path("review.json"))
    return [x for x in (over_limit(p),) if x] + ([f"review.json: {x}" for x in problems(d)] if d is not None else [])
