"""Editor: cuts each variant, captions and mixes it, exports every format and hands a timeline to KapeCut."""
import math
import shutil

from agents.visual import clips_of
from vagent import kapecut, media
from vagent.core import RULES, file_digest, read_json

GAP, HOLD = 0.12, 0.7  # seconds between lines, and after the last one
VARIES = RULES["results_disclaimer"]  # shown on every real result
FIT = {"9:16": "null", "4:5": f"crop=1080:1350:0:{media.SAFE[0]}", "1:1": "crop=1080:1080:0:(ih-oh)*0.3",
       "16:9": "split[a][b];[a]scale=240:-2,crop=240:134,format=gbrp,boxblur=8:2,colorlevels=romax=0.6:gomax=0.6:bomax=0.6,scale=1920:1080:flags=bicubic,format=yuv420p[bg];[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0"}


def edit(p, feedback=""):
    d, au, cl = read_json(p.path("shotlist.json")), read_json(p.path("audio/manifest.json")), read_json(p.path("clips/manifest.json"))
    fps, shots, work = p.cfg["fps"], {s["id"]: s for s in d["shots"]}, p.path(".work")
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    old = {v["id"]: v for v in read_json(p.path("renders/index.json"), {"variants": []})["variants"]}
    made, total = [], len(d["variants"])
    try:
        for k, v in enumerate(d["variants"]):
            say = lambda part, text: p.progress(100 * (k + part) / total, f"Ad {v['id']}: {text}")
            say(0, "cutting to the voice")
            lines, cuts, secs = timeline(p, v, shots, au, cl)
            tmp = work / v["id"]
            tmp.mkdir()
            for c in cuts:
                seg = work / f"{c['id']}-{c['skip']}-{c['frames']}-{c['zoom']}.mp4"
                if not seg.exists():
                    src = p.path("clips", cl[c["id"]]["file"])
                    still = src.suffix.lower() in media.IMAGE_EXT
                    w, h = (2 * round(x * c["zoom"] / 2) for x in (1080, 1920))
                    media.ffmpeg(p, *(["-loop", "1"] if still else ["-ss", f"{c['skip'] / fps:.4f}"] if c["skip"] else []), "-i", src, "-an", "-vf",
                                 f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,format=yuv420p" + ("" if still else ",tpad=stop_mode=clone:stop=-1"),
                                 "-frames:v", c["frames"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", seg)
                c["seg"] = seg
            (tmp / "list.txt").write_text("".join(f"file '../{c['seg'].name}'\n" for c in cuts), encoding="utf-8")
            media.ffmpeg(p, "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "-movflags", "+faststart", "clean.mp4", cwd=tmp)

            say(0.25, "mixing voice, music and effects")
            mix(p, tmp, lines, au, fps, secs, click_at(cuts, fps))
            caps, notes = captions(lines, cuts, fps)
            (tmp / "captions.srt").write_text(srt_text(caps), encoding="utf-8")
            files = {}
            for n, fmt in enumerate(p.brief["formats"]):
                say(0.35 + 0.2 * n, f"exporting {fmt}")
                name = f"{v['id']}_{fmt.replace(':', 'x')}.mp4"
                (tmp / "c.ass").write_text(ass_text(p, fmt, caps, notes), encoding="utf-8")
                media.ffmpeg(p, "-i", "clean.mp4", "-i", "mix.m4a", "-filter_complex", f"[0:v]{FIT[fmt]},setsar=1,ass=c.ass,format=yuv420p[v]", "-map", "[v]", "-map", "1:a",
                             "-c:v", "libx264", "-preset", "faster", "-crf", "19", "-c:a", "copy", "-movflags", "+faststart", name, cwd=tmp)
                files[fmt] = name
            say(0.95, "sending the timeline to KapeCut")
            used = [cl[c["id"]]["provider"] for c in cuts] + [au["lines"][x["id"]]["provider"] for x in lines] + [au["music"]["music"]["provider"]]
            out = deliver(p, v["id"], tmp, cuts, fps, old.get(v["id"], {}).get("dir"), [*files.values(), "clean.mp4", "mix.m4a", "voice.m4a", "music.m4a", "sfx.m4a", "captions.srt"])
            made.append({**{x: v[x] for x in ("id", "hook", "hook_type", "angle")}, "en": v.get("en", ""), "given": v.get("given", False), "dir": out,
                         "cuts": [{**{x: c[x] for x in ("id", "kind", "again")}, "at": round(c["first"] / fps, 3), "seconds": round(c["frames"] / fps, 3)} for c in cuts], "seconds": round(secs, 2), "files": files,
                         "placeholders": bool(set(used) & {"placeholder", "free voice", "silent"}), "hash": file_digest(p.path(out, files.get("9:16") or next(iter(files.values()))))})
            p.count("video_seconds", secs)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    p.write_json("renders/index.json", {"variants": made})
    kapecut.write_overview(p.dir, p.name, fps, made)
    return f"{len(made)} ads in {', '.join(p.brief['formats'])}, timelines ready for KapeCut"


def timeline(p, v, shots, au, cl):
    """(spoken lines, cuts, seconds) of one ad, cut to the voice."""
    fps, lines, cuts, t = p.cfg["fps"], [], [], 0
    for i, sid in enumerate(v["shots"]):
        last = i == len(v["shots"]) - 1
        n = round((au["lines"][sid]["seconds"] + (HOLD if last else GAP)) * fps)
        lines.append({"id": sid, "first": t, "frames": n, "beat": shots[sid]["beat"], "captions": steady(media.caption_chunks(au["lines"][sid]["words"], p.cfg["caption_words"]))})
        cuts += split(p, lines[-1], clips_of(shots[sid]), cl, fps)
        t += n
    return lines, cuts, t / fps


def click_at(cuts, fps):
    return next((c["first"] / fps + 0.25 for c in cuts if c["kind"] == "pen"), None)


def captions(lines, cuts, fps):
    """(captions, small notes) in seconds of the whole ad."""
    caps = steady([(c["first"] / fps + a, c["first"] / fps + b, text) for c in lines for a, b, text in c["captions"]])
    return caps, [(c["first"] / fps, (c["first"] + c["frames"]) / fps, c["note"]) for c in cuts if c["note"]]


def srt_text(caps):
    return "\n".join(f"{i}\n{srt(a)} --> {srt(b)}\n{x}\n" for i, (a, b, x) in enumerate(caps, 1))


def ass_text(p, fmt, caps, notes):
    return media.ass(media.SIZES[fmt], caps, p.cfg["caption_font"], p.cfg["caption_size"] * (0.9 if fmt == "16:9" else 1), notes=notes)


def steady(caps):
    """Close small gaps between captions, so they don't flicker."""
    return [(a, caps[i + 1][0] if i + 1 < len(caps) and caps[i + 1][0] - b < 0.35 else b, t) for i, (a, b, t) in enumerate(caps)]


def split(p, line, clips, made, fps):
    """Cut a spoken line into shots of max_shot or less. When it has too few clips, one comes back closer up."""
    n, top, out = line["frames"], int(p.cfg["max_shot"] * fps), []
    clips = clips[:max(1, int(n / fps / 0.8))]  # no flashes
    count, at, used = max(len(clips), math.ceil(n / top)), 0, {}
    for i in range(count):
        c, size = clips[i % len(clips)], n // count + (i < n % count)
        e, again = made[c["id"]], used.get(c["id"], 0)
        src = p.path("clips", e["file"])
        have = None if src.suffix.lower() in media.IMAGE_EXT or p.old else int(media.duration(src) * fps)
        skip = 0
        if have and c["kind"] == "talking":
            skip = min(at, max(0, have - size))  # keeps the lips in sync
        elif have and again:
            skip = max(0, min(again, have - size))
        elif have and c["kind"] == "pen" and e["provider"] == "higgsfield":
            skip = max(0, have - size)  # ends on the approved last frame
        a, b = at / fps, (at + size) / fps
        out.append({"id": c["id"], "kind": c["kind"], "first": line["first"] + at, "frames": size, "skip": skip, "zoom": 1.15 if i // len(clips) % 2 and e.get("provider") != "placeholder" else 1,  # a card is never zoomed: its text stays in frame
                    "again": bool(again) and c["kind"] != "talking",
                    "note": VARIES if c["kind"] == "result" else "", "captions": [(max(x, a) - a, min(y, b) - a, t) for x, y, t in line["captions"] if x < b - 0.02 and y > a + 0.02]})
        used[c["id"]] = again + size
        at += size
    return out


def srt(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def mix(p, tmp, cuts, au, fps, secs, click):
    """voice, ducked music and effects as separate tracks at final loudness, plus the mix. cuts: the spoken lines."""
    c = p.cfg
    parts = "".join(f"[{i}:a]apad,atrim=0:{x['frames'] / fps:.6f}[a{i}];" for i, x in enumerate(cuts))
    media.ffmpeg(p, *sum((["-i", p.path("audio/wav", x["id"] + ".wav")] for x in cuts), []), "-filter_complex",
                 parts + "".join(f"[a{i}]" for i in range(len(cuts))) + f"concat=n={len(cuts)}:v=0:a=1[v]", "-map", "[v]", tmp / "voice.wav")
    media.ffmpeg(p, "-i", tmp / "voice.wav", "-stream_loop", "-1", "-i", p.path("audio", au["music"]["music"]["file"]), "-filter_complex",
                 f"[1:a]aresample=48000,loudnorm=I=-16:TP=-2,aresample=48000,volume={c['music_volume']}[m];[m][0:a]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350,"
                 f"atrim=0:{secs:.6f},afade=t=out:st={max(0, secs - 0.6):.3f}:d=0.6[o]", "-map", "[o]", tmp / "music.wav")
    at = {"whoosh": cuts[1]["first"] / fps - 0.15 if len(cuts) > 1 else None}
    for k, beat in (("pop", "DEMO"), ("ding", "CTA")):
        at[k] = next((x["first"] / fps for x in cuts if x["beat"] == beat), None)
    at["click"] = click
    at = {k: max(0, v) for k, v in at.items() if v is not None and k in au["sfx"]}  # whoosh, pop and ding are only in ads from before the rebuild
    graph = f"anullsrc=r=48000:cl=stereo,atrim=0:{secs:.6f}[z];" + "".join(
        f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={c['sfx_volume']},adelay={round(t * 1000)}:all=1[s{i}];" for i, t in enumerate(at.values()))
    media.ffmpeg(p, *sum((["-i", p.path("audio", au["sfx"][k]["file"])] for k in at), []), "-filter_complex",
                 graph + "[z]" + "".join(f"[s{i}]" for i in range(len(at))) + f"amix=inputs={len(at) + 1}:duration=first:normalize=0[o]", "-map", "[o]", tmp / "sfx.wav")
    stems = ["voice", "music", "sfx"]
    inputs = sum((["-i", tmp / f"{s}.wav"] for s in stems), [])
    media.ffmpeg(p, *inputs, "-filter_complex", "amix=inputs=3:duration=first:normalize=0[o]", "-map", "[o]", tmp / "raw.wav")
    level = media.loudness(tmp / "raw.wav")
    gain = min(20, c["loudness"] - level) if level > -55 else 0
    limit = f"volume={gain:.2f}dB,alimiter=limit=0.84:level=0"
    for s in stems:
        media.ffmpeg(p, "-i", tmp / f"{s}.wav", "-af", limit, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", tmp / f"{s}.m4a")
    media.ffmpeg(p, "-i", tmp / "raw.wav", "-af", limit, "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", tmp / "mix.m4a")


def deliver(p, vid, tmp, cuts, fps, old, names):
    """Move the finished files to renders/<variant>. If you edited that KapeCut project, or it is in use, a new folder is made instead."""
    n, target = 1, old or f"renders/{vid}"
    while True:
        d = p.path(target)
        if not d.exists() or kapecut.untouched(d):
            d.mkdir(parents=True, exist_ok=True)
            try:
                for name in names:
                    shutil.copy2(tmp / name, d / (name + ".new"))
                for name in names:
                    (d / (name + ".new")).replace(d / name)
                kapecut.write_project(d, f"{p.name} {vid}", (1080, 1920), fps, "clean.mp4", cuts, ["voice.m4a", "music.m4a", "sfx.m4a"], p.cfg["caption_font"], p.cfg["caption_size"])
                return target
            except PermissionError:  # KapeCut has the video open
                for f in d.glob("*.new"):
                    f.unlink(missing_ok=True)
        n += 1
        target = f"renders/{vid}_v{n}"


def check(p):
    bad = []
    for v in read_json(p.path("renders/index.json"))["variants"]:
        for fmt, f in v["files"].items():
            w, h, frames = media.video_info(p.path(v["dir"], f))
            if (w, h) != media.SIZES[fmt]:
                bad.append(f"{f} is {w}x{h}")
            if any(c["seconds"] > p.cfg["max_shot"] + 0.01 for c in v.get("cuts", [])):
                bad.append(f"Ad {v['id']} has a shot over {p.cfg['max_shot']:g} seconds")
            if abs(frames / p.cfg["fps"] - v["seconds"]) > 0.2:
                bad.append(f"{f} is {frames / p.cfg['fps']:.1f}s, expected {v['seconds']:.1f}s")
    return bad
