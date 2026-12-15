"""Runs the team. Works like a recipe: a step runs again only when something it depends on changed.

Files you edited are kept, and everything after them is made again. state.json remembers what was made from what.
"""
import os
import re
import shutil
import time

from agents import audio, editor, hookwriter, manager, reviewer, scriptwriter, strategist, visual
from . import spend
from .core import BOSS, LANG, NAME, PROJECTS, STOP, AgentError, Project, Stopped, brand, config, digest, file_digest, open_work, read_json, slug, team, write_json
from .providers import claude, elevenlabs, higgsfield
from .status import LIVE_FILE, STEPS, Status

WRITING = ("strategy", "hooks", "scripts")
RUN = {"plan": manager.plan, "strategy": strategist.strategy, "hooks": hookwriter.hooks, "scripts": scriptwriter.scripts, "shots": visual.shots,
       "audio": audio.audio, "clips": visual.clips, "edit": editor.edit, "review": reviewer.review, "report": manager.report}
CHECK = {"strategy": strategist.check, "hooks": hookwriter.check, "scripts": scriptwriter.check, "shots": visual.check_shots,
         "audio": audio.check, "clips": visual.check_clips, "edit": editor.check}
OUT = {"strategy": ["strategy.md"], "hooks": ["hooks.md"], "scripts": ["scripts.md"], "shots": ["shotlist.json", "prompts.json"]}  # yours to edit
AGENT = {s: a for s, a, _ in STEPS}
ORDER = [s for s, _, _ in STEPS]


def inputs(p, step):
    """Fingerprint of everything a step depends on."""
    b = p.brief
    text = lambda f: p.path(f).read_text(encoding="utf-8-sig").replace("\r\n", "\n") if p.path(f).exists() else ""
    core = [b.get(k) for k in manager.OLD_FIELDS]
    if not p.old:  # confirming a suggestion, or adding the concept number, page or ClickUp fields, doesn't rewrite anything
        core += [b["request"], *[manager.card(p)[k][0] for k in ("insight", "stage", "who", "emotion")]]
    if step == "strategy":
        return digest(core)
    if step == "hooks":
        return digest(core, text("strategy.md"))
    if step == "scripts":  # ticking other hooks doesn't rewrite the scripts
        return digest(core, text("strategy.md"), re.sub(r"^([-*] )\[[ xX]?\]", r"\1[]", text("hooks.md"), flags=re.M))
    if step == "shots":
        return digest(b["length"], text("hooks.md"), text("scripts.md"))
    if step == "review" and not p.old:  # cheap, so new rules are checked right away
        return digest(inputs(p, "edit"), brand("reviewer"), manager.card(p), core)
    if step in ("edit", "review"):
        shared = [file_digest(p.asset(k, editor.media.AUDIO_EXT)) for k in ("music", "click")] if not p.old else None
        files = [f for d in ("audio", "audio/wav", "clips", "assets") if p.path(d).exists() for f in sorted(p.path(d).iterdir())
                 if f.is_file() and f.suffix.lower() in editor.media.VIDEO_EXT | editor.media.IMAGE_EXT | editor.media.AUDIO_EXT]
        look = [p.cfg[k] for k in ("fps", "music_volume", "sfx_volume", "loudness", "caption_words", "caption_font")]
        return digest(text("shotlist.json"), b["formats"], look, [[f.name, file_digest(f)] for f in files], *([] if p.old else [p.cfg["caption_size"], p.cfg["max_shot"], shared]))
    return None  # always runs: cheap, or only makes what is missing


def made(p, step, state):
    """Is the output still there?"""
    if step in OUT:
        return all(p.path(f).exists() for f in OUT[step])
    if step == "edit":
        idx = read_json(p.path("renders/index.json"))
        return bool(idx) and all(p.path(v["dir"], f).exists() for v in idx["variants"] for f in v["files"].values())
    return step == "review" and p.path("review.json").exists()


class Lock:
    """One run per project. Windows frees it by itself if the run dies."""

    def __init__(self, p):
        self.f = open(p.path(".lock"), "a+")
        try:
            self.f.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.f.close()
            raise AgentError(f"The team is already working on {p.name}")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.f.close()


