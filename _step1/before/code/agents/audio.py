"""Audio Producer: one Dutch voice file per line, a soft music bed and the pen click."""
import math

from agents.manager import brief_text
from vagent import media, spend
from vagent.core import digest, drop_ours, file_digest, read_json, write_json
from vagent.providers import claude, elevenlabs

WPS = 2.3  # words a second in calm Dutch


def voice_ready(p):
    """ElevenLabs only speaks with a voice from the Supplend library."""
    return elevenlabs.ready() and bool(p.cfg["elevenlabs_voice_id"]) and not p.demo and not p.old


def music_ready(p):
    return elevenlabs.ready() and not p.demo and not p.old


def talk_clip(p, line_id):
    """Footage of someone saying this line. Its sound is the voice, so the lips match."""
    f = next((f for f in sorted(p.path("clips").glob(f"{line_id}-talk.*")) if f.suffix.lower() in media.VIDEO_EXT), None)
    e = read_json(p.path("clips/manifest.json"), {}).get(f"{line_id}-talk", {})
    return f if f and (f.name != e.get("file") or file_digest(f) != e.get("hash")) and media.has_sound(f) else None


def plan(p):
    """Voice lines with what is already there."""
    man = read_json(p.path("audio/manifest.json"), {"lines": {}})
    paid, c, out = voice_ready(p), p.cfg, []
    for s in read_json(p.path("shotlist.json"))["shots"]:
        e = man["lines"].get(s["id"], {})
        sig = digest(s["line"], c["elevenlabs_voice_id"], c["elevenlabs_model"]) if paid else digest(s["line"], c["free_voice"], c["free_voice_rate"])
        here = [f for f in p.path("audio").glob(s["id"] + ".*") if f.suffix.lower() in media.AUDIO_EXT]
        mine = next((f for f in here if f.name != e.get("file") or file_digest(f) != e.get("hash")), None)
        bought = e.get("provider") == "elevenlabs" and e.get("line") == s["line"]
        ok = bool(here) and (bool(p.old and e) or (bought and not paid) or (e.get("sig") == sig and (bought or not paid)))
        talk = None if mine or p.old else talk_clip(p, s["id"])
        out.append({"id": s["id"], "line": s["line"], "sig": sig, "entry": e, "mine": mine, "talk": talk, "todo": not mine and not talk and not ok, "paid": paid})
    return out


def music_sig(p, direction):
    return digest(direction.get("music"), p.cfg["elevenlabs_music_model"])


def music_to_buy(p):
    if not music_ready(p) or p.asset("music", media.AUDIO_EXT):
        return False
    f, e = p.path("audio/music.mp3"), read_json(p.path("audio/manifest.json"), {}).get("music", {}).get("music", {})
    return not f.exists() or (file_digest(f) == e.get("hash") and (e.get("provider") == "placeholder" or e.get("sig") != music_sig(p, read_json(p.path("audio/direction.json"), {}))))


def quote(p):
    """Rows for spend.Quote. ElevenLabs credits are estimated from the length."""
    if p.old:
        return []
    lines = [j for j in plan(p) if j["todo"] and j["paid"]]
    secs = math.ceil(sum(len(j["line"].split()) for j in lines) / WPS)
    return [("elevenlabs", secs, "seconds of voice", p.cfg["credits"]["voice_second"]), ("elevenlabs", int(music_to_buy(p)), "music take", p.cfg["credits"]["music"])]


def extra(p, man, kind, name, sig, fake, real=None):
    """Music or the click: reuse it, or make it."""
    e, f, paid = man.get(kind, {}).get(name, {}), p.path("audio", f"{name}.mp3"), bool(real) and music_ready(p)
    if f.exists() and (file_digest(f) != e.get("hash") or (e.get("sig") == sig and (e.get("provider") == "elevenlabs" or not paid))):
        return e if file_digest(f) == e.get("hash") else {"file": f.name, "provider": "yours", "sig": sig, "hash": None}
    if f.exists() and (paid and not p.may_spend or e.get("provider") == "elevenlabs" and not paid):
        return e  # good enough: nothing is bought without your OK
    paid = paid and p.may_spend
    tmp = f.with_name("_tmp-" + f.name)
    if paid:
        p.report("api", f"ElevenLabs {name}")
        real(tmp)
        spend.log(p, "elevenlabs", p.cfg["elevenlabs_music_model"], 1, p.cfg["credits"]["music"], "estimate")
    else:
        fake(tmp)
    tmp.replace(f)
    e = {"file": f.name, "provider": "elevenlabs" if paid else "placeholder", "sig": sig, "hash": file_digest(f)}
    man.setdefault(kind, {})[name] = e
    write_json(p.path("audio/manifest.json"), man)
    return e


