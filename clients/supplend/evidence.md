# Evidence per rule: Supplend
Made 9 Dec 2026 (build step 7). Where each rule in `rules.json`, `profile.md`, `production.md`, `claims.md`, `concepts.md`, `customer.md` and `lessons.md` comes from. Nothing in the rules changed; guesses are marked "(guess, untested)" in `profile.md`.

**Classes**
- **AUDIT**: backed by `audit.md` (37 prospecting videos, 12 months). The number is cited when the audit gives one.
- **CARLOS/CLIENT**: set by a person: Carlos's production rules, the client's site or product facts, or a process rule Runard decided. A decision, not proof that it performs.
- **RESEARCH**: a dated outside source. Recheck after its date.
- **GUESS**: a creative rule with no evidence in the files. Often from the setup brief (`SUPPLEND-PROMPT.md`) or added while building. Test it before treating it as true.

`lessons.md` has no lessons yet, so nothing to classify there.

| # | Rule | Where | Class | Evidence |
|---|---|---|---|---|
| 1 | Nail visible in the first 3 seconds | profile, rules `checklist.nail` | AUDIT | 10 of 15 winners |
| 2 | Nail on the first frame / first second / first clip of every hook | profile, rules `nail_first`, `first_shot_kinds`, hooks, shots | GUESS | stricter than the audit's 3 seconds; untested |
| 3 | Pen 2.0 clicked and brushed on the nail | profile, rules `pen_required` | AUDIT | 12 of 15 winners show it; 8 of 11 losers never do |
| 4 | Trigger ads: little product, soft end (pen exception) | profile, rules `teep.soft`, script | AUDIT | TEEP definition in the audit, no number |
| 5 | Only Pen 2.0, no old pen footage; check the label frame by frame | profile, production | CARLOS/CLIENT | Carlos: old pen footage gets rejected, label check |
| 6 | No shot over 3 seconds; clips 5 s, cut to 3 or less | profile, production, rules `max_shot` | CARLOS/CLIENT | Carlos's production rules |
| 7 | "Resultaat verschilt per persoon" on real results | profile, claims, rules | CARLOS/CLIENT | client notes Runard gave in the setup brief; original source not recorded |
| 8 | Nail, pen, captions between y 285 and 1635 | profile, production, rules `safe_zone` | CARLOS/CLIENT | 4:5 cut from the middle of 9:16 (delivery spec, math). Reels bottom zone not confirmed (`safe_area_confirmed: false`) |
| 9 | One TEEP stage, landing page tells the same story | profile, strategy | AUDIT | matching page did best (Kuntazweg page), product page worst; no numbers |
| 10 | No humor | profile, hooks, rules `no_humor` | AUDIT | listed under "what loses", no number |
| 11 | No shaming | profile, hooks | GUESS | not in the audit or Carlos's rules |
| 12 | No offer at the start, no price or deal in the hook | profile, rules `no_offer_first` | AUDIT | "opening with the offer" loses, no number |
| 13 | Banned claims, cosmetic label | profile, claims, rules `banned_patterns` | CARLOS/CLIENT | site labels the pen cosmetic; banned list from the client notes |
| 14 | Never invent proof; no AI person posing as customer, pedicurist or doctor; results always real | profile, claims | CARLOS/CLIENT | honesty rules in the client notes (also consumer law) |
| 15 | No logo in the first 3 seconds | profile, production | CARLOS/CLIENT | Carlos's style rules |
| 16 | Carlos decides concepts and approves ads; briefs from Carlos or Thomas followed as written | profile, team, rules `agent_rules` | CARLOS/CLIENT | team.md, setup brief |
| 17 | English meaning with every Dutch line | profile, rules | CARLOS/CLIENT | Runard doesn't read Dutch (process) |
| 18 | "Would a Dutch person over 45 believe it and feel respected?" | profile, rules `agent_rules.manager.viewer` | GUESS | the audience fact is backed (two thirds of buyers are over 45, customer.md); that this test predicts results is untested |
| 19 | From insight to ad: moment, own words, stage, ad, page | profile, rules | AUDIT | the audit's method, no number |
| 20 | 70% proven / 30% new; 2/3/3/2 TEEP mix | profile, rules `teep` | AUDIT | the audit's plan; gap: 29 of 37 ads are Exploration |
| 21 | Hooks: Dutch, calm, "je", words a person over 45 uses with a friend | profile, rules `agent_rules.hookwriter` | GUESS | setup brief; untested |
| 22 | Hook 12 words or fewer | profile, rules `hook_max_words` | GUESS | no source |
| 23 | Mistake hooks first | profile, rules `best_hook` | AUDIT | listed under "what wins", no count |
| 24 | Then question, bold claim, problem, POV, testimonial (order) | profile, rules `hook_types` | GUESS | no source for the order |
| 25 | Script: natural spoken Dutch, short sentences | profile, rules `agent_rules.scriptwriter` | GUESS | setup brief; untested |
| 26 | Write "tea tree olie", check every spelling | profile, production, rules `typo_patterns` | CARLOS/CLIENT | the client's spelling; a typo was caught before |
| 27 | Beats include mistake, root story, pen demo | profile, rules `beats` | AUDIT | root story in 8 winners; pen 12 of 15; mistake hook wins |
| 28 | Beat order, and "15 s may skip root and proof, never demo" | profile, rules `script_rules` | GUESS | order and the 15 s rule have no source |
| 29 | Demo: click, twist, thin layer up to the cuticle, twice a day | profile | CARLOS/CLIENT | product facts from the site |
| 30 | Proof is a true fact from the brand files or brief | profile | CARLOS/CLIENT | honesty rule |
| 31 | CTA per TEEP stage; price only in Purchase ads | profile, rules | AUDIT | TEEP definitions (Purchase = the deal) |
| 32 | Neutral narrator, never a pretend customer or pedicurist | profile, rules | CARLOS/CLIENT | claims honesty rules |
| 33 | Something changes every 2 to 3 seconds | profile, production | CARLOS/CLIENT | Carlos's style: a cut every 2 to 3 s |
| 34 | Nail and pen in the upper middle of the frame | profile, rules `subject_bottom` | GUESS | the safe zone is backed; "upper middle" and y 1000 are not |
| 35 | Shot kinds list | profile, rules `shot_kinds` | GUESS | a working list, no source |
| 36 | Library first, reuse only with Runard's OK | profile, production | CARLOS/CLIENT | Carlos's production rules |
| 37 | AI mainly for what nobody can film, few AI shots per ad | profile | AUDIT | AI scenes without the pen lose, no number; plus Carlos's library-first rule |
| 38 | Problem shots look like phone POV on a bed or sofa | profile, production | CARLOS/CLIENT | Carlos's production rules |
| 39 | Pen 2.0 packshot as reference for AI pen shots | profile, rules `still_reference` | GUESS | a method to get the label right; untested |
| 40 | A human-sounding voice carries the ad | profile, rules `agent_rules.audio` | AUDIT | real human voices had no losers; same script 2.4 with a real expert vs 1.37 with an AI avatar |
| 41 | Voice is calm | profile | CARLOS/CLIENT | Carlos's style: calm, warm and serious |
| 42 | Soft music under the voice | profile, production | CARLOS/CLIENT | Carlos's style rules |
| 43 | Music warm, slow, instrumental, no lead melody, no vocals, no drop; volume 0.14 | profile, rules `music_volume` | GUESS | no source |
| 44 | The real pen click is the only sound effect, clearly heard | profile, rules | GUESS | setup brief; untested |
| 45 | Calm pace | profile, rules `agent_rules.editor` | GUESS | Carlos sets a calm tone and a cut every 2 to 3 s; a calm pace itself is untested |
| 46 | Captions large, white, dark outline, at most 5 words a line | profile, production | CARLOS/CLIENT | Carlos's style rules |
| 47 | Captions 4 words a line, Arial Black, size 88 | rules `caption_words`, `caption_font`, `caption_size` | GUESS | stricter than Carlos's 5; no source |
| 48 | Separate voice, music and click tracks in KapeCut | profile, rules | CARLOS/CLIENT | Runard's workflow (process) |
| 49 | Reviewer: would a Dutch person over 45 with this problem stop? | profile, rules `agent_rules.reviewer` | GUESS | same as 18 |
| 50 | Reviewer: does the CTA fit the TEEP stage? | profile, rules | AUDIT | TEEP definitions |
| 51 | Proofread the Dutch like a careful native | profile, rules | CARLOS/CLIENT | the spelling rule (26) |
| 52 | Winner / mid / loser: €2,000+ and ROAS 2+ / 1.5-2 / €500+ under 1.5 | rules `result_labels`, audit | AUDIT | the audit's own definitions (15 / 11 / 11) |
| 53 | Words per second 2.3; words after the hook per length | rules `words_per_second`, `words_after_hook` | GUESS | no source |
| 54 | Free voice rate -4% | rules `settings` | GUESS | no source |
| 55 | Over 100 credits for a concept, Carlos says yes too | profile, production, rules `carlos_limit` | CARLOS/CLIENT | Carlos's production rules |
| 56 | 720p to 1080p; image first, then animate; text and logos added in the edit | production | CARLOS/CLIENT | Carlos's production rules |
| 57 | Models and credit prices | production | RESEARCH | Nov 2026 price list; Higgsfield API docs read 7 Dec 2026. Recheck |
| 58 | Offers and prices | profile, rules `defaults.offer`, claims | RESEARCH | site checked 3 and 7 Dec 2026. Recheck before use |
| 59 | Site wording ("aanpakken bij de wortel" etc.), 94%, Bologna study, "2 to 4 weeks" | claims | RESEARCH | site read 7 Dec 2026; wording on the site is not approval |
| 60 | Trustpilot about 4.2 from about 2,000 reviews; buyers who kept going were happy | customer, claims | RESEARCH | Trustpilot, 3 Dec 2026 |
| 61 | Two thirds of buyers over 45; fears and moments | customer, rules `defaults.audience` | CARLOS/CLIENT | client notes in the setup brief; original source not recorded |
| 62 | Concept list; "Stop niet in week 3" hero idea | concepts | CARLOS/CLIENT | the audit's insights; the hero idea is Runard's proposal, not approved |
| 63 | Lessons need 3,000+ impressions per ad | rules `learning.min_impressions` | GUESS | set by Runard Dec 9 2026, untested |
| 64 | Lessons need €500+ spend per ad | rules `result_labels.loser_spend` | GUESS | set by Runard Dec 9 2026, untested (same number as the audit's loser limit, row 52) |
| 65 | Lessons need 20%+ gap between sibling ads | rules `learning.min_gap` | GUESS | set by Runard Dec 9 2026, untested |

**Totals:** AUDIT 15, CARLOS/CLIENT 25, RESEARCH 4, GUESS 21 (65 rules). The 21 guesses: rows 2, 11, 18, 21, 22, 24, 25, 28, 34, 35, 39, 43, 44, 45, 47, 49, 53, 54, 63, 64, 65.
