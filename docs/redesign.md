# Redesign: 2 agents
Mapping approved by Runard on 8 Dec 2026 with 6 changes, all included here. Steps 0 to 4 were approved to build.

## Design
- **Producer:** Claude Code in VS Code. Runard talks to it. It runs the job and logs client results.
- **Reviewer:** required and independent. Built in step 5: `.claude/agents/reviewer.md`.
- The other roles (manager, strategist, hook writer, scriptwriter, visual, audio, editor) become skills and tools. So do the Footage Logger and Reference Scout.
- If testing later shows a helper agent is needed, explain why and ask Runard first.
- Supplend rules live only in `clients/supplend/`, never in general skills.
- The office chat box becomes status-only (step 8).

## Claims
- Reuse a claim without asking only if a person already approved that exact wording, including the Dutch.
- Flag anything new or changed, even one word or a new translation.
- Nothing is marked approved without Runard's confirmation.
- Regulated categories: every claim is listed for a human. Wording on the client's site is not approval.

## Reviewer contract (built in step 5)
- **Gets:** the brief, the files and the output. Not the Producer's reasoning.
- **Returns:** `Pass`, `Fix` (what, where, suggested change) or `Needs me` (a decision only Runard can make).
- **Scores:** hook, pacing and CTA, 1 to 10. 7 is ready to test with money, 9 is rare.
- **Fixes:** highlights the top fix, and still lists every claim, brand or compliance problem.
- **Rounds:** at most 2 fix rounds, then ask Runard.
- **Also checks:** details from other clients.
- **Flags:** new Dutch (or other non-English) lines for a native speaker's check, and places where AI labeling may be needed (EU AI Act Art. 50, Meta AI labels).
- **Says** what it couldn't check. Never promises sales.

### Sorting lines for the final check (built in step 5)
The final check stays strict: every spoken line needs a person's approval. Later the Reviewer may sort lines into "likely claim" and "likely ordinary". A person still approves them. Ordinary lines may be approved as one batch.

## Where each rule goes
**G** = general skill or tool (names are working names, built in steps 3 to 6). **S** = `clients/supplend/`. **P** = Producer, `CLAUDE.md`. **R** = Reviewer.
In `rules.json`, the Supplend text of each old role is under `agent_rules`.

