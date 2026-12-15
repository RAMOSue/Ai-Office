"""Supplend ad team. Run from the VS Code terminal.

  python agent.py ad "C012, the pedicure gave up on me, 30s"    make ads from a brief (or --file brief.txt)
  python agent.py ad "..." --demo                same, with free placeholders only
  python agent.py chat                           talk to the Manager
  python agent.py continue <project>             carry on after you edited a file (--from hooks redoes that step and the rest)
  python agent.py reuse <project> <target-clip> <number>  approve one suggested clip from an earlier project
  python agent.py skip-reuse <project> <target-clip>      skip reuse suggestions for one shot
  python agent.py stills <project> [names]       you looked at the stills in stills/, they may be animated
  python agent.py approve <project>              OK the credits and make the voice and clips
  python agent.py carlos <project> yes           Carlos said yes to a quote over the limit
  python agent.py spent <project> nano_banana_pro 3 6    log credits used by hand (model, count, credits)
  python agent.py qa <project> A nail=pass voice=fail    record what you saw or heard (no marks = show the checklist)
  python agent.py status [project]               where things are and what needs you
  python agent.py notes <project>                open KapeCut notes
  python agent.py result <project> A spend=2400 roas=2.1    log how an ad did (winner, mid or loser). For a job it may propose a lesson
  python agent.py open <project>                 open the ad's folder, and KapeCut if it is closed
  python agent.py office                         open the 3D studio
  python agent.py doctor                         check tools and accounts

Producer tools. <job> is jobs/<client>/<job>, or a project name. Free, except buy. No Claude calls.
  python agent.py check <job> [--final]          are the files complete, are the claims approved (exit code 1 when not)
  python agent.py render <job> [--final]         cut every ad in every ratio. --final runs the check first
  python agent.py mix <job>                      voice, ducked music and effects, in mix/
  python agent.py captions <job>                 .srt and .ass, in captions/
  python agent.py frames <job> [files] [--at 0,1.5 | --count 6] [--clips]    frames and a contact sheet
  python agent.py footage <job> [files]          find the shots in raw footage, writes clips.json (--scene 0.1 for dark footage)
  python agent.py match <job>                    compare the shot list with the described footage: matched, uncertain, missing (with NEEDED CLIP cards)
  python agent.py refs <job> [files]             the same for reference videos, writes refs.json
  python agent.py kapecut <job>                  refresh the KapeCut projects and list the open Notes
  python agent.py pack <job>                     CapCut edit pack in pack/, with HOW-TO.md and the NEEDED CLIP cards
  python agent.py review <job> [file]            save the Reviewer's reply (default <job>/reviewer-reply.txt) as review.json and review.md
  python agent.py using <job> <skill> [--done]   log that you loaded a skill (or are done), so the office lights its helper
  python agent.py quote <job>                    items x price = total. Then approve <job>, then buy <job>
  python agent.py buy <job>                      spend credits, only on the exact quote Runard approved

carlos, spent, stills, notes and result also take a job.

Lessons (proposals wait in learning/inbox.md; approve writes them, with a backup and a CHANGELOG.md line):
  python agent.py lessons list | sweep | for <client>
  python agent.py lessons approve L001 --reason "..." [--general --to .claude/skills/<skill>/SKILL.md]
  python agent.py lessons reject|retire|renew L001 --reason "..."
  python agent.py lessons add --scope client:<id>|general --source feedback|research --kind lesson|spec|trend --evidence "..." --text "..." [--to ...]
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agents.manager import CHOICES  # noqa: E402
from vagent.core import BOSS, NAME, AgentError, Project, load_env, open_work, read_json, team  # noqa: E402


OPTIONS = ("variants", "length", "concept", "title", "source", "insight", "stage", "who", "emotion", "page", "style", "destination", "bucket", "offer", "audience", "platform", "facts")


def ask_first(a, demo, what):
    """Nothing uses Claude before you say yes."""
    from vagent.studio import uses_claude
    why = uses_claude(demo)
    if not why or a.yes:
        return
    if not sys.stdin.isatty():
        raise AgentError(f"{why}. Runard has to OK that first. Then add --yes, or use --demo for a free run.")
    if input(f"{why} ({what}). Start? (y/n) ").strip().lower() not in ("y", "yes"):
        raise AgentError("Nothing started. Add --demo for a free run.")


def run(name, no_open=False, **k):
    from vagent import studio
    from vagent.chat import Chat
    from vagent.kapecut import open_folder
    studio.run(name, **k)
    print("\n" + Chat(name).status())
    if not no_open and read_json(Project(name).path("status.json"))["state"] == "done":
        open_folder(Project(name).path("renders"))


def cmd_ad(a):
    from vagent import studio
    text = "\n".join(x for x in (a.brief, Path(a.file).read_text(encoding="utf-8-sig") if a.file else "") if x)
    if not text.strip():
        raise AgentError("Give me a brief, or --file with one")
    ask_first(a, a.demo, "about 6 to 9 calls for one ad")
    name = studio.start(text, a.name, a.demo, {k: getattr(a, k) for k in OPTIONS})
    print(f"Project: projects/{name}")
    run(name, a.no_open)


def cmd_continue(a):
    ask_first(a, Project(a.project).brief.get("demo") and not a.live, "only for the steps that changed")
    run(a.project, a.no_open, redo=a.step, live=a.live)


def work(a, any_client=False):
    """The job or project a tool works on."""
    p = open_work(a.project, any_client)
    p.demo = bool(p.brief.get("demo"))
    return p


def tool(name, *options):
    """A command that runs vagent.tools.<name> and prints what it made."""
    def cmd(a):
        from vagent import office, tools
        p = work(a)
        with office.track(p, {"kapecut_sync": "kapecut"}.get(name, name)):
            print("\n".join(getattr(tools, name)(p, **{k: getattr(a, k) for k in options})))
    return cmd


def cmd_check(a):
    from vagent.check import is_final, problems
    from vagent.office import track
    p = work(a, any_client=True)
    with track(p, "check", "agent.py check" + (" --final" if a.final else "")):
        bad, notes = problems(p, a.final)
    for x in notes:
        print(f"Note: {x}")
    for x in bad:
        print(f"FAIL: {x}")
    print(f"Check {'FAILED: ' + str(len(bad)) + ' problems' if bad else 'passed'} ({'final' if a.final or is_final(p) else 'draft'}) for {p.name}")
    return 1 if bad else 0


def cmd_review(a):
    from vagent.review import save
    p = work(a, any_client=True)
    f = Path(a.file) if a.file else p.path("reviewer-reply.txt")
    text = sys.stdin.read() if a.file == "-" else f.read_text(encoding="utf-8-sig") if f.exists() else ""
    if not text.strip():
        raise AgentError(f"No reply from the Reviewer in {a.file or f}")
    from vagent.office import track
    with track(p, "review"):
        out = save(p, text)
    print("\n".join(out))
    return 1 if out[-1].startswith("STOP") else 0


def cmd_using(a):
    """The Producer logs that it loaded a skill (or is done with it), so the office can light the helper. Nothing else."""
    from vagent.office import log
    p = work(a, any_client=True)
    if not p.job:
        raise AgentError("using works on jobs only: jobs/<client>/<job>")
    if a.skill != "*" and not (Path(__file__).resolve().parent / ".claude/skills" / a.skill / "SKILL.md").exists():
        raise AgentError(f"No skill {a.skill} in .claude/skills/")
    log(p.dir, "end" if a.done else "start", "skill", a.skill, f"skill {a.skill}")
    print(f"{'Done with' if a.done else 'Using'} {'every skill' if a.skill == '*' else a.skill} on {p.name}")


def cmd_approve(a):
    if open_work(a.project).job:
        return tool("approve")(a)
    run(a.project, a.no_open, approve=True)


def cmd_reuse(a):
    from vagent.studio import approve_reuse
    print(approve_reuse(a.project, a.target, a.choice))


def cmd_skip_reuse(a):
    from vagent.studio import skip_reuse
    print(skip_reuse(a.project, a.target))


def cmd_stills(a):
    from agents.visual import approve_stills
    new = approve_stills(open_work(a.project), a.names)
    print(f"Approved: {', '.join(new)}. Run continue to go on." if new else "Those were already approved.")


def cmd_carlos(a):
    from vagent import spend, studio
    over = studio.carlos_yes(a.project)
    print(f"Noted: {BOSS} said yes to " + " and ".join(f"{spend.num(v)} {spend.NAMES[k]} credits" for k, v in over.items()) + f". Next: python agent.py approve {a.project}")


def cmd_spent(a):
    from vagent.spend import manual
    manual(a.project, a.model, a.count, a.credits, a.note)
    print(f"Logged in {open_work(a.project).path('STATUS.md')}")


def cmd_qa(a):
    from agents.reviewer import POINTS, mark, write_qa
    p, marks = Project(a.project), dict(m.split("=", 1) for m in a.marks if "=" in m)
    if marks and not a.ad:
        raise AgentError("Say which ad, like: qa " + a.project + " A nail=pass")
    rows = {a.ad.upper(): mark(p, a.ad, marks, a.by, a.note)} if marks else write_qa(p)
    for ad, points in rows.items():
        print(f"Ad {ad}")
        for k in POINTS:
            print(f"  {k:7} {points[k][0]:20} {points[k][1]}")


def cmd_chat(a):
    from vagent.chat import HELP, Chat
    chat, boss = Chat(a.project, a.demo), team()["manager"]
    print(f"{boss}: Hi! {HELP}\n(type quit to leave)")
    while True:
        try:
            text = input("You: ")
        except (EOFError, KeyboardInterrupt):
            break
        if text.strip().lower() in ("quit", "exit", "bye"):
            break
        try:
            reply, job = chat.send(text)
            print(f"{boss}: {reply}")
            if job:
                job()
                print(f"{boss}: {chat.status()}")
        except AgentError as e:
            print(f"{boss}: {e}")


def cmd_status(a):
    from vagent.chat import Chat
    print(Chat(a.project).status())


def cmd_notes(a):
    from vagent.chat import Chat
    print(Chat(a.project).notes())


def cmd_result(a):
    from vagent.tools import log_result
    p = open_work(a.project)
    r = log_result(p, a.ad, dict(m.split("=", 1) for m in a.metrics if "=" in m), a.note)
    print(f"Logged for ad {r['variant']}: {r['hook']}. {r['label'].capitalize()}.")
    if p.job:
        from vagent.learning import from_result
        print("\n".join(from_result(p, r)))


def cmd_lessons(a):
    from vagent import learning
    if a.action in ("approve", "reject", "retire", "renew") and not a.id:
        raise AgentError(f"Say which lesson: lessons {a.action} L001 --reason \"...\"")
    out = {"list": lambda: learning.listing(), "sweep": lambda: learning.sweep(),
           "for": lambda: learning.applies(a.id) or [f"No approved lessons for {a.id} yet."],
           "approve": lambda: learning.approve(a.id, a.reason, a.general, a.to), "reject": lambda: learning.reject(a.id, a.reason),
           "retire": lambda: learning.retire(a.id, a.reason), "renew": lambda: learning.renew(a.id, a.reason),
           "add": lambda: learning.add(a.scope, a.source, a.kind, a.evidence, a.text, a.to)}[a.action]()
    print("\n".join(out))


def cmd_open(a):
    from vagent.kapecut import open_folder, start_app
    p = Project(a.project)
    if not p.dir.exists():
        raise AgentError(f"No project called {a.project}")
    v = next((x for x in read_json(p.path("renders/index.json"), {"variants": []})["variants"] if x["id"] == (a.ad or "A").upper()), None)
    d = p.path(v["dir"]) if v else p.dir
    open_folder(d)
    start_app()
    print(f"In KapeCut press Open folder and pick: {d}" if v else f"No finished ads yet. Opened {d}")


def cmd_office(a):
    from office.server import serve
    serve(a.port, open_browser=not a.no_browser)


def cmd_doctor(_):
    from vagent import kapecut, studio
    ok = True
    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        print(f"{tool:11} {'OK' if path else 'MISSING'}")
        ok &= bool(path)
    for k, v in studio.tools().items():
        print(f"{k:11} {v}")
    print(f"{'KapeCut':11} {kapecut.connection()['detail']}")
    if not ok:
        print("\nInstall ffmpeg on Windows:  winget install Gyan.FFmpeg   then reopen VS Code.")
    return 0 if ok else 1


def main():
    load_env()
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError):
            pass
    ap = argparse.ArgumentParser(description=f"{NAME} ad team", epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        s = sub.add_parser(name)
        for names, kw in args:
            s.add_argument(*names, **kw)
        s.set_defaults(fn=fn)
    arg = lambda *n, **k: (n, k)
    quiet = arg("--no-open", action="store_true", help="don't open the folder when done")
    sure = arg("--yes", action="store_true", help="you already said yes to using Claude")
    add("ad", cmd_ad, arg("brief", nargs="?", default=""), arg("--file", help=f"text file with a brief from {' or '.join(CHOICES['source'])}"), arg("--name"), arg("--variants", type=int), arg("--length", type=int),
        *[arg(f"--{k}", choices=CHOICES.get(k)) for k in OPTIONS[2:]], arg("--demo", action="store_true"), sure, quiet)
    add("continue", cmd_continue, arg("project"), arg("--from", dest="step"), arg("--live", action="store_true", help="switch a demo project to the real tools"), sure, quiet)
    add("approve", cmd_approve, arg("project"), quiet)
    add("reuse", cmd_reuse, arg("project"), arg("target"), arg("choice", type=int))
    add("skip-reuse", cmd_skip_reuse, arg("project"), arg("target"))
    add("stills", cmd_stills, arg("project"), arg("names", nargs="*"))
    add("carlos", cmd_carlos, arg("project"), arg("yes", choices=["yes"]))
    add("spent", cmd_spent, arg("project"), arg("model"), arg("count", type=int), arg("credits", type=float), arg("--note", default=""))
    add("qa", cmd_qa, arg("project"), arg("ad", nargs="?"), arg("marks", nargs="*"), arg("--by", default="Runard"), arg("--note", default=""))
    add("chat", cmd_chat, arg("project", nargs="?"), arg("--demo", action="store_true"))
    add("status", cmd_status, arg("project", nargs="?"))
    add("notes", cmd_notes, arg("project", nargs="?"))
    add("result", cmd_result, arg("project"), arg("ad"), arg("metrics", nargs="*"), arg("--note", default=""))
    add("lessons", cmd_lessons, arg("action", choices=["list", "approve", "reject", "retire", "renew", "sweep", "add", "for"]), arg("id", nargs="?", help="lesson id, or the client id for 'for'"),
        arg("--reason", default=""), arg("--general", action="store_true", help="Runard says this lesson is general (no client words allowed)"), arg("--to", help="target file, a general skill's SKILL.md"),
        arg("--scope", default=""), arg("--source", default="feedback"), arg("--kind", default="lesson"), arg("--evidence", default=""), arg("--text", default=""))
    add("open", cmd_open, arg("project"), arg("ad", nargs="?"))
    final = arg("--final", action="store_true", help="the version that will be published")
    files = arg("files", nargs="*")
    scene = arg("--scene", type=float, help="how big a change counts as a cut, 0 to 1. Normal is 0.3, lower finds more cuts in dark or similar shots")
    add("check", cmd_check, arg("project"), final)
    add("review", cmd_review, arg("project"), arg("file", nargs="?"))
    add("render", tool("render", "final"), arg("project"), final)
    add("frames", tool("frames", "files", "at", "count", "clips"), arg("project"), files, arg("--at", default=""), arg("--count", type=int, default=6), arg("--clips", action="store_true"))
    add("footage", tool("footage", "files", "words", "scene"), arg("project"), files, scene, arg("--transcribe", dest="words", action="store_true", help="not built yet"))
    add("refs", tool("refs", "files", "scene"), arg("project"), files, scene)
    add("kapecut", tool("kapecut_sync"), arg("project"))
    for name in ("mix", "captions", "match", "pack", "quote", "buy"):
        add(name, tool(name), arg("project"))
    add("using", cmd_using, arg("project"), arg("skill", nargs="?", default="*"), arg("--done", action="store_true"))
    add("office", cmd_office, arg("--port", type=int, default=8765), arg("--no-browser", action="store_true"))
    add("doctor", cmd_doctor)
    a = ap.parse_args()
    try:
        sys.exit(a.fn(a) or 0)
    except AgentError as e:
        sys.exit(f"Stopped: {e}")
    except KeyboardInterrupt:
        sys.exit("Stopped. Run continue to pick it up again.")


if __name__ == "__main__":
    main()
