"""One-off: makes the code read the client's rules. Starts from _step1/before/code, every old text must occur exactly once."""
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
B = R / "_step1/before/code"
E = {}
src = lambda name: (B / name).read_text(encoding="utf-8")


def f(name, *pairs):
    E.setdefault(name, []).extend(pairs)


f("vagent/core.py",
  ('from pathlib import Path\n\nROOT', 'from pathlib import Path\n\nfrom . import client\n\nROOT'),
  ('DEFAULTS = {\n    "fps": 30, "variants": 3, "length": 30, "formats": ["9:16", "4:5"],\n',
   '# the client\'s own settings (language, look, limits) are in clients/<id>/rules.json. config.json wins over both\nDEFAULTS = {\n    "fps": 30, "variants": 3,\n'),
  ('    "elevenlabs_voice_id": "", "elevenlabs_model"', '    "elevenlabs_model"'),
  ('    "free_voice": "nl-NL-FennaNeural", "free_voice_rate": "-4%",\n    "music_volume": 0.14, "sfx_volume"', '    "sfx_volume"'),
  ('''    "carlos_limit": {"higgsfield": 100, "elevenlabs": 100},
    "caption_words": 4, "caption_font": "Arial Black", "caption_size": 88, "max_shot": 3.0,
    "clickup_editor": "", "clickup_strategist": "CAR",
''', ''),
  (src("vagent/core.py").split("# brand/<file>.md that goes")[1].split("\n\n\ndef brand")[0], "@@KNOWS@@"),
  ("# brand/<file>.md that goes@@KNOWS@@", '''# shortcut: one client per process, read at start. Load it per project when a second client runs next to this one
CLIENT = client.load(json.loads((ROOT / "config.json").read_text(encoding="utf-8")).get("client", "supplend") if (ROOT / "config.json").exists() else "supplend")
RULES, NAME, LANG, BOSS = CLIENT.rules, CLIENT.rules["name"], CLIENT.rules["brief"]["language"], CLIENT.rules["approver"]
MAX_SHOT = RULES["settings"]["max_shot"]
# client file that goes into each agent's system prompt. Claude runs without CLAUDE.md or skills here, so this is all it knows.
KNOWS = RULES["knows"]'''),
  ('{(BRAND / f"{f}.md").read_text(encoding="utf-8-sig").strip()}', '{CLIENT.text(f)}'),
  ('    cfg = dict(DEFAULTS)\n', '    cfg = {**DEFAULTS, **client.load(CLIENT.id).rules["settings"]}\n'),
  ('outputs and handoff, then the system prompt."""\n', 'outputs and handoff, then the system prompt. {{x}} is filled in from the client\'s rules.json."""\n'),
  ('    return {k.strip(): v.strip() for k, v in meta.items()}, m[2].strip() +',
   '    rules = client.load(CLIENT.id).rules\n    prompt = re.sub(r"\\{\\{(\\w+)\\}\\}", lambda x: {**rules, **rules["agent_rules"][agent]}[x[1]], m[2].strip())\n'
   '    return {k.strip(): v.strip() for k, v in meta.items()}, prompt +'),
  ('[BRAND / "assets"])):  # brand/assets is shared', '[CLIENT.assets])):  # the client\'s assets are shared'))

f("vagent/status.py",
  ("from .core import ROOT, TITLES, team", "from .core import ROOT, RULES, TITLES, team"),
  (src("vagent/status.py").split("STEPS = [\n")[1].split("]\n\n\ndef stages")[0], '''    (step, agent, RULES["steps"][step]) for step, agent in (
        ("plan", "manager"), ("strategy", "strategist"), ("hooks", "hookwriter"), ("scripts", "scriptwriter"), ("shots", "visual"),
        ("audio", "audio"), ("clips", "visual"), ("edit", "editor"), ("review", "reviewer"), ("report", "manager"))
'''))

