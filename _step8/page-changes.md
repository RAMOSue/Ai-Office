# Build step 8: exact changes per file
Date: 9 Dec 2026. Copies of the files before the change: `_step8/before/`. No Claude calls, no credits, nothing installed.

## Thresholds (item 1)
- `clients/supplend/rules.json`: new line `"learning": {"min_impressions": 3000, "min_gap": 0.2}` after `result_labels`. `result_labels.loser_spend` stays 500.
- `clients/supplend/evidence.md`: rows 63, 64, 65 (3,000 impressions, €500 spend, 20% gap), all GUESS, "set by Runard Dec 9 2026, untested". Totals now GUESS 21, 65 rules.
- `vagent/learning.py`: new `thresholds(rules)`; `from_result` uses it. Same logic as before (rules.json `learning` wins over `DEFAULTS`).
- `tests/fixtures/clients/demo-luma/rules.json`: new, only `result_labels.loser_spend` (no `learning`), so the fixture keeps the defaults.
- `tests/test_learning.py`: new `test_thresholds_per_client` (Supplend = 3000 / 0.2 / 500; demo-luma = defaults; an ad with 2,500 impressions gets "needs 3,000+ impressions").

## Office (items 2 to 6)
- `vagent/office.py` (new, read-only): steps 0 to 8 with gates, crew-to-role map, activity log (`log`, `track`, `in_use`), active job, status card from `JOB.md`, Reviewer verdict and fix round, Waiting-for-you collector, `snapshot()` for the page, `chat_reply()` for the chat box.
- `office/server.py`:
  - new `GET /api/office[?job=<client>/<job>]` returns `office.snapshot()`.
  - `POST /api/chat` now only returns `office.chat_reply(...)` with `status_only: true`. It no longer creates the old `Chat`, never calls `_start`, Claude or `studio`.
  - removed the unused `_chat` state and the `Chat` import.
- `office/index.html`:
  - left panel: new "Producer workflow" block (`#workflow`) above "The crew"; new `#tracked` note under the crew list.
  - right panel: new "Waiting for you" fold (`#waitingSection`, `#waiting`) at the top.
  - bottom bar: removed the `+ New ad` button; prompt placeholder "Type status"; new line `#statusOnly`: "Status only. Give instructions in VS Code (Claude Code)."
  - CSS for the new parts (`.wf-*`, `.agent.lit`, `.agent.dim`, `.wait*`, `#statusOnly`).
- `office/js/main.js`:
  - `ROLES`: titles (role labels) and blurbs only. manager = "Producer", reviewer = "Reviewer", the others "Helper: ...". Ids, default names, `steps` (legacy statuses) unchanged. Names still come from `office/team.json`.
  - new `officeState`, `helperOf`, `producerText`, `reviewerText`, `renderWorkflow`, `renderWaiting`, `pollOffice` (polls `/api/office` every 1.5 s).
  - `statusOf`: a helper shows "In use" only when `/api/office` says it is lit. `doingText`: lit = the label, idle helper = "Idle", Producer = its step, Reviewer = last verdict and fix round.
  - `renderTeamPanel`: rows get `lit` or `dim`; the agent card lists what a helper watches.
  - chat: `send()` posts the text only and shows the reply; the "Yes, use Claude / Free demo / No" buttons are gone; empty chat says it is status only.
  - removed approve paths: credit quote "Yes, proceed" (now a note with `python agent.py approve <project>`), "Approve the spend" in Your call (now the command as text), and their click handlers; `+ New ad` handler removed. "Stale quote" note now names `python agent.py continue <project>`.
  - unchanged: 3D room, crew art and names, pan, zoom, drag, pinch, live activity feed, notch, Stop, Demo, Open folder, "No, don't spend".
- `agent.py`:
  - every Producer tool run (`render`, `mix`, `captions`, `frames`, `footage`, `refs`, `match`, `kapecut`, `pack`, `quote`, `buy`, `approve` on a job), plus `check` and `review`, writes start and end lines to `<job>/activity.jsonl` (legacy projects write nothing).
  - new command `python agent.py using <job> [<skill>] [--done]`: logs that the Producer loaded a skill (or is done). It checks the skill exists and does nothing else.
- `CLAUDE.md`: one line under "Skills per step" telling the Producer to run `using`; the office line now says it is status only.
- `docs/redesign.md`: new section "Office (step 8)" (signals, helper map, not tracked, chat, Waiting for you); thresholds lines updated; build plan row 8 = built, waiting for Runard's OK.
- `jobs/supplend/demo-test/JOB.md`: status card filled in (it was empty) so the office has something to show: test job, claims still need review, no real footage.
- `tests/test_office.py` (new, 9 tests): collector (claims, quote, AI labels, Reviewer needs-me, safe area, lessons proposed and expired; other client's lesson hidden), helper lights (only from real start lines; failed tool still ends; skill log; `--done`; legacy writes no log), chat box refuses commands, and the real `/api/chat` endpoint starts nothing.

## Runs
- `python -m unittest discover tests`: 64 tests, OK.
- Office on 127.0.0.1:8766 (8765 was already taken by an older `python agent.py office` started 14:54, pid 13160, still running the old code; I left it alone). Page served, API ok, console: no errors, only 4 WebGL "GPU stall due to ReadPixels" performance warnings from headless Edge with software rendering.
- Screenshots: headless Edge driven over its debug port with aiohttp (already installed). `render` on demo-test ran during shot 03a (`render-run.txt`).
- Legacy: `python agent.py ad "C012, the pedicure gave up on me, 30s" --demo --no-open` exit 0, 3 ads (`legacy-run.txt`, project demo-c012-the-pedicure-gave-up-on-me-10).

## Screenshots
- `01-overview.png`: whole office, workflow with steps, gates and status card, crew, Waiting for you.
- `02-workflow-producer-reviewer.png`: Producer workflow on demo-test, Producer and Reviewer (not reviewed yet, fix round 0/2).
- `02b-reviewer-verdict-and-skill-lit.png`: bad-review-test job: Reviewer "Needs me", fix round 0/2, Marites lit by the claims-check skill.
- `03a-helper-lit-tool-render.png`, `03b-helper-lit-tool-full.png`: KapeCut lit during a real `agent.py render` run.
- `03c-helper-idle-after-render.png`, `04-helpers-idle.png`: all helpers dimmed, "Idle".
- `03d-helper-lit-skill-claims-check.png`: skill lit from `agent.py using`.
- `05-chat-status-only.png`: "approve the spend" refused ("Not run..."), "status" answered, the note under the box.
- `06-waiting-for-you.png`, `06c-waiting-for-you-demo-test-full.png` (other panels hidden for the shot only): demo-test items. `06b-waiting-for-you-bad-review-test.png`: a job with Reviewer items.
