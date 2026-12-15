"""ffmpeg helpers, captions, and the free placeholder media used until the accounts are connected."""
import asyncio
import textwrap
import subprocess
from pathlib import Path

from .core import RULES, AgentError

SIZES = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "16:9": (1920, 1080)}
CAPTION = RULES["captions"]
SAFE = tuple(RULES["safe_zone"])  # what 4:5 keeps of the 1920 high frame
VIDEO_EXT = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp"}
AUDIO_EXT = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg"}


def run(p, cmd, cwd=None):
    if p and cmd[0] == "ffmpeg":
        shown = [Path(c).name if isinstance(c, Path) else str(c) for c in cmd if str(c) not in ("-y", "-hide_banner", "-loglevel", "error")]
        p.report("bash", " ".join(c if len(c) < 70 else c[:67] + "..." for c in shown))
    try:
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise AgentError(f"{cmd[0]} is not installed. Run: python agent.py doctor")
    if r.returncode:
        raise AgentError(f"{cmd[0]} failed: " + "\n".join(r.stderr.strip().splitlines()[-6:]))
    return r


def ffmpeg(p, *args, cwd=None):
    return run(p, ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], cwd)


def duration(path):
    return float(run(None, ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).stdout.strip())


def video_info(path):
    w, h, n = run(None, ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,nb_frames",
                         "-of", "csv=p=0", path]).stdout.strip().split(",")[:3]
    return int(w), int(h), int(n) if n.isdigit() else 0


def has_sound(path):
    return bool(run(None, ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path]).stdout.strip())


