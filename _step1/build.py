"""One-off: writes clients/supplend/rules.json and demo.json, and turns agents/*.md into templates."""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R / "_step1/before/code"))
from vagent import core; core.BRAND = R / "brand"
from agents import manager, hookwriter, scriptwriter, visual, reviewer
from vagent import status
def show(x, pad=""):
    flat = json.dumps(x, ensure_ascii=False)
    if not isinstance(x, (dict, list)) or len(flat) + len(pad) < 150 and not (isinstance(x, dict) and pad == ""): return flat
    q = pad + "  "
    rows = [f"{q}{json.dumps(k)}: {show(v, q)}" for k, v in x.items()] if isinstance(x, dict) else [q + show(v, q) for v in x]
    a, b = "{}" if isinstance(x, dict) else "[]"
    return a + "\n" + ",\n".join(rows) + "\n" + pad + b
def cut(agent, parts):
    f = R / "agents" / f"{agent}.md"; t = (R / "_step1/before/code/agents" / f"{agent}.md").read_bytes().decode()
    head, body = t.split("\n---\n", 1) if "\n---\n" in t else t.split("\r\n---\r\n", 1)
    nl = "\r\n" if "\r\n" in t else "\n"
    body = body.replace("the Supplend ad team", "the {{name}} ad team").replace("one client, Supplend", "one client, {{name}}")
    for k, v in parts.items():
        assert body.count(v) == 1, (agent, k, body.count(v)); body = body.replace(v, "{{" + k + "}}")
    f.write_bytes((head.replace("brand/assets/", "the client's assets/").replace("brand files", "client files") + nl + "---" + nl + body).encode())
    return parts
between = lambda a, s, e: (t := (R / "_step1/before/code/agents" / f"{a}.md").read_text(encoding="utf-8"))[t.index(s):t.index(e, t.index(s)) + len(e)]
A = {
 "manager": cut("manager", {
  "who": between("manager", "Carlos Leeseman, the creative", "Carlos's strategy."),
  "language_rule": "Runard does not read Dutch, so give the English meaning with any Dutch.",
  "viewer": "Would a Dutch person over 45 believe it and feel respected?",
  "brief_source": "A brief from Carlos or Thomas is followed as written"}),
 "strategist": cut("strategist", {
  "who": "Carlos decides the strategy, so you fill gaps with suggestions and never change what a brief already says.",
  "path": "Work from insight to ad: the moment, their own words, the TEEP stage, the ad, the page.",
  "plan": between("strategist", "Name one TEEP stage", "hurts them."),
  "quotes": "Keep customer quotes in Dutch with the English meaning after them."}),
 "hookwriter": cut("hookwriter", {
  "language_rule": "You write the first seconds, in Dutch.",
  "voice": "said calmly, in words a Dutch person over 45 uses with a friend. Say \"je\". Mistake hooks come first: name something they do wrong or a reason it keeps coming back.",
  "types": "The other types are question, bold claim, problem, POV and testimonial.",
  "first_second": "The viewer sees the nail in the first second.",
  "tone": "Serious and warm. No jokes, no shaming, and no price or deal in the hook."}),
 "scriptwriter": cut("scriptwriter", {
  "language_rule": "in natural spoken Dutch for people over 45, with the English meaning beside it.",
  "voice": "Write how a calm, kind person talks: \"je\", short sentences,",
  "spelling": "Write \"tea tree olie\" and check every spelling.",
  "beats": between("scriptwriter", "The beats are the mistake", "Use a price only in a Purchase ad."),
  "narrator": between("scriptwriter", "The narrator is a neutral voice.", "names the real person.")}),
 "visual": cut("visual", {
  "must_show": between("visual", "The first clip of every hook", "on the nail."),
  "pace": "Something changes every 2 to 3 seconds.",
  "framing": "Keep nail and pen in the upper middle of the frame,",
  "kinds": between("visual", "Kinds: nail, pen", "end card)."),
  "library": between("visual", "Pen and nail shots are usually", "few ai shots."),
  "look": "Problem shots look like a phone filmed POV on a bed or sofa.",
  "reference": "For the pen, refer to the packshot that goes along as reference."}),
 "audio": cut("audio", {"voice": "The voice is Dutch, calm and human. It carries the ad.", "sound": between("audio", "Music is a soft bed", "clearly heard.")}),
 "editor": cut("editor", {"rules": between("editor", "the nail is on frame one", "\"Resultaat verschilt per persoon\"."), "tracks": "separate voice, music and click tracks"}),
 "reviewer": cut("reviewer", {
  "language_rule": "Runard does not read Dutch, so explain everything in English and quote the Dutch.",
  "viewer": "would a Dutch person over 45 with this problem stop?", "cta": "is the next step clear, and does it fit the TEEP stage?",
  "claims": between("reviewer", "Check the Dutch like", "ask Carlos.")}),
}
cfg = json.loads((R / "_step1/before/code/config.json").read_text(encoding="utf-8"))
client_keys = ["length", "formats", "elevenlabs_voice_id", "free_voice", "free_voice_rate", "music_volume", "carlos_limit", "caption_words", "caption_font", "caption_size", "max_shot", "clickup_editor", "clickup_strategist"]
B = reviewer.BANNED.pattern
banned = [r"gene(es|ze)\w*", r"99[.,]7", r"94\s?%", "bologna", r"klinisch\w*", r"dood(t|en)\b[^.?!]*schimmel", r"schimmel[^.?!]*\bdood(t|en)?\b",
          r"(binnen|in|na) (\d+|een|twee|drie|vier|zes) (dagen|weken)\b[^.?!]*(weg|resultaat|schimmelvrij)", r"(weg|resultaat|schimmelvrij)[^.?!]*(binnen|in|na) (\d+|een|twee|drie|vier|zes) (dagen|weken)\b"]
