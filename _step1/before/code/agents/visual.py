"""Visual Director: what is on screen for every line, the still and motion prompts, and the clips.

One spoken line can hold several clips, so nothing stays on screen longer than 3 seconds.
AI shots go still first: you make the still in Higgsfield, approve it, and only then is it animated with Kling.
"""
import math
import re
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agents.hookwriter import picked
from agents.manager import brief_text, stage
from agents.scriptwriter import WPS, body
from vagent import media, spend
from vagent.core import PROJECTS, STOP, AgentError, digest, drop_ours, file_digest, read_json, write_json
from vagent.providers import claude, higgsfield

S = {"type": "string"}
KINDS = {"nail": "NAIL", "pen": "PEN ON NAIL", "talking": "TALKING", "result": "REAL RESULT", "root": "ROOT", "life": "B-ROLL", "graphic": "GRAPHIC"}
SOURCES = {"real": "real footage or HeyGen, drop it in", "drive": "Drive b-roll, drop it in", "ai": "AI still, then Kling", "graphic": "edit graphic, made in the edit"}
CLIP = {"type": "object", "additionalProperties": False, "required": ["kind", "source", "visual", "still", "end_still", "motion"],
        "properties": {"kind": {**S, "enum": list(KINDS)}, "source": {**S, "enum": list(SOURCES)}, "visual": S, "still": S, "end_still": S, "motion": S}}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["lines"], "properties": {"lines": {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["id", "clips"], "properties": {"id": S, "clips": {"type": "array", "items": CLIP}}}}}}
LOOK = ("Vertical 9:16 photo that looks like a phone snapshot, natural light, real skin texture. The subject sits in the upper middle of the frame, with room above and below. "
        "No text, numbers, logos, labels or arrows added.")
REUSE_FILE = "clips/reuse.json"
REUSE_STOP_WORDS = {"the", "and", "for", "with", "from", "that", "this", "into", "over", "under", "close", "closeup",
                    "shot", "clip", "footage", "video", "nail", "phone", "camera", "a", "an", "of", "on", "in", "to"}


def need(line):
    """How many clips a line needs to stay under 3 seconds each."""
    return max(1, math.ceil((len(line.split()) / WPS + 0.2) / 2.8))


def template(s, st):
    """Demo shots."""
    c = lambda kind, source, visual, still="", end="", motion="": {"kind": kind, "source": source, "visual": visual, "still": still, "end_still": end, "motion": motion}
    pen = c("pen", "drive", "Pen 2.0 brushes a thin layer on the nail, close-up")
    sets = {"HOOK": [c("nail", "drive", s.get("see") or "The nail, close-up, phone POV on the sofa"), c("nail", "drive", "Same nail, a little closer")],
            "MISTAKE": [c("life", "drive", "Half-used tubes in a bathroom drawer"), c("life", "drive", "Hand closes the drawer")],
            "MOMENT": [c("life", "drive", "Bare feet on the bathroom floor"), c("life", "drive", "Socks being pulled on")],
            "ROOT": [c("root", "ai", "Cross-section of a nail and its root", "Clean 3D cross-section of a toe, nail plate and nail root clearly visible, soft neutral background", "",
                       "Slow push-in towards the nail root"), c("nail", "drive", "The nail from the side")],
            "DEMO": [c("pen", "real", "Hand clicks and twists Pen 2.0"), pen], "PROOF": [c("pen", "drive", "Pen 2.0 on a wooden table, label to camera"), pen],
            "CTA": [c("life", "drive", "Feet in sandals, relaxed"), c("graphic", "graphic", "End card: pen, link and guarantee")]}
    pool = sets.get(s["beat"], sets["MOMENT"])
    if st == "Trigger" and s["beat"] == "CTA":
        pool = pool[:1]
    return [dict(pool[i % len(pool)]) for i in range(max(need(s["line"]), 2 if s["beat"] == "DEMO" else 1))]


def tidy(line_id, clips):
    """Rules the code holds, whatever was written: real things stay real, AI pen shots end on an approved frame."""
    out = []
    for k, c in enumerate(clips):
        c = {x: str(c.get(x, "")).strip() for x in CLIP["required"]}
        if c["kind"] in ("talking", "result"):
            c["source"] = "real"
        if c["kind"] == "graphic" or c["source"] == "graphic":
            c["kind"], c["source"] = "graphic", "graphic"
        if c["source"] != "ai":
            c["still"] = c["end_still"] = c["motion"] = ""
        elif c["kind"] == "pen" and not c["end_still"]:
            c["end_still"] = c["still"] + " Same scene at the end of the movement: the smooth brush rests on the nail, the pen label faces the camera."
        c["id"] = f"{line_id}-talk" if c["kind"] == "talking" else f"{line_id}-{chr(97 + k)}"
        out.append(c)
    return out


