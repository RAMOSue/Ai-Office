"""The Producer's tools, for a job (jobs/<client>/<job>) or an older project. No Claude calls.

Everything here is free except buy(), which only runs on the exact quote Runard approved.
"""
import datetime
import re
import shutil
import tempfile
from pathlib import Path

from agents import audio, editor, visual
from agents.reviewer import log_result  # noqa: F401  the Producer logs results
from . import check, kapecut, media, spend, studio
from .core import BOSS, CLIENT, JOBS, AgentError, digest, read_json, write_json

NO_TRANSCRIPT = "Transcription: NOT BUILT. Runard still has to choose ElevenLabs speech-to-text (costs credits) or a free local tool."


def free(p):
    """Voice, music and stand-in cards without credits. Demo mode turns the paid services and Claude off, and keeps what was already bought."""
    check.files_ok(p)
    live, p.demo, p.may_spend = p.demo, True, False
    try:
        audio.audio(p)
        visual.clips(p)
    finally:
        p.demo = live


def timelines(p):
    """[(ad, spoken lines, cuts, seconds)] from what is in audio/ and clips/ now."""
    d, au, cl = (read_json(p.path(f)) for f in ("shotlist.json", "audio/manifest.json", "clips/manifest.json"))
    return [(v, *editor.timeline(p, v, {s["id"]: s for s in d["shots"]}, au, cl)) for v in d["variants"]]


def render(p, final=False):
    if final:
        bad, _ = check.problems(p, final=True)
        if bad:
            raise AgentError("final export refused, nothing was rendered:\n  " + "\n  ".join(bad))
    with studio.Lock(p):
        free(p)
        editor.edit(p)
        bad = editor.check(p)
        if bad:
            raise AgentError("; ".join(bad))
        idx = read_json(p.path("renders/index.json"))
        if final:
            fake = [v["id"] for v in idx["variants"] if v["placeholders"]]
            if fake:
                raise AgentError(f"Rendered as a draft, not a final: ad {', '.join(fake)} still has placeholder clips, music or a stand-in voice")
            write_json(p.path("renders/index.json"), {**idx, "final": True})
    return [f"Ad {v['id']}: {v['dir']}, {v['seconds']}s, {', '.join(v['files'])}" + (" (has placeholders)" if v["placeholders"] else "") for v in idx["variants"]]


def mix(p):
    with studio.Lock(p):
        free(p)
        au, out = read_json(p.path("audio/manifest.json")), []
        for v, lines, cuts, secs in timelines(p):
            d = p.path("mix", v["id"])
            d.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory() as tmp:
                editor.mix(p, Path(tmp), lines, au, p.cfg["fps"], secs, editor.click_at(cuts, p.cfg["fps"]))
                for s in ("voice", "music", "sfx", "mix"):
                    shutil.copy2(Path(tmp, f"{s}.m4a"), d)
            out.append(f"Ad {v['id']}: mix/{v['id']}/mix.m4a, {secs:.1f}s, {media.loudness(d / 'mix.m4a'):.1f} LUFS (target {p.cfg['loudness']:g}), plus voice, ducked music and sfx")
    return out


def captions(p):
    with studio.Lock(p):
        free(p)
        out = []
        for v, lines, cuts, _ in timelines(p):
            caps, notes = editor.captions(lines, cuts, p.cfg["fps"])
            p.write(f"captions/{v['id']}.srt", editor.srt_text(caps))
            for fmt in p.brief["formats"]:
                p.write(f"captions/{v['id']}_{fmt.replace(':', 'x')}.ass", editor.ass_text(p, fmt, caps, notes))
            out.append(f"Ad {v['id']}: captions/{v['id']}.srt, {len(caps)} captions, .ass for {', '.join(p.brief['formats'])}")
    return out


# ---------- credits ----------