f("agents/manager.py",
  ("from vagent.core import PROJECTS, read_json, team, TITLES", "from vagent.core import BOSS, LANG, PROJECTS, RULES, read_json, team, TITLES"),
  ('''LENGTHS = (15, 30, 60)
STAGES = ["Trigger", "Exploration", "Evaluation", "Purchase"]
MIX = dict(zip(STAGES, (2, 3, 3, 2)))  # per 10 concepts
STYLES = ["VSL", "UGC", "ANIM", "BROLL", "DEMO", "FOUNDER", "MEME", "STATIC"]
DESTINATIONS = ["OP", "PDP", "ADV", "LIS"]
CHOICES = {"stage": STAGES, "who": ["me now", "future me"], "style": STYLES, "destination": DESTINATIONS, "bucket": ["proven", "new"], "source": ["Carlos", "Thomas"]}
''', '''TEEP, CLICKUP, CONCEPT = RULES["teep"], RULES["clickup"], RULES["concept_pattern"]
LENGTHS = tuple(RULES["lengths"])
listed = lambda xs, word: f"{', '.join(map(str, xs[:-1]))} {word} {xs[-1]}"  # 15, 30 and 60
STAGES = TEEP["stages"]
SOFT = TEEP["soft"]  # the stage that shows little product
MIX = dict(zip(STAGES, TEEP["mix"]))  # per 10 concepts
STYLES, DESTINATIONS = CLICKUP["styles"], CLICKUP["destinations"]
CHOICES = {"stage": STAGES, "who": RULES["who"], "style": STYLES, "destination": DESTINATIONS, "bucket": RULES["bucket"], "source": list(CLICKUP["strategists"])}
'''),
  ('"stage": "TEEP stage", "who"', '"stage": TEEP["label"], "who"'),
  ('''BASE = {"brand": "supplend", "product": "Supplend Nagelverzorgingspen", "market": "Netherlands and Belgium", "language": "Dutch"}
DEFAULT = {"audience": "people over 45 with kalknagels, tired of trying things", "platform": "Meta",
           "offer": "365 dagen geld terug. Product page: 1 pen €19,99, 3 pens €39,98 (2+1), 5 pens €59,97 (3+2). Checked 3 Dec 2026, recheck first"}
''', 'BASE, DEFAULT = RULES["brief"], RULES["defaults"]\n'),
  ('BRIEF_RULES = ("The product is always the Supplend pen. concept =', 'BRIEF_RULES = (f"{RULES[\'product_rule\']} concept ='),
  ('"source = Carlos or Thomas only when', 'f"source = {\' or \'.join(CHOICES[\'source\'])} only when'),
  ('"stage = TEEP stage. who = me now or future me. page = landing page. bucket = proven or new.',
   'f"stage = {TEEP[\'label\']}. who = {\' or \'.join(RULES[\'who\'])}. page = landing page. bucket = {\' or \'.join(RULES[\'bucket\'])}.'),
  ('"length = the closest of 15, 30 and 60.', 'f"length = the closest of {listed(LENGTHS, \'and\')}.'),
  ('    m = re.search(r"\\bC\\d{3,4}\\b", text)\n', '    m = re.search(rf"\\b{CONCEPT}\\b", text)\n'),
  ('r"(\\bconcept:?\\s*)?\\bC\\d{3,4}\\b"', 'rf"(\\bconcept:?\\s*)?\\b{CONCEPT}\\b"'),
  ('(re.search(r"\\bC\\d{3,4}\\b", text) and', '(re.search(rf"\\b{CONCEPT}\\b", text) and'),
  ('re.fullmatch(r"C\\d{3,4}", b["concept"], re.I)', 're.fullmatch(CONCEPT, b["concept"], re.I)'),
  ('return card(p)["stage"][0] or "Exploration"', 'return card(p)["stage"][0] or TEEP["default"]'),
  ('''f"{count(1, 'proven')} proven, {count(1, 'new')} new (plan: 70/30).")''', '''f"{', '.join(f'{count(1, k)} {k}' for k in RULES['bucket'])} (plan: {TEEP['split']}).")'''),
  ("(Scriptwriter): scripts.md, Dutch with English", "(Scriptwriter): scripts.md, {LANG} with English"),
  ("Over the limit, Carlos decides.", "Over the limit, {BOSS} decides."),
  ("(Audio Producer): Dutch voice, soft music, pen click", "(Audio Producer): {RULES['steps']['audio']}"),
  ("'ElevenLabs', 'free Dutch stand-in voice')", "'ElevenLabs', f'free {LANG} stand-in voice')"),
  ('"the hooks next to a script, the fixed layout of the files and the list of shots are already settled. carlos = one thing only Carlos can',
   'f"the hooks next to a script, the fixed layout of the files and the list of shots are already settled. carlos = one thing only {BOSS} can'),
  ('"This ad has no concept number. Ask Carlos for it."', 'f"This ad has no concept number. Ask {BOSS} for it."'),
  ("These are suggestions, Carlos decides:", "These are suggestions, {BOSS} decides:"),
  ('"What is your Editor code in ClickUp? (Pav is PAV, Christian is CHR)"', 'f"What is your Editor code in ClickUp? ({CLICKUP[\'editor_codes\']})"'),
  ('" (suggestion, check with Carlos)" if', 'f" (suggestion, check with {BOSS})" if'),
  ('{"Thomas": "THO", "Carlos": "CAR"}.get(', 'CLICKUP["strategists"].get('),
  ('"Copy this into ClickUp, board ACE - Netherlands. Nothing', 'f"Copy this into ClickUp, board {CLICKUP[\'board\']}. Nothing'),
  ("{b['concept'] or 'C??? (ask Carlos)'}", "{b['concept'] or f'C??? (ask {BOSS})'}"),
  ('"- Status: Review (ready to schedule only when it is final and approved)"', 'f"- Status: {CLICKUP[\'status\']}"'),
  ("f\"- TEEP stage: {tag('stage')}\"", "f\"- {TEEP['label']}: {tag('stage')}\""))