def shots(p, feedback=""):
    b = p.brief
    st = "" if p.old else stage(p)
    variants, todo = [], {}
    for i, h in enumerate(picked(p)):
        ids = [f"hook-a{h['angle']}-{h['n']:02d}"]  # stays the same when you tick other hooks
        todo[ids[0]] = {"id": ids[0], "beat": "HOOK", "line": h["text"], "en": h["en"], "see": h["see"]}
        for k, (beat, line, en) in enumerate(body(p, h["angle"], b["length"]), 1):
            sid = f"angle{h['angle']}-{k:02d}-{beat.lower()}"  # the same body serves every hook of an angle
            todo[sid] = {"id": sid, "beat": beat, "line": line, "en": en}
            ids.append(sid)
        variants.append({"id": chr(65 + i), "angle": h["angle"], "hook_type": h["type"], "hook": h["text"], "en": h["en"], "given": h["given"], "shots": ids})
    # lines that didn't change keep their clips, so nothing is made or bought again
    before, old_prompts = p.before if p.before and not p.fresh else ({}, {})
    same = [s for s in before.get("shots", []) if todo.get(s["id"], {}).get("line") == s["line"]]
    if p.old:
        return old_shots(p, variants, todo, {s["id"]: s for s in same}, old_prompts)
    blank = {"still": "", "end_still": "", "motion": ""}
    kept = {} if feedback else {s["id"]: [{**c, **old_prompts.get("clips", {}).get(c["id"], blank)} for c in s["clips"]] for s in same if s.get("clips")}
    new = [s for i, s in todo.items() if i not in kept]
    if claude.mode(p.demo) == "placeholder":
        made = {s["id"]: template(s, st) for s in new}
    elif not new:
        made = {}
    else:
        rows = "\n".join(f"{s['id']} | {s['beat']} | {need(s['line'])} clips | {s['line']} | EN: {s['en']}" + (f" | first second: {s['see']}" if s.get("see") else "") for s in new)
        r = p.ask("visual", f"<brief>\n{brief_text(p)}\n</brief>\n\n<strategy>\n{p.read('strategy.md')}\n</strategy>\n\n<lines>\n{rows}\n</lines>\n\n"
                  f"Plan what is on screen for every line and keep its id. Give each line the number of clips shown, in order. The TEEP stage is {st}. "
                  "visual = a short note in English for the editor. Only for source ai, fill still (the Nano Banana Pro prompt for the start frame), motion (the Kling prompt: one action, one camera move) "
                  "and, when the shot must end in an exact pose, end_still. Leave them empty for every other source."
                  + (f"\n\nThe Manager sent it back: {feedback}" if feedback else ""), SCHEMA)
        made = {s["id"]: s["clips"] for s in r["lines"] if s["clips"]}
    missing = [s["id"] for s in new if s["id"] not in made]
    if missing:
        raise AgentError(f"The shot list is missing {', '.join(missing)}. Run continue to try again.")
    clips_ = {i: kept.get(i) or tidy(i, made[i]) for i in todo}
    p.write_json("shotlist.json", {"length": b["length"], "variants": variants, "shots": [
        {**{k: v for k, v in s.items() if k != "see"}, "clips": [{k: c[k] for k in ("id", "kind", "source", "visual")} for c in clips_[i]]} for i, s in todo.items()]})
    p.write_json("prompts.json", {
        "note": "AI shots only. still and end_still are for Nano Banana Pro, motion is for Kling. look is added to every still.", "look": old_prompts.get("look", LOOK),
        "clips": {c["id"]: {k: c[k] for k in blank} for i in todo for c in clips_[i] if c["source"] == "ai"}})
    n = [c["source"] for i in todo for c in clips_[i]]
    return f"{len(n)} clips for {len(variants)} ads: {n.count('real')} real, {n.count('drive')} Drive, {n.count('ai')} AI, {n.count('graphic')} graphic"


