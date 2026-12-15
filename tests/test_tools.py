"""agent.py check and the credit gate. Everything happens in a temp folder, and the network is blocked."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import agent
from vagent import check, client, core, media, spend, studio, tools
from vagent.check import wording_hash
from vagent.core import AgentError, file_digest, write_json
from vagent.providers import elevenlabs, higgsfield

LINE = "Een dun laagje, twee keer per dag."
BRIEF = """client: supplend
concept: C999
product: Nagelverzorgingspen
goal: test
job_type: new ad
style: calm
format: UGC
platforms: [Meta]
length: 15
ratios: ["9:16"]
audience: people over 45
edit_path: A
references: none
variants: 1
credits_ok_up_to: 0
"""
CARD = ("[NEEDED CLIP #01 | 0:00.0-0:03.0 | pen on the nail | 9:16 vertical | window light | purpose: show the use]\n"
        "How to film it: camera: phone on a stand; distance: 20 cm; movement: none; takes: 3\n"
        "Where to source it: 1. client library: assets/ 2. own footage\n"
        "Fallback (free first): 1. packshot (free) 2. AI product still, animated (credits)\n"
        "AI label: option 2 shows the product made by AI: label likely needed. Final call: Runard\n")


class JobCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.dir = self.root / "jobs" / "supplend" / "test-job"
        for d in (self.dir, self.root / "projects"):
            d.mkdir(parents=True)
        shutil.copytree(client.CLIENTS / "supplend", self.root / "clients" / "supplend")
        for where, name, value in ((core, "JOBS", self.root / "jobs"), (tools, "JOBS", self.root / "jobs"), (core, "PROJECTS", self.root / "projects"), (spend, "PROJECTS", self.root / "projects"),
                                   (client, "CLIENTS", self.root / "clients"), (studio, "LIVE_FILE", self.root / "live.json")):
            patcher = patch.object(where, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        net = patch("urllib.request.urlopen", side_effect=AssertionError("a test tried to use the network"))
        net.start()
        self.addCleanup(net.stop)
        self.write("brief.yaml", BRIEF)
        self.shots(LINE)
        self.claims()

    def write(self, name, text):
        f = self.dir / name
        f.parent.mkdir(exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def shots(self, line):
        write_json(self.dir / "shotlist.json", {"length": 15, "variants": [{"id": "A", "angle": 1, "hook": line, "hook_type": "mistake", "shots": ["l1"]}], "shots": [
            {"id": "l1", "beat": "HOOK", "line": line, "en": "A thin layer, twice a day.", "clips": [{"id": "l1-a", "kind": "pen", "source": "ai", "visual": "Brush on the nail"}]}]})

    def claims(self, text=LINE, status="approved", approved=LINE):
        write_json(self.dir / "claims.json", {"claims": [{"claim": text, "english": "A thin layer, twice a day.", "type": "use", "status": status,
                                                          "approved_by": "Test Person" if status == "approved" else None, "approved_wording_hash": wording_hash(approved) if status == "approved" else None, "source": "test"}]})

    def run_agent(self, *args):
        """(exit code, output) of python agent.py ..."""
        out = io.StringIO()
        with patch.object(sys, "argv", ["agent.py", *args]), patch.object(agent, "load_env"), contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as e:
            agent.main()
        code = e.exception.code
        return (code, out.getvalue()) if isinstance(code, int) else (1, out.getvalue() + code)

    def fails(self, text, *args):
        code, out = self.run_agent("check", str(self.dir), *args)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)


class CheckTests(JobCase):
    def test_complete_job_passes_as_draft_and_as_final(self):
        self.write("shots.md", CARD)
        for args in ((), ("--final",)):
            code, out = self.run_agent("check", str(self.dir), *args)
            self.assertEqual(code, 0, out)

    def test_missing_required_field(self):
        self.write("brief.yaml", BRIEF.replace("audience: people over 45\n", ""))
        self.fails("required field 'audience' is missing")

    def test_unquoted_ratio(self):  # YAML reads 9:16 as the number 556
        self.write("brief.yaml", BRIEF.replace('"9:16"', "9:16"))
        self.fails("Put quotes around it")

    def test_shotlist_and_footage_fields(self):
        d = json.loads((self.dir / "shotlist.json").read_text(encoding="utf-8"))
        del d["shots"][0]["line"]
        write_json(self.dir / "shotlist.json", d)
        self.fails("shots #1: required field 'line'")
        self.shots(LINE)
        write_json(self.dir / "clips.json", {"clips": [{"file": "a.mp4", "shots": []}]})
        self.fails("clip #1: required field 'duration'")

    def test_unapproved_claim_blocks_only_the_final(self):
        self.claims(status="needs review")
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)
        self.fails("has status 'needs review', not 'approved'", "--final")
        code, out = self.run_agent("render", str(self.dir), "--final")
        self.assertEqual(code, 1)
        self.assertIn("nothing was rendered", out)
        self.assertFalse((self.dir / "renders").exists())

    def test_delivery_step_counts_as_final(self):
        self.claims(status="needs review")
        self.write("JOB.md", "# Job\nStep: 7 of 8\n")
        self.fails("FINAL BLOCKED")

    def test_changed_wording(self):
        self.claims(text=LINE.replace("twee", "drie"), approved=LINE)
        self.fails("WORDING CHANGED", "--final")

    def test_script_changed_after_approval(self):
        self.shots(LINE.replace("dun", "heel dun"))
        self.fails("is not word for word in claims.json", "--final")

    def test_banned_claim_anywhere(self):
        for name, text in (("hooks.md", "- Dit geneest je nagel"), ("brief.txt", "eerste veranderingen in 2 tot 4 weken"),
                           ("captions/A.srt", "1\n00:00:00,000 --> 00:00:01,000\nhet doodt\n\n2\n00:00:01,000 --> 00:00:02,000\nde schimmel\n")):
            self.write(name, text)
            self.fails(f"BANNED CLAIM in {name}")
            (self.dir / name).unlink()

    def test_client_leak(self):
        other = self.root / "clients" / "glowco"
        (other / "products").mkdir(parents=True)
        (other / "products" / "shine-mug.md").touch()
        write_json(other / "rules.json", {"name": "GlowCo", "brief": {"product": "GlowCo Lamp"}})
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)
        self.write("script.md", "Just like the Shine Mug ad")
        self.fails('CLIENT LEAK in script.md: "Shine Mug" belongs to client glowco')

    def test_needed_clip_card(self):
        self.write("shots.md", CARD)
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)
        self.write("shots.md", CARD.replace("Fallback (free first): 1. packshot (free) 2. AI product still, animated (credits)", "Fallback:").replace("window light", "").replace("distance: 20 cm; ", ""))
        self.fails("NEEDED CLIP #01: missing light, distance, Fallback (numbered, 1. first)")
        self.write("shots.md", CARD.replace("9:16 vertical", "vertical").replace("\nWhere to source it: 1. client library: assets/ 2. own footage", "").replace("AI label: option 2 shows the product made by AI: label likely needed. Final call: Runard", "AI label:"))
        self.fails("NEEDED CLIP #01: missing format (ratio), Where to source it, AI label")
        self.write("shots.md", CARD[:60])
        self.fails("the card is cut off")

    def test_ai_fallback_needs_a_label_line(self):
        self.write("shots.md", CARD.replace("label likely needed. Final call: Runard", "maybe"))
        self.fails("an option uses AI, so the AI label line must say whether a label is likely needed")
        self.write("shots.md", CARD.replace("2. AI product still, animated (credits)", "2. film it again").replace("option 2 shows the product made by AI: label likely needed. Final call: Runard", "none"))
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)  # no AI, so any label line will do

    def test_ai_label_says_which_case(self):
        label = tools.ai_label(["film it (free)", "AI presenter (HeyGen) says the line", "AI background behind the real product", "AI product still, animated"])
        self.assertIn("option 2 uses a realistic AI person or voice: label likely needed", label)
        self.assertIn("option 3 is an AI background or abstract graphic behind the real product: label likely not needed", label)
        self.assertIn("option 4 shows the product made or changed by AI: label likely needed, and a claims risk", label)
        self.assertIn("Final call: Runard", label)
        self.assertEqual(tools.ai_label(["film it (free)"]), "none from this card, no option uses AI. Final call: Runard")

    def test_full_card_from_the_shot_list(self):
        p = core.open_work(self.dir)
        need = {"n": 3, "clip": {"id": "l1-a", "kind": "pen", "source": "ai", "visual": "Brush on the nail"}, "line": {"beat": "DEMO", "line": LINE, "en": "x"},
                "uses": [("A", "0:01.0-0:02.5"), ("B", "0:03.0-0:04.5")], "seconds": 1.5}
        text = tools.card(p, need)
        self.assertEqual(check.card_problems(text.split("[NEEDED CLIP", 1)[1]), [])
        for part in ("[NEEDED CLIP #03 | 0:01.0-0:02.5 | Brush on the nail | 9:16 vertical |", "How to film it: camera: ", "; distance: ", "; movement: ", "; takes: ",
                     "Where to source it: 1. own footage", "Fallback (free first): 1. a real close-up", "AI label: option 3 uses AI", "Final call: Runard", "Save as: clips/l1-a.mp4 (ad A, at least 1.5s)", "Also in: ad B, 0:03.0-0:04.5"):
            self.assertIn(part, text)


class MatchTests(JobCase):
    def test_matches_on_descriptions_not_file_names(self):
        write_json(self.dir / "shotlist.json", {"length": 15, "variants": [{"id": "A", "angle": 1, "hook": LINE, "hook_type": "mistake", "shots": ["l1"]}], "shots": [
            {"id": "l1", "beat": "HOOK", "line": LINE, "en": "A thin layer, twice a day.", "clips": [
                {"id": "l1-a", "kind": "life", "source": "drive", "visual": "Coffee mug with steam on a wooden table"},
                {"id": "l1-b", "kind": "life", "source": "drive", "visual": "Person typing on a laptop at a desk"},
                {"id": "l1-c", "kind": "pen", "source": "drive", "visual": "Hand clicks the pen, close-up"}]}]})
        shot = lambda text: {"in": 0, "out": 3, "frames": [], "description": text}
        write_json(self.dir / "clips.json", {"clips": [{"file": "footage/pen-closeup.mp4", "duration": 3, "shots": [shot("A white mug of coffee with steam lines on a brown wooden table")]},
                                                       {"file": "footage/b.mp4", "duration": 3, "shots": [shot("An open laptop on a grey desk, nobody in frame")]},
                                                       {"file": "footage/c.mp4", "duration": 3, "shots": [shot("")]}]})
        with patch.object(media, "free_voice", side_effect=lambda p, text, voice, out, rate: (media.ffmpeg(p, "-f", "lavfi", "-i", "sine=d=4", out), ("free voice", media.spread_words(text, 4)))[1]):
            out = tools.match(core.open_work(self.dir))
        result = json.loads((self.dir / "match.json").read_text(encoding="utf-8"))
        self.assertEqual([(r["clip"], r["file"]) for r in result["matched"]], [("l1-a", "footage/pen-closeup.mp4")])
        self.assertEqual([r["clip"] for r in result["uncertain"]], ["l1-b"])
        self.assertEqual([r["clip"] for r in result["missing"]], ["l1-c"])  # the file is called pen-closeup, but shows a mug
        self.assertEqual(result["not_described"], ["footage/c.mp4 0.0-3.0s"])
        cards = (self.dir / "needed-clips.md").read_text(encoding="utf-8")
        self.assertEqual(cards.count("[NEEDED CLIP"), 1)
        self.assertIn("[NEEDED CLIP #03 |", cards)
        self.assertIn("1 matched, 1 uncertain (Runard decides), 1 missing", out[0])
        self.assertEqual(check.check_cards(core.open_work(self.dir)), [])  # the cards match writes are complete

    def test_a_card_too_long_for_the_screen_is_refused_not_cut(self):
        with self.assertRaises(AgentError):
            media.card_clip(None, "word " * 3000, 1, self.dir / "x.mp4")

    def test_match_needs_a_footage_log(self):
        with self.assertRaises(AgentError):
            tools.match(core.open_work(self.dir))


class FootageTests(JobCase):
    def test_finds_known_cuts_and_keeps_descriptions(self):
        (self.dir / "footage").mkdir()
        src = sum((["-f", "lavfi", "-i", f"color={c}:s=90x160:r=25:d={d}"] for c, d in (("white", 1), ("black", 2.4), ("white", 1))), [])
        media.ffmpeg(None, *src, "-filter_complex", "concat=n=3", self.dir / "footage" / "a.mp4")
        p = core.open_work(self.dir)
        tools.footage(p)
        data = json.loads((self.dir / "clips.json").read_text(encoding="utf-8"))
        shots = data["clips"][0]["shots"]
        self.assertEqual([(s["in"], s["out"], len(s["frames"])) for s in shots], [(0, 1, 1), (1, 3.4, 2), (3.4, 4.4, 1)])
        shots[0]["description"] = "white wall"
        write_json(self.dir / "clips.json", data)
        tools.footage(p)
        self.assertEqual(json.loads((self.dir / "clips.json").read_text(encoding="utf-8")), data)
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)


class CreditGateTests(JobCase):
    """Keys are faked and both providers are mocked, so nothing can be sent or spent."""

    def setUp(self):
        super().setUp()
        (self.dir / "stills").mkdir()
        write_json(self.dir / "prompts.json", {"clips": {"l1-a": {"still": "a nail", "end_still": "", "motion": "slow push-in"}}})
        (self.dir / "stills" / "l1-a.png").write_bytes(b"still")
        write_json(self.dir / "stills" / "approved.json", {"l1-a.png": file_digest(self.dir / "stills" / "l1-a.png")})
        write_json(self.dir / "audio" / "direction.json", {"music": "soft piano"})

        def voice(text, voice_id, model, out):
            media.ffmpeg(None, "-f", "lavfi", "-i", "sine=d=2", out)
            return [["x", 0.1, 1.9]]
        fakes = {"voice": (elevenlabs, voice), "music": (elevenlabs, lambda prompt, secs, model, out: out.write_bytes(b"music")), "generate": (higgsfield, lambda model, body, out, sig, pending: out.write_bytes(b"clip"))}
        self.calls = {}
        for name, (where, fake) in fakes.items():
            patcher = patch.object(where, name, side_effect=fake)
            self.calls[name] = patcher.start()
            self.addCleanup(patcher.stop)
        for where in (elevenlabs, higgsfield):
            patcher = patch.object(where, "ready", return_value=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        cfg = core.config()
        patcher = patch.object(core, "config", lambda: {**cfg, "elevenlabs_voice_id": "test"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def count(self):
        return [m.call_count for m in self.calls.values()]

    def refused(self, text, *args):
        code, out = self.run_agent(*args)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)
        self.assertEqual(self.count(), [0, 0, 0])

    def test_nothing_is_bought_without_the_exact_approval(self):
        job = str(self.dir)
        self.refused("REFUSED, no credits used", "buy", job)
        self.refused("there is none yet", "approve", job)
        code, out = self.run_agent("quote", job)
        self.assertEqual(code, 0, out)
        self.assertIn("1 Kling clips × 7.5 = 7.5", out)
        self.refused("REFUSED, no credits used", "buy", job)  # a quote is not an OK
        self.refused("Carlos has to say yes first", "approve", job)  # voice and music are over 100 credits
        self.assertEqual(self.run_agent("carlos", job, "yes")[0], 0)
        self.refused("REFUSED, no credits used", "buy", job)  # Carlos's yes is not Runard's
        self.assertEqual(self.run_agent("approve", job)[0], 0)
        self.shots("Een andere zin.")
        self.refused("REFUSED, no credits used", "buy", job)  # the approved quote was for other words
        self.shots(LINE)
        code, out = self.run_agent("buy", job)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.count(), [1, 1, 1])
        self.assertEqual(self.run_agent("buy", job)[0], 1)  # the approval is used up
        self.assertEqual(self.count(), [1, 1, 1])

    def test_free_tools_never_buy(self):
        media.ffmpeg(None, "-f", "lavfi", "-i", "color=s=90x160", "-frames:v", "1", self.dir / "stills" / "l1-a.png")  # a real picture, for the stand-in card
        tools.visual.approve_stills(core.open_work(self.dir))
        with patch.object(media, "free_voice", side_effect=lambda p, text, voice, out, rate: (media.ffmpeg(p, "-f", "lavfi", "-i", "sine=d=2", out), ("free voice", media.spread_words(text, 2)))[1]):
            tools.captions(core.open_work(self.dir))
        self.assertEqual(self.count(), [0, 0, 0])

    def test_spending_counts_across_jobs_and_projects_of_a_concept(self):
        other = self.root / "jobs" / "supplend" / "other-job"
        other.mkdir()
        (other / "brief.yaml").write_text(BRIEF, encoding="utf-8")
        write_json(self.root / "projects" / "older" / "brief.json", {"brand": "supplend", "concept": "C999"})
        for d in (other, self.root / "projects" / "older"):
            write_json(d / "spend.json", {"rows": [{"service": "higgsfield", "credits": 48}], "carlos_ok": {}})
        p = core.open_work(self.dir)
        self.assertEqual(studio.quote(p).over()["higgsfield"], 103.5)

    def test_a_job_of_another_client_is_refused(self):
        self.write("brief.yaml", BRIEF.replace("client: supplend", "client: glowco"))
        with self.assertRaises(AgentError):
            core.open_work(self.dir)


if __name__ == "__main__":
    unittest.main()