assert "|".join(banned) == B
offer = ["€", "korting", "gratis", "actie", "aanbieding", r"\beuro\b", r"\d\s?%"]; assert "|".join(offer) == reviewer.OFFER.pattern
typo = reviewer.TYPO.pattern[len(r"\b("):-len(r")\b")].split("|"); cta = reviewer.CTA.pattern[len(r"\b("):-len(r")\b")].split("|")
rules = {
 "id": "supplend", "name": "Supplend",
 "approver": "Carlos", "example_brief": "C012, the pedicure gave up on me, 30s", "concept_pattern": r"C\d{3,4}",
 "brief": manager.BASE, "language_code": "nl", "defaults": manager.DEFAULT, "product_rule": "The product is always the Supplend pen.",
 "research_people": "Dutch and Belgian people over 45",
 "settings": {k: cfg[k] for k in client_keys},
 "lengths": list(manager.LENGTHS), "words_after_hook": scriptwriter.WORDS, "words_per_second": scriptwriter.WPS,
 "hook_types": hookwriter.TYPES, "best_hook": "mistake", "hook_max_words": hookwriter.MAX, "beats": scriptwriter.BEATS,
 "teep": {"label": "TEEP stage", "stages": manager.STAGES, "mix": list(manager.MIX.values()), "split": "70/30", "default": "Exploration", "soft": "Trigger"},
 "who": manager.CHOICES["who"], "bucket": manager.CHOICES["bucket"],
 "script_rules": {"soft": "This is a Trigger ad: mostly MOMENT lines, at most one short DEMO line and a soft CTA. ",
                  "normal": "Beats in order: MISTAKE, ROOT, DEMO, PROOF, CTA. A beat can have several lines. The 15s cut may skip ROOT and PROOF, never DEMO. "},
 "clickup": {"board": "ACE - Netherlands", "styles": manager.STYLES, "destinations": manager.DESTINATIONS, "strategists": {"Carlos": "CAR", "Thomas": "THO"},
             "editor_codes": "Pav is PAV, Christian is CHR", "status": "Review (ready to schedule only when it is final and approved)"},
 "nail_first": True, "pen_required": True, "no_offer_first": True, "no_humor": True,
 "first_shot_kinds": ["nail", "result", "pen"], "shot_kinds": visual.KINDS,
 "card_colors": {"NAIL": "0x5c4a1e", "PEN ON NAIL": "0x1e4d5c", "TALKING": "0x7a1c18", "REAL RESULT": "0x2d5c3a", "ROOT": "0x4a2a5c", "B-ROLL": "0x3d2522"},
 "still_look": visual.LOOK, "pen_end_still": "Same scene at the end of the movement: the smooth brush rests on the nail, the pen label faces the camera.",
 "still_reference": "For pen shots add the Pen 2.0 packshot as reference.", "pen_look": "is it Pen 2.0, clicked and brushed? Check the label frame by frame",
 "hero": "the nail", "reuse_stop_words": ["nail"], "click_to_record": "Record the real Pen 2.0 click",
 "safe_zone": [285, 1635], "subject_bottom": 1000,
 "captions": {"color": "#ffffff", "outline": "#000000", "bottom": 557, "kapecut_y": 1330, "kapecut_note_y": 1404},
 "results_disclaimer": "Resultaat verschilt per persoon",
 "banned_patterns": banned, "typo_patterns": typo, "offer_patterns": offer, "cta_words": cta,
 "checklist": reviewer.POINTS, "result_labels": {"spend": 2000, "winner_roas": 2, "mid_roas": 1.5, "loser_spend": 500},
 "steps": {s: j for s, _, j in status.STEPS},
 "files": {"product": "products/nagelverzorgingspen.md"}, "knows": core.KNOWS, "agent_rules": A}
