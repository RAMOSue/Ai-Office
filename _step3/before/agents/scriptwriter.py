"""Scriptwriter: the body after the hook, with English beside it, in 15s, 30s and 60s."""
import re

from agents.manager import LENGTHS, SOFT, TEEP, brief_text, listed, stage
from agents.strategist import angles
from vagent.core import CLIENT, LANG, RULES, AgentError
from vagent.providers import claude

BEATS = RULES["beats"]
WPS = RULES["words_per_second"]  # calm speech
WORDS = {int(n): tuple(x) for n, x in RULES["words_after_hook"].items()}  # words after the hook
LINE = {"type": "object", "additionalProperties": False, "required": ["beat", "line", "en"],
        "properties": {"beat": {"type": "string", "enum": BEATS}, "line": {"type": "string"}, "en": {"type": "string"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["angles"], "properties": {"angles": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["angle", *[f"s{n}" for n in LENGTHS]],
    "properties": {"angle": {"type": "integer"}, **{f"s{n}": {"type": "array", "items": LINE} for n in LENGTHS}}}}}}
one = lambda s: re.sub(r"\s+", " ", s).replace("|", "/").strip()


def template(st):
    """Demo bodies."""
    demo = CLIENT.json("demo.json")["scripts"]
    return {int(n): lines for n, lines in demo.get(st, demo[TEEP["default"]]).items()}


def scripts(p, feedback=""):
    b, (found, _) = p.brief, angles(p)
    if claude.mode(p.demo) == "placeholder":
        got = {n: template(stage(p)) for n, _, _ in found}
    else:
        ranges = ", ".join(f"{n}s: {lo} to {hi} words" for n, (lo, hi) in WORDS.items())
        st = stage(p)
        r = p.ask("scriptwriter", f"<brief>\n{brief_text(p)}\n</brief>\n\n<strategy>\n{p.read('strategy.md')}\n</strategy>\n\n<hooks>\n{p.read('hooks.md')}\n</hooks>\n\n"
                  f"For every angle write what comes after the hook, in three lengths. {LANG} word counts for the whole body, hook not included, for calm speech: {ranges}. The {TEEP['label']} is {st}. "
                  + RULES["script_rules"]["soft" if st == SOFT else "normal"]
                  + f"line = the {LANG} that is spoken. en = its meaning in plain English for the editor."
                  + f" If the brief contains a written-out script, use its {LANG} words exactly in the {b['length']}s version, whatever the word count."
                  + (f"\n\nThe Manager sent it back: {feedback}" if feedback else ""), SCHEMA)
        got = {a["angle"]: {n: [(x["beat"], one(x["line"]), one(x["en"])) for x in a[f"s{n}"]] for n in LENGTHS} for a in r["angles"]}
    out = [f"# Scripts: {b['concept'] or 'no concept number'} - {b['title']}", f"Each ad opens with a ticked hook from hooks.md, then one of these. Only the {LANG} before | EN: is spoken and captioned. "
           "Edit freely, then run: python agent.py continue " + p.name]
    for n, name, _ in found:
        if n in got:
            out.append(f"## Angle {n}: {name}")
            out += [f"### {s}s\n" + "\n".join(f"- {beat}: {line} | EN: {en}" for beat, line, en in got[n][s]) for s in LENGTHS]
    p.write("scripts.md", "\n\n".join(out))
    return f"{len(got)} script{'s' * (len(got) != 1)}, each in {listed([f'{n}s' for n in LENGTHS], 'and')}"


def read_scripts(p):
    """{angle: {seconds: [(beat, Dutch line, English)]}}"""
    out, angle, secs = {}, None, None
    for line in p.read("scripts.md").splitlines():
        if m := re.match(r"## Angle (\d+)", line):
            angle, secs = int(m[1]), None
        elif m := re.match(r"### (\d+)s", line):
            secs = int(m[1])
        elif (m := re.match(rf"[-*] (PROBLEM|{'|'.join(BEATS)}): (.+)", line.strip(), re.I)) and angle and secs:
            nl, _, en = m[2].partition("|")
            out.setdefault(angle, {}).setdefault(secs, []).append((m[1].upper(), nl.strip(), re.sub(r"^\s*EN:\s*", "", en).strip()))
    return out


def body(p, angle, seconds):
    lines = read_scripts(p).get(angle, {}).get(seconds)
    if not lines:
        raise AgentError(f"scripts.md has no {seconds}s script for Angle {angle}")
    return lines


def check(p):
    got, bad, b = read_scripts(p), [], p.brief
    trigger = not p.old and stage(p) == SOFT
    for n, _, _ in angles(p)[0]:
        for s, (lo, hi) in WORDS.items():
            lines = got.get(n, {}).get(s, [])
            count = sum(len(t.split()) for _, t, _ in lines)
            if not lines:
                bad.append(f"Angle {n} has no {s}s script")
                continue
            if not (b.get("source") and s == b["length"]) and not p.old and not lo * (0.6 if trigger else 0.85) <= count <= hi * 1.1:
                bad.append(f"Angle {n} {s}s body is {count} {LANG} words, aim for {lo} to {hi}")
            if lines[-1][0] != "CTA":
                bad.append(f"Angle {n} {s}s doesn't end on a CTA")
            if RULES["pen_required"] and not p.old and not trigger and not any(x[0] == "DEMO" for x in lines):
                bad.append(f"Angle {n} {s}s never shows the pen (no DEMO line)")
    return bad
