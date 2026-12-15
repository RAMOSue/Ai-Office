# Build step 7 evidence (9 Dec 2026): learning loop
- demo.sh / demo.txt: every example, run in a throwaway copy of the folder (all numbers are TEST DATA). The real `learning/inbox.md`, `CHANGELOG.md`, `clients/supplend/lessons.md` and `jobs/supplend/demo-test/results.jsonl` were not touched.
- tests.txt: `python -m unittest discover tests`, 54 pass (9 new in tests/test_learning.py).
- legacy-demo.txt: `python agent.py ad "C012, the pedicure gave up on me, 30s" --demo --no-open`, exit 0, no Claude calls.
- diff.txt and claude-md.diff: changes against before/ (files as they were). Not in before/: `.claude/skills/supplend/SKILL.md` (one sentence added: legacy rules are in clients/supplend/LEGACY.md).
- New: vagent/learning.py, learning/inbox.md, CHANGELOG.md, clients/supplend/LEGACY.md, clients/supplend/evidence.md, tests/test_learning.py.
- Not tested: real ad numbers; the 1,000-impression and 20%-gap defaults are guesses.
