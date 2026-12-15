"""The Reviewer's answer shape, agent.py review, and the fix-round limit. No Claude calls."""
import copy
import json
import re
import unittest
from pathlib import Path

from test_skills import leaks
from test_tools import JobCase
from vagent import review

AGENT = Path(__file__).resolve().parent.parent / ".claude/agents/reviewer.md"
GOOD = {
    "verdict": "Needs me",
    "ads": [{"id": "A", "scores": {"hook": 6, "pacing": 7, "cta": 7}, "top_fix": "Show the subject on frame 1"}],
    "fix": [{"type": "claim", "what": "Unlisted claim", "where": "shotlist.json shots[0].line", "change": "Add it to claims.json as needs review"}],
    "needs_me": [{"type": "native check", "what": "New Dutch line", "where": "shotlist.json shots[0].line", "why": "Needs a native speaker"}],
    "lines": [{"text": "Een dun laagje.", "en": "A thin layer.", "where": "shotlist.json shots[0].line", "kind": "likely ordinary"}],
    "leak_check": "Searched all files for names not in this client's files: none found",
    "couldnt_check": ["Motion and sound: stills only"],
}


def bad(**change):
    d = copy.deepcopy(GOOD)
    for k, v in change.items():
        d.pop(k) if v is None else d.__setitem__(k, v)
    return d


class SchemaTests(unittest.TestCase):
    def test_good_reply(self):
        self.assertEqual(review.problems(GOOD), [])

    def test_bad_replies(self):
        for d, why in (
            (bad(verdict="Maybe"), "verdict must be one of"),
            (bad(couldnt_check=None), "'couldnt_check' is missing"),
            (bad(couldnt_check=[]), "couldnt_check must list"),
            (bad(ads=[{"id": "A", "scores": {"hook": 11, "pacing": 7, "cta": 7}, "top_fix": "x"}]), "score hook"),
            (bad(ads=[{"id": "A", "scores": {"hook": 6, "pacing": 7.5, "cta": 7}, "top_fix": "x"}]), "score pacing"),
            (bad(ads=[{"id": "A", "scores": {"hook": 6, "pacing": 7, "cta": 7}}]), "top_fix"),
            (bad(fix=[{"type": "claim", "what": "x", "where": ""}]), "fix #1 needs"),
            (bad(needs_me=[{"type": "vibes", "what": "x", "where": "y", "why": "z"}]), "type must be one of"),
            (bad(lines=[{"text": "x", "where": "y", "kind": "approved"}]), "lines #1"),
            (bad(needs_me=[]), "the lists say Fix"),
            (bad(verdict="Pass"), "the lists say Needs me"),
            (bad(approved=["Een dun laagje."]), "never approves"),
            (bad(couldnt_check=["This ad will sell"]), "never promises"),
        ):
            with self.subTest(why=why):
                self.assertTrue(any(why in x for x in review.problems(d)), review.problems(d))

    def test_reply_inside_a_fence(self):
        self.assertEqual(review.parse("Here:\n```json\n" + json.dumps(GOOD) + "\n```"), GOOD)

    def test_agent_file(self):
        text = AGENT.read_text(encoding="utf-8")
        self.assertTrue(re.match(r"---\nname: reviewer\ndescription: .+\ntools: Read, Glob, Grep, Bash\n---\n", text))
        self.assertEqual(leaks(text), [], "no client words in the general Reviewer")
        for k in ("safe_area_confirmed", "y 1248", "Needs me", "native check", "ai label", "couldnt_check", "likely ordinary", "never approve"):
            self.assertIn(k, text)


class ReviewToolTests(JobCase):
    def reply(self, d):
        self.write("reviewer-reply.txt", "```json\n" + json.dumps(d) + "\n```")

    def test_saves_json_and_markdown(self):
        self.write("JOB.md", "# Job\nStep: 6 of 8\nFix round: 1\n")
        self.reply(GOOD)
        code, out = self.run_agent("review", str(self.dir))
        self.assertEqual(code, 0, out)
        saved = json.loads((self.dir / "review.json").read_text(encoding="utf-8"))
        self.assertEqual((saved["verdict"], saved["round"]), ("Needs me", 1))
        md = (self.dir / "review.md").read_text(encoding="utf-8")
        for k in ("# Review: Needs me", "TOP FIX", "## Needs me", "## Lines sorted", "## Couldn't check"):
            self.assertIn(k, md)
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)

    def test_wrong_shape_is_not_saved(self):
        self.reply(bad(verdict="Pass"))
        code, out = self.run_agent("review", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("was not saved", out)
        self.assertFalse((self.dir / "review.json").exists())

    def test_broken_saved_review_fails_check(self):
        (self.dir / "review.json").write_text(json.dumps(bad(ads=[])), encoding="utf-8")
        self.fails("review.json: there are no ads")

    def test_round_limit(self):
        for n, code in ((2, 0), (3, 1)):
            self.write("JOB.md", f"# Job\nStep: 6 of 8\nFix round: {n}\n")
            self.assertEqual(self.run_agent("check", str(self.dir))[0], code)
        self.fails("Fix round 3 is over the limit of 2. Stop: ask Runard")
        self.reply(GOOD)
        self.assertIn("STOP: Fix round 3", self.run_agent("review", str(self.dir))[1])
        self.write("JOB.md", "# Job\nStep: 6 of 8\nFix round: 3\nFix rounds allowed: 3\n")
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)

    def test_final_without_review_is_noted(self):
        self.write("JOB.md", "# Job\nStep: 7 of 8\n")
        self.assertIn("Not independently reviewed", self.run_agent("check", str(self.dir))[1])

    def test_review_md_may_quote_leaks_and_banned_words(self):
        other = self.root / "clients" / "luma"
        other.mkdir()
        (other / "rules.json").write_text(json.dumps({"name": "Luma"}), encoding="utf-8")
        self.write("review.md", "Cut \"geneest\" and the Luma bottle")
        self.assertEqual(self.run_agent("check", str(self.dir))[0], 0)
        self.write("notes.md", "Luma bottle")
        self.fails("CLIENT LEAK in notes.md")
