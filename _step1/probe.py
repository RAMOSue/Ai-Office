"""Records what live mode WOULD send to Claude, plus constants and checks, without any call.  probe.py <code root> <out.json>"""
import sys, json, re, tempfile, shutil, time
from pathlib import Path
root, out, real = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
from vagent import core
if hasattr(core, "BRAND") and root != real: core.BRAND = real / "brand"
core.TEAM_FILE = real / "office" / "team.json"
tmp = Path(tempfile.mkdtemp()); P0 = tmp / "projects"; P0.mkdir()
core.PROJECTS = P0
from agents import manager, strategist, hookwriter, scriptwriter, visual, audio, editor, reviewer
from vagent import studio, spend, chat, media, kapecut, status
from vagent.providers import claude, elevenlabs, higgsfield
for m in (manager, visual, spend, studio): m.PROJECTS = P0
claude.mode = lambda demo=False: "cli"
shutil.copytree(real / "_step1/before/run", P0 / "x")
got = {}
class Done(Exception): pass
def ask(self, agent, task, schema=None, web=False):
    got[f"{cur}:{agent}:{'web' if web else 'task'}"] = [task, schema]
    if web: return "notes"
    raise Done
core.Project.ask = ask
def go(name, fn):
    global cur; cur = name
    try: r = fn()
    except Done: return
    except Exception as e: r = f"{type(e).__name__}: {e}"
    got["result:" + name] = r