f("agents/strategist.py",
  ("import CARD, CHOICES, STAGES, brief_text, mix\nfrom vagent.core import results_summary", "import CARD, CHOICES, TEEP, brief_text, mix\nfrom vagent.core import BOSS, CLIENT, RULES, results_summary"),
  (src("agents/strategist.py").split('        stage = b["stage"]')[1].split('             "moment": b["title"]')[0], "@@"),
  ('        stage = b["stage"]@@', '''        demo = CLIENT.json("demo.json")["strategy"]
        stage = b["stage"] or next((s for s, words in demo["stage_by_title"].items() if re.search(words, b["title"], re.I)), TEEP["default"])
        d = {"card": {"insight": b["title"], "stage": stage, **{k: demo[k] for k in ("who", "style")}, **{k: demo[k][stage] for k in ("emotion", "page", "destination", "bucket")}},
'''),
  ('{"name": b["title"], "idea": "The mistake first, then why a nail takes time, then the pen on the nail.", "format": "Voice-over on nail and pen shots", "why": "Closest to the audit\'s winners"}',
   '{"name": b["title"], **demo["angle"]}'),
  ("how Dutch and Belgian people over 45 talk", "how {RULES['research_people']} talk"),
  ('f"For Carlos: {one(x)}"', 'f"For {BOSS}: {one(x)}"'),
  ('"Lines marked (suggestion) are not decided yet. Carlos decides."', 'f"Lines marked (suggestion) are not decided yet. {BOSS} decides."'))

