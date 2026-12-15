# Supplend Ad Team + EditR Studio

Give the Manager a concept or a brief from Carlos, get Dutch ads with several hooks to test, and review them in KapeCut.

## Setup (Windows)
1. Install Python 3.10+ and ffmpeg (`winget install Gyan.FFmpeg`), then reopen VS Code.
2. `pip install -r requirements.txt`
3. `python agent.py doctor` shows what is connected.
4. When you have accounts, copy `.env.example` to `.env` and paste the keys yourself. Anything without a key uses a placeholder.

Claude uses your Claude Code login unless you add `ANTHROPIC_API_KEY`. That counts toward your Claude plan, so the team asks before every real run.

## Make an ad
```
python agent.py ad "C012, the pedicure gave up on me, 30s" --demo    free, with example words
python agent.py ad "C012, the pedicure gave up on me, 30s"           real hooks and script, uses Claude
python agent.py ad --file brief.txt --source Carlos                  from a pasted brief
```
Every Dutch line comes with its English meaning.

## From script to finished ad
Everything is in `projects/<name>/`.

1. Read `hooks.md` and `scripts.md`. Tick the hooks you want and change any line.
2. Open `shots.md`. It lists every clip and its file name. Put your footage in `clips/` under that name.
3. For AI shots, make the stills in Higgsfield, save them in `stills/`, look at them, then run `python agent.py stills <name>`.
4. Run `python agent.py continue <name>`. Only what changed is made again.
5. If it costs credits you see the price first. Run `python agent.py approve <name>` to go on. Over 100 credits for a concept, Carlos has to say yes first: `python agent.py carlos <name> yes`.
6. Check `renders/A/qa.md` and `contact.png`. Copy the ClickUp text from `clickup.md`.

Credits used are in `STATUS.md`. Log what you make by hand: `python agent.py spent <name> nano_banana_pro 3 6`.

## Review in KapeCut
Press **Open folder** in KapeCut and pick `projects/<name>` to see all ads after each other, or `projects/<name>/renders/A` for one ad (export from there). Leave Notes, then tell Claude in VS Code "fix the notes".
After the ad has run: `python agent.py result <name> A spend=2400 roas=2.1`. The team uses it next time.

## Rules and knowledge
`clients/supplend/` holds what the team knows about Supplend: product, customer, claims, audit, production rules. Edit a file there to change a rule.

## The studio
`python agent.py office` opens it. Talk to the Manager in the top bar. **Your call** shows what needs you, **Stop** stops the team, and **Demo** makes a free demo ad.

- Click the pencil next to a name to rename someone. Leave it empty to get the default back.
- Drag to rotate, right-drag to pan, scroll to zoom. Click someone to pinch them, drag to pick them up.
- To see Claude Code's own commands there, copy `vscode-setup/claude-settings.json` to `.claude/settings.json`.
- For VS Code tasks, copy `vscode-setup/tasks.json` to `.vscode/`.