def quote(p):
    """Show the price and remember exactly what was shown."""
    check.files_ok(p)
    if p.job and audio.music_to_buy(p) and read_json(p.path("audio/direction.json"), {"placeholder": True}).get("placeholder"):
        raise AgentError('Write the music prompt first, in audio/direction.json: {"music": "..."}. Then run quote again')
    with studio.Lock(p):
        q, mark = studio.quote(p), studio.approval(p)
        state = read_json(p.path("state.json"), {})
        write_json(p.path("state.json"), {**state, "asked": mark})
    over = {} if p.demo else q.over()
    out = [f"Buy now: {q.text(q.now) or 'nothing' + (' (demo)' if p.demo else ' (no keys, or no approved stills)')}", f"Everything still planned: {q.text(q.plan) or 'nothing'}", f"Quote fingerprint: {mark}"]
    return out + ([studio.carlos_text(p, over)] if over else []) + ([f"Needs Runard's OK on this exact quote. Then: approve, and {'buy' if p.job else 'it runs'}"] if q.now else [])


def no_carlos(p, q):
    over = q.over()
    if over:
        raise AgentError(f"{studio.carlos_text(p, over)} When {BOSS} said yes: python agent.py carlos <job> yes")


def approve(p):
    """Runard said yes to the quote that was just shown."""
    studio.check_quote(p)
    with studio.Lock(p):
        q = studio.quote(p)
        if p.demo or not q.now:
            raise AgentError("There is nothing to buy")
        no_carlos(p, q)
        write_json(p.path("state.json"), {**read_json(p.path("state.json")), "approved": studio.approval(p)})
    return [f"Approved: {q.text(q.now)}. Nothing is bought until you run buy"]


def buy(p):
    """The only tool that spends credits."""
    if not p.job:
        raise AgentError("For an older project, approve also buys")
    check.files_ok(p)
    with studio.Lock(p):
        state, q = read_json(p.path("state.json"), {}), studio.quote(p)
        if p.demo or not q.now:
            raise AgentError("There is nothing to buy")
        if state.get("approved") != studio.approval(p):
            raise AgentError("REFUSED, no credits used: Runard has not approved this exact quote. Run quote, ask Runard, then approve")
        no_carlos(p, q)
        write_json(p.path("state.json"), {k: v for k, v in state.items() if k not in ("approved", "asked")})  # used up, also when something fails half way
        p.may_spend = True
        try:
            audio.audio(p)
            visual.clips(p)
        finally:
            p.may_spend = False
    return [f"Bought: {q.text(q.now)}. See STATUS.md"]


# ---------- looking at video ----------

def shoot(p, video, times, where):
    """Frames at these times, plus contact sheets of up to 48. Returns (frames, sheets) as paths in the job."""
    d = p.path("frames", where)
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    for i, t in enumerate(times, 1):
        media.ffmpeg(p, "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-q:v", "3", d / f"{i:04d}.jpg")
        if not (d / f"{i:04d}.jpg").exists():
            raise AgentError(f"{Path(video).name} has no frame at {t:.2f}s")
    cols = min(8, len(times))
    media.ffmpeg(p, "-i", "%04d.jpg", "-vf", f"scale=270:480:force_original_aspect_ratio=decrease,pad=278:488:-1:-1,setsar=1,tile={cols}x{min(6, -(-len(times) // cols))}", "sheet-%02d.png", cwd=d)
    rel = lambda k: [f.relative_to(p.dir).as_posix() for f in sorted(d.glob(k))]
    return rel("*.jpg"), rel("sheet-*.png")


def folder_name(p, f):
    return f"{re.sub(r'[^A-Za-z0-9_-]+', '-', f.stem)[:40]}-{digest(short(p, f))[:6]}"


def short(p, f):
    return f.relative_to(p.dir).as_posix() if f.is_relative_to(p.dir) else str(f)


def videos(p, files, *folders):
    """The given files, or every video in the first of these folders that has any. Another client's files are refused."""
    out = []
    for x in files:
        f = next((c.resolve() for c in (p.path(x), Path(x)) if c.is_file()), None)
        if not f or f.suffix.lower() not in media.VIDEO_EXT:
            raise AgentError(f"{x} is not a video file")
        for root, mine in ((JOBS.resolve(), JOBS.resolve() / CLIENT.id), (CLIENT.dir.parent.resolve(), CLIENT.dir.resolve())):
            if f.is_relative_to(root) and not f.is_relative_to(mine):
                raise AgentError(f"{x} belongs to another client")
        out.append(f)
    for d in folders:
        out = out or sorted(f.resolve() for f in p.path(d).glob("*") if f.suffix.lower() in media.VIDEO_EXT)
    if not out:
        raise AgentError(f"No videos found. Put them in {' or '.join(f'{d}/' for d in folders)}, or name the files")
    return out