def loudness(path):
    """Integrated loudness in LUFS."""
    r = run(None, ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"])
    found = [x.split()[1] for x in r.stderr.splitlines() if x.strip().startswith("I:")]
    return max(-60.0, float(found[-1])) if found and found[-1] != "-inf" else -60.0


# ---------- captions ----------

def ass_time(t):
    cs = max(0, round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def ass(size, events, font="Arial Black", px=80, margin=None, notes=()):
    """events: [(start, end, text)]. px: letter size on a 1080 wide frame. notes: small lines under the captions. Writes a styled subtitle file as text."""
    W, H = size
    fs = round(min(W, H) / 1080 * px)
    if margin is None:
        margin = {1920: CAPTION["bottom"], 1350: CAPTION["bottom"] - SAFE[0]}.get(H, round(H * (0.29 if H > W else 0.12)))  # same spot in 9:16 and 4:5

    def fit(text):
        """Shrink a caption with a very long Dutch word, like nagelverzorgingspen."""
        wide = max((len(w) for w in text.split()), default=1) * fs * 0.7
        return f"{{\\fs{int(fs * W * 0.86 / wide)}}}" if wide > W * 0.86 else ""
    color = lambda k: f"&H00{CAPTION[k][5:7]}{CAPTION[k][3:5]}{CAPTION[k][1:3]}".upper()  # #rrggbb, but backwards
    clean = lambda s: s.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", "\\N")
    head = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: C,{font},{fs},{color('color')},{color('outline')},&H80000000,0,1,{max(3, fs // 12)},0,2,{W // 14},{W // 14},{margin},1\n"
            f"Style: N,Arial,{round(fs * 0.45)},{color('color')},{color('outline')},&H80000000,0,1,3,0,2,{W // 14},{W // 14},{max(10, margin - 52)},1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    return head + "".join(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},{s},{fit(t) if s == 'C' else ''}{clean(t)}\n"
                          for s, rows in (("C", events), ("N", notes)) for a, b, t in rows)


def caption_chunks(words, n):
    """Group timed words into short captions, breaking after punctuation."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= n or w[0][-1:] in ".?!,:":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    for a, b in zip(out, out[1:]):  # no lone last word after a full caption
        if len(b) == 1 and len(a) == n > 2 and a[-1][0][-1:] not in ".?!,:":
            b.insert(0, a.pop())
    return [(c[0][1], c[-1][2], " ".join(w[0] for w in c)) for c in out]


def spread_words(text, seconds):
    """Word timings by length, for audio without timestamps."""
    words = text.split()
    weights = [len(w) + 2 for w in words]
    t, out = 0.0, []
    for w, k in zip(words, weights):
        d = seconds * k / sum(weights)
        out.append([w, round(t, 3), round(t + d, 3)])
        t += d
    return out


# ---------- placeholders ----------

def free_voice(p, text, voice, out, rate="+0%"):
    """Free Microsoft voice (needs internet). Falls back to a silent track of the right length."""
    try:
        import edge_tts

        async def go():
            words = []
            with open(out, "wb") as f:
                async for c in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
                    if c["type"] == "audio":
                        f.write(c["data"])
                    else:
                        words.append([c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7])
            return words
        timed = asyncio.run(go())
        spoken = text.split()
        ok = len(timed) == len(spoken)  # the voice splits numbers and symbols its own way
        return "free voice", [[w, *t] for w, t in zip(spoken, timed)] if ok else spread_words(text, duration(out))
    except Exception:
        secs = max(1.0, len(text.split()) / RULES["words_per_second"])
        ffmpeg(p, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{secs:.2f}", "-q:a", "9", out)
        return "silent", spread_words(text, secs)


def placeholder_music(p, seconds, out):
    """A soft, slow chord bed, made by ffmpeg."""
    chord = "+".join(f"0.08*sin(2*PI*{f}*t)" for f in (110, 164.81, 220, 277.18))
    ffmpeg(p, "-f", "lavfi", "-i", f"aevalsrc='({chord})*(0.7+0.3*sin(2*PI*0.12*t))':s=44100:d={seconds:.2f}", "-af", "lowpass=f=1800", out)


def placeholder_sfx(p, kind, out):
    src = {"click": ("anoisesrc=d=0.06:c=white:a=0.9:s=7", "bandpass=f=3200:w=2600,afade=t=out:st=0.004:d=0.05,apad=pad_dur=0.1")}[kind]
    ffmpeg(p, "-f", "lavfi", "-i", src[0], "-af", src[1], out)


def placeholder_clip(p, title, source, visual, seconds, out, picture=None):
    """A labelled card in place of a shot."""
    color = RULES["card_colors"].get(title, "0x26262a")
    words, lines = visual.split() + ([""] if source else []), [""]
    for w in words[:22]:
        if len(lines[-1]) + len(w) > 26:
            lines.append("")
        lines[-1] = (lines[-1] + " " + w).strip()
    note = out.with_suffix(".ass")
    note.write_text(ass((720, 1280), [(0, seconds + 1, f"PLACEHOLDER\n{title}\n \n" + "\n".join(lines) + (f"\n \n{source}" if source else ""))], px=46, margin=800), encoding="utf-8")
    src = ["-loop", "1", "-i", picture] if picture else ["-f", "lavfi", "-i", f"color=c={color}:s=720x1280:r=30"]
    ffmpeg(p, *src, "-t", f"{seconds:.2f}", "-vf",
           f"scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,vignette=a='PI/5+0.12*sin(t*2)':eval=frame,ass={note.name}",
           "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", out.name, cwd=out.parent)
    note.unlink()


def card_clip(p, text, seconds, out):
    """A NEEDED CLIP card on screen: the whole text, wrapped, inside the 4:5 safe area and above the Reels bottom 35%.
    The letters get smaller until it fits. It is never cut: a card too long even at the smallest size is refused."""
    W, H, left = 1080, 1920, 110
    top, bottom = SAFE[0] + 40, round(H * 0.65) - 30
    for fs in range(40, 19, -1):
        width = int((W - 2 * left) / (fs * 0.5))  # Arial is about 0.45 em a letter
        rows = [r for line in text.splitlines() for r in (textwrap.wrap(line, width) or [""])]
        if (len(rows) + 2) * fs * 1.25 <= bottom - top:
            break
    else:
        raise AgentError("This NEEDED CLIP card is too long to show in full on screen. Make its fields shorter in shotlist.json")
    clean = lambda s: s.replace("\\", "/").replace("{", "(").replace("}", ")")
    note = out.with_name("_card-" + out.stem + ".ass")
    note.write_text(
        f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 1\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"  # 1: if a row is still too wide, libass wraps it instead of cutting it
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: K,Arial,{fs},&H00FFFFFF,&H00000000,&H00000000,0,1,2,0,7,{left},{left},0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n"
        f"Dialogue: 0,{ass_time(0)},{ass_time(seconds + 1)},K,{{\\pos({left},{top})\\c&H00D7FF&\\b1}}PLACEHOLDER: NOT THE REAL SHOT{{\\r}}\\N\\N" + "\\N".join(map(clean, rows)) + "\n",
        encoding="utf-8")
    tmp = out.with_name("_tmp-" + out.name)
    try:
        ffmpeg(p, "-f", "lavfi", "-i", f"color=c=0x1d1d22:s={W}x{H}:r=30", "-t", f"{seconds:.2f}",
               "-vf", f"drawbox=x=0:y={SAFE[0]}:w=iw:h={bottom + 30 - SAFE[0]}:color=0x2c2c34:t=fill,ass={note.name}", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp.name, cwd=out.parent)
        tmp.replace(out)
    finally:
        note.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)


def contact_sheet(p, video, times, out):
    """One small frame per shot, with the 4:5 safe area drawn on it."""
    n, cols = len(times), min(6, len(times))
    ins = sum((["-ss", f"{t:.3f}", "-i", video] for t in times), [])
    box = f"drawbox=y={SAFE[0]}:h=4:w=iw:color=yellow:t=fill,drawbox=y={SAFE[1]}:h=4:w=iw:color=yellow:t=fill,scale=270:480,setsar=1,pad=278:488:4:4"
    parts = "".join(f"[{i}:v]trim=end_frame=1,{box}[f{i}];" for i in range(n))
    rows = -(-n // cols)
    ffmpeg(p, *ins, "-filter_complex", parts + "".join(f"[f{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,tile={cols}x{rows}[o]", "-map", "[o]", "-frames:v", "1", out)