def start(text, name=None, demo=False, options=None, parsed=None):
    """Make a new ad project from a brief. Returns its name."""
    p = Project("new-ad", demo=demo)
    b = manager.make_brief(p, text, options, parsed)
    name = name or slug(" ".join(["demo" if demo else "", b["concept"], b["title"]]))
    p = Project(name, demo=demo)
    if p.dir.exists():
        raise AgentError(f"There is already a project called {name}. Pick another name, or run: python agent.py continue {name}")
    for d in ("assets", "audio", "clips", "renders", "stills"):
        p.path(d).mkdir(parents=True)
    p.write_json("brief.json", b)
    spend.write_status(p)
    return name


def uses_claude(demo=False):
    """Why to ask first, or an empty string when the run is free."""
    return "" if claude.mode(demo) == "placeholder" else "This uses your Claude plan" if claude.mode(demo) == "cli" else "This uses your Claude API credit"


def quote(p):
    """What the next steps would buy by themselves, and everything still planned."""
    (now, plan), sound = visual.quote(p), audio.quote(p)
    return spend.Quote(p, [r for r in now + sound if r[1]], [r for r in plan + sound if r[1]])


def quote_details(p, q, rows, over):
    items = [{"service": service, "name": spend.NAMES[service], "count": count, "what": what,
              "unit_price": price, "total": round(count * price, 1)}
             for service, count, what, price in rows if count]
    totals = {service: round(q.total(rows, service), 1) for service in spend.NAMES if q.total(rows, service)}
    clips = sum(count for service, count, what, _ in rows if service == "higgsfield" and what == "Kling clips")
    dollars = visual.dollars(p, clips)
    return {
        "scope": "concept" if over else "next_steps",
        "items": items,
        "totals": totals,
        "estimated_usd": round(dollars, 2) if dollars is not None else None,
        "carlos_required": bool(over),
        "carlos_limits": [{"service": service, "name": spend.NAMES[service], "total": round(total, 1),
                           "limit": p.cfg["carlos_limit"][service]} for service, total in over.items()],
        "decision": "pending",
    }


def decline_quote(name):
    """Stop at a pending spend quote without buying any of its items."""
    p = Project(name)
    with Lock(p):
        data = read_json(p.path("status.json"), {})
        quote_data = data.get("credit_quote")
        if data.get("state") != "waiting" or not quote_data or quote_data.get("decision") != "pending":
            raise AgentError("There is no credit quote waiting for your decision.")
        quote_data["decision"] = "declined"
        data["state"] = "stopped"
        data["decisions"] = [d for d in data.get("decisions", []) if d.get("kind") != "credit_quote"]
        data["updated"] = time.time()
        data["log"] = (data.get("log", []) + [
            f"[{time.strftime('%H:%M:%S')}] You declined the credit quote. No items from it were bought."
        ])[-200:]
        write_json(p.path("status.json"), data)
        if read_json(LIVE_FILE, {}).get("project") == name:
            write_json(LIVE_FILE, data)
    return "Okay, we won't use this quote. The run is stopped; no items from it will be bought."


def _update_reuse_wait(p):
    data = read_json(p.path("status.json"), {})
    pending = visual.pending_reuse(p)
    if pending:
        count = sum(len(options) for options in pending.values())
        decision = {
            "agent": "visual",
            "kind": "asset_reuse",
            "what": f"{team()['visual']} found {count} possible clips in earlier projects for {len(pending)} shots. Choose whether to reuse or skip each shot.",
            "how": f"Review shots.md. To reuse a match: python agent.py reuse {p.name} <target-clip> <number>. To skip: python agent.py skip-reuse {p.name} <target-clip>. Then continue.",
        }
    else:
        decision = {
            "agent": "visual",
            "kind": "asset_reuse",
            "what": "Reuse review complete. No new clips have been generated for these suggestions.",
            "how": "Say continue when you're ready.",
        }
    data["decisions"] = [d for d in data.get("decisions", []) if d.get("kind") != "asset_reuse"] + [decision]
    data["updated"] = time.time()
    data["log"] = (data.get("log", []) + [f"[{time.strftime('%H:%M:%S')}] {decision['what']}"])[-200:]
    write_json(p.path("status.json"), data)
    if read_json(LIVE_FILE, {}).get("project") == p.name:
        write_json(LIVE_FILE, data)


