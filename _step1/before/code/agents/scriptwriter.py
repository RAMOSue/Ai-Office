"""Scriptwriter: the Dutch body after the hook, with English beside it, in 15s, 30s and 60s."""
import re

from agents.manager import LENGTHS, brief_text, stage
from agents.strategist import angles
from vagent.core import AgentError
from vagent.providers import claude

BEATS = ["MOMENT", "MISTAKE", "ROOT", "DEMO", "PROOF", "CTA"]
WPS = 2.3  # words a second in calm Dutch
WORDS = {15: (16, 25), 30: (44, 56), 60: (98, 122)}  # words after the hook
LINE = {"type": "object", "additionalProperties": False, "required": ["beat", "line", "en"],
        "properties": {"beat": {"type": "string", "enum": BEATS}, "line": {"type": "string"}, "en": {"type": "string"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["angles"], "properties": {"angles": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["angle", "s15", "s30", "s60"],
    "properties": {"angle": {"type": "integer"}, **{f"s{n}": {"type": "array", "items": LINE} for n in LENGTHS}}}}}}
one = lambda s: re.sub(r"\s+", " ", s).replace("|", "/").strip()


def template(st):
    """Demo bodies. Only facts from brand/product.md."""
    if st == "Trigger":
        a = ("MOMENT", "Je zegt er niets van. Je legt gewoon een andere mat neer.", "You say nothing. You just put down another mat.")
        b = ("MOMENT", "Maar je blijft eraan denken. Want dit wil je haar besparen.", "But you keep thinking about it. Because you want to spare her this.")
        c = ("MOMENT", "Je hebt het zelf ook te lang laten zitten. Schaamte doet dat.", "You left it too long yourself too. Shame does that.")
        d = ("DEMO", "Een dun laagje, 's ochtends en 's avonds.", "A thin layer, morning and evening.")
        e = ("CTA", "Lees rustig wat je zelf kunt doen.", "Take your time to read what you can do yourself.")
        extra = [("MOMENT", "Je trekt sokken aan, ook als het warm is. Je zoekt een plekje waar niemand naar je voeten kijkt.", "You wear socks even when it is warm. You look for a spot where nobody looks at your feet."),
                 ("MOMENT", "En nu ben je niet meer alleen bang voor jezelf, maar ook voor haar.", "And now you are afraid for her too, not just for yourself."),
                 ("MOMENT", "Je hoeft het niet vandaag op te lossen. Je hoeft alleen te beginnen.", "You don't have to solve it today. You only have to begin.")]
        return {15: [a, e], 30: [a, b, c, d, e], 60: [a, b, c, *extra, d, e]}
    cta = {"Purchase": ("CTA", "Drie pennen, en je betaalt er twee. Bekijk de actie via de link.", "Three pens, and you pay for two. See the deal through the link."),
           "Evaluation": ("CTA", "Niet goed? Je krijgt 365 dagen lang je geld terug.", "Not happy? You get your money back for 365 days.")}.get(
        st, ("CTA", "Bekijk via de link hoeveel pennen jij nodig hebt.", "See through the link how many pens you need."))
    m1 = ("MISTAKE", "Veel mensen smeren een paar weken en stoppen dan.", "Many people treat it for a few weeks and then stop.")
    r1 = ("ROOT", "Maar een nagel groeit langzaam, vanuit de wortel.", "But a nail grows slowly, from the root.")
    r2 = ("ROOT", "Een hele teennagel doet daar acht tot tien maanden over.", "A whole toenail takes eight to ten months.")
    d0 = ("DEMO", "Klik, draai, en een dun laagje op de nagel.", "Click, twist, and a thin layer on the nail.")
    d1 = ("DEMO", "Tot aan de nagelriem. Twee keer per dag.", "Up to the cuticle. Twice a day.")
    pr = ("PROOF", "Met tea tree olie, vitamine C en aloë vera.", "With tea tree oil, vitamin C and aloe vera.")
    extra = [("MISTAKE", "Logisch ook. Je ziet niets veranderen, en je hebt al zo veel geprobeerd.", "Makes sense. You see nothing change, and you have tried so much already."),
             ("ROOT", "Wat je vandaag ziet, is dus oude nagel. De nieuwe moet nog komen.", "So what you see today is old nail. The new one still has to come."),
             ("DEMO", "Dit is de nagelverzorgingspen van Supplend. Het kwastje is klein en zacht.", "This is Supplend's nail care pen. The brush is small and soft."),
             ("PROOF", "Hij past in je toilettas, dus je slaat minder snel een dag over.", "It fits in your toiletry bag, so you skip a day less easily.")]
    return {15: [m1, d0, cta], 30: [m1, r1, r2, d0, d1, cta], 60: [m1, extra[0], r1, r2, extra[1], extra[2], d0, d1, pr, extra[3], cta]}


