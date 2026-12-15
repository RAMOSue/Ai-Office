import unittest
from unittest.mock import patch

from agents import reviewer, visual
from vagent import client, core


class ClientTests(unittest.TestCase):
    def test_every_prompt_is_filled_in_from_the_client(self):
        for agent, files in core.KNOWS.items():
            prompt = core.spec(agent)[1]
            self.assertNotIn("{{", prompt)
            for f in files:
                self.assertIn(f'<brand file="{f}.md">', prompt)
            self.assertNotIn("needs review", prompt)  # the claim table is for people

    def test_no_claim_is_approved_by_the_team(self):
        table = (client.load().dir / "claims.md").read_text(encoding="utf-8").split(client.CUT)[1]
        rows = [line for line in table.splitlines() if line.startswith("| ") and not line.startswith("| Claim (")]
        self.assertTrue(rows)
        for row in rows:  # a status, then an empty "Approved by"
            self.assertRegex(row, r" \| (needs review|banned) \| \| ")

    def test_rules_json_switches_the_nail_rule(self):
        shots = {"variants": [{"id": "A", "shots": ["x"]}], "shots": [{"id": "x", "line": "kort", "clips": [{"id": "x-a", "kind": "life", "source": "drive"}]}]}
        p = type("P", (), {"old": False, "path": lambda self, f: f})()
        with patch.object(visual, "read_json", lambda f, d=None: shots if f == "shotlist.json" else {}), patch.object(visual, "stage", lambda p: "Trigger"):
            self.assertEqual(visual.check_shots(p), ["Ad A doesn't open on the nail"])
            with patch.dict(core.RULES, nail_first=False):
                self.assertEqual(visual.check_shots(p), [])

    def test_banned_words(self):
        for bad in ("Dit geneest je nagel", "99,7% werkt", "binnen 3 weken resultaat"):
            self.assertTrue(reviewer.BANNED.search(bad), bad)
        self.assertFalse(reviewer.BANNED.search("Een dun laagje, twee keer per dag."))


if __name__ == "__main__":
    unittest.main()
