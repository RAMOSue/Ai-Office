---
name: footage-logging
description: Describes and logs video clips from contact sheets so they can be matched to a script. Use when Runard adds footage, when clips.json has empty descriptions, or when looking for a clip for a beat.
---

# Footage logging
Updated: 2026-12-08. Review by: 2027-06-08.

## Rules
1. Run `footage`, then open every sheet it names. Dark or similar shots: add `--scene 0.1`.
2. Describe only what you see. Never guess from the file name.
3. For each shot write: subject, action, shot size, angle, place, light, and where the subject sits in the frame.
4. Add what it could be used for: hook, problem, demo, proof, b-roll or CTA.
5. Note problems: logo, text, old packaging, a face, another brand, dark, cropped.
6. Frames can't show motion, focus during the move, shake, lip sync or sound. Write "check in player" where that matters.
7. Speech: leave the transcript empty. No transcription tool is installed. Ask Runard what is said, and never make words up.
8. Say "looks like" when unsure. Don't name a person or call someone a customer unless Runard said so.
9. Read only this client's footage.
10. When matching a beat, give file, in and out time, and how well it fits: good, usable or poor.
11. Then run `match`. It reads only your descriptions, so name what a beat would look for (the subject, the object, the place). Look at every match before it goes in the cut.

## QA checks this adds
- [ ] Every shot in `clips.json` has a description
- [ ] Descriptions match the frames
- [ ] Motion, focus and sound are marked "check in player" where they matter
- [ ] No invented speech or identity
- [ ] Other brands and old packaging are noted

## Sources
- How the `footage` tool works (`vagent/tools.py`, 8 Dec 2026).