def scripts(p, feedback=""):
    b, (found, _) = p.brief, angles(p)
    if claude.mode(p.demo) == "placeholder":
        got = {n: template(stage(p)) for n, _, _ in found}
    else:
        ranges = ", ".join(f"{n}s: {lo} to {hi} words" for n, (lo, hi) in WORDS.items())
        st = stage(p)
        r = p.ask("scriptwriter", f"<brief>\n{brief_text(p)}\n</brief>\n\n<strategy>\n{p.read('strategy.md')}\n</strategy>\n\n<hooks>\n{p.read('hooks.md')}\n</hooks>\n\n"
                  f"For every angle write what comes after the hook, in three lengths. Dutch word counts for the whole body, hook not included, for calm speech: {ranges}. The TEEP stage is {st}. "
                  + ("This is a Trigger ad: mostly MOMENT lines, at most one short DEMO line and a soft CTA. " if st == "Trigger" else
                     "Beats in order: MISTAKE, ROOT, DEMO, PROOF, CTA. A beat can have several lines. The 15s cut may skip ROOT and PROOF, never DEMO. ")
                  + "line = the Dutch that is spoken. en = its meaning in plain English for the editor."
                  + f" If the brief contains a written-out script, use its Dutch words exactly in the {b['length']}s version, whatever the word count."
                  + (f"\n\nThe Manager sent it back: {feedback}" if feedback else ""), SCHEMA)
        got = {a["angle"]: {n: [(x["beat"], one(x["line"]), one(x["en"])) for x in a[f"s{n}"]] for n in LENGTHS} for a in r["angles"]}
    out = [f"# Scripts: {b['concept'] or 'no concept number'} - {b['title']}", "Each ad opens with a ticked hook from hooks.md, then one of these. Only the Dutch before | EN: is spoken and captioned. "
           "Edit freely, then run: python agent.py continue " + p.name]
    for n, name, _ in found:
        if n in got:
            out.append(f"## Angle {n}: {name}")
            out += [f"### {s}s\n" + "\n".join(f"- {beat}: {line} | EN: {en}" for beat, line, en in got[n][s]) for s in LENGTHS]
    p.write("scripts.md", "\n\n".join(out))
    return f"{len(got)} script{'s' * (len(got) != 1)}, each in 15s, 30s and 60s"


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
    trigger = not p.old and stage(p) == "Trigger"
    for n, _, _ in angles(p)[0]:
        for s, (lo, hi) in WORDS.items():
            lines = got.get(n, {}).get(s, [])
            count = sum(len(t.split()) for _, t, _ in lines)
            if not lines:
                bad.append(f"Angle {n} has no {s}s script")
                continue
            if not (b.get("source") and s == b["length"]) and not p.old and not lo * (0.6 if trigger else 0.85) <= count <= hi * 1.1:
                bad.append(f"Angle {n} {s}s body is {count} Dutch words, aim for {lo} to {hi}")
            if lines[-1][0] != "CTA":
                bad.append(f"Angle {n} {s}s doesn't end on a CTA")
            if not p.old and not trigger and not any(x[0] == "DEMO" for x in lines):
                bad.append(f"Angle {n} {s}s never shows the pen (no DEMO line)")
    return bad
