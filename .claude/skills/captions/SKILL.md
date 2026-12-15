---
name: captions
description: Writes, places and checks captions and on-screen text. Use when adding subtitles, text overlays or an end card, or when checking a video for sound-off viewing.
---

# Captions
Updated: 2026-12-08. Review by: 2027-06-08.

## Rules
1. Caption every spoken line. The message must work with the sound off.
2. Spoken captions match the spoken words exactly. An overlay may be shorter but may not say more than the voice.
3. Style, words per line and position come from the client's rules. If there are none: large, high contrast, at most 5 words a line, 2 lines at most.
4. Break lines where a speaker would pause. Keep a number with its unit.
5. Stay inside the safe area of each platform (format-short-vertical) and off faces, hands and the product.
6. Captions appear with the word, not before it.
7. One text block at a time. If an overlay is up, move or drop the caption.
8. Check spelling in the spoken language. Flag new non-English text for a native speaker.
9. Text on screen is a claim too. Disclaimers stay up long enough to read.

## QA checks this adds
- [ ] Every spoken line is captioned or shown as an overlay
- [ ] Captions match the voice word for word
- [ ] Readable on a phone at arm's length
- [ ] Inside the safe area in every ratio
- [ ] Nothing covers the face, hands or product
- [ ] Spelling checked, new non-English lines flagged
- [ ] No claim on screen that is missing from `claims.json`

## Sources
- House rules from the earlier agent team, general parts only (`docs/redesign.md`, 8 Dec 2026).
- Editing craft, no study behind it. Test it on the client's own results.
