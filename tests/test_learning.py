import datetime as dt
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from vagent import learning
from vagent.client import leaks
from vagent.core import AgentError

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests/fixtures/clients"
HOOKS = {"A": ("Fout nummer een?", "mistake", "h1"), "B": ("Waarom komt het terug?", "question", "h2"), "C": ("Ken je dit?", "question", "h3")}


class LearningTests(unittest.TestCase):
    def setUp(self):
        """A throwaway Agent folder: the real supplend client, two skills, an empty inbox."""
        self.root = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / "clients/supplend", self.root / "clients/supplend")
        for s in ("hooks", "supplend"):
            shutil.copytree(ROOT / ".claude/skills" / s, self.root / ".claude/skills" / s)
        self.addCleanup(shutil.rmtree, self.root, True)
        p = patch.object(learning, "ROOT", self.root)
        p.start()
        self.addCleanup(p.stop)
        learning.write([])

    def job(self, name="j1", results=()):
        d = self.root / "jobs/supplend" / name
        d.mkdir(parents=True)
        body = ["b1", "b2", "b3"]
        (d / "shotlist.json").write_text(json.dumps({"variants": [{"id": k, "hook": h, "hook_type": t, "shots": [s, *body]} for k, (h, t, s) in HOOKS.items()]}), encoding="utf-8")
        rows = [{"variant": ad, "hook": HOOKS[ad][0], "metrics": m, "note": "test"} for ad, m in results]
        (d / "results.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return SimpleNamespace(job=True, dir=d, path=lambda f: d / f), rows

    GOOD_A = {"spend": "910", "impressions": "39500", "views_3s": "12245"}
    GOOD_B = {"spend": "820", "impressions": "41000", "views_3s": "5740"}

    def propose_one(self, name="j1"):
        p, rows = self.job(name, [("A", self.GOOD_A), ("B", self.GOOD_B)])
        return learning.from_result(p, rows[-1])

    def test_thresholds_per_client(self):
        """Supplend sets 3,000 impressions (Runard, 9 Dec 2026); the demo-luma fixture sets none and keeps the defaults."""
        sup = learning.thresholds(json.loads((ROOT / "clients/supplend/rules.json").read_text(encoding="utf-8")))
        self.assertEqual(sup, {"min_impressions": 3000, "min_gap": 0.2, "min_spend": 500.0})
        luma = learning.thresholds(json.loads((FIXTURES / "demo-luma/rules.json").read_text(encoding="utf-8")))
        self.assertEqual((luma["min_impressions"], luma["min_gap"]), (learning.DEFAULTS["min_impressions"], learning.DEFAULTS["min_gap"]))
        p, rows = self.job("thin", [("A", {**self.GOOD_A, "impressions": "2500"}), ("B", self.GOOD_B)])
        self.assertIn("needs 3,000+ impressions (ad A has 2,500)", "\n".join(learning.from_result(p, rows[-1])))

    def test_strength_is_counted(self):
        self.assertEqual(learning.strength(1, 5000, 500), "weak signal")
        self.assertEqual(learning.strength(2, 900, 500), "pattern")
        self.assertEqual(learning.strength(3, 900, 500), "pattern")
        self.assertEqual(learning.strength(4, 900, 500), "rule candidate")
        self.assertEqual(learning.strength(5, 400, 500), "pattern")  # one result under the minimum spend
        self.assertEqual(learning.strength(9, 0, 0), "pattern")  # feedback without spend never becomes a rule candidate

    def test_one_comparison_is_a_weak_signal_and_a_second_job_makes_a_pattern(self):
        out = self.propose_one()
        self.assertIn("Proposed lesson L001", out[0])
        e = learning.read()[0]
        self.assertEqual((e["status"], e["scope"], e["change file"]), ("proposed", "client:supplend", "clients/supplend/lessons.md"))
        self.assertTrue(e["strength"].startswith("weak signal"))
        self.assertIn("hook rate 31.0%", e["evidence"][0])
        self.assertEqual((self.root / "clients/supplend/lessons.md").read_text(encoding="utf-8"), (ROOT / "clients/supplend/lessons.md").read_text(encoding="utf-8"))
        self.assertIn("Added this result to L001", self.propose_one("j2")[0])
        e = learning.read()[0]
        self.assertEqual((e["results"], len(e["evidence"])), ("2", 2))
        self.assertTrue(e["strength"].startswith("pattern"))

    def test_thin_results_propose_nothing(self):
        cases = [([("A", self.GOOD_A), ("C", {"spend": "40", "roas": "0.5"})], ["needs €500+ spend (ad C has €40)", "add 3s views and impressions for hook rate"]),
                 ([("B", self.GOOD_B)], ["no sibling to compare: log a result for ad A or C"]),
                 ([("A", self.GOOD_A), ("B", {**self.GOOD_B, "views_3s": "11800"})], ["no clear difference"])]
        for i, (results, want) in enumerate(cases):
            p, rows = self.job(f"thin{i}", results)
            out = "\n".join(learning.from_result(p, rows[-1]))
            for w in want:
                self.assertIn(w, out)
            self.assertIn("No lesson proposed", out)
        self.assertEqual(learning.read(), [])

    def test_approve_writes_backup_and_changelog(self):
        self.propose_one()
        with self.assertRaises(AgentError):
            learning.approve("L001", "")  # Runard's reason is required
        out = learning.approve("L001", "Runard OK in chat")
        self.assertRegex(out[1], r"^\| \d{4}-\d\d-\d\d \| L001 \| approved \| clients/supplend/lessons.md \| Runard OK in chat \| Runard \|$")
        self.assertIn(out[1], (self.root / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertIn("| L001 |", (self.root / "clients/supplend/lessons.md").read_text(encoding="utf-8"))
        self.assertTrue(list((self.root / "learning/backups").iterdir()))
        self.assertEqual(learning.read()[0]["status"], "approved")
        with self.assertRaises(AgentError):
            learning.approve("L001", "again")

    def test_a_client_lesson_never_goes_into_a_general_skill_without_general(self):
        self.propose_one()
        skill = ".claude/skills/hooks/SKILL.md"
        before = (self.root / skill).read_text(encoding="utf-8")
        with self.assertRaisesRegex(AgentError, "can only go into clients/supplend/lessons.md"):
            learning.approve("L001", "x", to=skill)
        with self.assertRaisesRegex(AgentError, "only into a general skill"):
            learning.approve("L001", "x", general=True, to=".claude/skills/supplend/SKILL.md")
        with self.assertRaisesRegex(AgentError, "only into a general skill"):
            learning.approve("L001", "x", general=True)  # still pointing at the client's file
        self.assertEqual((self.root / skill).read_text(encoding="utf-8"), before)
        entries = learning.read()
        entries[0]["change text"] = "Ask Carlos before kalknagel hooks"
        learning.write(entries)
        with self.assertRaisesRegex(AgentError, "may not name a client"):
            learning.approve("L001", "x", general=True, to=skill)
        entries[0]["change text"] = "Mistake hooks kept more viewers than question hooks."
        learning.write(entries)
        learning.approve("L001", "Runard says this is general", general=True, to=skill)
        self.assertRegex((self.root / skill).read_text(encoding="utf-8"), r"\n## Lessons\n- L001 \(approved [\d-]+, expires [\d-]+\): Mistake hooks")
        self.assertEqual(learning.read()[0]["scope"], "general")

    def test_isolation_another_client_never_gets_these_lessons(self):
        self.propose_one()
        learning.approve("L001", "ok")
        lid, text = "L001", learning.read()[0]["change text"]
        mine = learning.applies("supplend", self.root / "clients")
        self.assertTrue(any(text in x for x in mine))
        shutil.copytree(FIXTURES / "demo-luma", self.root / "clients/demo-luma")
        theirs = learning.applies("demo-luma", self.root / "clients")
        self.assertEqual([x for x in theirs if lid in x or text in x or leaks(x)], [])
        self.assertEqual(learning.applies("demo-luma", FIXTURES), [])

    def test_sweep_marks_expired_and_lists_old_lessons_without_deleting(self):
        self.propose_one()
        learning.approve("L001", "ok")
        learning.add("client:supplend", "research", "trend", "a dated note", "a trend")
        later = dt.date.today() + dt.timedelta(days=400)
        with patch.object(learning, "today", lambda: later):
            self.assertIn("EXPIRED, run lessons sweep", "\n".join(learning.listing()))
            out = "\n".join(learning.sweep())
        self.assertIn("EXPIRED in inbox: L002", out)
        self.assertIn("NEEDS RENEW OR RETIRE: L001 in clients/supplend/lessons.md", out)
        self.assertEqual([e["status"] for e in learning.read()], ["approved", "expired"])
        self.assertIn("| L001 |", (self.root / "clients/supplend/lessons.md").read_text(encoding="utf-8"))
        learning.renew("L002", "still true")
        self.assertEqual(learning.read()[1]["status"], "proposed")
        learning.retire("L001", "no longer true")
        self.assertRegex((self.root / "clients/supplend/lessons.md").read_text(encoding="utf-8"), r"\| L001 \| [\d-]+ \| [\d-]+ \| retired \|")
        self.assertEqual(learning.applies("supplend", self.root / "clients"), [])

    def test_trends_expire_sooner_than_lessons(self):
        self.assertEqual((learning.LIFE["trend"], learning.LIFE["spec"], learning.LIFE["lesson"]), (30, 182, 365))


class NeutralTests(unittest.TestCase):
    def test_claude_md_names_no_client(self):
        text = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertEqual(leaks(text), [])
        self.assertEqual(re.findall(r"(?i)\b(dutch|clickup|nail|pen|kalk\w*|pedicure|C012|frame link)\b", text), [])


if __name__ == "__main__":
    unittest.main()
