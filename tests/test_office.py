"""Build step 8: the office is status only. The Waiting-for-you collector, the helper lights and the chat box."""
import json
import shutil
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vagent import learning, office

INBOX = """# Lessons inbox

## L001
- status: proposed
- scope: client:supplend
- expires: 2099-01-01
- change text: Mistake hooks beat question hooks on hook rate

## L002
- status: proposed
- scope: client:demo-luma
- expires: 2099-01-01
- change text: Luma bottles open on the UV cap

## L003
- status: expired
- scope: general
- expires: 2026-01-01
- change text: Cut every 2 seconds
"""


class OfficeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.job = self.root / "jobs/supplend/2026-12-09-test"
        self.job.mkdir(parents=True)
        (self.job / "JOB.md").write_text("# Job: supplend - test\nStep: 3 of 8\nFix round: 1\n\n## Status\nDone: script\nMissing: claims OK\nNext: your OK on 2 claims\nThen: shot list\n\n## Decisions\n", encoding="utf-8")
        (self.job / "claims.json").write_text(json.dumps({"claims": [
            {"claim": "Nieuwe regel.", "english": "New line.", "status": "needs review"},
            {"claim": "Oude regel.", "english": "Old line.", "status": "approved"},
            {"claim": "Geneest alles.", "english": "Cures all.", "status": "banned"}]}), encoding="utf-8")
        (self.job / "needed-clips.md").write_text("[NEEDED CLIP #02 | 0:01.0-0:02.0 | hand | 9:16]\nAI label: option 3 uses a realistic AI person or voice: label likely needed (EU AI Act Art. 50). Final call: Runard\n", encoding="utf-8")
        (self.job / "review.json").write_text(json.dumps({"verdict": "Needs me", "fix": [], "needs_me": [{"type": "claim", "what": "Pick the number", "where": "shots[3]", "why": "sources disagree"}]}), encoding="utf-8")
        (self.job / "state.json").write_text(json.dumps({"asked": "abc"}), encoding="utf-8")
        (self.root / "clients/supplend").mkdir(parents=True)
        (self.root / "clients/supplend/rules.json").write_text(json.dumps({"safe_area_confirmed": False}), encoding="utf-8")
        (self.root / "learning").mkdir()
        (self.root / "learning/inbox.md").write_text(INBOX, encoding="utf-8")
        for p in (patch.object(learning, "ROOT", self.root), patch.object(learning, "today", lambda: __import__("datetime").date(2026, 12, 9))):
            p.start()
            self.addCleanup(p.stop)

    def collect(self):
        fake = SimpleNamespace(now=[("higgsfield", 2, "Kling clips", 7.5)], text=lambda rows: "Higgsfield: 2 Kling clips × 7.5 = 15. Total 15 credits")
        with patch("vagent.studio.quote", lambda p: fake), patch("vagent.core.Job", lambda d: d):
            return office.waiting(self.job, self.root / "clients")

    # ---------- Waiting for you ----------

    def test_collector_reads_every_source(self):
        items = self.collect()
        kinds = [x["kind"] for x in items]
        self.assertEqual(kinds.count("claim"), 1)  # approved and banned claims are not waiting
        self.assertIn("Nieuwe regel.", items[kinds.index("claim")]["what"])
        q = items[kinds.index("credits")]
        self.assertIn("15 credits", q["what"])
        self.assertIn("python agent.py approve jobs/supplend/2026-12-09-test", q["how"])
        self.assertIn("Needed clip #02", items[kinds.index("ai label")]["what"])
        self.assertIn("review.md", items[kinds.index("reviewer")]["how"])
        self.assertIn("clients/supplend/rules.json", items[kinds.index("safe area")]["how"])
        lessons = [x for x in items if x["kind"] == "lesson"]
        self.assertEqual([x["what"].split(" ")[1] for x in lessons], ["L001", "L003"])
        self.assertIn("lessons approve L001", lessons[0]["how"])
        self.assertIn("lessons renew L003", lessons[1]["how"])
        for x in items:
            self.assertTrue(x["what"] and x["where"] and x["how"])

    def test_collector_shows_only_this_client(self):
        text = json.dumps(self.collect())
        self.assertNotIn("demo-luma", text)
        self.assertNotIn("Luma", text)

    def test_quote_needs_asked_and_not_approved(self):
        (self.job / "state.json").write_text(json.dumps({"asked": "abc", "approved": "abc"}), encoding="utf-8")
        self.assertNotIn("credits", [x["kind"] for x in self.collect()])

    def test_card_and_reviewer(self):
        c = office.card(self.job)
        self.assertEqual((c["client"], c["step"], c["status"]["Next"]), ("supplend", 3, "your OK on 2 claims"))
        r = office.reviewer(self.job)
        self.assertEqual((r["verdict"], r["fix_round"], r["allowed"]), ("Needs me", 1, 2))
        self.assertEqual(office.snapshot(root=self.root / "jobs")["job"]["job"], "2026-12-09-test")
        self.assertIsNone(office.snapshot(root=self.root / "nojobs")["job"])
        self.assertIn("No active job", office.chat_reply("status", office.snapshot(root=self.root / "nojobs")))

    # ---------- helper lights ----------

    def test_helpers_light_only_on_a_real_event(self):
        h, _ = office.helpers(self.job)
        self.assertFalse(any(x["lit"] for x in h.values()))
        self.assertEqual(h["editor"]["label"], "Idle")
        p = SimpleNamespace(job=True, dir=self.job)
        with office.track(p, "captions"):
            h, _ = office.helpers(self.job)
            self.assertTrue(h["editor"]["lit"])
            self.assertRegex(h["editor"]["label"], r"^In use: captions \(agent\.py captions, started \d\d:\d\d\)$")
            self.assertFalse(h["hookwriter"]["lit"])
        self.assertFalse(office.helpers(self.job)[0]["editor"]["lit"])
        with self.assertRaises(ValueError), office.track(p, "frames"):
            raise ValueError("tool failed")
        self.assertFalse(office.helpers(self.job)[0]["visual"]["lit"])  # a failed run still ends
        self.assertEqual(office.events(self.job)[-1]["ok"], False)

    def test_skills_light_from_the_producer_log(self):
        office.log(self.job, "start", "skill", "hooks", "skill hooks")
        office.log(self.job, "start", "skill", "sound", "skill sound")
        h, _ = office.helpers(self.job)
        self.assertTrue(h["hookwriter"]["lit"] and h["audio"]["lit"])
        office.log(self.job, "end", "skill", "hooks")
        self.assertFalse(office.helpers(self.job)[0]["hookwriter"]["lit"])
        office.log(self.job, "end", "skill", "*")  # using <job> --done
        self.assertFalse(office.helpers(self.job)[0]["audio"]["lit"])
        office.log(self.job, "start", "tool", "quote")
        self.assertTrue(office.helpers(self.job)[1][0].startswith("In use: quote"))  # not a helper's: shown on the Producer

    def test_legacy_project_writes_no_log(self):
        with office.track(SimpleNamespace(job=False, dir=self.job), "captions"):
            pass
        self.assertFalse((self.job / "activity.jsonl").exists())

    # ---------- the chat box ----------

    def test_chat_rejects_commands(self):
        snap = {"job": None, "steps": office.snapshot(root=self.root / "nojobs")["steps"], "waiting": []}
        for text in ("approve", "new", "continue", "C012, the pedicure gave up on me, 30s", "redo hooks", "result A spend=2400", "lessons approve L001"):
            self.assertTrue(office.chat_reply(text, snap).startswith("Not run."), text)
        self.assertIn("VS Code", office.chat_reply("approve", snap))

    def test_chat_endpoint_runs_nothing(self):
        from http.server import ThreadingHTTPServer
        from office import server
        srv = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        boom = lambda *a, **k: self.fail("the chat box started something")
        with patch("vagent.studio.start", boom), patch("vagent.studio.run", boom), patch("vagent.chat.Chat", boom), patch.object(server, "_start", boom):
            for text in ("new", "approve", "continue", "C012, the pedicure gave up on me, 30s"):
                req = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/api/chat", data=json.dumps({"text": text}).encode(),
                                             headers={"Content-Type": "application/json"}, method="POST")
                r = json.loads(urllib.request.urlopen(req, timeout=10).read())
                self.assertTrue(r["reply"].startswith("Not run.") and r["status_only"], text)


if __name__ == "__main__":
    unittest.main()