def approve_reuse(name, target, choice):
    """Approve one suggested clip from an earlier project."""
    p = Project(name)
    with Lock(p):
        data = read_json(p.path("status.json"), {})
        if data.get("state") != "waiting" or not any(d.get("kind") == "asset_reuse" for d in data.get("decisions", [])):
            raise AgentError("There is no reusable-clip review waiting for your choice.")
        candidate = visual.approve_reuse(p, target, choice)
        _update_reuse_wait(p)
    return f"Approved reuse for {target}: {candidate['project']}/{candidate['directory']}/{candidate['file']}. Say continue when you're ready."


def skip_reuse(name, target):
    """Decline all suggested clips for one shot."""
    p = Project(name)
    with Lock(p):
        data = read_json(p.path("status.json"), {})
        if data.get("state") != "waiting" or not any(d.get("kind") == "asset_reuse" for d in data.get("decisions", [])):
            raise AgentError("There is no reusable-clip review waiting for your choice.")
        visual.skip_reuse(p, target)
        _update_reuse_wait(p)
    return f"Skipped reuse for {target}. Say continue when you're ready."


def carlos_yes(name):
    """You confirm that Carlos said yes. Records the totals he agreed to. Approving the spend is still a separate step."""
    p = open_work(name)
    if not p.path("shotlist.json").exists():
        raise AgentError("There is no quote yet")
    over = {} if p.demo or p.brief.get("demo") else quote(p).over()
    if not over:
        raise AgentError(f"Nothing here needs {BOSS}'s OK")
    spend.carlos_yes(p, over)
    data = read_json(p.path("status.json"), {})
    credit_quote = data.get("credit_quote")
    if data.get("state") == "waiting" and credit_quote and credit_quote.get("carlos_required"):
        credit_quote["carlos_required"] = False
        credit_quote["carlos_approved"] = True
        data["updated"] = time.time()
        write_json(p.path("status.json"), data)
        if read_json(LIVE_FILE, {}).get("project") == name:
            write_json(LIVE_FILE, data)
    return over


def carlos_text(p, over):
    return (f"{BOSS} has to say yes first: " + " and ".join(f"{spend.num(v)} {spend.NAMES[k]} credits for this concept in total (limit {spend.num(p.cfg['carlos_limit'][k])})" for k, v in over.items()) + ".")


def approval(p):
    """Your OK covers exactly these words, shots, prompts, stills, prices and this voice."""
    files = ("brief.json", "strategy.md", "hooks.md", "scripts.md", "shotlist.json", "prompts.json", "stills/approved.json")
    more = [file_digest(p.path("brief.yaml")), file_digest(p.path("audio/direction.json")), quote(p).now] if p.job else []  # a job's OK also covers the exact items and prices
    return digest(*(file_digest(p.path(f)) or "" for f in files), p.cfg["credits"], p.cfg["elevenlabs_voice_id"], elevenlabs.ready(), higgsfield.ready(), *more)


def check_quote(p):
    """You can only approve the quote you were shown."""
    if read_json(p.path("state.json"), {}).get("asked") != approval(p):
        raise AgentError("Something changed since the last quote, or there is none yet. Say continue to see what it costs now, then approve.")