def old_shots(p, variants, todo, kept, old_prompts):
    """Ticking other hooks in an ad from before the rebuild: stand-in cards, nothing is bought."""
    shot = lambda i, s: kept.get(i) or {**{k: s[k] for k in ("id", "beat", "line")}, "type": "creator", "visual": "Creator talks to camera"}
    p.write_json("shotlist.json", {"product": p.brief["product"], "length": p.brief["length"], "variants": variants, "shots": [shot(i, s) for i, s in todo.items()]})
    p.write_json("prompts.json", {**old_prompts, "shots": {i: old_prompts.get("shots", {}).get(i, "Creator talks to camera") for i in todo}})
    return f"{len(todo)} shots for {len(variants)} ads"


def clips_of(shot):
    """Clips of a line. Older shot lists have one clip per line, with the line's own name."""
    return shot.get("clips") or [{"id": shot["id"], "kind": shot.get("type", "life"), "source": "drive", "visual": shot.get("visual", "")}]


def check_shots(p):
    d, pr = read_json(p.path("shotlist.json"), {}), read_json(p.path("prompts.json"), {})
    by = {s["id"]: s for s in d.get("shots", [])}
    bad = [f"{v['id']} uses line {i}, which isn't in shotlist.json" for v in d.get("variants", []) for i in v["shots"] if i not in by]
    if p.old or bad:
        return bad
    for v in d["variants"]:
        if clips_of(by[v["shots"][0]])[0]["kind"] not in ("nail", "result", "pen"):
            bad.append(f"Ad {v['id']} doesn't open on the nail")
        if stage(p) != "Trigger" and not any(c["kind"] == "pen" for i in v["shots"] for c in clips_of(by[i])):
            bad.append(f"Ad {v['id']} never shows the pen on the nail")
    bad += [f"Line {s['id']} needs {need(s['line'])} clips to stay under 3 seconds each, has {len(clips_of(s))}" for s in by.values() if len(clips_of(s)) < need(s["line"])]
    return bad + [f"prompts.json has no still and motion prompt for {c['id']}" for s in by.values() for c in clips_of(s) if c["source"] == "ai"
                  and not all(pr.get("clips", {}).get(c["id"], {}).get(k) for k in ("still", "motion"))]


# ---------- stills ----------

def still_files(p, cid):
    """{name without extension: file or None} that an AI clip needs before it can move."""
    pr = read_json(p.path("prompts.json"), {}).get("clips", {}).get(cid, {})
    names = [cid] + ([f"{cid}-end"] if pr.get("end_still") else [])
    find = lambda n: next((f for f in sorted(p.path("stills").glob(n + ".*")) if f.suffix.lower() in media.IMAGE_EXT), None) if p.path("stills").exists() else None
    return {n: find(n) for n in names}


def approved(p, f):
    return bool(f) and read_json(p.path("stills/approved.json"), {}).get(f.name) == file_digest(f)


def approve_stills(p, names=()):
    """You looked at these stills and they may be animated. An edited or replaced still needs a new OK."""
    ai = [c["id"] for s in read_json(p.path("shotlist.json"), {"shots": []})["shots"] for c in clips_of(s) if c["source"] == "ai"]
    found = {n: f for cid in dict.fromkeys(ai) for n, f in still_files(p, cid).items() if f}
    unknown = [n for n in names if n not in found]
    if unknown or not found:
        raise AgentError(f"No still called {', '.join(unknown)} in stills/" if unknown else "There are no stills in stills/ yet. shots.md says which ones to make and how to name them.")
    ok, new = read_json(p.path("stills/approved.json"), {}), []
    for n in names or found:
        if ok.get(found[n].name) != file_digest(found[n]):
            ok[found[n].name] = file_digest(found[n])
            new.append(n)
    write_json(p.path("stills/approved.json"), ok)
    if new:
        spend.log(p, "higgsfield", "nano_banana_pro", len(new), len(new) * p.cfg["credits"]["still"], "approved stills")
    return new


# ---------- clips ----------

class Pending:
    """Paid requests in flight, saved to disk so a stopped run can pick them up again."""

    def __init__(self, path):
        self.path, self.lock, self.data = path, threading.Lock(), read_json(path, {})

    def get(self, k):
        return self.data.get(k)

    def put(self, k, v):
        with self.lock:
            self.data[k] = v
            write_json(self.path, self.data)

    def drop(self, k):
        with self.lock:
            self.data.pop(k, None)
            write_json(self.path, self.data)


