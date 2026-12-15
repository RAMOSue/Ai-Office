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
from .check import blank
from .core import BOSS, CLIENT, JOBS, AgentError, digest, file_digest, read_json, write_json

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
        ready(p)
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




# ---------- NEEDED CLIP cards ----------

clock = lambda t: f"{int(round(t, 1) // 60)}:{round(t, 1) % 60:04.1f}"
AI = re.compile(r"\bAI\b|\b(Higgsfield|Kling|HeyGen|ElevenLabs|Nano Banana|Seedance)\b")
HOW = {"camera": "phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical", "distance": "close enough that the subject fills the middle of the frame",
       "movement": "none: hold still and let the action happen", "takes": "3 takes of at least 5 seconds"}
LIGHT = "soft daylight from a window in front of the subject, no light behind it"
WHERE = {"real": ["own footage: film it as above", "client library: {lib}", "stock: none, this must be the real thing", "reuse: an earlier job of this client, only with Runard's OK for that clip"],
         "drive": ["client library: {lib}", "own footage: film it as above", "stock search: \"{terms}\"", "reuse: an earlier job of this client, only with Runard's OK for that clip"],
         "ai": ["own footage: film it as above, real wins over AI", "client library: {lib}", "stock search: \"{terms}\"", "AI: still first, Runard approves the still, then it is animated. Costs credits: quote first"],
         "graphic": ["made in the edit, no footage needed"]}
FALLBACK = {"real": ["leave the shot out and hold the shot before it (free). Never fake a real person or result"],
            "drive": ["another clip of the same subject from the client library, closer up (free)", "film it with any phone in daylight (free)", "a stock clip from the search terms (may cost money: ask Runard)"],
            "ai": ["a real close-up of the same subject, filmed with a phone (free)", "a simple graphic in the edit (free)", "the AI still, animated, after Runard approves the still and the quote (credits)"],
            "graphic": ["plain text on the shot before it, in the caption style (free)"]}
LAW = "EU AI Act Art. 50 from 2 Aug 2026, Meta AI labels"


def ai_label(items, where=()):
    """Does a fallback (or a source) use AI, and would that likely need a label? Runard always decides."""
    said = []
    for i, x in enumerate(items, 1):
        if not AI.search(x):
            continue
        low = x.lower()
        if re.search(r"person|people|presenter|creator|face|voice|avatar|hand|talking|heygen", low):
            said.append(f"{i} uses a realistic AI person or voice: label likely needed")
        elif re.search(r"background|abstract|backdrop|texture", low):
            said.append(f"{i} is an AI background or abstract graphic behind the real product: label likely not needed")
        elif re.search(r"product|packshot", low):
            said.append(f"{i} shows the product made or changed by AI: label likely needed, and a claims risk if it looks better than the real product")
        else:
            said.append(f"{i} uses AI: label likely needed if it shows a realistic person or the product, likely not for a background only")
    if not said and any(AI.search(x) for x in where):
        return f"the AI source under Where to source it: label likely needed if it shows a realistic person or the product, likely not for a background only ({LAW}). Final call: Runard"
    if not said:
        return "none from this card, no option uses AI. Final call: Runard"
    return f"option {'; option '.join(said)} ({LAW}). Final call: Runard"


def needs(p):
    """{clip id: need} for every clip the ads use, numbered in order of first use, so a clip keeps its number everywhere."""
    fps, d = p.cfg["fps"], read_json(p.path("shotlist.json"))
    lines = {s["id"]: s for s in d["shots"]}
    clips = {c["id"]: (c, s) for s in d["shots"] for c in visual.clips_of(s)}
    out = {}
    for v, _, cuts, _ in timelines(p):
        for c in cuts:
            n = out.setdefault(c["id"], {"n": len(out) + 1, "clip": clips[c["id"]][0], "line": lines[clips[c["id"]][1]["id"]], "uses": [], "seconds": 0})
            n["uses"].append((v["id"], f"{clock(c['first'] / fps)}-{clock((c['first'] + c['frames']) / fps)}"))
            n["seconds"] = max(n["seconds"], round(c["frames"] / fps, 2))
    return out