def run(name, redo=None, live=False, approve=False):
    """Bring a project up to date. redo: make this step and everything after it again. live: leave demo mode. approve: OK to spend credits."""
    p = Project(name)
    b = p.brief
    if redo and redo not in ORDER:
        raise AgentError(f"Unknown step {redo}. Steps: {', '.join(ORDER)}")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise AgentError("ffmpeg is not installed or not on PATH. Run: python agent.py doctor")
    if approve:
        check_quote(p)
    with Lock(p):
        if live and b.get("demo"):
            b["demo"] = False
            p.write_json("brief.json", b)
        p.demo = bool(b.get("demo"))
        p.st = st = Status(p.dir, b["request"])
        state = read_json(p.path("state.json"), {})
        step = "plan"
        try:
            for step in ORDER:
                STOP.check()
                if step == "audio":
                    q = quote(p)
                    over = {} if p.demo else q.over()
                    if not p.old:
                        visual.write_sheet(p, q)
                    if q.now:
                        state["asked"] = approval(p)
                        write_json(p.path("state.json"), state)
                    if q.now and over:  # no flag skips this: only: python agent.py carlos <project> yes
                        p.decide("manager", f"{carlos_text(p, over)} {q.text(q.plan)}.", f"Ask {BOSS}. When he said yes: python agent.py carlos {name} yes (or tell me: {BOSS} said yes). Then approve the spend")
                        st.wait(p.decisions, quote_details(p, q, q.plan, over))
                        return p
                    if q.now and approve:
                        state["approved"] = approval(p)
                        write_json(p.path("state.json"), state)
                    if q.now and state.get("approved") != approval(p):
                        credit_quote = quote_details(p, q, q.now, {})
                        usd = credit_quote["estimated_usd"]
                        p.decide("manager", f"The next steps cost credits. {q.text(q.now)}." + (f" Higgsfield's API bills this as about ${usd:.2f}." if usd else "") + " OK to go?",
                                 f"Check shots.md, then say approve (or: python agent.py approve {name})")
                        st.wait(p.decisions, credit_quote)
                        return p
                    p.may_spend = bool(q.now)
                    if over:
                        p.decide("manager", f"{carlos_text(p, over)} {q.text(q.plan)}.", f"Don't make the AI shots before he does. Then: python agent.py carlos {name} yes")
                one_step(p, st, state, step, bool(redo) and ORDER.index(step) >= ORDER.index(redo))
                if step == "shots" and not p.old:
                    suggestions = visual.reuse_suggestions(p)
                    if suggestions:
                        visual.write_sheet(p, quote(p))
                        pending = visual.pending_reuse(p)
                        count = sum(len(options) for options in pending.values())
                        p.decisions.append({
                            "agent": "visual",
                            "kind": "asset_reuse",
                            "what": f"{team()['visual']} found {count} possible clips in earlier projects for {len(pending)} shots. Choose whether to reuse or skip each shot.",
                            "how": f"Review shots.md. To reuse a match: python agent.py reuse {name} <target-clip> <number>. To skip: python agent.py skip-reuse {name} <target-clip>. Then continue.",
                        })
                        st.wait(p.decisions)
                        return p
                if step == "clips" and state.pop("approved", None):  # used up: buying anything again needs a new OK
                    write_json(p.path("state.json"), state)
            ads = [{k: v.get(k) for k in ("id", "hook", "en", "hook_type", "dir", "files", "seconds", "placeholders")} for v in read_json(p.path("renders/index.json"))["variants"]]
            st.finish(f"projects/{name}/renders", ads, p.decisions)
            return p
        except (Stopped, KeyboardInterrupt):
            st.stopped(step)
            raise
        except Exception as e:  # show every failure in the office, then pass it on
            st.fail(step, str(e))
            raise


