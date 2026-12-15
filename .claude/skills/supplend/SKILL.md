---
name: supplend
description: Supplend brand knowledge and ad rules for this folder. Use only for Supplend work, before making, changing, checking or writing anything for a Supplend ad, when Runard pastes a brief from Carlos or Thomas, or asks about the Supplend product, customer, audit, TEEP, credits or competitors. Never for another client.
---

# Supplend ads
The client id is `supplend`. Load it with the client-profile skill. All rules are in `clients/supplend/`.

Always read `profile.md` and `claims.md`. Then only what the task needs:

| Task | Read |
|---|---|
| Any words on screen or spoken | `products/nagelverzorgingspen.md`, `customer.md` |
| Hooks, concepts, TEEP stage, what wins | `audit.md`, `concepts.md` |
| Stills, clips, models, credits, style, safe area | `production.md`, then the supplend-ai-generation skill if installed (it wins on models and prices) |
| ClickUp, who decides what | `team.md` |
| Other brands | `competitors.md` |
| Where things are | `links.md` |

## How to work
1. New jobs follow the steps in `CLAUDE.md`. Use the legacy run (`python agent.py ad ...`) only when Runard asks for it. Its commands and rules are in `clients/supplend/LEGACY.md`.
2. Carlos decides concepts, concept numbers and claims. A brief from Carlos or Thomas is followed as written. Tell Runard where it conflicts with a rule.
3. Credits: every quote needs Runard's yes. Over 100 credits for a concept, Carlos has to say yes too. Log what you make by hand with `python agent.py spent`.
4. Changing a rule: edit the file in `clients/supplend/` (`rules.json` for what the code checks), only with Runard's OK.
