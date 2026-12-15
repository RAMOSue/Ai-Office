# Legacy: the 8-agent run for Supplend (until step 9)
Moved here from `CLAUDE.md` on 9 Dec 2026 (build step 7), unchanged, so `CLAUDE.md` names no client. The Producer reads this only when Runard asks for the legacy run or types its command, and only for Supplend.

## Supplend rules that were in CLAUDE.md
- Supplend jobs: use the supplend skill too. Skills and plugins made for Supplend are only for Supplend jobs.
- Over 100 credits for a concept, Carlos has to say yes too (`carlos_limit` in `rules.json`).
- `carlos <job> yes` also takes a job.
- The transcription tool, once built, must be tested on Dutch first.

```
python agent.py ad "C012, the pedicure gave up on me, 30s" --demo    # free: example words, placeholder clips
python agent.py ad --file brief.txt --source Carlos   # a brief from Carlos or Thomas, followed as written
python agent.py continue <project>                    # redo what changed (--from hooks: that step and the rest, --live: take a demo live)
python agent.py reuse <project> <target-clip> <number>   # Runard approved this earlier clip
python agent.py skip-reuse <project> <target-clip>    # no reuse for this shot
python agent.py stills <project> [names]              # Runard looked at these stills, they may be animated
python agent.py approve <project>                     # OK the quote that was just shown
python agent.py carlos <project> yes                  # Carlos said yes to a total over the limit
python agent.py spent <project> nano_banana_pro 3 6   # log credits used by hand: model, count, credits
python agent.py qa <project> A nail=pass voice=fail   # record what Runard saw or heard
python agent.py result <project> A spend=2400 roas=2.1   # winner, mid or loser
python agent.py status <project> | notes <project> | open <project> | chat | office | doctor
```
**Approvals**
- `--yes` only after Runard said yes to that run in this chat. `--demo` is free. `--no-open` keeps folders closed.
- With keys set, a run stops at `waiting` with items x price = total. Run `approve` only after Runard's yes to that quote. If a file changed, `continue` shows a new quote.
- Over `carlos_limit` in `clients/supplend/rules.json` (100 credits, all projects of the concept added up), nothing is bought until Runard says Carlos said yes. Then run `carlos <project> yes`, and approve separately.
- Stills first: made by hand in Higgsfield, saved in `stills/`. Run `stills` only after Runard looked at them. Kling animates only approved stills.
- Nothing is posted to ClickUp, Drive, Frame, Slack or Meta.

**Files in `projects/<name>/`**
- In order: `brief.json`, `plan.md`, `strategy.md`, `hooks.md` (every ticked `[x]` hook becomes an ad), `scripts.md` (Dutch `| EN:` English, only the Dutch is spoken), `shotlist.json`, `prompts.json`, `shots.md`, `audio/`, `clips/`, `renders/<ad>/`, `review.md`, `report.md`, `clickup.md`. `STATUS.md` is the credit log.
- To change something, edit that step's file and run `continue`. Edited text files are kept. Old files go to `.history/`.
- Own material wins: put it in `clips/` under the name in `shots.md`, or in `audio/` under the line's name. No shot is over 3 seconds. A `-talk` clip holds the whole line and its sound becomes the voice.
- Stop with Ctrl+C or the office's Stop button, then `continue`. If a run fails, read the error or `status.json` and fix the cause first.
- Ads from before the Supplend rebuild (like demo-glowmug) still open and re-edit, but are not rewritten or spent on.

**KapeCut**
- `projects/<name>` shows all ads after each other and is remade on every edit, so change the Scenes, not its `project.json`. Each `renders/<ad>` folder is its own project: fix Notes and export there, with the kapecut skill (do its Connect step first).
- Once a KapeCut project is edited, later runs leave it alone and make `A_v2`. Say so when that happens.
- A Note about words or a shot belongs in `scripts.md`, `hooks.md` or `prompts.json`, then `continue`.

**Client files and office**
- The agents read `clients/supplend/` on every run. `rules.json` holds what the code checks. Change a rule there, not in the code, and only with Runard's OK. `brand/` is the old copy and is not read.
- Prices and dates can be old. Recheck them on the site before an ad uses them.
- `python agent.py office` opens the 3D office. Use the crew names from `office/team.json`.