hw = src("agents/hookwriter.py")
f("agents/hookwriter.py",
  ("import brief_text, stage", "import SOFT, brief_text, stage"),
  ("import AgentError, results_summary", "import CLIENT, LANG, RULES, AgentError, results_summary"),
  ('"""Hook Writer: Dutch hooks', '"""Hook Writer: hooks'),
  ('TYPES = ["mistake", "question", "bold claim", "problem", "POV", "testimonial"]', 'TYPES = RULES["hook_types"]'),
  ("MAX = 12\n", 'MAX = RULES["hook_max_words"]\n'),
  (hw[hw.index("\nNAIL = "):hw.index("\n\ndef hooks")], ""),
  ('[(*h, False) for h in (TRIGGER if stage(p) == "Trigger" else DEMO)]', '[(*h, False) for h in CLIENT.json("demo.json")["hooks"]["soft" if stage(p) == SOFT else "normal"]]'),
  ('"Write 6 hooks for each angle, strongest first. Start with 2 of the type mistake, unless the brief asks for something else or the stage is Trigger. "',
   'f"Write 6 hooks for each angle, strongest first. Start with 2 of the type {RULES[\'best_hook\']}, unless the brief asks for something else or the stage is {SOFT}. "'),
  ('"text = the Dutch line. en = its meaning in plain English for the editor. first_second = what shows the nail in',
   'f"text = the {LANG} line. en = its meaning in plain English for the editor. first_second = what shows {RULES[\'hero\']} in'),
  ('"Tick [x] the hooks you want made. Each ticked hook becomes one ad on the same body. Only the Dutch is',
   'f"Tick [x] the hooks you want made. Each ticked hook becomes one ad on the same body. Only the {LANG} is'),
  ('        if not p.old:\n            bad += [f"No note on what shows the nail in', '        if RULES["nail_first"] and not p.old:\n            bad += [f"No note on what shows {RULES[\'hero\']} in'))

sw = src("agents/scriptwriter.py")
f("agents/scriptwriter.py",
  ('"""Scriptwriter: the Dutch body', '"""Scriptwriter: the body'),
  ("import LENGTHS, brief_text, stage", "import LENGTHS, SOFT, TEEP, brief_text, listed, stage"),
  ("from vagent.core import AgentError", "from vagent.core import CLIENT, LANG, RULES, AgentError"),
  ('BEATS = ["MOMENT", "MISTAKE", "ROOT", "DEMO", "PROOF", "CTA"]\nWPS = 2.3  # words a second in calm Dutch\nWORDS = {15: (16, 25), 30: (44, 56), 60: (98, 122)}',
   'BEATS = RULES["beats"]\nWPS = RULES["words_per_second"]  # calm speech\nWORDS = {int(n): tuple(x) for n, x in RULES["words_after_hook"].items()}'),
  ('"required": ["angle", "s15", "s30", "s60"]', '"required": ["angle", *[f"s{n}" for n in LENGTHS]]'),
  (sw[sw.index('    """Demo bodies.'):sw.index("\n\n\ndef scripts")],
   '    """Demo bodies."""\n    demo = CLIENT.json("demo.json")["scripts"]\n    return {int(n): lines for n, lines in demo.get(st, demo[TEEP["default"]]).items()}'),
  ('in three lengths. Dutch word counts', 'in three lengths. {LANG} word counts'),
  ('{ranges}. The TEEP stage is {st}. "', '{ranges}. The {TEEP[\'label\']} is {st}. "'),
  ('''("This is a Trigger ad: mostly MOMENT lines, at most one short DEMO line and a soft CTA. " if st == "Trigger" else
                     "Beats in order: MISTAKE, ROOT, DEMO, PROOF, CTA. A beat can have several lines. The 15s cut may skip ROOT and PROOF, never DEMO. ")''',
   'RULES["script_rules"]["soft" if st == SOFT else "normal"]'),
  ('+ "line = the Dutch that', '+ f"line = the {LANG} that'),
  ('use its Dutch words exactly', 'use its {LANG} words exactly'),
  ('"Each ad opens with a ticked hook from hooks.md, then one of these. Only the Dutch before', 'f"Each ad opens with a ticked hook from hooks.md, then one of these. Only the {LANG} before'),
  ('each in 15s, 30s and 60s"\n', 'each in {listed([f\'{n}s\' for n in LENGTHS], \'and\')}"\n'),
  ('stage(p) == "Trigger"\n', 'stage(p) == SOFT\n'),
  ('is {count} Dutch words', 'is {count} {LANG} words'),
  ('if not p.old and not trigger and not any(', 'if RULES["pen_required"] and not p.old and not trigger and not any('))

