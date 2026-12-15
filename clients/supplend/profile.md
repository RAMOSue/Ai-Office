# Client profile: Supplend
A summary for people. Where each rule comes from: `evidence.md`. "(guess, untested)" = no evidence in the files yet. The code reads `rules.json`, the agents read the files listed there under `knows`.

- **Name and id:** Supplend, `supplend`
- **Decides and approves:** Carlos Leeseman (concepts, concept numbers, claims, finished ads). Thomas Just also writes briefs. See `team.md`
- **Market and language:** Netherlands and Belgium, Dutch
- **Regulated category:** yes. Cosmetic product, health-adjacent. Every claim needs a human review before it is used. See the table in `claims.md`
- **Product:** Nagelverzorgingspen, only the new Pen 2.0. See `products/nagelverzorgingspen.md`
- **Audience:** people over 45 with kalknagels, tired of trying things, ashamed of their feet. See `customer.md`
- **Voice:** calm, warm and serious. Everyday Dutch, "je". A voice that sounds human
- **Visuals:** phone POV, natural light, real skin. A cut every 2 to 3 seconds. Large white captions with a dark outline. See `production.md`

## Must always
- Nail on the first frame (guess, untested): the audit backs the first 3 seconds
- Pen 2.0 clicked and brushed on the nail (Trigger ads are the exception)
- No shot over 3 seconds
- "Resultaat verschilt per persoon" on real results
- Nail, pen and captions between y 285 and 1635. Not yet confirmed for the Reels bottom UI zone (`safe_area_confirmed: false` in `rules.json`): until Runard confirms with Carlos or a real export, the Reviewer marks "Needs me" for anything below y 1248 in 9:16. Only Runard changes that setting
- Say which TEEP stage it is, with a landing page that tells the same story

## Never
- Humor, shaming (guess, untested), or opening with the offer
- Banned claims (`claims.md`), invented proof or invented concept numbers
- AI people posing as a customer, pedicurist or doctor
- Old pen footage, or a logo in the first 3 seconds

## Rules by craft
The readable version of `agent_rules` in `rules.json`. The code reads `rules.json`, so change both.

**Briefs**
- Carlos decides the strategy and approves ads. Fill gaps with suggestions and extra hooks, never replace his strategy
- A brief from Carlos or Thomas is followed as written. Point out conflicts
- Runard doesn't read Dutch: give the English meaning with every Dutch line, customer quotes too
- Test for everything: would a Dutch person over 45 believe it and feel respected? (guess, untested)

**Strategy**
- From insight to ad: the moment, their own words, the TEEP stage, the ad, the page
- One TEEP stage per ad. Plan 70% proven and 30% new. Per 10 concepts: 2 Trigger, 3 Exploration, 3 Evaluation, 2 Purchase. Say where a concept helps or hurts this

**Hooks**
- Dutch, calm, "je", words a person over 45 uses with a friend. 12 words or fewer (guess, untested)
- Mistake hooks first: something they do wrong, or why it keeps coming back. Then question, bold claim, problem, POV, testimonial (this order: guess, untested)
- The nail is visible in the first second (guess, untested). No jokes, shaming, price or deal

**Script**
- Natural spoken Dutch, short sentences (guess, untested). Write "tea tree olie" and check every spelling
- Beats: mistake, root story, pen demo, proof, CTA. The 15s cut may skip root and proof, never the demo (order and 15s rule: guess, untested)
- Demo: click, twist, a thin layer up to the nagelriem (cuticle), twice a day
- Proof is a true fact from the brand files or the brief
- CTA per stage: Exploration to read or find out, Evaluation to the proof or guarantee, Purchase to the deal. A price only in Purchase ads
- Trigger ads: a small human moment, little product, a soft end
- Neutral narrator. Never "I had this too", "my customers" or "as a pedicurist" unless the brief names the real person

**Shots**
- The first clip of every hook shows the nail (guess, untested). The demo shows Pen 2.0 clicked, twisted and brushed
- Something changes every 2 to 3 seconds. Nail and pen in the upper middle of the frame (guess, untested)
- Kinds (guess, untested): nail, pen, talking (real person or HeyGen presenter), result (a real customer's nail over time), root (inside the nail), life, graphic
- Library first. AI mainly for what nobody can film, like the root, and only a few shots per ad. Results are always real
- Problem shots look like a phone filmed POV on a bed or sofa. For AI pen shots, send the Pen 2.0 packshot as reference (guess, untested)

**Sound and edit**
- A Dutch, calm, human voice carries the ad
- Music is a soft bed nobody notices: warm, slow, instrumental, no lead melody, no vocals, no drop (guess, untested)
- The real pen click is the only sound effect, and it is clearly heard (guess, untested)
- Calm pace (guess, untested). Captions at most 5 words a line, inside the 4:5 area
- KapeCut gets separate voice, music and click tracks

**Review**
- Explain in English and quote the Dutch
- Hook: would a Dutch person over 45 with this problem stop? (guess, untested) CTA: is the next step clear, and does it fit the TEEP stage?
- Check the Dutch like a careful native proofreader

## Offers (recheck on the site before using one)
| Offer | Where | Checked |
|---|---|---|
| 1 pen €19,99, 3 pens €39,98 (2+1), 5 pens €59,97 (3+2) | Product page | 3 Dec 2026 |
| 1 pen €19,99, 3 pens €39,99 (2+1), 6 pens €59,99 (3+3) | Gezondheidsweek page | 7 Dec 2026 |
| 365 days money back, even with empty pens | Site | 3 Dec 2026 |
| Shipping €2,95, free from €39 | Site | 3 Dec 2026 |

## Delivery
- **Platforms:** Meta. 9:16 and 4:5, in 15, 30 or 60 seconds
- **ClickUp:** board ACE - Netherlands, one Frame link with all hooks. Text to copy only, nothing is posted. Runard's editor code is not confirmed
- **Budget:** over 100 Higgsfield or 100 ElevenLabs credits for a concept, Carlos has to say yes first. Every quote needs Runard's OK