def frames(p, files=(), at="", count=6, clips=False):
    if not files and not clips:
        ads = read_json(p.path("renders/index.json"), {"variants": []})["variants"]
        files = [f"{v['dir']}/{v['files'].get('9:16') or next(iter(v['files'].values()))}" for v in ads]
    try:
        times = [float(x) for x in at.split(",") if x.strip()]
    except ValueError:
        raise AgentError("Use --at with seconds, like --at 0,1.5,3")
    if count < 1 or min(times, default=0) < 0:
        raise AgentError("Use --count 1 or more, and times from 0")
    out = []
    for f in videos(p, files, "clips"):
        secs = media.duration(f)
        when = times or [secs * (i + 0.5) / count for i in range(count)]
        _, sheets = shoot(p, f, when, folder_name(p, f))
        out.append(f"{short(p, f)}: frames at {', '.join(f'{t:.2f}' for t in when)}s. Sheet: {', '.join(sheets)}")
    return out


def scenes(p, f, where, level):
    """Where the picture changes by more than level (0 to 1), with 1 to 3 frames per shot."""
    secs = media.duration(f)
    log = media.run(p, ["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-an", "-vf", f"select='gt(scene,{level})',showinfo", "-f", "null", "-"]).stderr
    edges = [0.0]
    for t in map(float, re.findall(r"pts_time:([\d.]+)", log)):
        if t - edges[-1] >= 0.3 and secs - t >= 0.3:  # no flashes
            edges.append(round(t, 3))
    shots = [{"in": a, "out": b, "description": ""} for a, b in zip(edges, [*edges[1:], round(secs, 3)])]
    per = [1 if s["out"] - s["in"] < 2 else 2 if s["out"] - s["in"] < 5 else 3 for s in shots]
    times = [s["in"] + (s["out"] - s["in"]) * (i + 0.5) / n for s, n in zip(shots, per) for i in range(n)]
    pics, sheets = shoot(p, f, times, where)
    for s, n in zip(shots, per):
        s["frames"], pics = pics[:n], pics[n:]
    return {"scene": level, "duration": round(secs, 3), "shots": shots, "sheets": sheets}


def catalog(p, name, key, files, scene, extra):
    """Add videos to clips.json or refs.json. A video that didn't change keeps its entry, with everything the Producer wrote in it.
    scene: how big a change counts as a cut. Asking for another value finds the shots again."""
    if scene is not None and not 0 < scene < 1:
        raise AgentError("Use --scene with a number between 0 and 1, like 0.1")
    data = read_json(p.path(name), {key: []})
    rows = {r["file"]: r for r in data[key]}
    out = []
    for f in files:
        file, st = short(p, f), f.stat()
        stamp = digest(st.st_size, st.st_mtime_ns)
        old = rows.get(file, {})
        if old.get("stamp") != stamp or scene not in (None, old.get("scene")):
            p.backup(name)
            rows[file] = {"file": file, "stamp": stamp, **extra(), **scenes(p, f, f"{key}/{folder_name(p, f)}", scene or 0.3)}
            write_json(p.path(name), {**data, key: list(rows.values())})  # saved as we go
        r = rows[file]
        out.append(f"{file}: {r['duration']:.1f}s, {len(r['shots'])} shots, {sum(len(s['frames']) for s in r['shots'])} frames. Sheet: {', '.join(r['sheets'])}")
    return out


def transcribe(p, f):
    """Hook for speech to text: return [[word, start, end], ...] for the transcript field in clips.json. A paid service goes through quote and approve first."""
    raise AgentError(NO_TRANSCRIPT)


def footage(p, files=(), words=False, scene=None):
    found = videos(p, files, "footage", "clips")
    if words:
        transcribe(p, found[0])
    return catalog(p, "clips.json", "clips", found, scene, lambda: {"description": "", "transcript": None}) + ["Descriptions in clips.json are empty: the Producer looks at the sheets and fills them in.", NO_TRANSCRIPT]


