"""Strategist: the customer insight, the TEEP stage, the landing page, and the angle. Carlos decides, so anything the brief didn't say is a suggestion."""
import re

from agents.manager import CARD, CHOICES, STAGES, brief_text, mix
from vagent.core import results_summary
from vagent.providers import claude

S, L = {"type": "string"}, {"type": "array", "items": {"type": "string"}}
obj = lambda **k: {"type": "object", "additionalProperties": False, "required": list(k), "properties": k}
SCHEMA = obj(card=obj(**{k: {**S, **({"enum": CHOICES[k]} if k in CHOICES else {})} for k in CARD}), moment=S, words=L, why=S,
             angles={"type": "array", "items": obj(name=S, idea=S, format=S, why=S)}, carlos=L)
one = lambda s: re.sub(r"\s+", " ", s).strip()


def strategy(p, feedback=""):
    b = p.brief
    if claude.mode(p.demo) == "placeholder":
        stage = b["stage"] or ("Trigger" if re.search(r"daughter|dochter|family|gezin", b["title"], re.I) else "Evaluation" if re.search(r"proof|week 3|testimonial", b["title"], re.I)
                               else "Purchase" if re.search(r"how many pens|offer|deal", b["title"], re.I) else "Exploration")
        d = {"card": {"insight": b["title"], "stage": stage, "who": "me now", "emotion": {"Trigger": "worry about family", "Purchase": "relief"}.get(stage, "tired of trying things"),
                      "page": {"Purchase": "offer page", "Evaluation": "product page with the quiz"}.get(stage, "advertorial that tells the same story"),
                      "style": "UGC", "destination": dict(zip(STAGES, ("ADV", "ADV", "PDP", "OP")))[stage], "bucket": "proven" if stage == "Exploration" else "new"},
             "moment": b["title"], "words": ["(demo: real customer words come from Claude's research or your brief)"], "why": "Demo template.",
             "angles": [{"name": b["title"], "idea": "The mistake first, then why a nail takes time, then the pen on the nail.", "format": "Voice-over on nail and pen shots", "why": "Closest to the audit's winners"}],
             "carlos": []}
    else:
        base = f"<brief>\n{brief_text(p)}\n</brief>\n\n<mix>\n{mix(p)}\n</mix>"
        notes = "none, use the brand files"
        if p.cfg["research"]:  # off by default: web research uses a lot of Claude
            p.progress(20, "Looking for the customer's own words")
            notes = p.ask("strategist", f"{base}\n\nSearch the web for how Dutch and Belgian people over 45 talk about this exact moment: reviews, forums, questions. "
                          "Write at most 8 short findings with a source link each. Quote only what you really found. If a search finds nothing useful, say so.", web=True)
            p.write("research.md", f"# Research notes\n\n{notes}")
        p.progress(65, "Choosing the angle")
        d = p.ask("strategist", f"{base}\n\n<research>\n{notes}\n</research>\n\n<past_results>\n{results_summary() or 'none yet'}\n</past_results>\n\n"
                  "Write the strategy. card = the concept's fields: copy what the brief gives, suggest only what is empty. moment = the human moment the ad starts from. "
                  "words = customer phrases from the brief, the brand files or the research, never invented. why = one short paragraph, and say how this concept fits the mix. "
                  "angles: Angle 1 is the brief's concept. Add a second one only if it is a clearly different way to tell the same concept. "
                  "carlos = open choices that are his, empty if none." + (f"\n\nThe Manager sent it back: {feedback}" if feedback else ""), SCHEMA)
    card = [f"- {label}: {b[k]}" if b[k] else f"- {label}: {one(d['card'][k])} (suggestion)" for k, label in CARD.items()]
    for x in d["carlos"][:3]:
        p.decide("strategist", f"For Carlos: {one(x)}", "Put his answer in brief.json, then continue")
    sec = lambda t, xs: f"## {t}\n" + "\n".join(f"- {one(x)}" for x in xs)
    p.write("strategy.md", "\n\n".join([
        f"# Strategy: {b['concept'] or 'no concept number'} - {b['title']}", "Lines marked (suggestion) are not decided yet. Carlos decides.", "\n".join(["## Concept", *card]),
        f"The moment: {one(d['moment'])}", one(d["why"]), f"Mix: {mix(p)}", sec("Customer words", d["words"]), "Test first: Angle 1",
        *[f"## Angle {i}: {one(a['name'])}\n{one(a['idea'])}\n- Format: {one(a['format'])}\n- Why: {one(a['why'])}" for i, a in enumerate(d["angles"][:3], 1)]]))
    return f"{b['stage'] or d['card']['stage'] + ' (suggested)'}, {len(d['angles'])} angle{'s' * (len(d['angles']) != 1)}"


def angles(p):
    """[(number, name, text)] and the number to test first, read back from strategy.md."""
    text = p.read("strategy.md")
    found = [(int(m[1]), m[2].strip(), m[3].strip()) for m in re.finditer(r"^## Angle (\d+): (.+?)$(.*?)(?=^## |\Z)", text, re.M | re.S)]
    m = re.search(r"^Test first: Angle (\d+)", text, re.M)
    first = int(m[1]) if m else 1
    return found, first if any(a[0] == first for a in found) else (found[0][0] if found else 1)


def check(p):
    n = len(angles(p)[0])
    return [] if 1 <= n <= 3 else [f"strategy.md needs 1 to 3 angles written as '## Angle 1: name', found {n}"]
