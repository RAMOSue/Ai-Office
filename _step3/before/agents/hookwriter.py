"""Hook Writer: hooks with their English meaning. The ticked ones become ad variants."""
import re

from agents.manager import SOFT, brief_text, stage
from agents.strategist import angles
from vagent.core import CLIENT, LANG, RULES, AgentError, results_summary
from vagent.providers import claude

TYPES = RULES["hook_types"]
S = {"type": "string"}
HOOK = {"type": "object", "additionalProperties": False, "required": ["type", "text", "en", "first_second", "given"],
        "properties": {"type": {**S, "enum": TYPES}, "text": S, "en": S, "first_second": S, "given": {"type": "boolean"}}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["angles"], "properties": {"angles": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["angle", "hooks"], "properties": {"angle": {"type": "integer"}, "hooks": {"type": "array", "items": HOOK}}}}}}
ROW = re.compile(r"^[-*] \[([ xX]?)\] \((.+?)\) (.+)$")
one = lambda s: re.sub(r"\s+", " ", s).strip()
MAX = RULES["hook_max_words"]


def hooks(p, feedback=""):
    b = p.brief
    found, first = angles(p)
    if claude.mode(p.demo) == "placeholder":
        got = {n: [(*h, False) for h in CLIENT.json("demo.json")["hooks"]["soft" if stage(p) == SOFT else "normal"]] for n, _, _ in found}
    else:
        r = p.ask("hookwriter", f"<brief>\n{brief_text(p)}\n</brief>\n\n<strategy>\n{p.read('strategy.md')}\n</strategy>\n\n<past_results>\n{results_summary() or 'none yet'}\n</past_results>\n\n"
                  f"Write 6 hooks for each angle, strongest first. Start with 2 of the type {RULES['best_hook']}, unless the brief asks for something else or the stage is {SOFT}. "
                  f"text = the {LANG} line. en = its meaning in plain English for the editor. first_second = what shows {RULES['hero']} in the first second, in English. "
                  f"given = true only for a hook that is written out in the brief by {b['source'] or 'Runard'}: copy those word for word, put them first and leave them as they are, even if one breaks a rule."
                  + (f"\n\nThe Manager sent it back: {feedback}" if feedback else ""), SCHEMA)
        said = re.sub(r"\W+", " ", b["request"]).lower()
        got = {a["angle"]: [(h["type"], one(h["text"]), one(h["en"]), one(h["first_second"]), h["given"] and re.sub(r"\W+", " ", h["text"]).lower().strip() in said) for h in a["hooks"]] for a in r["angles"]}
    # tick what the brief gave. Else the strongest of the angle, one per type, so the test compares ideas.
    # testimonial hooks stay unticked: they need a real customer
    mine = got.get(first, [])
    ticked = {i for i, h in enumerate(mine) if h[4]}
    if not ticked:
        order, seen = [], set()
        for i, h in enumerate(mine):
            order.append((h[0] == "testimonial", h[0] in seen, i))
            seen.add(h[0])
        ticked = {i for _, _, i in sorted(order)[:b["variants"]]}
    out = [f"# Hooks: {b['concept'] or 'no concept number'} - {b['title']}", f"Tick [x] the hooks you want made. Each ticked hook becomes one ad on the same body. Only the {LANG} is spoken. "
           "Then run: python agent.py continue " + p.name]
    for n, name, _ in found:
        out.append(f"## Angle {n}: {name}\n" + "\n".join(
            f"- [{'x' if n == first and i in ticked else ' '}] ({t}) {h}\n  - EN: {en}\n  - First second: {see}" + (f"\n  - From {b['source'] or 'your brief'}" if given else "")
            for i, (t, h, en, see, given) in enumerate(got.get(n, []))))
    p.write("hooks.md", "\n\n".join(out))
    return f"{sum(map(len, got.values()))} hooks, {len(ticked)} picked for testing"


def rows(p):
    """Every hook in hooks.md: angle, ticked, type, text, English, what shows the nail, and whether it came from the brief."""
    out, angle, n = [], None, 0
    for line in p.read("hooks.md").splitlines():
        line, m = line.strip(), re.match(r"## Angle (\d+)", line)
        if m:
            angle, n = int(m[1]), 0
        elif (m := ROW.match(line)) and angle:
            n += 1
            out.append({"angle": angle, "n": n, "on": m[1].lower() == "x", "type": m[2], "text": m[3].strip(), "en": "", "see": "", "given": False})
        elif out and (m := re.match(r"- (EN|First second): (.*)", line)):
            out[-1]["en" if m[1] == "EN" else "see"] = m[2]
        elif out and line.startswith("- From "):
            out[-1]["given"] = True
    return out


def picked(p):
    on = [r for r in rows(p) if r["on"]]
    if not on:
        raise AgentError("No hook is ticked in hooks.md. Put an x in the [ ] of each hook you want made.")
    if len(on) > 26:
        raise AgentError("More than 26 hooks are ticked in hooks.md. Untick some.")
    return on


def check(p):
    all_, bad = rows(p), []
    for n, name, _ in angles(p)[0]:
        mine = [r for r in all_ if r["angle"] == n]
        if not 3 <= len(mine) <= 12:
            bad.append(f"Angle {n} needs 3 to 12 hooks, has {len(mine)}")
        bad += [f"Too long for a calm 4 seconds ({MAX} words max): \"{r['text']}\"" for r in mine if len(r["text"].split()) > MAX and not r["given"]]
        if RULES["nail_first"] and not p.old:
            bad += [f"No note on what shows {RULES['hero']} in the first second: \"{r['text']}\"" for r in mine if r["on"] and not r["see"]]
    return bad