def refs(p, files=(), scene=None):
    if any(re.match(r"https?:|www\.", x, re.I) for x in files):
        raise AgentError("This tool only reads video files on this computer. The Producer opens links")
    today = datetime.date.today()
    return catalog(p, "refs.json", "refs", videos(p, files, "refs"), scene, lambda: {
        "added": today.isoformat(), "expires": (today + datetime.timedelta(days=30)).isoformat(), "hook": "", "structure": "", "pacing": ""})


# ---------- handing the edit over ----------

def kapecut_sync(p):
    """Write the KapeCut projects again, and read the open Notes as a fix list."""
    check.files_ok(p)
    ads = {v["id"]: v for v in read_json(p.path("renders/index.json"), {"variants": []})["variants"]}
    if not ads:
        raise AgentError("There is no cut yet. Run render first")
    out, fps = [], p.cfg["fps"]
    with studio.Lock(p):
        for v, _, cuts, secs in timelines(p):
            ad = ads.get(v["id"])
            if not ad or [(c["id"], round(c["first"] / fps, 3)) for c in cuts] != [(c["id"], c["at"]) for c in ad.get("cuts", [])] or round(secs, 2) != ad["seconds"]:
                out.append(f"Ad {v['id']}: the shot list changed after the last render, so run render")
            elif not kapecut.untouched(p.path(ad["dir"])):
                out.append(f"Ad {v['id']}: {ad['dir']} was edited in KapeCut, kept as it is")
            else:
                kapecut.write_project(p.path(ad["dir"]), f"{p.name} {v['id']}", (1080, 1920), fps, "clean.mp4", cuts, ["voice.m4a", "music.m4a", "sfx.m4a"], p.cfg["caption_font"], p.cfg["caption_size"])
                out.append(f"Ad {v['id']}: {ad['dir']} refreshed, {len(cuts)} Scenes")
        kapecut.write_overview(p.dir, p.name, fps, list(ads.values()))
    notes = studio.notes(p.dir if p.job else p.name)
    todo = [f"- [ ] Ad {n['ad']}, note {n['n']}" + (f", {n['scene']}" if n["scene"] else "") + (f" at {n['time']:.1f}s" if n["time"] is not None else "") + f": {n['text']}" for n in notes]
    p.write("fixes.md", "# Open KapeCut Notes\n" + ("\n".join(todo) or "None."))
    return out + [f"Open Notes: {len(notes)}, saved in fixes.md", *todo]


clock = lambda t: f"{int(round(t, 1) // 60)}:{round(t, 1) % 60:04.1f}"
FILM = {"real": "Film the real person or the real result with a phone, or get it from the client. Never AI.", "drive": "Look in the client's footage library first. Not there: film it with a phone.",
        "ai": "Make the still first and let Runard approve it, then animate it. Costs credits: run quote first.", "graphic": "Make it as a graphic in the edit."}
BACKUP = {"real": "Leave this shot out and hold the shot before it. Never fake it.", "drive": "Use another clip of the same subject, closer up.",
          "ai": "Use a real close-up of the same subject, or a simple graphic.", "graphic": "Plain text on the shot before it, in the caption style."}


def card(n, c, line, uses):
    """The full NEEDED CLIP card. The Producer can set light, purpose, how and fallback on the clip in shotlist.json."""
    flat = lambda x: re.sub(r"\s+", " ", str(x)).replace("|", "/").replace("[", "(").replace("]", ")").strip()
    purpose = c.get("purpose") or f"{line['beat']}, shown while we hear \"{line['line']}\"" + (f" ({line['en']})" if line.get("en") else "")
    also = "".join(f"\nAlso in: ad {ad}, {t}" for ad, t in uses[1:])
    return (f"[NEEDED CLIP #{n:02d} | {uses[0][1]} | {flat(c['visual'])} | {flat(c.get('orientation') or 'vertical')} | {flat(c.get('light') or 'natural light')} | purpose: {flat(purpose)}]\n"
            f"How to film or source it: {flat(c.get('how') or FILM[c['source']])}\nFallback: {flat(c.get('fallback') or BACKUP[c['source']])}\nSave as: clips/{c['id']} (ad {uses[0][0]}){also}")