def jobs(p):
    """What each clip needs."""
    pr, man, out = read_json(p.path("prompts.json"), {}).get("clips", {}), read_json(p.path("clips/manifest.json"), {}), {}
    for s in read_json(p.path("shotlist.json"))["shots"]:
        for c in clips_of(s):
            cid, e, text = c["id"], man.get(c["id"], {}), pr.get(c["id"], {})
            stills = still_files(p, cid) if c["source"] == "ai" else {}
            ready = bool(stills) and all(approved(p, f) for f in stills.values())
            paid = ready and higgsfield.ready() and not p.demo and not p.old
            pics = [file_digest(f) for f in stills.values()]
            sig = digest("kling", text.get("motion"), pics) if paid else digest(c["visual"], c["kind"], c["source"], pics)
            here = [f for f in p.path("clips").glob(cid + ".*") if f.suffix.lower() in media.VIDEO_EXT | media.IMAGE_EXT]
            # a file we didn't make (or that changed since) is yours and always wins
            mine = next((f for f in here if f.name != e.get("file") or file_digest(f) != e.get("hash")), None)
            bought = e.get("provider") == "higgsfield"
            ok = bool(here) and (p.old or (bought and not paid) or (e.get("sig") == sig and (bought or not paid)))
            out[cid] = {"clip": c, "motion": text.get("motion", ""), "stills": stills, "sig": sig, "entry": e, "mine": mine, "todo": not mine and not ok, "paid": paid, "bought": bought}
    return list(out.values())


def reuse_suggestions(p):
    """Find likely matching clips in other projects; these are suggestions, never automatic reuse."""
    state = read_json(p.path(REUSE_FILE), {})
    resolved = state.get("resolved", {}) if isinstance(state, dict) else {}
    resolved = resolved if isinstance(resolved, dict) else {}
    local_manifest = read_json(p.path("clips/manifest.json"), {})
    local_clips = p.path("clips")
    local_shots = read_json(p.path("shotlist.json"), {"shots": []}).get("shots", [])
    targets = {c["id"]: c for shot in local_shots for c in clips_of(shot)}
    suggestions = {}

    source_projects = sorted(
        (d for d in PROJECTS.iterdir() if d.is_dir() and d.name != p.name
         and (d / "brief.json").is_file() and (d / "shotlist.json").is_file()),
        key=lambda d: d.stat().st_mtime,
        reverse=True,
    ) if PROJECTS.exists() else []

    for target_id, target in targets.items():
        if target_id in resolved:
            continue
        existing = [f for f in local_clips.glob(target_id + ".*") if f.suffix.lower() in media.VIDEO_EXT]
        entry = local_manifest.get(target_id, {})
        if existing and (entry.get("provider") != "placeholder" or any(
                f.name != entry.get("file") or file_digest(f) != entry.get("hash") for f in existing)):
            continue
        target_words = _reuse_words(target.get("visual", ""))
        if not target_words:
            continue
        matches, seen_hashes = [], set()
        for project_dir in source_projects:
            source_shots = read_json(project_dir / "shotlist.json", {"shots": []}).get("shots", [])
            source_clips = {c["id"]: c for shot in source_shots for c in clips_of(shot)}
            manifest = read_json(project_dir / "clips" / "manifest.json", {})
            for directory in ("clips", "assets"):
                clips_dir = project_dir / directory
                if not clips_dir.is_dir():
                    continue
                for source_file in clips_dir.iterdir():
                    if not source_file.is_file() or source_file.suffix.lower() not in media.VIDEO_EXT:
                        continue
                    source_entry = manifest.get(source_file.stem, {}) if directory == "clips" else {}
                    if (source_entry.get("provider") == "placeholder" and source_file.name == source_entry.get("file")
                            and file_digest(source_file) == source_entry.get("hash")):
                        continue
                    source_clip = source_clips.get(source_file.stem)
                    if source_clip and source_clip.get("kind") != target.get("kind"):
                        continue
                    source_words = _reuse_words(source_clip.get("visual", "") if source_clip else source_file.stem)
                    shared = target_words & source_words
                    if not shared:
                        continue
                    content_hash = file_digest(source_file)
                    if not content_hash or content_hash in seen_hashes:
                        continue
                    score = len(shared) / len(target_words | source_words)
                    if source_clip and source_clip.get("source") == target.get("source"):
                        score += 0.15
                    if source_clip and _reuse_words(source_clip.get("visual", "")) == target_words:
                        score += 0.5
                    provider = source_entry.get("provider", "supplied")
                    if provider == "placeholder":
                        provider = "supplied"
                    matches.append({
                        "project": project_dir.name,
                        "directory": directory,
                        "file": source_file.name,
                        "clip": source_file.stem,
                        "visual": source_clip.get("visual", source_file.stem) if source_clip else source_file.stem,
                        "kind": source_clip.get("kind", "") if source_clip else "",
                        "source": source_clip.get("source", "") if source_clip else "",
                        "provider": provider,
                        "hash": content_hash,
                        "score": round(score, 4),
                    })
                    seen_hashes.add(content_hash)
        if matches:
            suggestions[target_id] = sorted(matches, key=lambda x: -x["score"])[:3]

    write_json(p.path(REUSE_FILE), {"candidates": suggestions, "resolved": resolved})
    return suggestions


