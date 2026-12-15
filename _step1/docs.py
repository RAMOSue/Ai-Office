from pathlib import Path
def sub(files, *pairs):
    for f in files:
        t = Path(f).read_bytes().decode()
        for a, b in pairs:
            assert t.count(a) == 1, (f, t.count(a), a); t = t.replace(a, b)
        Path(f).write_bytes(t.encode())
sub(["CLAUDE.md", "AGENTS.md"],
 ("(`carlos_limit` in `config.json`,", "(`carlos_limit` in `clients/supplend/rules.json`,"),
 ("Guide: `brand/safe-zone.png`. Shared music and the pen click go in `brand/assets/`.", "Guide: `clients/supplend/assets/safe-zone.png`. Shared music and the pen click go in `clients/supplend/assets/`."),
 ("## Brand knowledge: brand/\nThe agents read these files on every run: product, customer, audit, claims, production, competitors, concepts, team, links.\nChange a rule there, not in the code.",
  "## Client knowledge: clients/supplend/\nThe agents read these files on every run: products/, customer, audit, claims, production, competitors, concepts, team.\n"
  "`rules.json` has the rules the code checks (language, nail first, pen, shot length, TEEP, ClickUp, banned words, captions, limits) and which file each agent reads. `demo.json` has the demo words.\n"
  "`profile.md`, `lessons.md`, `links.md` and the claim table in `claims.md` are for people. Never mark a claim approved: only Runard does.\n"
  "`brand/` is the old copy and is not read any more. Change a rule in `clients/supplend/`, not in the code."),
 ("`config.json`: models, voice, prices, limits.", "`config.json`: which client, models, prices. A setting put there wins over the client's `rules.json`."),
 ("- `vagent/studio.py`: runs", "- `vagent/client.py`: loads `clients/<id>/`. `{{x}}` in `agents/<name>.md` is filled in from its `rules.json`.\n- `vagent/studio.py`: runs"))
sub(["README.md"], ("`brand/` holds what", "`clients/supplend/` holds what"))
sub([".claude/skills/supplend/SKILL.md"], ("The knowledge is in `brand/` in", "The knowledge is in `clients/supplend/` in"), ("`claims.md`, `product.md`, `customer.md`", "`claims.md`, `products/nagelverzorgingspen.md`, `customer.md`"),
 ('dates in `brand/` matter', 'dates in `clients/supplend/` matter'), ("edit the file in `brand/`.", "edit the file in `clients/supplend/` (`rules.json` for what the code checks)."))