vi = src("agents/visual.py")
f("agents/visual.py",
  ("import brief_text, stage", "import SOFT, TEEP, brief_text, stage"),
  ("from vagent.core import PROJECTS, STOP,", "from vagent.core import CLIENT, MAX_SHOT, PROJECTS, RULES, STOP,"),
  ("so nothing stays on screen longer than 3 seconds", "so nothing stays on screen longer than the client's max_shot"),
  (vi[vi.index('KINDS = {"nail"'):vi.index("\nSOURCES")], 'KINDS = RULES["shot_kinds"]'),
  (vi[vi.index('LOOK = ("Vertical'):vi.index("\nREUSE_FILE")], 'LOOK = RULES["still_look"]'),
  ('"video", "nail", "phone"', '"video", "phone"'),
  ('"of", "on", "in", "to"}', '"of", "on", "in", "to", *RULES["reuse_stop_words"]}'),
  ('to stay under 3 seconds each."""', 'to stay under max_shot each."""'),
  ("+ 0.2) / 2.8))", "+ 0.2) / (MAX_SHOT - 0.2)))"),
  (vi[vi.index("    c = lambda kind, source, visual, still"):vi.index('    pool = sets.get(')],
   '    sets = CLIENT.json("demo.json")["shots"]\n    if s.get("see"):\n        sets["HOOK"][0]["visual"] = s["see"]\n'),
  ('if st == "Trigger" and s["beat"]', 'if st == SOFT and s["beat"]'),
  ('c["still"] + " Same scene at the end of the movement: the smooth brush rests on the nail, the pen label faces the camera."', 'c["still"] + " " + RULES["pen_end_still"]'),
  ("in order. The TEEP stage is {st}.", "in order. The {TEEP['label']} is {st}."),
  ('if clips_of(by[v["shots"][0]])[0]["kind"] not in ("nail", "result", "pen"):', 'if RULES["nail_first"] and clips_of(by[v["shots"][0]])[0]["kind"] not in RULES["first_shot_kinds"]:'),
  ("doesn't open on the nail", "doesn't open on {RULES['hero']}"),
  ('if stage(p) != "Trigger" and not any(', 'if RULES["pen_required"] and stage(p) != SOFT and not any('),
  ("clips to stay under 3 seconds each, has", "clips to stay under {MAX_SHOT:g} seconds each, has"),
  ('"Save your footage in clips/ under the name shown (any video format). Check the Drive library before making anything. Every clip is cut to 3 seconds',
   'f"Save your footage in clips/ under the name shown (any video format). Check the Drive library before making anything. Every clip is cut to {MAX_SHOT:g} seconds'),
  ('"Keep nail and pen between y 285 and about 1000. Captions sit below that, and 4:5 cuts off everything outside 285 to 1635. Guide: brand/safe-zone.png"',
   'f"Keep nail and pen between y {media.SAFE[0]} and about {RULES[\'subject_bottom\']}. Captions sit below that, and 4:5 cuts off everything outside {media.SAFE[0]} to {media.SAFE[1]}. "\n'
   '           f"Guide: clients/{CLIENT.id}/assets/safe-zone.png"'),
  ('"# AI stills to make in Higgsfield\\nNano Banana Pro, 9:16, 1k. For pen shots add the Pen 2.0 packshot as reference. Save',
   'f"# AI stills to make in Higgsfield\\nNano Banana Pro, 9:16, 1k. {RULES[\'still_reference\']} Save'))