def card(p, need):
    """The full NEEDED CLIP card. Every field can be set on the clip in shotlist.json, the rest comes from its source."""
    c, line, uses = need["clip"], need["line"], need["uses"]
    flat = lambda x: re.sub(r"\s+", " ", str(x)).replace("|", "/").replace("[", "(").replace("]", ")").strip()
    listed = lambda xs: " ".join(f"{i}. {flat(x)}" for i, x in enumerate(xs, 1))
    lib = f"clients/{CLIENT.id}/assets/" + (f" and the folders in clients/{CLIENT.id}/links.md" if (CLIENT.dir / "links.md").exists() else "")
    where = [x.format(lib=lib, terms=flat(c.get("stock") or c["visual"])) for x in c.get("where") or WHERE[c["source"]]]
    back = c.get("fallback") or FALLBACK[c["source"]]
    ratios = p.brief["formats"] if isinstance(p.brief["formats"], list) else [p.brief["formats"]]
    fmt = c.get("format") or f"{ratios[0]} " + ("vertical" if media.SIZES.get(ratios[0], (1, 2))[1] > media.SIZES.get(ratios[0], (1, 2))[0] else "horizontal") + "".join(f", subject inside {r}" for r in ratios[1:])
    purpose = c.get("purpose") or f"{line['beat']}, shown while we hear \"{line['line']}\"" + (f" ({line['en']})" if line.get("en") else "")
    also = "".join(f"\nAlso in: ad {ad}, {t}" for ad, t in uses[1:])
    return (f"[NEEDED CLIP #{need['n']:02d} | {uses[0][1]} | {flat(c['visual'])} | {flat(fmt)} | {flat(c.get('light') or LIGHT)} | purpose: {flat(purpose)}]\n"
            f"How to film it: {'; '.join(f'{k}: {flat(c.get(k) or HOW[k])}' for k in HOW)}\n"
            f"Where to source it: {listed(where)}\n"
            f"Fallback (free first): {listed(back)}\n"
            f"AI label: {flat(c.get('ai_label') or ai_label(back, where))}\n"
            f"Save as: clips/{c['id']}.mp4 (ad {uses[0][0]}, at least {need['seconds']:.1f}s){also}")


def placeholders(p):
    """{clip id: (need, card)} for the clips that are still a stand-in card."""
    man = read_json(p.path("clips/manifest.json"), {})
    return {k: (n, card(p, n)) for k, n in needs(p).items() if man.get(k, {}).get("provider") == "placeholder"}


def stamp(p):
    """Show each placeholder clip's full card on screen. Only for jobs: older projects keep their short cards."""
    if not p.job:
        return
    man, todo = read_json(p.path("clips/manifest.json")), {}
    for k, (n, text) in placeholders(p).items():
        if man[k].get("card") != digest(text):
            f = p.path("clips", man[k]["file"])
            media.card_clip(p, text, 5, f)
            todo[k] = {**man[k], "hash": file_digest(f), "card": digest(text)}  # a new hash, so it isn't taken for your own clip
    if todo:
        write_json(p.path("clips/manifest.json"), {**man, **todo})


def ready(p):
    """Free voice, music and cards, with the full NEEDED CLIP card on every placeholder."""
    free(p)
    stamp(p)


# ---------- matching footage to the shot list ----------

STOP_WORDS = {"the", "and", "with", "from", "that", "this", "into", "onto", "over", "under", "for", "its", "his", "her", "their", "then", "while", "shot", "clip", "footage", "video",
              "frame", "camera", "phone", "close", "closeup", "wide", "medium", "some", "very", "looks", "like", "seen", "shown", "same", "little", "bit", "there", "are", "has", "have"}
