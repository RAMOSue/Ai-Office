import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".claude/skills"
CLIENT_SKILLS = {"supplend"}
GENERAL = sorted(d for d in SKILLS.iterdir() if d.is_dir() and d.name not in CLIENT_SKILLS)
FIRST_BATCH = set("""hooks pacing editing captions sound storytelling claims-check color generation footage-logging references
style-ugc style-ecommerce style-direct-response format-short-vertical
method-hook-body-cta method-problem-solution method-demo client-profile""".split())

# client words that may never be in a general skill
LEAK = re.compile(r"supplend|kalknagel|nagel|nail fungus|pen 2\.0|carlos|thomas|teep|tea tree|gezondheidsweek|kuntazweg|resultaat verschilt", re.I)
CODES = re.compile(r"\b(PAV|CHR|THO|CAR)\b")  # capitals only, "car" is a normal word


def leaks(text):
    return [m[0] for p in (LEAK, CODES) for m in p.finditer(text)]


def split(d):
    m = re.match(r"---\n(.*?)\n---\n(.*)", (d / "SKILL.md").read_text(encoding="utf-8"), re.S)
    return (dict(line.split(": ", 1) for line in m[1].splitlines()), m[2]) if m else ({}, "")


class SkillTests(unittest.TestCase):
    def test_first_batch_is_there(self):
        self.assertEqual(FIRST_BATCH - {d.name for d in GENERAL}, set())

    def test_no_client_words_in_general_skills(self):
        for f in (f for d in GENERAL for f in d.rglob("*") if f.is_file()):
            with self.subTest(file=f.relative_to(SKILLS).as_posix()):
                self.assertEqual(leaks(f.read_text(encoding="utf-8")), [])

    def test_the_leak_check_catches_leaks(self):
        for bad in ("Ask CARLOS", "Kalknagels", "editor code PAV", "Resultaat verschilt per persoon"):
            self.assertTrue(leaks(bad), bad)
        self.assertEqual(leaks("a car in a snail race"), [])

    def test_frontmatter(self):
        for d in [*GENERAL, *(SKILLS / c for c in CLIENT_SKILLS)]:
            with self.subTest(skill=d.name):
                head, _ = split(d)
                self.assertEqual(head.get("name"), d.name)
                self.assertIn("Use ", head.get("description", ""))  # says when
                self.assertLessEqual(len(head["description"]), 1024)

    def test_body(self):
        for d in GENERAL:
            with self.subTest(skill=d.name):
                body = split(d)[1]
                self.assertLess(len(body.splitlines()), 120)
                rules = re.search(r"^## Rules\n(.*?)^## ", body, re.M | re.S)
                numbers = [int(n) for n in re.findall(r"^(\d+)\. ", rules[1], re.M)]
                self.assertGreaterEqual(len(numbers), 3)
                self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
                self.assertRegex(body, r"(?m)^## QA checks this adds\n- \[ \] ")
                self.assertRegex(body, r"Updated: \d{4}-\d\d-\d\d\. Review by: \d{4}-\d\d-\d\d\.")

    def test_links_go_one_level_deep(self):
        for d in GENERAL:
            for link in re.findall(r"\]\((?!https?:)([^)]+)\)", split(d)[1]):
                with self.subTest(skill=d.name, link=link):
                    self.assertTrue((d / link).is_file())
                    self.assertNotRegex((d / link).read_text(encoding="utf-8"), r"\]\((?!https?:)")


if __name__ == "__main__":
    unittest.main()