f("agents/audio.py",
  ("one Dutch voice file", "one voice file"),
  ("from vagent.core import digest,", "from vagent.core import CLIENT, LANG, NAME, RULES, digest,"),
  ("WPS = 2.3  # words a second in calm Dutch", 'WPS = RULES["words_per_second"]  # calm speech'),
  ("from the Supplend library", "from the client's library"),
  ('{"music": "Soft, warm and calm piano and pads, 70 bpm, no drums, instrumental, no lead melody", "placeholder"', '{"music": CLIENT.json("demo.json")["music"], "placeholder"'),
  ('"The voice is a free Dutch stand-in" +', 'f"The voice is a free {LANG} stand-in" +'),
  ('"Put the Supplend voice ID in', 'f"Put the {NAME} voice ID in'),
  ('"Add ELEVENLABS_API_KEY to .env and the Supplend voice', 'f"Add ELEVENLABS_API_KEY to .env and the {NAME} voice'),
  ('"Record the real Pen 2.0 click and save it as brand/assets/click.wav"', 'f"{RULES[\'click_to_record\']} and save it as clients/{CLIENT.id}/assets/click.wav"'))

f("agents/editor.py",
  ("from vagent.core import file_digest", "from vagent.core import RULES, file_digest"),
  ('VARIES = "Resultaat verschilt per persoon"', 'VARIES = RULES["results_disclaimer"]'),
  ("into shots of 3 seconds or less", "into shots of max_shot or less"))

rv = src("agents/reviewer.py")
f("agents/reviewer.py",
  ("runs the Supplend checklist", "runs the client's checklist"),
  ("import brief_text, card, stage", "import SOFT, brief_text, card, stage"),
  ("from vagent.core import RESULTS, AgentError", "from vagent.core import BOSS, MAX_SHOT, RESULTS, RULES, AgentError"),
  (rv[rv.index("# never allowed, whoever"):rv.index("PASS, FAIL, LOOK")], '''# never allowed, whoever wrote it (claims.md)
BANNED = re.compile("|".join(RULES["banned_patterns"]), re.I)
TYPO = re.compile(rf"\\b({'|'.join(RULES['typo_patterns'])})\\b", re.I)
OFFER = re.compile("|".join(RULES["offer_patterns"]), re.I)
CTA = re.compile(rf"\\b({'|'.join(RULES['cta_words'])})\\b", re.I)
'''),
  (rv[rv.index("EYES = {"):rv.index("\n\n\ndef measure")], 'POINTS = RULES["checklist"]\nEYES = {k: POINTS[k] for k in ("nail", "pen", "voice", "safe")}  # only a person can pass these'),
  ("hook_fits = the hook names a mistake, or", "hook_fits = the hook names a {RULES['best_hook']}, or"),
  ('"Score every ad and check its words.', 'f"Score every ad and check its words.'),
  ('"broken_claims = lines that break claims.md, quoted with the reason in English. unsure_claims = lines Carlos should',
   'f"broken_claims = lines that break claims.md, quoted with the reason in English. unsure_claims = lines {BOSS} should'),
  ('f"For Carlos, are these', 'f"For {BOSS}, are these'),
  ('    out["nail"] = (FAIL,', '    out["nail"] = (PASS, "not a rule for this client") if not RULES["nail_first"] else (FAIL,'),
  ('    out["pen"] = (PASS, "not needed in a Trigger ad") if st == "Trigger" else', '    out["pen"] = (PASS, "not a rule for this client") if not RULES["pen_required"] else (PASS, f"not needed in a {SOFT} ad") if st == SOFT else'),
  ('(LOOK, "is it Pen 2.0, clicked and brushed? Check the label frame by frame")', '(LOOK, RULES["pen_look"])'),
  ('(PASS, "mistake hook") if v["hook_type"] == "mistake" and', '(PASS, f"{RULES[\'best_hook\']} hook") if v["hook_type"] == RULES["best_hook"] and'),
  ('PASS, "Trigger ads open on a moment") if st == "Trigger"', 'PASS, f"{SOFT} ads open on a moment") if st == SOFT'),
  ('if OFFER.search(m["script"][0]) or a.get("offer_first") else (FAIL, "Claude reads humor in it") if a.get("humor") else',
   'if RULES["no_offer_first"] and (OFFER.search(m["script"][0]) or a.get("offer_first")) else (FAIL, "Claude reads humor in it") if RULES["no_humor"] and a.get("humor") else'),
  ("if long <= 3.01 else", "if long <= MAX_SHOT + 0.01 else"),
  ('LOOK, "ask Carlos: " +', 'LOOK, f"ask {BOSS}: " +'),
  ("suggested, Carlos decides", "suggested, {BOSS} decides"),
  ('for f in ("9:16", "4:5")) else', 'for f in RULES["settings"]["formats"]) else'),
  (rv[rv.index('    if "spend" not in metrics or'):rv.index("\n\n\ndef log_result")], '''    r = RULES["result_labels"]
    if "spend" not in metrics or "roas" not in metrics:
        return "not enough spend yet" if "spend" in metrics and number(metrics["spend"], True) < r["loser_spend"] else "no label (needs spend and roas)"
    spend, roas = number(metrics["spend"], True), number(metrics["roas"])
    if spend >= r["spend"] and roas >= r["mid_roas"]:
        return "winner" if roas >= r["winner_roas"] else "mid"
    return "loser" if spend >= r["loser_spend"] and roas < r["mid_roas"] else "not enough spend yet"'''))