| From | Rule | New home |
|---|---|---|
| Manager | Short, plain, friendly English | P |
| Manager | Say what is done and what is needed | P: status card |
| Manager | Say which teammate owns it | Dropped: no teammates |
| Manager | Carlos decides concepts and approves ads; suggest extra hooks, never replace his strategy | S: rules.json, team.md |
| Manager | Give the English meaning with any Dutch | S: rules.json; P for every client |
| Manager | Hold work against the brief and the brand files | P first, then R |
| Manager | Would a Dutch person over 45 believe it and feel respected? | S: rules.json, used by R |
| Manager | Does it follow claims.md? | P and R, with the claims rules above |
| Manager | Pass work that is good enough to make | R: `Pass` |
| Manager | Send back only for a problem you can name, and say what to change | R: `Fix` |
| Manager | A brief from Carlos or Thomas is followed as written; point out conflicts, don't rewrite | S: rules.json |
| Strategist | Fill gaps with suggestions, never change what a brief says | S: rules.json |
| Strategist | Work from moment to own words, TEEP stage, ad, page | S: rules.json |
| Strategist | Start from something real customers feel or say | G: strategy skill |
| Strategist | Call it an assumption when nothing real supports it | G: strategy skill, checked by R |
| Strategist | One TEEP stage and a landing page with the same story | S: rules.json |
| Strategist | Watch the 70/30 split and 2/3/3/2 mix | S: rules.json |
| Strategist | Plain English for the team | P |
| Strategist | Customer quotes in Dutch with English after | S: rules.json |
| Strategist | Lean toward the audit and past results, and say so | G: strategy skill; the audit is S |
| Hook Writer | First seconds in Dutch, calm, "je", words a person over 45 uses | S: rules.json |
| Hook Writer | One spoken line of 12 words or fewer | G: hooks skill; limit in S: rules.json |
| Hook Writer | Mistake hooks first; the other hook types | S: rules.json |
| Hook Writer | Open a question that the body answers | G: hooks skill |
| Hook Writer | Testimonial hook only with a real customer in the brief | G: hooks skill, checked by R |
| Hook Writer | Nail visible in the first second | S: rules.json |
| Hook Writer | Say what shows each hook, filmable with a phone | G: hooks skill |
| Hook Writer | Hooks differ in idea, not just wording | G: hooks skill; P: variants |
| Hook Writer | Same body after every hook, so each must lead into it | G: hooks skill |
| Hook Writer | Serious and warm; no jokes, shaming, price or deal | S: rules.json |
| Scriptwriter | Natural spoken Dutch with English beside it, "je", short sentences | S: rules.json |
| Scriptwriter | Everyday words, one idea per line, 4 to 14 words a line | G: script skill |
| Scriptwriter | Read it aloud; rewrite brochure talk or translated English | G: script skill |
| Scriptwriter | "tea tree olie", check every spelling | S: rules.json; R flags new Dutch for a native speaker |
| Scriptwriter | Beats, demo wording, proof is a true fact, CTA per TEEP stage, Trigger exception, price only in Purchase ads | S: rules.json |
| Scriptwriter | Neutral narrator, never a pretend customer or pedicurist | S: rules.json, claims.md |
| Scriptwriter | First line follows any of the angle's hooks | G: script skill |
| Scriptwriter | Cut the 15s to its core, don't squeeze the long one | G: script skill |
| Visual Director | Decide what is on screen for every spoken line | G: shots skill; P: step 4 |
| Visual Director | Nail in the first clip; Pen 2.0 clicked, twisted and brushed | S: rules.json |
| Visual Director | Something changes every 2 to 3 seconds | S: rules.json |
| Visual Director | Subject inside the 4:5 cut and above the captions | G: shots skill; numbers in S: rules.json |
| Visual Director | Shot kinds | S: rules.json |
| Visual Director | Source order: real, library, approved reuse, AI, graphic | G: shots skill |
| Visual Director | Suggest clips from earlier projects, reuse only after Runard's explicit OK | P: and only from the same client |
| Visual Director | Library first, AI for what nobody can film, results always real, few AI shots | S: rules.json |
| Visual Director | AI still: one clear picture with subject, place, light, camera distance | G: shots skill |
| Visual Director | Problem shots look like phone POV on a bed or sofa | S: rules.json |
| Visual Director | Never ask AI for text, labels, logos, numbers or arrows | G: shots skill |
| Visual Director | Packshot as reference for the pen | S: rules.json |
| Visual Director | Motion prompt: one action, one calm camera move | G: shots skill |
| Audio Producer | Dutch, calm, human voice that carries the ad | S: rules.json |
| Audio Producer | Soft music bed; the real pen click is the only effect | S: rules.json |
| Audio Producer | Music prompt: mood, tempo, instruments; never an artist or song | G: audio skill |
| Editor | Cut to the voice, captions, music mix, both formats, done by ffmpeg | G: edit tool (today's code) |
| Editor | Nail on frame one, 3s shots, calm pace, caption style, "Resultaat verschilt per persoon" | S: rules.json |
| Editor | KapeCut timeline with separate voice, music and click tracks | G: edit tool; track list in S: rules.json |
| Reviewer | Check each ad before Runard sees it | R |
| Reviewer | Explain in English and quote the Dutch | S: rules.json; R |
| Reviewer | Scores for hook, pacing and CTA; 7 is ready, 9 is rare | R |
| Reviewer | Hook: would a Dutch person over 45 stop? CTA: fits the TEEP stage? | S: rules.json, used by R |
| Reviewer | Pacing: does every line earn its time? | R |
| Reviewer | One fix per ad | R, changed: top fix first, plus every claim, brand or compliance problem |
| Reviewer | Judge only words and numbers | R, changed: check what it can open, say what it couldn't check |
| Reviewer | Never promise sales | R |
| Reviewer | Proofread the Dutch | R, and flag new Dutch for a native speaker |
| Reviewer | A root-story line no stronger than the site is fine | Replaced: flagged unless that exact wording was approved. The old pipeline keeps the old rule until step 9 |
| Reviewer | Name a claim as unsure only when a careful person would ask Carlos | Replaced: flag every new or changed claim |
| All | Inputs, outputs and handoff at the top of each file | P: steps; each skill's inputs and outputs |

### Rules that are only in the Python code
Not a full list. Do a full sweep before step 9.

| From | Rule | New home |
|---|---|---|
| hookwriter.py | Hooks written out in the brief are copied word for word and go first | G: hooks skill |
| hookwriter.py | 6 hooks per angle, strongest first, 2 of the best type first | G: hooks skill; best type in S: rules.json |
| strategist.py | Research: at most 8 findings with a source link, quote only what was really found | G: strategy skill |
| strategist.py | A second angle only if it is clearly different | G: strategy skill |
| visual.py | Lines that didn't change keep their clips, so nothing is bought twice | G: shots tool |
| visual.py | An edited or replaced still needs a new OK | P and G: shots tool |
| reviewer.py | Never pass what only eyes or ears can judge; a check counts for that version only | R |
| reviewer.py | Winner, mid or loser limits | S: rules.json |

## What changes or is lost
- **One-command run:** kept as legacy until step 9. After that, work goes step by step with the Producer.
- **Manager's automatic second try:** replaced by the Producer revising its own work, then the Reviewer.
- **Strict JSON between agents:** replaced by `agent.py check`.
- **Office chat:** status-only from step 8.
- **Context:** one Producer holds more than 8 small agents did. Tools will write short summaries, and `JOB.md` keeps the state.
- **Credits:** always ask Runard first. This is stricter than "single tests under 100 credits may run without asking" in `production.md`. Carlos's 100-credit limit stays on top.

## Tools (step 3)
Code in `vagent/tools.py` and `vagent/check.py`, tests in `tests/test_tools.py`, evidence in `_step3/`.
- **Jobs** live in `jobs/<client>/<job>/`. The edit plan is `variants` in `shotlist.json`: the order of the lines in each ad.
- **Final** means `--final`, Step 7 or 8 in `JOB.md`, or a last render that was final. Every spoken line must then be in `claims.json` word for word and approved, because code can't tell a claim from a normal sentence.
- **Banned** = `banned_patterns` in the client's `rules.json`, the banned rows in its `claims.md`, and those in the job's `claims.json`.
- **Credits:** `quote` stores a fingerprint of the files, items and prices. `approve` and `buy` refuse when anything changed, and one approval works once. Jobs and old projects of the same concept count together for Carlos's limit.
- **Can't check:** claims inside footage, graphics or a CapCut export. The Reviewer (step 5) has to look.

## Skills (step 4)
In `.claude/skills/<name>/SKILL.md`, tests in `tests/test_skills.py`, evidence in `_step4/`.
- **Core:** hooks, pacing, editing, captions, sound, storytelling, claims-check, color, generation, footage-logging, references
- **Style:** style-ugc, style-ecommerce, style-direct-response
- **Format:** format-short-vertical, with `platforms/meta.md` and `platforms/tiktok.md`
- **Method:** method-hook-body-cta, method-problem-solution, method-demo
- **Client:** client-profile loads one client. supplend points to `clients/supplend/`
- **Working names in the tables above:** strategy and script skill = storytelling, shots skill = editing and generation, audio skill = sound.
- **Supplend rules** that were only in `agent_rules` now also have a readable version in `clients/supplend/profile.md`.
- **Each skill** has numbered rules, a "QA checks this adds" list for the Reviewer, and a review date.
- **Transcription (decided):** a free local tool, installed only when Runard has real footage with speech. Ask him before installing, then test its Dutch accuracy.

## Reviewer (step 5)
Agent in `.claude/agents/reviewer.md`, code in `vagent/review.py`, tests in `tests/test_review.py`, evidence in `_step5/`.
- **Called** by the Producer at the script and claims gate (step 3) and at QA (step 6), with only the job path and the fix round.
- **Reads** the brief, this client's folder, the job's files and frames, and the skills the brief names. Never another client's folder: it finds leaks by flagging any name that isn't in this client's files.
- **Runs** only `agent.py check` and `agent.py frames`. In a headless run that is enforced with `--allowedTools`. Inside VS Code the frontmatter can't limit Bash to two commands, so there it is an instruction.
- **Answers** with one JSON object. `python agent.py review <job> [file]` checks its shape (verdict matches the lists, scores 1 to 10, every item has type, what, where and a change or a why, lines sorted, couldn't-check not empty, nothing approved, no sales promise) and writes `review.json` and `review.md`.
- **Lines sorted:** every line is `likely claim` or `likely ordinary`. Both still need Runard's approval; ordinary lines may be approved as one batch.
- **Safe area:** captions or subject in the Reels bottom 35% (below y 1248 in 9:16) are `Needs me` while the client's `rules.json` has `safe_area_confirmed: false`, even inside the client's own zone. Only Runard changes that setting.
- **Rounds:** `Fix round: N` in `JOB.md`. The Producer adds 1 after applying Fix items. Over 2, `check` fails and `review` says STOP (exit code 1): ask Runard. Runard can allow more with `Fix rounds allowed: N`.
- **Legacy:** the `ad` pipeline keeps its own `agents/reviewer.py`. Nothing in it changed.

## NEEDED CLIP cards, matching and the CapCut pack (step 6)
Code in `vagent/tools.py` (`card`, `match`, `pack`), `vagent/check.py` (`card_problems`), `vagent/media.py` (`card_clip`). Tests in `tests/test_tools.py`, evidence in `_step6/`.
- **Card:** number, in-out time, what to film, format (ratio), light, purpose, how to film it (camera, distance, movement, takes), where to source it, numbered fallbacks (free first), AI label line, save-as. Built from the clip's fields in `shotlist.json`; empty fields get a default from the clip's source. Numbers follow the order of first use, so a clip has the same number everywhere.
- **Same text** in `needed-clips.md` (from `match`), on the placeholder in the render (whole text, wrapped, inside the 4:5 area and above the Reels bottom 35%; a card too long to show is refused, never cut; placeholders are never zoomed), and in `pack/`.
- **AI label line:** from the fallbacks. Realistic AI person or voice, or the product made or changed by AI: label likely needed (and a claims risk if the product looks better than it is). AI background or abstract graphic behind the real product: likely not. Always "Final call: Runard". `check` fails an AI option without that.
- **match:** plain word matching on the Producer's descriptions in `clips.json`, never on file names. 60% of the wanted words or more: matched. 34% or more, a talking shot (no transcription) or a shot that is too short: uncertain, Runard decides. Less: missing, with a card. Undescribed shots are never matched. It writes the list only; the Producer trims a match into `clips/`.
- **Pack:** `HOW-TO.md` (files, steps for CapCut desktop, export per ratio, the cards), `edit.md`, `needed-clips.md`, `needed/NN-<clip>.mp4` placeholders, voice, captions, music, effects, `safe-area_<ratio>.png` guides.
- **Tested** on synthetic drawn footage only (7 of 7 sorted right). Accuracy on real phone footage is not tested yet.

## Learning loop (step 7)
Code in `vagent/learning.py` (and `lessons()`, `leaks()` in `vagent/client.py`), commands in `agent.py`, tests in `tests/test_learning.py`, evidence in `_step7/`.
- **Inbox:** every proposed lesson lands in `learning/inbox.md` first: id, added, expires, kind, scope (`client:<id>` or `general`), source (feedback, results, research), key, results, lowest spend, min spend, strength, evidence, change file, change text, decided, reason. Status: proposed, approved, rejected, expired, retired. Nothing is deleted.
- **Strength** is counted by the code: 1 result = weak signal, 2 to 3 = pattern, 4+ with every result above the client's minimum spend = rule candidate. A new result with the same key (for example `hook_rate|hook_type|mistake>question`) is added to the open proposal instead of making a new one.
- **result feeds it:** after logging, `result` compares the ad with a sibling in the same job that differs in one thing only (hook, opening visual or body, from `shotlist.json`). Hook and opening visual compare hook rate (3s views / impressions); body compares hold rate (thruplays / 3s views). Too thin = no lesson, with the exact reason: under the client's minimum spend (`result_labels.loser_spend`, €500 for Supplend), under the minimum impressions (1,000 by default, 3,000 for Supplend), no hook rate or hold rate, no sibling with a result, or less than 20% apart. Lessons come only from jobs, not legacy projects.
- **Defaults that are guesses:** 1,000 impressions and 20% apart are code defaults (`DEFAULTS` in `learning.py`). A client's `rules.json` can override them under `learning` (`learning.thresholds()`). Supplend (set by Runard on 9 Dec 2026, untested, GUESS rows 63 to 65 in `evidence.md`): 3,000 impressions per ad, €500 spend, 20% gap. A client without `learning` keeps the defaults (tested with the demo-luma fixture).
- **Approve** (`lessons approve <id> --reason`), only after Runard's yes: client scope goes only into `clients/<id>/lessons.md` (a row with id, added, expires, status, lesson, evidence). A general skill only with `--general --to .claude/skills/<skill>/SKILL.md`, never a client's own skill, and only when the text passes the leak check (the `tests/test_skills.py` word list plus every client's id, name and approver). Each approve, retire and renew makes a backup in `learning/backups/` and a line in `CHANGELOG.md`.
- **Expiry:** lessons 12 months, platform specs 6 months, trends 30 days. `lessons sweep` marks old proposals `expired` and lists approved lessons in `clients/*/lessons.md` and skills, and skills past their "Review by" date, as needs renew or retire. `renew` and `retire` act on Runard's word.
- **Isolation:** a job uses `lessons for <client>`: that client's approved lessons and approved general ones. Tested with the demo-luma fixture.
- **CLAUDE.md** names no client now. The Supplend legacy run and Supplend-only lines moved to `clients/supplend/LEGACY.md`. A test keeps it that way.
- **Evidence:** `clients/supplend/evidence.md` classifies 62 rules as AUDIT (15), CARLOS/CLIENT (25), RESEARCH (4) or GUESS (18). Guesses are marked "(guess, untested)" in `profile.md`; no rule was changed.

## Office (step 8)
Code in `vagent/office.py` (read-only), `office/server.py` (`GET /api/office`, `POST /api/chat`), `office/index.html`, `office/js/main.js`. Tests in `tests/test_office.py`, evidence in `_step8/`.
- **Shows:** the steps 0 to 8 from `CLAUDE.md` with their gates, the active job's status card (from its `JOB.md`), the Producer's step, the Reviewer's last verdict and fix round N/2, the helpers, and "Waiting for you". The old pipeline's panels (concept, usage, live activity, credit quote) stay for legacy projects.
- **Active job:** the job whose `JOB.md` or `activity.jsonl` changed last. None = "No active job".
- **Two agents:** Producer = the manager character, Reviewer = the reviewer character. Names and art unchanged; only the role labels changed.
- **Helpers** (the other crew) and what lights them:

| Crew id | Label | Skills (lit by the Producer's log) | Tools (lit by the tool run itself) |
|---|---|---|---|
| strategist | Helper: storytelling | storytelling, method-hook-body-cta, method-problem-solution, method-demo | - |
| researcher | Helper: references | references | refs |
| hookwriter | Helper: hooks | hooks, pacing | - |
| scriptwriter | Helper: claims-check | claims-check | check |
| visual | Helper: footage | footage-logging, editing, generation, color | footage, frames, match |
| audio | Helper: sound | sound | mix |
| editor | Helper: captions and cut | captions | captions, render, pack, kapecut |

- **Signal source:** `<job>/activity.jsonl`, one JSON line per event: `{"t", "event": "start"|"end", "kind": "tool"|"skill", "name", "cmd", "ok"}`. Tools: `agent.py` writes start and end around every tool run on a job (also `check` and `review`; the end line is written when the tool fails too). Skills: the Producer runs `python agent.py using <job> <skill>` when it loads a skill and `python agent.py using <job> [<skill>] --done` when finished (`CLAUDE.md`, Skills per step). A helper is lit only while a start has no end. No timer, no animation. Tools that belong to no helper (`quote`, `approve`, `buy`, `review`) and the style, format and client skills show on the Producer.
- **Not tracked:** transcription (not built), and anything the Producer does in chat without a tool or a logged skill. A skill the Producer forgets to log stays dark; a skill it forgets to end stays lit with its start time. A tool killed hard (no `finally`) leaves a start without an end.
- **Chat box:** status only. `POST /api/chat` answers "status" (or an empty line) from the active job and refuses everything else with "Not run. Status only. Give instructions in VS Code (Claude Code)." It no longer calls the old `Chat` class, so nothing in it can start a run, approve, or call Claude. `+ New ad`, "Yes, proceed" and "Approve the spend" are gone; the credit quote shows the `approve` command instead. Still there: Demo (free legacy run), Stop, "No, don't spend" (decline), Open folder. `python agent.py chat` in a terminal is legacy and unchanged.
- **Waiting for you:** read-only, no buttons. For the active job only, plus its client and general lessons: claims with status `needs review` in `claims.json`; a credit quote shown (`state.json` "asked") and not approved, with what it would buy now; every "AI label:" line in `needed-clips.md`; the Reviewer's `Needs me` items in `review.json`; `safe_area_confirmed: false` in the client's `rules.json`; lessons in `learning/inbox.md` that are proposed or expired with scope `client:<this client>` or `general`. Each item has what, which job or client, and the command or file to approve it. Another client's job or lesson never shows.

## Build plan
| Step | What | Status |
|---|---|---|
| 0 | Backup in `_backup/before-redesign.zip` | done |
| 1 | Supplend rules in `clients/supplend/` | done |
| 2 | Producer: `CLAUDE.md`, this file, job templates | done |
| 3 | Tools, including `agent.py check` and the footage log | done. Transcription waits for real footage with speech |
| 4 | Skills, including reference scouting | built, waiting for Runard's OK |
| 5 | Reviewer | built, waiting for Runard's OK |
| 6 | NEEDED CLIP cards, footage matching and the CapCut edit pack | built, waiting for Runard's OK |
| 7 | Learning loop: inbox, approval list, CHANGELOG, expiry dates | built, waiting for Runard's OK |
| 8 | Office: Producer workflow, helper lights, status-only chat, Waiting for you | built, waiting for Runard's OK |
| 9 | Test 3 real jobs, then ask Runard before retiring the old pipeline | not started |

Each step needs Runard's OK before it starts.

## New skill proposal
When no skill fits, the Producer fills this in, shows it in chat and waits.

```
Skill name:
What it does, in one line:
Why this job needs it:
Use it when / not when:
Inputs:
Outputs:
Rules (general only, client rules stay in clients/<id>/):
Tools, costs and permissions:
How we test it:
What we do if Runard says no:
```