def _reuse_words(text):
    return set(re.findall(r"[a-z0-9]+", str(text).lower())) - REUSE_STOP_WORDS


def pending_reuse(p):
    state = read_json(p.path(REUSE_FILE), {})
    if not isinstance(state, dict):
        return {}
    candidates, resolved = state.get("candidates", {}), state.get("resolved", {})
    return {target: options for target, options in candidates.items() if target not in resolved}


def approve_reuse(p, target_id, choice):
    """Copy one explicitly selected prior clip into this project's clip folder."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", target_id):
        raise AgentError("Invalid clip name.")
    state = read_json(p.path(REUSE_FILE), {})
    candidates, resolved = state.get("candidates", {}), state.get("resolved", {})
    if target_id in resolved or target_id not in candidates:
        raise AgentError(f"No reusable-clip suggestion is waiting for {target_id}.")
    try:
        candidate = candidates[target_id][int(choice) - 1]
    except (ValueError, IndexError, TypeError):
        raise AgentError(f"Choose one of the listed suggestions for {target_id}.")
    if candidate["project"] == p.name:
        raise AgentError("A clip can only be reused from another project.")
    directory = candidate.get("directory", "clips")
    if directory not in ("clips", "assets"):
        raise AgentError("That suggestion has an invalid source folder.")
    project_dir = (PROJECTS / candidate["project"]).resolve()
    if project_dir.parent != PROJECTS.resolve() or Path(candidate["file"]).name != candidate["file"]:
        raise AgentError("That suggestion has an invalid source path.")
    source_dir = (project_dir / directory).resolve()
    if source_dir.parent != project_dir:
        raise AgentError("That suggestion has an invalid source folder.")
    source = source_dir / candidate["file"]
    if not source.is_file() or file_digest(source) != candidate["hash"]:
        raise AgentError("That source clip changed or is missing. Continue to refresh the suggestions.")
    target_ids = {c["id"] for shot in read_json(p.path("shotlist.json"), {"shots": []}).get("shots", []) for c in clips_of(shot)}
    if target_id not in target_ids:
        raise AgentError(f"{target_id} is not a clip in this project's shot list.")

    local_clips = p.path("clips")
    local_clips.mkdir(exist_ok=True)
    entry = read_json(p.path("clips/manifest.json"), {}).get(target_id, {})
    existing = [f for f in local_clips.glob(target_id + ".*") if f.suffix.lower() in media.VIDEO_EXT | media.IMAGE_EXT]
    for f in existing:
        if entry.get("provider") != "placeholder" or f.name != entry.get("file") or file_digest(f) != entry.get("hash"):
            raise AgentError(f"{target_id} already has a supplied clip; it won't be overwritten.")
    destination = local_clips / (target_id + source.suffix.lower())
    temporary = local_clips / f"_reuse-{target_id}-{candidate['hash'][:8]}{source.suffix.lower()}"
    if temporary.exists():
        raise AgentError("A temporary reuse file already exists; inspect it before trying again.")
    try:
        shutil.copy2(source, temporary)
        if file_digest(temporary) != candidate["hash"]:
            raise AgentError("The clip could not be copied reliably.")
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()
    for f in existing:
        if f != destination:
            f.unlink()
    resolved[target_id] = {"action": "reused", "project": candidate["project"], "directory": directory,
                           "file": candidate["file"], "hash": candidate["hash"]}
    write_json(p.path(REUSE_FILE), {"candidates": candidates, "resolved": resolved})
    return candidate


def skip_reuse(p, target_id):
    """Record that Runard chose not to reuse any of a shot's suggestions."""
    state = read_json(p.path(REUSE_FILE), {})
    candidates, resolved = state.get("candidates", {}), state.get("resolved", {})
    if target_id in resolved or target_id not in candidates:
        raise AgentError(f"No reusable-clip suggestion is waiting for {target_id}.")
    resolved[target_id] = {"action": "skipped"}
    write_json(p.path(REUSE_FILE), {"candidates": candidates, "resolved": resolved})


