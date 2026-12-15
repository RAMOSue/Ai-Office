---
name: editing
description: Plans shots and cuts a video ad, with footage choice, framing, cut order, versions and handoff to KapeCut or CapCut. Use for the shot list, the rough cut, an edit pack, a re-edit, or fixing edit notes.
---

# Editing
Updated: 2026-12-08. Review by: 2027-06-08.

## Rules
1. Decide what is on screen for every spoken line.
2. Choose footage in this order where it fits: real footage, the client's library, approved reuse, AI, graphic.
3. Reuse a clip only from the same client, and only after Runard's explicit OK for that clip.
4. Match a beat only to a clip you found and looked at. Otherwise write a NEEDED CLIP card (`CLAUDE.md`, step 4).
5. Cut to the voice. Cut on the action or on the end of a thought.
6. Keep the subject inside every ratio that will be exported, and above the captions.
7. Text, logos, numbers and arrows are added in the edit, never generated.
8. Lines that didn't change keep their clips, so nothing is made or bought twice.
9. Never change what a clip proves. No re-ordered before and after, no sped-up result without saying so.
10. Keep voice, music and effects on separate tracks.
11. Path A: `render`, then `kapecut`, and the kapecut skill for Notes. Path B: `pack`. Run `check` before handing over.
12. Never overwrite an edit Runard made by hand. Make a new version.

## QA checks this adds
- [ ] Every line has a picture that fits its meaning
- [ ] Subject visible in every exported ratio
- [ ] No black frames, flash frames or jumps nobody meant
- [ ] Every reused clip has an OK in `JOB.md`
- [ ] Every missing clip has a full card
- [ ] `check` ran, and its result is shown

## Sources
- House rules from the earlier agent team, general parts only (`docs/redesign.md`, 8 Dec 2026).
- Editing craft, no study behind it. Test it on the client's own results.