def pack(p):
    """CapCut edit pack in pack/: cut list, needed clips, captions, clean voice and the music on its own."""
    mix(p)
    captions(p)
    fps, d, cl, au = p.cfg["fps"], read_json(p.path("shotlist.json")), read_json(p.path("clips/manifest.json")), read_json(p.path("audio/manifest.json"))
    lines = {s["id"]: s for s in d["shots"]}
    clips = {c["id"]: (c, s) for s in d["shots"] for c in visual.clips_of(s)}
    out, uses = p.path("pack"), {}
    out.mkdir(exist_ok=True)
    music = p.path("audio", au["music"]["music"]["file"])
    shutil.copy2(music, out / f"music{music.suffix}")
    for k, e in au["sfx"].items():
        f = p.path("audio", e["file"])
        shutil.copy2(f, out / f"{k}{f.suffix}")
    cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
    doc = []
    for v, spoken, cuts, secs in timelines(p):
        shutil.copy2(p.path("mix", v["id"], "voice.m4a"), out / f"{v['id']}_voice.m4a")
        shutil.copy2(p.path("captions", f"{v['id']}.srt"), out / f"{v['id']}_captions.srt")
        doc += [f"## Ad {v['id']}: {v['hook']}" + (f" ({v['en']})" if v.get("en") else ""), f"{secs:.1f}s. Voice: {v['id']}_voice.m4a. Captions: {v['id']}_captions.srt", "",
                "### Beat sheet", "| Time | Beat | Voice | English |", "|---|---|---|---|",
                *[f"| {clock(x['first'] / fps)}-{clock((x['first'] + x['frames']) / fps)} | {x['beat']} | {cell(lines[x['id']]['line'])} | {cell(lines[x['id']].get('en', ''))} |" for x in spoken], "",
                "### Cut list", "| # | Time | Clip | Start in clip | Zoom | On screen | Small text |", "|---|---|---|---|---|---|---|"]
        for i, c in enumerate(cuts, 1):
            t = f"{clock(c['first'] / fps)}-{clock((c['first'] + c['frames']) / fps)}"
            gone = cl[c["id"]]["provider"] == "placeholder"
            if gone:
                uses.setdefault(c["id"], []).append((v["id"], t))
            doc.append(f"| {i} | {t} | {'NEEDED: ' + c['id'] if gone else 'clips/' + cl[c['id']]['file']} | {c['skip'] / fps:.1f}s | {c['zoom']:.0%} | {cell(clips[c['id']][0]['visual'])} | {c['note']} |")
        doc.append("")
    stand_in = {e["provider"] for e in au["lines"].values()} & {"free voice", "silent"}
    p.backup("pack/edit.md")
    p.backup("pack/needed-clips.md")
    p.write("pack/needed-clips.md", "# Needed clips\n\n" + ("\n\n".join(card(n, *clips[k], u) for n, (k, u) in enumerate(uses.items(), 1)) or "None. Every clip is there."))
    open_ = len(check.problems(p, final=True)[0])
    p.write("pack/edit.md", "\n".join([
        f"# CapCut edit pack: {p.name}", f"Ratios: {', '.join(p.brief['formats'])}, {fps} fps. Keep the subject and captions between y {media.SAFE[0]} and {media.SAFE[1]} of 1920.",
        f"Music is the plain track, so lower it under the voice in CapCut (about {p.cfg['music_volume']:.0%}).", *(["**The voice is a free stand-in. Don't publish it.**"] if stand_in else []),
        *([f"**NOT CLEARED TO PUBLISH: {open_} open points. Run check with --final to see them.**"] if open_ else []), "", *doc]))
    return [f"pack/edit.md: beat sheet and cut list for {len(d['variants'])} ads", f"pack/needed-clips.md: {len(uses)} full cards", f"Files: {', '.join(f.name for f in sorted(out.iterdir()))}",
            *([f"Not cleared to publish: {open_} open points"] if open_ else [])]