def clips(p, feedback=""):
    p.path("clips").mkdir(exist_ok=True)
    work = jobs(p)
    man, todo = {}, [j for j in work if j["todo"]]
    if any(j["paid"] for j in todo) and not p.may_spend:
        raise AgentError("Some clips cost credits and you haven't approved them. Run continue to see the quote.")
    for j in work:
        if j["mine"]:
            drop_ours(p.path("clips"), j)
            man[j["clip"]["id"]] = {"file": j["mine"].name, "provider": "yours", "sig": j["sig"], "hash": None}
        elif not j["todo"]:
            man[j["clip"]["id"]] = j["entry"]
    saved = read_json(p.path("clips/manifest.json"), {})
    lock, done = threading.Lock(), [0]
    pending = Pending(p.path("clips/pending.json"))

    def make(j):
        c, out = j["clip"], p.path("clips", j["clip"]["id"] + ".mp4")
        pics = list(j["stills"].values())
        STOP.check()
        if j["paid"]:
            p.report("api", f"Higgsfield Kling 3.0: {c['visual'][:60]}")

            def build():
                urls = [higgsfield.upload(f) for f in pics]
                return {"prompt": j["motion"], "image_url": urls[0], **({"last_image_url": urls[1]} if len(urls) > 1 else {}), "duration": 5, "sound": "off"}
            higgsfield.generate(p.cfg["higgsfield_video_model"], build, out, j["sig"], pending)
            p.count("higgsfield_clips")
        else:
            tmp = out.with_name("_tmp-" + out.name)
            media.placeholder_clip(p, KINDS.get(c["kind"], "SHOT"), "" if p.old else SOURCES[c["source"]], c["visual"], 5, tmp, next((f for f in pics if f), None))
            tmp.replace(out)
        with lock:
            if j["paid"]:
                spend.log(p, "higgsfield", "kling3_0 std 5s", 1, p.cfg["credits"]["clip"], c["id"])
            man[c["id"]] = {"file": out.name, "provider": "higgsfield" if j["paid"] else "placeholder", "sig": j["sig"], "hash": file_digest(out)}
            write_json(p.path("clips/manifest.json"), {**saved, **man})  # saved as we go, so nothing is paid for twice
            done[0] += 1
            p.progress(100 * done[0] / len(todo), f"Clip {done[0]}/{len(todo)}: {c['visual']}")

    with ThreadPoolExecutor(p.cfg["higgsfield_parallel"]) as pool:
        errors = [f.exception() for f in [pool.submit(make, j) for j in todo]]
    errors = [e for e in errors if e]
    # a failed clip keeps its old entry, else its stand-in card would pass for your own footage
    p.write_json("clips/manifest.json", {**saved, **man} if errors else man)
    if errors:
        raise errors[0] if isinstance(errors[0], AgentError) else AgentError(f"A clip failed: {errors[0]}")
    fake = [j["clip"] for j in work if man[j["clip"]["id"]]["provider"] == "placeholder"]
    live = " --live" if p.demo else ""
    if fake and p.old:
        p.decide("visual", f"{len(fake)} of {len(man)} clips are placeholder cards.", "Drop your own clips into clips/ with the same names, then continue")
    elif fake:
        n = {k: sum(c["source"] == k for c in fake) for k in SOURCES}
        own = n["real"] + n["drive"] + n["graphic"]
        if own:
            p.decide("visual", f"{own} clips still need footage: {n['real']} real or HeyGen, {n['drive']} Drive b-roll, {n['graphic']} edit graphics.",
                     f"shots.md lists them. Drop each one into clips/ with the name shown, then continue{live}")
        if n["ai"]:
            p.decide("visual", f"{n['ai']} AI shots need a still you approve before they can be animated.",
                     f"Make the stills from shots.md, save them in stills/, then: python agent.py stills {p.name}")
    return f"{len(man)} clips" + (f", {len(fake)} placeholders" if fake else "")