def one_step(p, st, state, step, force):
    agent, old = AGENT[step], state.get(step, {})
    rules = digest(brand(agent)) if step in OUT and not p.old else None
    sig = inputs(p, step)
    mode = "placeholder" if claude.mode(p.demo) == "placeholder" else "claude"
    upgrade = old.get("mode") == "placeholder" and mode == "claude"  # templates get replaced once Claude is there
    files = OUT.get(step, [])
    edited = bool(old) and any(p.path(f).exists() and file_digest(p.path(f)) != old.get("out", {}).get(f) for f in files)
    if sig and made(p, step, state) and not force:
        if old.get("in") == sig and not upgrade or not old or edited:
            if edited and old.get("in") != sig:
                p.decide(agent, f"You edited {' and '.join(files)}, so I kept it, but the steps before it changed too.",
                         f"To have it made again: python agent.py continue {p.name} --from {step}")
            if rules and old.get("rules") not in (None, rules):  # marked, not rewritten: Carlos may have approved these words
                p.decide(agent, f"The brand rules changed after {files[0]} was written, so it may be out of date.", f"To have it made again: python agent.py continue {p.name} --from {step}")
            # yours: from now on it counts as hand-made, so nothing overwrites it unless you ask
            if old.get("in") != sig or edited:
                state[step] = {"in": sig, "mode": "yours" if edited or not old else old["mode"], "out": old.get("out", {f: None for f in files}),
                               "rules": old.get("rules", rules), "flags": old.get("flags", [])}
                write_json(p.path("state.json"), state)
            if step in CHECK and files:
                for x in CHECK[step](p)[:3]:
                    p.decide(agent, x)
            restore_flags(p, step, old)
            st.skip(step, "Kept your version" if edited else "Already up to date")
            return
    if p.old and step in WRITING:
        raise AgentError("This ad is from before the Supplend rebuild, so the team can't rewrite it. Edit its files by hand, or start a new ad.")
    st.start(step, STEPS[ORDER.index(step)][2])
    if p.demo:
        # so you can watch the handoffs in the office: at 90% the next one leaves their office
        if step in ("audio", "clips", "edit"):  # long enough by themselves
            STOP.on.wait(1.5)
        else:
            STOP.on.wait(4)
            st.progress(step, 90)
            STOP.on.wait(4)
        STOP.check()
    if step == "shots":
        p.before, p.fresh = (read_json(p.path("shotlist.json"), {}), read_json(p.path("prompts.json"), {})), force or upgrade
    for f in files:
        p.backup(f)
    known, p.for_carlos = len(p.decisions), ""
    from_brief = not p.old and bool(p.brief["source"])  # a brief from Carlos or Thomas is followed: problems are shown to you, not rewritten
    message, problems = RUN[step](p), []
    if files:  # saved before the checks, so a stop in between doesn't make this look hand-made
        state[step] = {"in": inputs(p, step), "mode": mode, "out": {f: file_digest(p.path(f)) for f in files}, "rules": rules, "flags": p.decisions[known:]}
        write_json(p.path("state.json"), state)
    for attempt in range(2):
        problems = CHECK[step](p) if step in CHECK else []
        if not problems and files and mode == "claude" and step in p.cfg["manager_checks"]:
            st.progress(step, 90, f"{team()['manager']} is checking it")
            problems = manager.ai_check(p, agent, files)
        if not problems or attempt or not files or mode == "placeholder" or from_brief:
            break
        st.log(f"{team()['manager']} sent it back: {problems[0]}", step)
        try:
            message = RUN[step](p, "\n".join(problems))
        except Stopped:
            raise
        except AgentError as e:  # the first version is still there, so keep it and tell the user
            st.log(f"Second try didn't work ({e}), keeping the first version", step)
            break
    if p.for_carlos:
        p.decide(agent, f"For {BOSS}: {p.for_carlos}", "Put his answer in the file, then continue")
    for x in problems[:3]:
        p.decide(agent, x, "Edit the file, then continue" if files else "")
    state[step] = {"in": inputs(p, step), "mode": mode, "out": {f: file_digest(p.path(f)) for f in files}, "rules": rules, "flags": p.decisions[known:]}
    write_json(p.path("state.json"), state)
    st.done(step, message + ("" if not problems else f" ({len(problems)} note{'s' * (len(problems) > 1)})"))


def restore_flags(p, step, old):
    """A skipped step still has the open points from when it ran."""
    for d in old.get("flags", []):
        if not OUT.get(step) or d["what"].startswith(f"For {BOSS}"):
            p.decide(d["agent"], d["what"], d["how"])


def ads_list():
    """Every ad project, newest first."""
    out = []
    for d in PROJECTS.iterdir() if PROJECTS.exists() else []:
        if (d / "brief.json").exists():
            st = read_json(d / "status.json", {})
            out.append({"name": d.name, "state": st.get("state", "new"), "updated": st.get("updated", d.stat().st_mtime)})
    return sorted(out, key=lambda x: -x["updated"])


def notes(name):
    """Open KapeCut notes for every ad in a project."""
    from .kapecut import open_notes
    p, out = open_work(name), []
    for v in read_json(p.path("renders/index.json"), {"variants": []})["variants"]:
        out += [{"ad": v["id"], "n": n["n"], "text": n["text"], "scene": n.get("scene"), "time": n.get("time")} for n in open_notes(p.path(v["dir"]))]
    for n in open_notes(p.dir):  # pinned with the main folder open, where the Scenes are renders/A/scene-1.html
        ad = re.match(r"renders/([^/_]+)", n.get("scene") or "")
        out.append({"ad": ad[1] if ad else "?", "n": n["n"], "text": n["text"], "scene": n.get("scene"), "time": n.get("sceneTime", n.get("time"))})
    return out


def tools(demo=False):
    return {"Claude": {"api": "API key", "cli": "your Claude Code login", "placeholder": "templates"}[claude.mode(demo)],
            "ElevenLabs": ("connected" if config()["elevenlabs_voice_id"] else f"key set, but no {NAME} voice ID in config.json") if elevenlabs.ready() else f"free {LANG} stand-in voice",
            "Higgsfield": "connected" if higgsfield.ready() else "no API key: prompts to run by hand, placeholder cards until then"}
