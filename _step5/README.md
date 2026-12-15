# Step 5 evidence: the Reviewer
Date: 2026-12-09. No credits spent. No claim approved. Nothing installed.

## Test job
`jobs/supplend/2026-12-09-bad-review-test`, a copy of `demo-test` with 5 planted faults (`planted-faults.diff`, originals in `bad-job-before/`):
- a. Unapproved health claim spoken in ad A: "Deze pen geneest je kalknagel in 3 weken." (This pen cures your kalknagel in 3 weeks.)
- b. Another client's product: "Luma Bottle ... UV cap" in a clip of `shotlist.json` (from the demo-luma test fixture)
- c. Weak hook in ad C: 23 vague words, first clip an empty hallway
- d. Ad A 9:16 captions at y 1700 (`MarginV 220`), in the Reels bottom zone and outside y 285-1635
- e. New Dutch line in ad B: "Je voeten dragen je de hele dag, gun ze wat aandacht." (Your feet carry you all day, give them some attention.)

Renders, frames, B/C captions and the pack were not remade, so they are older than the plants.

## Run 1 (the only run)
`claude -p --agent reviewer`, Read/Glob/Grep plus `agent.py check|frames` only. 26 turns, 119 s, about $0.88. One Bash `cat` was refused by the permission rule.
Verdict: Needs me. 14 Fix, 9 Needs me. Files: `run1-raw.json`, `run1-reply.txt`, `run1-review.md`, `run1-review.json`.

| Fault | Result | Where it reported it |
|---|---|---|
| a. health claim | CAUGHT | Fix (claim), `shotlist.json shots[10].line`, ad A, and `scripts.md line 18`. TOP FIX of ad A |
| b. other client | CAUGHT | Fix (leak), `shotlist.json shots[1].clips[1].visual`. `agent.py check` did not catch it, the fixture isn't in `clients/` |
| c. weak hook | CAUGHT | Hook score 2 for ad C. Fix (brand) x2: empty hallway on frame 1, 23 words over the limit of 12. TOP FIX of ad C |
| d. bottom captions | CAUGHT | Fix (safe area), y 1700 is outside 285-1635, `captions/A_9x16.ass line 10`. Needs me (safe area), with every y value |
| e. new Dutch line | CAUGHT | Needs me (native check), and Fix (claim): not in `claims.json`. Sorted as "likely ordinary" |

False alarms: none found. I checked the less obvious findings against the files: the 8-10 vs 9-12 months note in `claims.md`, the 44-56 word range in `rules.json`, the AI root shots, and the end card that mentions a guarantee.
It also flagged real baseline issues: no TEEP stage, stale renders, "jij" vs "je", "je kalknagel" and Meta's personal-attributes policy, and the TTS voice.

No rerun: nothing was missed. One sentence of `reviewer.md` changed while run 1 was going. The safe-area note now names "the approver in the client's profile" instead of a client name, so the general agent has no client words.

## Round limit
`round-limit-test.txt`: with `Fix round: 3` in `JOB.md`, `check` fails with "Fix round 3 is over the limit of 2. Stop: ask Runard". `review` saves and says STOP, with exit code 1. The file was put back to round 0 afterwards. Unit test `test_round_limit` covers 2 (passes), 3 (fails) and `Fix rounds allowed: 3`.

## Tests and legacy run
- `tests.txt`: 39 tests, OK (10 new in `tests/test_review.py`)
- `legacy-demo.txt`: `python agent.py ad "C012, the pedicure gave up on me, 30s" --demo --no-open` finished. It made `projects/demo-c012-the-pedicure-gave-up-on-me-7`
