"""KapeCut link: every ad variant folder (projects/<name>/renders/A) is a KapeCut project.

It holds project.json, one Scene per shot (the clean picture with the captions drawn on top) and the voice, music and
sound effect tracks, so notes like "bigger caption here" can be fixed shot by shot.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from .core import RULES, file_digest, read_json, write_json

APPDATA = Path(os.environ.get("APPDATA", Path.home()))
LOCAL = Path(os.environ.get("LOCALAPPDATA", Path.home()))
SESSION = APPDATA / "KapeCut" / "session.json"  # KapeCut writes it while open, removes it on quit
EXE = LOCAL / "Programs" / "KapeCut" / "KapeCut.exe"

SCENE = """<!doctype html>
<html>
  <head>
    <meta charset="UTF-8" />
    <title>__TITLE__</title>
    <style>html, body { margin: 0; background: #000; } canvas { display: block; }</style>
  </head>
  <body>
    <canvas id="c" width="__W__" height="__H__"></canvas>
    <script src="/kc-video.js"></script>
    <script>
      // KapeCut Scene written by the ad team's Editor: one shot, with its captions drawn on top.
      const c = document.getElementById('c')
      const W = c.width, H = c.height
      const FPS = __FPS__, FIRST = __FIRST__, FRAMES = __FRAMES__ // where this shot starts in the video, and its length
      const CAPTIONS = __CAPTIONS__ // [start, end, text] in seconds of this Scene
      const CAPTION = { size: __SIZE__, y: __Y__, color: '__COLOR__', outline: '__OUTLINE__', font: __FONT__ }
      const NOTE = __NOTE__ // small line under the captions
      const query = new URLSearchParams(location.search)
      const scale = Number(query.get('scale')) > 0 ? Number(query.get('scale')) : 1
      c.width = 2 * Math.round((W * scale) / 2)
      c.height = 2 * Math.round((H * scale) / 2)
      const g = c.getContext('2d')
      g.scale(scale, scale)
      const edit = kcVideo(__VIDEO__)

      function caption(text) {
        g.font = `900 ${CAPTION.size}px "${CAPTION.font}", Arial, sans-serif`
        const wide = Math.max(...text.split(' ').map((w) => g.measureText(w).width))
        const size = wide > W * 0.86 ? (CAPTION.size * W * 0.86) / wide : CAPTION.size // very long Dutch words
        g.font = `900 ${size}px "${CAPTION.font}", Arial, sans-serif`
        g.textAlign = 'center'; g.textBaseline = 'alphabetic'; g.lineJoin = 'round'
        const lines = ['']
        for (const w of text.split(' ')) {
          const next = (lines[lines.length - 1] + ' ' + w).trim()
          if (g.measureText(next).width > W * 0.86 + 1 && lines[lines.length - 1]) lines.push(w)
          else lines[lines.length - 1] = next
        }
        lines.forEach((line, i) => {
          const y = CAPTION.y - (lines.length - 1 - i) * size * 1.2
          g.lineWidth = size / 6; g.strokeStyle = CAPTION.outline; g.strokeText(line, W / 2, y)
          g.fillStyle = CAPTION.color; g.fillText(line, W / 2, y)
        })
      }

      window.TOTAL = FRAMES / FPS
      window.ready = Promise.all([document.fonts.ready, edit.ready])
      window.renderAt = async (t) => {
        const n = Math.min(FRAMES - 1, Math.max(0, Math.floor(t * FPS + 0.001)))
        const frame = await edit.frameAt((FIRST + n + 0.5) / FPS) // the middle of the Frame, clear of rounding
        g.drawImage(frame, 0, 0, W, H)
        const now = CAPTIONS.find(([a, b]) => n / FPS >= a && n / FPS < b)
        if (now) caption(now[2])
        if (NOTE) {
          g.font = `${CAPTION.size * 0.45}px Arial, sans-serif`; g.textAlign = 'center'; g.lineJoin = 'round'
          g.lineWidth = 6; g.strokeStyle = CAPTION.outline; g.strokeText(NOTE, W / 2, __NOTE_Y__)
          g.fillStyle = CAPTION.color; g.fillText(NOTE, W / 2, __NOTE_Y__)
        }
      }
      if (query.has('t')) window.ready.then(() => window.renderAt(Number(query.get('t'))))
    </script>
  </body>
</html>
"""


def untouched(folder):
    """True when KapeCut, Claude or you haven't changed the project files since the Editor wrote them."""
    made = read_json(Path(folder) / ".kapecut" / "agent.json", {})
    return all(file_digest(Path(folder) / f) == h for f, h in made.items()) and (bool(made) or not (Path(folder) / "project.json").exists())


def write_project(folder, name, size, fps, video, cuts, audio, font, px=80):
    """cuts: [{id, first, frames, captions, note}]. Call it only for an untouched folder."""
    folder = Path(folder)
    old = read_json(folder / ".kapecut" / "agent.json", {})
    files = {}
    look = RULES["captions"]
    js = lambda x: json.dumps(x, ensure_ascii=False).replace("</", "<\\/")
    for i, c in enumerate(cuts, 1):
        caps = [[a, b, t] for a, b, t in c["captions"]]
        for x, y in zip(caps, caps[1:]):
            x[1] = y[0] if y[0] - x[1] < 0.35 else x[1]
        text = SCENE
        for key, value in {"__TITLE__": c["id"], "__W__": size[0], "__H__": size[1], "__FPS__": fps, "__FIRST__": c["first"], "__FRAMES__": c["frames"],
                           "__Y__": look["kapecut_y"], "__NOTE_Y__": look["kapecut_note_y"], "__COLOR__": look["color"], "__OUTLINE__": look["outline"],
                           "__VIDEO__": js(video), "__SIZE__": px, "__NOTE__": js(c.get("note", "")), "__FONT__": js(font), "__CAPTIONS__": js(caps)}.items():
            text = text.replace(key, str(value))
        files[f"scene-{i}.html"] = text
    files["project.json"] = json.dumps({"name": name, "size": {"w": size[0], "h": size[1]}, "fps": fps, "scenes": list(files),
                                        "audio": [{"file": f, "start": 0, "volume": 1} for f in audio]}, indent=2, ensure_ascii=False)
    for f, text in files.items():  # project.json last, once its Scenes exist
        (folder / f).write_bytes(text.encode("utf-8"))
    for f in set(old) - set(files):
        (folder / f).unlink(missing_ok=True)
    write_json(folder / ".kapecut" / "agent.json", {f: file_digest(folder / f) for f in files})


def write_overview(root, name, fps, ads):
    """projects/<name>/project.json: every ad after each other, so opening the main folder in KapeCut shows them all.
    It is remade on every edit. One you changed by hand is kept in .history first."""
    root = Path(root)
    target, scenes, audio, size, t = root / "project.json", [], [], None, 0
    for v in ads:
        ad = read_json(root / v["dir"] / "project.json")
        size = size or ad["size"]
        scenes += [f"{v['dir']}/{s}" for s in ad["scenes"]]
        audio.append({"file": f"{v['dir']}/mix.m4a", "start": round(t, 4), "volume": 1})  # one lane per ad, or KapeCut's player gets no room
        t += round(v["seconds"] * fps) / fps
    if not scenes:
        return
    if target.exists() and not untouched(root):
        (root / ".history").mkdir(exist_ok=True)
        target.replace(root / ".history" / f"project-{int(time.time())}.json")
    write_json(target, {"name": f"{name} all ads", "size": size, "fps": fps, "scenes": scenes, "audio": audio})
    target.write_bytes(target.read_bytes().replace(b"\r\n", b"\n"))  # as KapeCut saves it, so a plain save there is no change
    write_json(root / ".kapecut" / "agent.json", {"project.json": file_digest(target)})


def open_notes(folder):
    """Notes pinned in KapeCut that are not done yet."""
    return [n for n in read_json(Path(folder) / "notes.json", {"notes": []}).get("notes", []) if not n.get("done")]


def open_now():
    """The folder KapeCut has open, or None."""
    try:
        return Path(json.loads(SESSION.read_text(encoding="utf-8"))["project"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def connection():
    if not EXE.exists():
        return {"name": "KapeCut", "state": "not found", "detail": "KapeCut is not installed"}
    p = open_now()
    return {"name": "KapeCut", "state": "connected" if p else "not connected",
            "detail": f"Open project: {p}" if p else "KapeCut has no project open"}


def open_folder(folder: Path):
    """Show the project folder in File Explorer. Never breaks an edit."""
    if sys.platform != "win32":
        return
    try:
        os.startfile(str(folder))
    except OSError as e:
        print(f"Could not open {folder}: {e}")


def start_app():
    """Start KapeCut unless it is already running. It has no way to be told which folder to open."""
    if sys.platform != "win32" or not EXE.exists():
        return
    try:
        running = "KapeCut.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq KapeCut.exe"],
                                                  capture_output=True, text=True, errors="replace").stdout
        if not running:
            env = {k: v for k, v in os.environ.items() if k != "ELECTRON_RUN_AS_NODE"}  # set in VS Code terminals
            # detached, so closing the office (Ctrl+C) leaves KapeCut open
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            subprocess.Popen([str(EXE)], cwd=EXE.parent, env=env, creationflags=flags, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        print(f"Could not start KapeCut: {e}")