GOOD, MAYBE = 0.6, 0.34


def words(text):
    return {w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[a-z]+", str(text).lower()) if len(w) > 2 and w not in STOP_WORDS}


def fit(want, have):
    """Share of the wanted words found in a description. Words of 4+ letters also count when one starts the other: window, windowsill."""
    hit = lambda w: w in have or len(w) >= 4 and any(len(h) >= 4 and (h.startswith(w) or w.startswith(h)) for h in have)
    return sum(map(hit, want)) / len(want) if want else 0


def match(p):
    """Compare what the shot list needs with the footage log. Reads only the descriptions in clips.json, never file names."""
    check.files_ok(p)
    log = read_json(p.path("clips.json"))
    if not log or not log.get("clips"):
        raise AgentError("There is no clips.json. Run footage first, then describe every shot from the sheets (footage-logging skill)")
    pool = [(c["file"], s) for c in log["clips"] for s in c["shots"]]
    empty = [f"{f} {s['in']:.1f}-{s['out']:.1f}s" for f, s in pool if blank(s.get("description"))]
    pool = [(f, s, words(s["description"])) for f, s in pool if not blank(s.get("description"))]
    with studio.Lock(p):
        ready(p)
    rows, cards = [], []
    for k, n in needs(p).items():
        c = n["clip"]
        row = {"n": n["n"], "clip": k, "need": c["visual"], "seconds": n["seconds"]}
        if c["source"] == "graphic":
            rows.append({**row, "result": "edit", "reason": "a graphic, made in the edit"})
            continue
        want = words(" ".join([c["visual"], *c.get("look_for", [])]))
        ranked = sorted(((fit(want, have), f, s) for f, s, have in pool), key=lambda x: -x[0])
        score, f, s = ranked[0] if ranked else (0, None, None)
        found = {"file": f, "in": s["in"], "out": s["out"], "description": s["description"], "fit": round(score, 2)} if s else {}
        why = []
        if score >= MAYBE and c["kind"] == "talking":
            why.append("speech and lip sync not checked: there is no transcription tool")
        if score >= MAYBE and s["out"] - s["in"] < n["seconds"] - 0.05:
            why.append(f"the shot is {s['out'] - s['in']:.1f}s, the cut needs {n['seconds']:.1f}s")
        also = [f"{x[1]} {x[2]['in']:.1f}-{x[2]['out']:.1f}s" for x in ranked[1:] if x[0] >= GOOD and x[0] >= score - 0.1]
        if score >= GOOD and not why:
            rows.append({**row, **found, "result": "matched", "reason": f"{score:.0%} of the wanted words are in the description" + (f". Also fits: {', '.join(also)}" if also else "")})
        elif score >= MAYBE:
            rows.append({**row, **found, "result": "uncertain", "reason": "; ".join(why or [f"only {score:.0%} of the wanted words are in the description"]) + ". Runard decides"})
        else:
            rows.append({**row, "result": "missing", "reason": f"no described shot fits (best {score:.0%})", **({"closest": found} if found else {})})
            cards.append(card(p, n))
    write_json(p.path("match.json"), {"matched": [r for r in rows if r["result"] == "matched"], "uncertain": [r for r in rows if r["result"] == "uncertain"],
                                      "missing": [r for r in rows if r["result"] == "missing"], "edit": [r for r in rows if r["result"] == "edit"], "not_described": empty})
    cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
    p.backup("needed-clips.md")
    p.write("needed-clips.md", "# Needed clips\nFrom `python agent.py match`: nothing in the footage log fits these.\n\n" + ("\n\n".join(cards) or "None."))
    p.write("match.md", "\n".join(["# Footage match", "Plain word matching on the descriptions in clips.json, not on file names. Look at every match before it goes in the cut.", "",
                                   "| # | Clip | Needed | Result | Footage | Why |", "|---|---|---|---|---|---|",
                                   *[f"| {r['n']:02d} | {r['clip']} | {cell(r['need'])} | {r['result']} | " + (f"{r['file']} {r['in']:.1f}-{r['out']:.1f}s" if r.get("file") else "-") + f" | {cell(r['reason'])} |" for r in rows],
                                   *([f"\nNot described yet, so never matched: {', '.join(empty)}"] if empty else [])]))
    count = {x: sum(r["result"] == x for r in rows) for x in ("matched", "uncertain", "missing", "edit")}
    return [f"{count['matched']} matched, {count['uncertain']} uncertain (Runard decides), {count['missing']} missing, {count['edit']} made in the edit. See match.md",
            *[f"{r['result'].upper()}: #{r['n']:02d} {r['clip']}: " + (f"{r['file']} {r['in']:.1f}-{r['out']:.1f}s, " if r.get("file") else "") + r["reason"] for r in rows],
            f"needed-clips.md: {len(cards)} full cards", *([f"Not described, so not matched: {len(empty)} shots. Describe them first"] if empty else [])]


# ---------- CapCut edit pack ----------

def guide(p, fmt, out):
    """A see-through picture to lay over the edit: yellow = what the other ratio keeps, red = top of the Reels bottom 35%."""
    w, h = media.SIZES[fmt]
    boxes = [f"drawbox=y={media.SAFE[0]}:h=6:w=iw:color=yellow@0.9:t=fill,drawbox=y={media.SAFE[1]}:h=6:w=iw:color=yellow@0.9:t=fill,drawbox=y={round(h * 0.65)}:h=6:w=iw:color=red@0.9:t=fill"] if h == 1920 else []
    media.ffmpeg(p, "-f", "lavfi", "-i", f"color=c=black@0.0:s={w}x{h},format=rgba", "-vf", ",".join([*boxes, f"drawbox=x=0:y=0:w=iw:h=ih:color=white@0.6:t=4"]), "-frames:v", "1", out)


def pack(p):
    """CapCut edit pack in pack/: how-to, cut list, needed clips with their placeholder videos, captions, clean voice, music, effects and safe-area guides."""
    mix(p)
    captions(p)
    with studio.Lock(p):
        ready(p)
    fps, d, cl, au = p.cfg["fps"], read_json(p.path("shotlist.json")), read_json(p.path("clips/manifest.json")), read_json(p.path("audio/manifest.json"))
    lines, need, gone = {s["id"]: s for s in d["shots"]}, needs(p), placeholders(p)
    out = p.path("pack")
    out.mkdir(exist_ok=True)
    shutil.rmtree(out / "needed", ignore_errors=True)
    (out / "needed").mkdir()
    files = {}
    music = p.path("audio", au["music"]["music"]["file"])
    shutil.copy2(music, out / f"music{music.suffix}")
    files[f"music{music.suffix}"] = f"the music bed at full volume ({au['music']['music']['provider']}). Lower it under the voice"
    for k, e in au["sfx"].items():
        f = p.path("audio", e["file"])
        shutil.copy2(f, out / f"{k}{f.suffix}")
        files[f"{k}{f.suffix}"] = "sound effect, placed at the time in the ad table"
    for k, (n, _) in gone.items():
        name = f"needed/{n['n']:02d}-{k}.mp4"
        shutil.copy2(p.path("clips", cl[k]["file"]), out / name)
        files[name] = f"placeholder showing NEEDED CLIP #{n['n']:02d}, for the timeline until the real clip is there"
    ratios = p.brief["formats"] if isinstance(p.brief["formats"], list) else [p.brief["formats"]]
    for fmt in ratios:
        guide(p, fmt, out / f"safe-area_{fmt.replace(':', 'x')}.png")
        files[f"safe-area_{fmt.replace(':', 'x')}.png"] = f"see-through guide for {fmt}, top track only, hide it before export"
    cell = lambda x: str(x).replace("|", "/").replace("\n", " ")
    doc, ads = [], []
    for v, spoken, cuts, secs in timelines(p):
        shutil.copy2(p.path("mix", v["id"], "voice.m4a"), out / f"{v['id']}_voice.m4a")
        shutil.copy2(p.path("captions", f"{v['id']}.srt"), out / f"{v['id']}_captions.srt")
        files[f"{v['id']}_voice.m4a"], files[f"{v['id']}_captions.srt"] = f"clean voice of ad {v['id']}, starts at 0:00", f"captions of ad {v['id']}, timed to that voice"
        click = editor.click_at(cuts, fps)
        ads.append(f"| {v['id']} | {secs:.1f}s | {v['id']}_voice.m4a | {v['id']}_captions.srt | {'click at ' + clock(click) if click is not None else 'none'} |")
        doc += [f"## Ad {v['id']}: {v['hook']}" + (f" ({v['en']})" if v.get("en") else ""), f"{secs:.1f}s. Voice: {v['id']}_voice.m4a. Captions: {v['id']}_captions.srt", "",
                "### Beat sheet", "| Time | Beat | Voice | English |", "|---|---|---|---|",
                *[f"| {clock(x['first'] / fps)}-{clock((x['first'] + x['frames']) / fps)} | {x['beat']} | {cell(lines[x['id']]['line'])} | {cell(lines[x['id']].get('en', ''))} |" for x in spoken], "",
                "### Cut list", "| # | Time | Clip | Start in clip | Zoom | On screen | Small text |", "|---|---|---|---|---|---|---|"]
        for i, c in enumerate(cuts, 1):
            t = f"{clock(c['first'] / fps)}-{clock((c['first'] + c['frames']) / fps)}"
            src = f"NEEDED CLIP #{need[c['id']]['n']:02d}: pack/needed/{need[c['id']]['n']:02d}-{c['id']}.mp4" if c["id"] in gone else f"clips/{cl[c['id']]['file']}"
            doc.append(f"| {i} | {t} | {src} | {c['skip'] / fps:.1f}s | {c['zoom']:.0%} | {cell(need[c['id']]['clip']['visual'])} | {c['note']} |")
        doc.append("")
    cards = "\n\n".join(text for _, text in gone.values()) or "None. Every clip is there."
    stand_in = {e["provider"] for e in au["lines"].values()} & {"free voice", "silent"}
    open_ = len(check.problems(p, final=True)[0])
    warn = [*(["**The voice is a free stand-in. Don't publish it.**"] if stand_in else []), *([f"**NOT CLEARED TO PUBLISH: {open_} open points. Run check with --final to see them.**"] if open_ else [])]
    for name in ("edit.md", "needed-clips.md", "HOW-TO.md"):
        p.backup(f"pack/{name}")
    p.write("pack/needed-clips.md", "# Needed clips\n\n" + cards)
    p.write("pack/edit.md", "\n".join([f"# CapCut edit pack: {p.name}", f"Ratios: {', '.join(ratios)}, {fps} fps. Keep the subject and captions between y {media.SAFE[0]} and {media.SAFE[1]} of 1920.",
                                       f"Music is the plain track, so lower it under the voice in CapCut (about {p.cfg['music_volume']:.0%}).", *warn, "", *doc]))
    files = {"HOW-TO.md": "these steps", "edit.md": "beat sheet and cut list of every ad: which clip, where, from which second, zoom",
             "needed-clips.md": "the full NEEDED CLIP cards, the same as below", **files}
    p.write("pack/HOW-TO.md", how_to(p, ratios, fps, files, ads, cards, warn))
    return [f"pack/HOW-TO.md: step by step for CapCut desktop", f"pack/edit.md: beat sheet and cut list for {len(d['variants'])} ads", f"pack/needed-clips.md: {len(gone)} full cards",
            f"Files: {', '.join(sorted(f.relative_to(out).as_posix() for f in out.rglob('*') if f.is_file()))}", *([f"Not cleared to publish: {open_} open points"] if open_ else [])]


def how_to(p, ratios, fps, files, ads, cards, warn):
    cap, low = media.CAPTION, round(1920 * 0.65)
    size = lambda r: "x".join(map(str, media.SIZES[r]))
    return "\n".join([
        f"# Rebuild the edit in CapCut desktop: {p.name}", f"Made by `python agent.py pack` on {datetime.date.today().isoformat()}. Redo the pack after the shot list or the voice changes.", *warn, "",
        "## What is in pack/", "| File | What it is for |", "|---|---|", *[f"| {k} | {v} |" for k, v in files.items()],
        "Clips you already have are not copied: they stay in the job's clips/ folder, named in the cut list in edit.md.", "",
        "## Each ad", "| Ad | Length | Voice | Captions | Effect |", "|---|---|---|---|---|", *ads, "",
        "## Steps (one CapCut project per ad)",
        f"1. New project in CapCut desktop. Set the ratio to {ratios[0]} and the frame rate to {fps} fps.",
        "2. Import into the media panel: the voice, music, effect and captions files of this ad, everything in pack/needed/, the safe-area picture, and the clips named in the cut list (from clips/).",
        "3. Voice: drag `<ad>_voice.m4a` onto an audio track at 0:00. Don't move it: every time in edit.md is measured from it.",
        f"4. Music: drag `music` onto a second audio track at 0:00. Cut it where the voice ends. Volume about {p.cfg['music_volume']:.0%} (lower if you hear it over the words), fade out the last 0.5s.",
        "5. Effects: put the effect file on a third audio track at the time in the table above.",
        "6. Clips: follow the cut list in edit.md row by row on the main video track. For each row: drag the clip in, trim its start to 'Start in clip', and make it last exactly the row's time. Zoom 115% means scale 115%.",
        "7. Missing clips: where the cut list says NEEDED CLIP #NN, put `needed/NN-<clip>.mp4` there with the same length. Replace it when the real clip comes in (cards below).",
        f"8. Captions: import `<ad>_captions.srt` as captions. Style: {cap.get('font', p.cfg['caption_font'])}, white with a black outline, about {p.cfg['caption_size']}px on the 1080 wide frame, centred, bottom of the text about {cap['bottom']}px from the bottom edge.",
        f"9. Safe area: put `safe-area_{ratios[0].replace(':', 'x')}.png` on the top video track for the whole ad. Keep faces and the product between the yellow lines (y {media.SAFE[0]} to {media.SAFE[1]}), which is what {', '.join(ratios[1:]) or 'the other ratios'} keeps"
        + (f", and above the red line (y {low}), where Reels puts its buttons and text. The captions sit where step 8 says, " + ("which Runard confirmed" if CLIENT.rules.get("safe_area_confirmed") else f"which is {'below' if 1920 - cap['bottom'] > low else 'above'} the red line and still needs Runard's OK (safe_area_confirmed is false in clients/{CLIENT.id}/rules.json)") if media.SIZES[ratios[0]][1] == 1920 else "") + ". Hide it before you export.",
        "10. Play it once next to the draft in renders/<ad>/ if there is one. The pack and the draft use the same cut.",
        "11. Export, one file per ratio, H.264, AAC audio, bitrate on recommended or higher:",
        *[f"    - {r}: {size(r)}, {fps} fps, file `{p.name}_<ad>_{r.replace(':', 'x')}.mp4`" + ("" if i == 0 else f". Switch the project ratio to {r} first, then check every shot is still framed and the captions sit inside the picture") for i, r in enumerate(ratios)],
        "12. Hand back: save the exports in the job's renders/capcut/ folder and paste your notes (what you changed, what looks wrong) in chat or in fixes.md. Then the Producer runs `python agent.py check <job>`, and `--final` before anything is called final. Nothing is posted anywhere.",
        "", "## Needed clips", cards, ""])