see = {b: visual.template({"beat": b, "line": "w " * 11, "see": ""}, "Exploration") for b in ("HOOK", "MISTAKE", "MOMENT", "ROOT", "DEMO", "PROOF", "CTA")}
assert all(len(v) == 2 for v in see.values()), {k: len(v) for k, v in see.items()}
demo = {"strategy": {
  "stage_by_title": {"Trigger": "daughter|dochter|family|gezin", "Evaluation": "proof|week 3|testimonial", "Purchase": "how many pens|offer|deal"},
  "who": "me now", "style": "UGC",
  "emotion": {"Trigger": "worry about family", "Exploration": "tired of trying things", "Evaluation": "tired of trying things", "Purchase": "relief"},
  "page": {"Trigger": "advertorial that tells the same story", "Exploration": "advertorial that tells the same story", "Evaluation": "product page with the quiz", "Purchase": "offer page"},
  "destination": {"Trigger": "ADV", "Exploration": "ADV", "Evaluation": "PDP", "Purchase": "OP"},
  "bucket": {"Trigger": "new", "Exploration": "proven", "Evaluation": "new", "Purchase": "new"},
  "angle": {"idea": "The mistake first, then why a nail takes time, then the pen on the nail.", "format": "Voice-over on nail and pen shots", "why": "Closest to the audit's winners"}},
 "hooks": {"soft": hookwriter.TRIGGER, "normal": hookwriter.DEMO}, "scripts": {s: scriptwriter.template(s) for s in manager.STAGES}, "shots": see,
 "music": "Soft, warm and calm piano and pads, 70 bpm, no drums, instrumental, no lead melody"}
for n, d in (("rules", rules), ("demo", demo)):
    d = json.loads(json.dumps(d)); s = show(d) + "\n"; assert json.loads(s) == json.loads(json.dumps(d)); (R / "clients/supplend" / f"{n}.json").write_bytes(s.encode())
(R / "config.json").write_bytes((show({"client": "supplend", **{k: v for k, v in cfg.items() if k not in client_keys}}) + "\n").encode())
