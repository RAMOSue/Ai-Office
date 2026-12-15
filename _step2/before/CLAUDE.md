# Supplend Ad Team: instructions for Claude (and any AI assistant in VS Code)

Runard edits video ads for Supplend (the nail care pen, Netherlands and Belgium, Dutch ads). This team makes only those.
Carlos decides concepts, concept numbers and claims, and approves ads. The team edits from his briefs and suggests extra hooks.
When asked to make or change an ad, run the team instead of editing by hand. Use the supplend skill for anything about the brand.

## Run it
```
python agent.py ad "C012, the pedicure gave up on me, 30s" --demo    # free: example words and placeholder clips
python agent.py ad --file brief.txt --source Carlos                  # a brief from Carlos or Thomas, followed as written
python agent.py continue <project>                # after editing files; only redoes what changed
python agent.py continue <project> --from hooks   # redo that step and everything after it (old files go to .history/)
python agent.py continue <project> --live         # take a demo project live
python agent.py stills <project> [names]          # Runard looked at these stills, they may be animated
python agent.py approve <project>                 # OK the quote that was just shown
python agent.py carlos <project> yes              # Carlos said yes to a total over the limit
python agent.py spent <project> nano_banana_pro 3 6    # log credits used by hand: model, count, credits
python agent.py qa <project> A nail=pass voice=fail    # record what Runard saw or heard
python agent.py result <project> A spend=2400 roas=2.1 # winner, mid or loser; the next runs learn from it
python agent.py status <project> | notes <project> | open <project> | chat | office | doctor
```
More options: `python agent.py ad --help`. `--no-open` keeps folders closed. Never invent proof, results, customers or concept numbers.

## Ask before using anything that costs
- **Claude plan:** a real run takes about 6 to 9 Claude calls. The team asks first. Add `--yes` only after Runard said yes to that run in this chat. `--demo` is free.
- **Credits:** with Higgsfield or ElevenLabs keys set, a run stops at `waiting` and shows items × price = total. Tell Runard, and run `approve` only after Runard says yes to that quote. It only covers that exact quote: if a file changed, `continue` shows a new one.
- **Carlos:** over 100 credits for a concept (`carlos_limit` in `clients/supplend/rules.json`, all its projects added up) nothing is bought until Runard says Carlos said yes. Then run `carlos <project> yes`, and approve separately.
- **Stills first:** AI stills are made by hand in Higgsfield (Nano Banana Pro is not in its API) and saved in `stills/`. Run `stills` only after Runard looked at them. Kling animates only approved stills.
- The same rules go for the Higgsfield and ElevenLabs connectors. Log what they use with `spent`.
- Nothing is posted to ClickUp, Drive, Frame, Slack or Meta.
- To stop a run: the Stop button in the office, or Ctrl+C in the terminal. `continue` picks it up.

## A project: projects/<name>/
| Step | Who | Files |
|---|---|---|
| plan | Manager | `brief.json`, `plan.md` |
| strategy | Strategist | `strategy.md` |
| hooks | Hook Writer | `hooks.md`: every ticked `[x]` hook becomes ad A, B, C... |
| scripts | Scriptwriter | `scripts.md`: 15s, 30s and 60s, Dutch `\| EN:` English. Only the Dutch is spoken |
| shots | Visual Director | `shotlist.json`, `prompts.json`, and `shots.md` for people |
| audio | Audio Producer | `audio/` |
| clips | Visual Director | `clips/` |
| edit | Editor | `renders/A`, `B`, `C`: 9:16, 4:5, `contact.png` and a KapeCut project each |
| review, report | Reviewer, Manager | `renders/A/qa.md`, `review.md`, `report.md`, `clickup.md` (text to copy) |

- `STATUS.md` is the credit log.
- One spoken line has one or more clips, so no shot is over 3 seconds. Clip names: `angle1-04-demo-a.mp4`, `-b`, or `-talk` for someone saying the whole line (its sound becomes the voice).
- Own material wins: drop it in `clips/` under the name in `shots.md`, or a recording in `audio/` under the line's name.
- Keep nail and pen inside the 4:5 area. Guide: `clients/supplend/assets/safe-zone.png`. Shared music and the pen click go in `clients/supplend/assets/`.
- To change something, edit that step's file and run `continue`. Edited text files are kept.
- Ads of one angle share the same body, so only the hook differs.
- If a run fails, read the error in the terminal or `status.json`, fix the cause, then `continue`.
- Ads from before the rebuild (like demo-glowmug) still open and re-edit, but the team doesn't rewrite them or spend on them.

## Client knowledge: clients/supplend/
The agents read these files on every run: products/, customer, audit, claims, production, competitors, concepts, team.
`rules.json` has the rules the code checks (language, nail first, pen, shot length, TEEP, ClickUp, banned words, captions, limits) and which file each agent reads. `demo.json` has the demo words.
`profile.md`, `lessons.md`, `links.md` and the claim table in `claims.md` are for people. Never mark a claim approved: only Runard does.
`brand/` is the old copy and is not read any more. Change a rule in `clients/supplend/`, not in the code. Finished scripts are then marked as possibly out of date, not rewritten.
Prices and dates can be old. Recheck them on the site before an ad uses them.

## KapeCut
- `projects/<name>` opens in KapeCut as all ads after each other, for review. It is remade on every edit, so change the Scenes, not its `project.json`.
- Each `renders/<ad>` folder is a KapeCut project too; export one ad from there. To fix Notes, work in that folder with the kapecut skill, and do its Connect step first.
- Once a KapeCut project is edited, later runs leave it alone and make `A_v2` instead. Say so when that happens.
- A Note about the words or a shot belongs in `scripts.md`, `hooks.md` or `prompts.json`, then `continue`.

## The office
`python agent.py office` opens the 3D EditR Studio. One character per agent, the Manager in the middle and the only person.
Everyone stays in their own office and only walks to the working tables for their step. The Crew button switches to free time. Click someone in the crew panel to follow them, click again to reset the view.
Names are edited with the pencil in the crew panel and saved in `office/team.json`. Always use the names from there.
Brand (colors, fonts, logo from runardramos.vercel.app) is in `office/js/brand.js`, `office/fonts.css` and the CSS in `office/index.html`.

## Code map
- `agent.py`: commands. `agents/<name>.md`: an agent's inputs, outputs, handoff and system prompt. `agents/<name>.py`: its code.
- `vagent/client.py`: loads `clients/<id>/`. `{{x}}` in `agents/<name>.md` is filled in from its `rules.json`.
- `vagent/studio.py`: runs the steps, approval gate. `vagent/spend.py`: quotes, credit log, Carlos lock. `vagent/chat.py`: Manager chat. `vagent/core.py`: names, defaults, Stop, which agent reads which brand file.
- `vagent/providers/`: Claude, Higgsfield, ElevenLabs. Keys in `.env`, which Runard fills in (see `.env.example`); no key = placeholder. `config.json`: which client, models, prices. A setting put there wins over the client's `rules.json`.
- `vagent/media.py`: ffmpeg, captions, placeholders. `vagent/kapecut.py`: timelines and notes. `vagent/status.py`: steps and live status.
- `office/server.py`: local server. `office/js/world.js`: room. `chibi.js`: characters. `main.js`: behaviour and panels.
- Older versions: `_backup/before-supplend.zip` and `_backup/before-ad-team.zip`.