f("vagent/media.py",
  ("from .core import AgentError", "from .core import RULES, AgentError"),
  ("SAFE = (285, 1635)  #", 'CAPTION = RULES["captions"]\nSAFE = tuple(RULES["safe_zone"])  #'),
  ("{1920: 557, 1350: 557 - SAFE[0]}", '{1920: CAPTION["bottom"], 1350: CAPTION["bottom"] - SAFE[0]}'),
  ("    clean = lambda s:", '    color = lambda k: f"&H00{CAPTION[k][5:7]}{CAPTION[k][3:5]}{CAPTION[k][1:3]}".upper()  # #rrggbb, but backwards\n    clean = lambda s:'),
  ("Style: C,{font},{fs},&H00FFFFFF,&H00000000,", "Style: C,{font},{fs},{color('color')},{color('outline')},"),
  ("Style: N,Arial,{round(fs * 0.45)},&H00FFFFFF,&H00000000,", "Style: N,Arial,{round(fs * 0.45)},{color('color')},{color('outline')},"),
  ("len(text.split()) / 2.3)", 'len(text.split()) / RULES["words_per_second"])'),
  ('{"NAIL": "0x5c4a1e", "PEN ON NAIL": "0x1e4d5c", "TALKING": "0x7a1c18", "REAL RESULT": "0x2d5c3a", "ROOT": "0x4a2a5c", "B-ROLL": "0x3d2522"}.get(', 'RULES["card_colors"].get('))

f("vagent/kapecut.py",
  ("from .core import file_digest", "from .core import RULES, file_digest"),
  ("y: 1330, color: '#ffffff', outline: '#000000'", "y: __Y__, color: '__COLOR__', outline: '__OUTLINE__'"),
  ("g.strokeText(NOTE, W / 2, 1404)", "g.strokeText(NOTE, W / 2, __NOTE_Y__)"),
  ("g.fillText(NOTE, W / 2, 1404)", "g.fillText(NOTE, W / 2, __NOTE_Y__)"),
  ('    js = lambda x:', '    look = RULES["captions"]\n    js = lambda x:'),
  ('"__VIDEO__": js(video), "__SIZE__": px,', '"__Y__": look["kapecut_y"], "__NOTE_Y__": look["kapecut_note_y"], "__COLOR__": look["color"], "__OUTLINE__": look["outline"],\n'
   '                           "__VIDEO__": js(video), "__SIZE__": px,'))

f("vagent/providers/elevenlabs.py",
  ("ElevenLabs: Dutch voiceover", "ElevenLabs: voiceover"),
  ("import os\n\nfrom .http", "import os\n\nfrom ..core import RULES\nfrom .http"),
  ("Saves a Dutch mp3", "Saves an mp3 in the client's language"),
  ('body["language_code"] = "nl"', 'body["language_code"] = RULES["language_code"]'))