def audio(p, feedback=""):
    p.path("audio/wav").mkdir(parents=True, exist_ok=True)
    man = read_json(p.path("audio/manifest.json"), {"lines": {}})
    work, c, lines = plan(p), p.cfg, {}
    for i, j in enumerate(work):
        p.progress(70 * i / len(work), f"Voice line {i + 1}/{len(work)}")
        f = p.path("audio", j["id"] + ".mp3")
        if j["mine"]:
            drop_ours(p.path("audio"), j)
            f, e = j["mine"], {"file": j["mine"].name, "provider": "yours", "sig": j["sig"], "hash": None, "raw": None}
        elif j["talk"]:
            f, e = j["talk"], {"file": f"../clips/{j['talk'].name}", "provider": "talking clip", "sig": j["sig"], "hash": None, "raw": None}
        elif j["todo"]:
            tmp = f.with_name("_tmp-" + f.name)
            if j["paid"] and p.may_spend:
                p.report("api", f"ElevenLabs voice: \"{j['line'][:50]}\"")
                raw, who = elevenlabs.voice(j["line"], c["elevenlabs_voice_id"], c["elevenlabs_model"], tmp), "elevenlabs"
                p.count("tts_chars", len(j["line"]))
                spend.log(p, "elevenlabs", c["elevenlabs_model"], 1, media.duration(tmp) * c["credits"]["voice_second"], f"{j['id']}, estimate")
            else:
                p.report("api", f"Free voice: \"{j['line'][:50]}\"")
                who, raw = media.free_voice(p, j["line"], c["free_voice"], tmp, c["free_voice_rate"])
            tmp.replace(f)
            e = {"file": f.name, "provider": who, "sig": j["sig"], "hash": file_digest(f), "raw": raw, "line": j["line"]}
        else:
            e = j["entry"]
            f = p.path("audio", e["file"])
        # trim the silence around the line, keep the word timings in step
        wav, raw = p.path("audio/wav", j["id"] + ".wav"), e.get("raw")
        if raw:
            a = max(0.0, raw[0][1] - 0.04)
            media.ffmpeg(p, "-ss", f"{a:.3f}", "-i", f, "-t", f"{raw[-1][2] + 0.1 - a:.3f}", "-ac", "1", "-ar", "48000", wav)
            words = [[w, round(s - a, 3), round(t - a, 3)] for w, s, t in raw]
            secs = media.duration(wav)
        else:
            cut = "silenceremove=start_periods=1:start_threshold=-45dB"
            trim = "anull" if j["talk"] else f"{cut},areverse,{cut},areverse,apad=pad_dur=0.06"  # trimming would break the lip sync
            media.ffmpeg(p, "-i", f, "-vn", "-af", trim, "-ac", "1", "-ar", "48000", wav)
            secs = media.duration(wav)
            words = media.spread_words(j["line"], secs)
        lines[j["id"]] = {**e, "seconds": round(secs, 3), "words": words}
        write_json(p.path("audio/manifest.json"), {**man, "lines": {**man["lines"], **lines}})  # saved as we go

    man["lines"] = lines
    if p.old:
        p.write_json("audio/manifest.json", {"lines": lines, "music": man["music"], "sfx": man["sfx"]})
        return f"{len(lines)} voice lines"
    total = math.ceil((max(sum(lines[i]["seconds"] + 0.2 for i in v["shots"]) for v in read_json(p.path("shotlist.json"))["variants"]) + 2) / 5) * 5
    direction = read_json(p.path("audio/direction.json"))
    ask = music_to_buy(p) and claude.mode(p.demo) != "placeholder"  # only worth a Claude call when music gets bought
    if not direction or (direction.get("placeholder") and ask):
        if not ask:
            direction = {"music": "Soft, warm and calm piano and pads, 70 bpm, no drums, instrumental, no lead melody", "placeholder": True}
        else:
            direction = p.ask("audio", f"<brief>\n{brief_text(p)}\n</brief>\n\nWrite the ElevenLabs Music prompt for this ad's bed, in English, under 60 words.",
                              {"type": "object", "additionalProperties": False, "required": ["music"], "properties": {"music": {"type": "string"}}})
        write_json(p.path("audio/direction.json"), direction)
    p.progress(75, "Music bed")
    track = p.asset("music", media.AUDIO_EXT)
    own = lambda f: {"file": str(f), "provider": "yours", "sig": file_digest(f), "hash": None}
    music = {"music": own(track) if track else extra(p, man, "music", "music", music_sig(p, direction), lambda f: media.placeholder_music(p, total, f),
                                                     lambda f: elevenlabs.music(direction["music"], total, c["elevenlabs_music_model"], f))}
    p.progress(90, "Pen click")
    click = p.asset("click", media.AUDIO_EXT)
    sfx = {"click": own(click) if click else extra(p, man, "sfx", "click", "click", lambda f: media.placeholder_sfx(p, "click", f))}
    p.write_json("audio/manifest.json", {"lines": lines, "music": music, "sfx": sfx})
    used = {v["provider"] for v in lines.values()}
    if used & {"free voice", "silent"}:
        p.decide("audio", "The voice is a free Dutch stand-in" + (" and some lines are silent (no internet)" if "silent" in used else "") + ". Don't publish it.",
                 ("Put the Supplend voice ID in config.json (elevenlabs_voice_id)" if elevenlabs.ready() else "Add ELEVENLABS_API_KEY to .env and the Supplend voice ID to config.json")
                 + ", or record the lines into audio/ with the same names, then continue" + (" --live" if p.demo else ""))
    if not click:
        p.decide("audio", "The pen click is a stand-in sound.", "Record the real Pen 2.0 click and save it as brand/assets/click.wav")
    return f"{len(lines)} voice lines ({', '.join(sorted(used))}), music and pen click"


def check(p):
    d, lines, bad = read_json(p.path("shotlist.json")), read_json(p.path("audio/manifest.json"))["lines"], []
    for v in [] if p.old else d["variants"]:
        t = sum(lines[i]["seconds"] + 0.12 for i in v["shots"])
        if t > d["length"] * 1.15:
            bad.append(f"Ad {v['id']} runs {t:.0f}s, over the {d['length']}s target. Trim its lines in scripts.md")
        elif t < d["length"] * 0.75:
            bad.append(f"Ad {v['id']} runs {t:.0f}s, well under the {d['length']}s target. Add lines in scripts.md")
    return bad