def check_clips(p):
    man = read_json(p.path("clips/manifest.json"), {})
    return [f"Clip {k} is missing or empty" for k, v in man.items() if not k.startswith("_")
            and (not p.path("clips", v["file"]).exists() or p.path("clips", v["file"]).stat().st_size < 1000)]


def quote(p):
    """(now, plan) rows for spend.Quote. now: approved stills the code can animate. plan: every AI shot that isn't there yet, stills included."""
    if p.old:
        return [], []
    c, open_ = p.cfg["credits"], [j for j in jobs(p) if j["clip"]["source"] == "ai" and not j["mine"] and (j["todo"] or not j["bought"])]
    stills = sum(not approved(p, f) for j in open_ for f in j["stills"].values())
    return ([("higgsfield", sum(j["paid"] for j in open_), "Kling clips", c["clip"])],
            [("higgsfield", stills, "Nano Banana Pro stills", c["still"]), ("higgsfield", len(open_), "Kling clips", c["clip"])])


def dollars(p, count):
    """Higgsfield's API bills dollars. Its own estimate for the clips, or None."""
    usd = higgsfield.estimate(p.cfg["higgsfield_video_model"], {"prompt": "slow push-in", "image_url": "https://example.com/a.jpg", "duration": 5, "sound": "off"}) if count else None
    return usd * count if usd is not None else None


def write_sheet(p, q):
    """shots.md: the shot list for people, with the prompts to run by hand."""
    d, pr = read_json(p.path("shotlist.json")), read_json(p.path("prompts.json"))
    by = {s["id"]: s for s in d["shots"]}
    out = [f"# Shots: {p.brief['concept'] or 'no concept number'} - {p.brief['title']}",
           "Save your footage in clips/ under the name shown (any video format). Check the Drive library before making anything. Every clip is cut to 3 seconds or less, from its start.",
           "A -talk clip must hold the whole spoken line. Its sound becomes the voice, unless you put a recording in audio/.",
           "Keep nail and pen between y 285 and about 1000. Captions sit below that, and 4:5 cuts off everything outside 285 to 1635. Guide: brand/safe-zone.png"]
    for i in dict.fromkeys(i for v in d["variants"] for i in v["shots"]):
        s = by[i]
        out.append(f"## {s['beat']}: {s['line']}\n{s.get('en', '')}\n" + "\n".join(f"- `{c['id']}` {KINDS[c['kind']]}: {c['visual']} ({SOURCES[c['source']]})" for c in clips_of(s)))
    if pr["clips"]:
        out.append("# AI stills to make in Higgsfield\nNano Banana Pro, 9:16, 1k. For pen shots add the Pen 2.0 packshot as reference. Save each one in stills/ under its name, look at it, then run: "
                   f"python agent.py stills {p.name}\nThat logs one take per still. Log extra takes and anything else you make by hand: python agent.py spent {p.name} nano_banana_pro 2 4")
        for cid, x in pr["clips"].items():
            out.append(f"## `{cid}`\n- Start still: {x['still']} {pr['look']}" + (f"\n- End still, save as `{cid}-end`: {x['end_still']} {pr['look']}" if x["end_still"] else "")
                       + f"\n- Kling 3.0 std, 5 seconds, sound off: {x['motion']}")
        out.append(f"# Cost\n{q.text(q.plan) or 'Nothing left to make.'}")
    reuse = read_json(p.path(REUSE_FILE), {})
    candidates, resolved = reuse.get("candidates", {}), reuse.get("resolved", {})
    pending = {target: options for target, options in candidates.items() if target not in resolved}
    if pending:
        out.append("# Reusable clips from earlier projects\nThese clips may fit. Nothing is reused unless you approve it. Choose a numbered match with `python agent.py reuse "
                   f"{p.name} <target-clip> <number>`, or skip that shot with `python agent.py skip-reuse {p.name} <target-clip>`.")
        for target, options in pending.items():
            out.append(f"## `{target}`")
            out.extend(f"- {i}. `projects/{item['project']}/{item['directory']}/{item['file']}` - {item['visual']} ({item['provider']})"
                       for i, item in enumerate(options, 1))
    reused = {target: item for target, item in resolved.items() if item.get("action") == "reused"}
    if reused:
        out.append("# Reused clips")
        out.extend(f"- `{target}` from `projects/{item['project']}/{item.get('directory', 'clips')}/{item['file']}`"
                   for target, item in reused.items())
    p.write("shots.md", "\n\n".join(out))