f("vagent/spend.py", ("from .core import PROJECTS,", "from .core import BOSS, PROJECTS,"), ('f"Carlos said yes: {ok', 'f"{BOSS} said yes: {ok'))

f("vagent/studio.py",
  ("from .core import PROJECTS, STOP, AgentError,", "from .core import BOSS, LANG, NAME, PROJECTS, STOP, AgentError,"),
  ('"Nothing here needs Carlos\'s OK"', 'f"Nothing here needs {BOSS}\'s OK"'),
  ('("Carlos has to say yes first: " +', '(f"{BOSS} has to say yes first: " +'),
  ('f"Ask Carlos. When he said yes: python agent.py carlos {name} yes (or tell me: Carlos said yes)', 'f"Ask {BOSS}. When he said yes: python agent.py carlos {name} yes (or tell me: {BOSS} said yes)'),
  ('f"For Carlos: {p.for_carlos}"', 'f"For {BOSS}: {p.for_carlos}"'),
  ('startswith("For Carlos")', 'startswith(f"For {BOSS}")'),
  ('"key set, but no Supplend voice ID in config.json"', 'f"key set, but no {NAME} voice ID in config.json"'),
  ('else "free Dutch stand-in voice"', 'else f"free {LANG} stand-in voice"'))

f("vagent/chat.py",
  ("from .core import AgentError,", "from .core import BOSS, NAME, RULES, AgentError,"),
  ('"What\'s the concept number, like C012? (say none if Carlos hasn\'t', 'f"What\'s the concept number, like C012? (say none if {BOSS} hasn\'t'),
  ('"Which TEEP stage: Trigger, Exploration, Evaluation or Purchase? (none', 'f"Which {manager.TEEP[\'label\']}: {manager.listed(manager.STAGES, \'or\')}? (none'),
  ('"How long: 15, 30 or 60 seconds?"', 'f"How long: {manager.listed(manager.LENGTHS, \'or\')} seconds?"'),
  ('("Give me a concept, like: C012, the pedicure gave up on me, 30s. Or paste a brief from Carlos or Thomas.',
   '(f"Give me a concept, like: {RULES[\'example_brief\']}. Or paste a brief from {\' or \'.join(manager.CHOICES[\'source\'])}.'),
  ('        "Carlos said yes, notes,', '        f"{BOSS} said yes, notes,'),
  ('re.fullmatch(r"carlos (said|says) yes", low)', 're.fullmatch(rf"{BOSS.lower()} (said|says) yes", low)'),
  ('"Noted: Carlos said yes to " +', 'f"Noted: {BOSS} said yes to " +'),
  ("When he did, tell me: Carlos said yes.", "When he did, tell me: {BOSS} said yes."),
  ("a new Supplend ad idea", "a new {NAME} ad idea"),
  ("say yes for Carlos either", "say yes for {BOSS} either"))

f("agent.py",
  ("from vagent.core import AgentError,", "from vagent.core import BOSS, NAME, AgentError,"),
  ('"Noted: Carlos said yes to " +', 'f"Noted: {BOSS} said yes to " +'),
  ('help="text file with a brief from Carlos or Thomas"', 'help=f"text file with a brief from {\' or \'.join(CHOICES[\'source\'])}"'),
  ('description="Supplend ad team"', 'description=f"{NAME} ad team"'))

bad, done = 0, {}
for name, pairs in E.items():
    t = (B / name).read_bytes().decode()
    for a, b in pairs:
        if t.count(a) != 1:
            bad += 1
            print(name, t.count(a), repr(a[:110]))
            continue
        t = t.replace(a, b)
    done[name] = t
if bad:
    sys.exit(f"{bad} problems, nothing written")
for name, t in done.items():
    (R / name).write_bytes(t.encode())
print("written", len(done))