def proj(source="", stage=""):
    b = json.loads((P0/"x/brief.json").read_text(encoding="utf-8")); b["source"] = source; b["stage"] = stage; b["demo"] = False
    (P0/"x/brief.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
    p = core.Project("x"); p.cfg["research"] = True; p.for_carlos = ""; return p
(P0/"x/audio").mkdir(); (P0/"x/clips").mkdir()
sl = json.loads((P0/"x/shotlist.json").read_text(encoding="utf-8"))
lines = {s["id"]: {"seconds": 2.5, "provider": "free voice", "words": []} for s in sl["shots"]}
for src, st in (("", ""), ("Carlos", "Trigger"), ("Thomas", "Purchase")):
    t = f"{src}/{st}/"
    p = proj(src, st); (P0/"x/audio/manifest.json").write_text(json.dumps({"lines": lines}))
    go(t+"read_brief", lambda: manager.read_brief(p, "Long message\nC012 about a thing"))
    go(t+"strategy", lambda: strategist.strategy(p, "fb")); go(t+"hooks", lambda: hookwriter.hooks(p, "fb")); go(t+"scripts", lambda: scriptwriter.scripts(p, "fb"))
    go(t+"shots", lambda: visual.shots(p, "fb")); go(t+"review", lambda: reviewer.review(p))
    go(t+"ai_check", lambda: manager.ai_check(p, "scriptwriter", ["scripts.md"]))
    go(t+"check", lambda: [hookwriter.check(p), scriptwriter.check(p), visual.check_shots(p)])
    go(t+"plan", lambda: [manager.plan(p), p.read("plan.md")])
    go(t+"report", lambda: [manager.report(p), p.decisions, p.read("report.md"), p.read("clickup.md")])
    # break the rules on purpose: no nail first, no pen
    d = json.loads(json.dumps(sl))
    for s in d["shots"]:
        for c in s["clips"]: c["kind"] = "life"
        s["clips"] = s["clips"][:1]
    (P0/"x/shotlist.json").write_text(json.dumps(d)); go(t+"broken", lambda: visual.check_shots(p)); (P0/"x/shotlist.json").write_text(json.dumps(sl))
    r = p.read("scripts.md"); p.write("scripts.md", r.replace("- DEMO:", "- PROOF:")); go(t+"nodemo", lambda: scriptwriter.check(p)); p.write("scripts.md", r)
    idx = json.loads((P0/"x/renders/index.json").read_text(encoding="utf-8")); v = idx["variants"][0]
    media.video_info = lambda f: (1080, 1350 if "4x5" in str(f) else 1920, 900)
    for prov in ("placeholder", "yours"):
        (P0/"x/clips/manifest.json").write_text(json.dumps({c["id"]: {"provider": prov} for s in sl["shots"] for c in s["clips"]}))
        for script in (["Nu met korting, 3 voor €20"], ["Het geneest. 99,7% weg binnen 3 weken. Bologna. doodt de schimmel", "tea-tree-olie aloe vera"], ["Een rustige zin."]):
            for a in ({}, {"fix": "", "humor": True}, {"fix": "", "humor": False, "offer_first": True}, {"fix": "", "humor": False, "unsure_claims": ["u"], "page_fits": False}):
                go(f"{t}points/{prov}/{script[0][:8]}/{json.dumps(a)}", lambda: reviewer.points(p, v, {"script": script}, a, {}))
        long = json.loads(json.dumps(v)); long["cuts"][0]["seconds"] = 3.5
        go(f"{t}long/{prov}", lambda: reviewer.points(p, long, {"script": ["x"]}, {}, {})["shots"])
    c = chat.Chat("x"); go(t+"chat", lambda: c.think("what is next my friend, tell me more"))
    go(t+"over", lambda: studio.carlos_text(p, {"higgsfield": 120}))
    q = spend.Quote(p, [], [("higgsfield", 20, "Kling clips", 7.5)]); go(t+"overlimit", lambda: q.over())
    go(t+"sheet", lambda: [visual.write_sheet(p, q), p.read("shots.md")][1])
    go(t+"spendstatus", lambda: [spend.write_status(p), p.read("STATUS.md")][1])
    for x in ("music_to_buy",): setattr(audio, x, lambda p: True)
for st in ("Trigger", "Exploration", "Evaluation", "Purchase", "Other"):
    got["demo:"+st] = [scriptwriter.template(st), {b: visual.template({"beat": b, "line": "een twee drie vier vijf zes zeven acht negen tien elf twaalf", "see": see}, st) for b in ("HOOK", "MISTAKE", "MOMENT", "ROOT", "DEMO", "PROOF", "CTA", "ZZ") for see in ("", "seen")}]
claude.mode = lambda demo=False: "placeholder"
for title in ("my daughter", "gezin", "real proof", "stop niet in week 3", "how many pens", "a deal", "plain idea"):
    p = proj(); b = p.brief; b["title"] = title; (P0/"x/brief.json").write_text(json.dumps(b)); go("demo-strategy/"+title, lambda: [strategist.strategy(p), p.read("strategy.md"), hookwriter.hooks(p), p.read("hooks.md")])
for text in ("C012, the pedicure gave up on me, 30s", "stage: Trigger. Show nail\npage: x\n5 hooks 60s", "Evaluation, idea, tiktok, 12s", "teep: purchase, title: y"):
    got["parse:"+text] = manager.parse_brief(text); p = proj(); go("make:"+text, lambda: manager.make_brief(p, text))
p = proj(); got["tidy"] = visual.tidy("l", [{"kind": "pen", "source": "ai", "still": "S", "motion": "m"}, {"kind": "talking"}, {"kind": "result", "source": "ai"}])
got["need"] = [visual.need("w " * n) for n in range(1, 40)]; got["reuse_words"] = sorted(visual._reuse_words("the nail in a clip, pen brush"))
got["labels"] = [[s, r, reviewer.label({"spend": s, "roas": r})] for s in (100, 500, 1999, 2000, 9000) for r in (1, 1.49, 1.5, 1.99, 2, 3)] + [reviewer.label({"spend": 400}), reviewer.label({"spend": 600})]
got["ass"] = [media.ass(s, [(0, 1, "nagelverzorgingspen x")], notes=[(0, 1, "n")]) for s in media.SIZES.values()]
got["split"] = [(round(a["frames"]), a["note"]) for a in editor.split(type("P", (), {"cfg": core.config(), "old": True, "path": lambda s, *a: Path(*a)})(), {"frames": 200, "first": 0, "captions": []}, [{"id": "a", "kind": "result"}], {"a": {"file": "a.png", "provider": "yours"}}, 30)]
sent = []; elevenlabs.call_json = lambda n, u, h, b, **k: sent.append(b) or {"audio_base64": ""}; import os; os.environ["ELEVENLABS_API_KEY"] = "fake"; elevenlabs.voice("t", "v", "eleven_v4", tmp / "f"); got["tts_body"] = sent
del os.environ["ELEVENLABS_API_KEY"]; got["tools"] = studio.tools(True)
got["config"] = {k: v for k, v in sorted(core.config().items()) if k != "client"}; got["prompts"] = {a: core.spec(a)[1] for a in core.KNOWS}
def plain(x):
    if isinstance(x, re.Pattern): return [x.pattern, x.flags]
    if isinstance(x, dict): return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [plain(v) for v in x]
    return x if isinstance(x, (str, int, float, bool, type(None))) else None
for m in (manager, strategist, hookwriter, scriptwriter, visual, audio, editor, reviewer, chat, media, kapecut, status, studio, core):
    for k, v in vars(m).items():
        if k.isupper() and (x := plain(v)) is not None: got[f"const:{m.__name__}.{k}"] = x
text = json.dumps(plain(got), indent=1, ensure_ascii=False)  # key order kept: the model sees it in schemas
text = text.replace(json.dumps(str(tmp))[1:-1], "TMP").replace(time.strftime("%Y-%m-%d"), "TODAY")
out.write_text(text, encoding="utf-8"); shutil.rmtree(tmp); print(len(got), "records")
