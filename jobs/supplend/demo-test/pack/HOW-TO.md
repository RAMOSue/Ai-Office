# Rebuild the edit in CapCut desktop: demo-test
Made by `python agent.py pack` on 2026-12-09. Redo the pack after the shot list or the voice changes.
**The voice is a free stand-in. Don't publish it.**
**NOT CLEARED TO PUBLISH: 27 open points. Run check with --final to see them.**

## What is in pack/
| File | What it is for |
|---|---|
| HOW-TO.md | these steps |
| edit.md | beat sheet and cut list of every ad: which clip, where, from which second, zoom |
| needed-clips.md | the full NEEDED CLIP cards, the same as below |
| music.mp3 | the music bed at full volume (placeholder). Lower it under the voice |
| click.mp3 | sound effect, placed at the time in the ad table |
| needed/01-hook-a1-01-a.mp4 | placeholder showing NEEDED CLIP #01, for the timeline until the real clip is there |
| needed/02-hook-a1-01-b.mp4 | placeholder showing NEEDED CLIP #02, for the timeline until the real clip is there |
| needed/03-angle1-01-mistake-a.mp4 | placeholder showing NEEDED CLIP #03, for the timeline until the real clip is there |
| needed/04-angle1-01-mistake-b.mp4 | placeholder showing NEEDED CLIP #04, for the timeline until the real clip is there |
| needed/05-angle1-02-root-a.mp4 | placeholder showing NEEDED CLIP #05, for the timeline until the real clip is there |
| needed/06-angle1-02-root-b.mp4 | placeholder showing NEEDED CLIP #06, for the timeline until the real clip is there |
| needed/07-angle1-03-root-a.mp4 | placeholder showing NEEDED CLIP #07, for the timeline until the real clip is there |
| needed/08-angle1-03-root-b.mp4 | placeholder showing NEEDED CLIP #08, for the timeline until the real clip is there |
| needed/09-angle1-04-demo-a.mp4 | placeholder showing NEEDED CLIP #09, for the timeline until the real clip is there |
| needed/10-angle1-04-demo-b.mp4 | placeholder showing NEEDED CLIP #10, for the timeline until the real clip is there |
| needed/11-angle1-05-demo-a.mp4 | placeholder showing NEEDED CLIP #11, for the timeline until the real clip is there |
| needed/12-angle1-05-demo-b.mp4 | placeholder showing NEEDED CLIP #12, for the timeline until the real clip is there |
| needed/13-angle1-06-cta-a.mp4 | placeholder showing NEEDED CLIP #13, for the timeline until the real clip is there |
| needed/14-angle1-06-cta-b.mp4 | placeholder showing NEEDED CLIP #14, for the timeline until the real clip is there |
| needed/15-hook-a1-02-a.mp4 | placeholder showing NEEDED CLIP #15, for the timeline until the real clip is there |
| needed/16-hook-a1-02-b.mp4 | placeholder showing NEEDED CLIP #16, for the timeline until the real clip is there |
| needed/17-hook-a1-03-a.mp4 | placeholder showing NEEDED CLIP #17, for the timeline until the real clip is there |
| needed/18-hook-a1-03-b.mp4 | placeholder showing NEEDED CLIP #18, for the timeline until the real clip is there |
| safe-area_9x16.png | see-through guide for 9:16, top track only, hide it before export |
| safe-area_4x5.png | see-through guide for 4:5, top track only, hide it before export |
| A_voice.m4a | clean voice of ad A, starts at 0:00 |
| A_captions.srt | captions of ad A, timed to that voice |
| B_voice.m4a | clean voice of ad B, starts at 0:00 |
| B_captions.srt | captions of ad B, timed to that voice |
| C_voice.m4a | clean voice of ad C, starts at 0:00 |
| C_captions.srt | captions of ad C, timed to that voice |
Clips you already have are not copied: they stay in the job's clips/ folder, named in the cut list in edit.md.

## Each ad
| Ad | Length | Voice | Captions | Effect |
|---|---|---|---|---|
| A | 25.6s | A_voice.m4a | A_captions.srt | click at 0:15.2 |
| B | 24.0s | B_voice.m4a | B_captions.srt | click at 0:13.5 |
| C | 24.2s | C_voice.m4a | C_captions.srt | click at 0:13.7 |

## Steps (one CapCut project per ad)
1. New project in CapCut desktop. Set the ratio to 9:16 and the frame rate to 30 fps.
2. Import into the media panel: the voice, music, effect and captions files of this ad, everything in pack/needed/, the safe-area picture, and the clips named in the cut list (from clips/).
3. Voice: drag `<ad>_voice.m4a` onto an audio track at 0:00. Don't move it: every time in edit.md is measured from it.
4. Music: drag `music` onto a second audio track at 0:00. Cut it where the voice ends. Volume about 14% (lower if you hear it over the words), fade out the last 0.5s.
5. Effects: put the effect file on a third audio track at the time in the table above.
6. Clips: follow the cut list in edit.md row by row on the main video track. For each row: drag the clip in, trim its start to 'Start in clip', and make it last exactly the row's time. Zoom 115% means scale 115%.
7. Missing clips: where the cut list says NEEDED CLIP #NN, put `needed/NN-<clip>.mp4` there with the same length. Replace it when the real clip comes in (cards below).
8. Captions: import `<ad>_captions.srt` as captions. Style: Arial Black, white with a black outline, about 88px on the 1080 wide frame, centred, bottom of the text about 557px from the bottom edge.
9. Safe area: put `safe-area_9x16.png` on the top video track for the whole ad. Keep faces and the product between the yellow lines (y 285 to 1635), which is what 4:5 keeps, and above the red line (y 1248), where Reels puts its buttons and text. The captions sit where step 8 says, which is below the red line and still needs Runard's OK (safe_area_confirmed is false in clients/supplend/rules.json). Hide it before you export.
10. Play it once next to the draft in renders/<ad>/ if there is one. The pack and the draft use the same cut.
11. Export, one file per ratio, H.264, AAC audio, bitrate on recommended or higher:
    - 9:16: 1080x1920, 30 fps, file `demo-test_<ad>_9x16.mp4`
    - 4:5: 1080x1350, 30 fps, file `demo-test_<ad>_4x5.mp4`. Switch the project ratio to 4:5 first, then check every shot is still framed and the captions sit inside the picture
12. Hand back: save the exports in the job's renders/capcut/ folder and paste your notes (what you changed, what looks wrong) in chat or in fixes.md. Then the Producer runs `python agent.py check <job>`, and `--final` before anything is called final. Nothing is posted anywhere.

## Needed clips
[NEEDED CLIP #01 | 0:00.0-0:02.2 | Close-up of the thick yellow nail, phone POV on the sofa | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: HOOK, shown while we hear "De grootste fout bij kalknagels? Te vroeg stoppen." (The biggest mistake with kalknagels? Stopping too early.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Close-up of the thick yellow nail, phone POV on the sofa" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/hook-a1-01-a.mp4 (ad A, at least 2.2s)

[NEEDED CLIP #02 | 0:02.2-0:04.4 | Same nail, a little closer | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: HOOK, shown while we hear "De grootste fout bij kalknagels? Te vroeg stoppen." (The biggest mistake with kalknagels? Stopping too early.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Same nail, a little closer" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/hook-a1-01-b.mp4 (ad A, at least 2.2s)

[NEEDED CLIP #03 | 0:04.4-0:06.1 | Half-used tubes in a bathroom drawer | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: MISTAKE, shown while we hear "Veel mensen smeren een paar weken en stoppen dan." (Many people treat it for a few weeks and then stop.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Half-used tubes in a bathroom drawer" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-01-mistake-a.mp4 (ad A, at least 1.7s)
Also in: ad B, 0:02.8-0:04.4
Also in: ad C, 0:03.0-0:04.7

[NEEDED CLIP #04 | 0:06.1-0:07.8 | Hand closes the drawer | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: MISTAKE, shown while we hear "Veel mensen smeren een paar weken en stoppen dan." (Many people treat it for a few weeks and then stop.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Hand closes the drawer" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-01-mistake-b.mp4 (ad A, at least 1.7s)
Also in: ad B, 0:04.4-0:06.1
Also in: ad C, 0:04.7-0:06.3

[NEEDED CLIP #05 | 0:07.8-0:09.5 | Cross-section of a nail and its root | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: ROOT, shown while we hear "Maar een nagel groeit langzaam, vanuit de wortel." (But a nail grows slowly, from the root.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. own footage: film it as above, real wins over AI 2. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 3. stock search: "Cross-section of a nail and its root" 4. AI: still first, Runard approves the still, then it is animated. Costs credits: quote first
Fallback (free first): 1. a real close-up of the same subject, filmed with a phone (free) 2. a simple graphic in the edit (free) 3. the AI still, animated, after Runard approves the still and the quote (credits)
AI label: option 3 uses AI: label likely needed if it shows a realistic person or the product, likely not for a background only (EU AI Act Art. 50 from 2 Aug 2026, Meta AI labels). Final call: Runard
Save as: clips/angle1-02-root-a.mp4 (ad A, at least 1.7s)
Also in: ad B, 0:06.1-0:07.8
Also in: ad C, 0:06.3-0:08.1

[NEEDED CLIP #06 | 0:09.5-0:11.2 | The nail from the side | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: ROOT, shown while we hear "Maar een nagel groeit langzaam, vanuit de wortel." (But a nail grows slowly, from the root.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "The nail from the side" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-02-root-b.mp4 (ad A, at least 1.7s)
Also in: ad B, 0:07.8-0:09.6
Also in: ad C, 0:08.1-0:09.8

[NEEDED CLIP #07 | 0:11.2-0:13.1 | Cross-section of a nail and its root | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: ROOT, shown while we hear "Een hele teennagel doet daar acht tot tien maanden over." (A whole toenail takes eight to ten months.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. own footage: film it as above, real wins over AI 2. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 3. stock search: "Cross-section of a nail and its root" 4. AI: still first, Runard approves the still, then it is animated. Costs credits: quote first
Fallback (free first): 1. a real close-up of the same subject, filmed with a phone (free) 2. a simple graphic in the edit (free) 3. the AI still, animated, after Runard approves the still and the quote (credits)
AI label: option 3 uses AI: label likely needed if it shows a realistic person or the product, likely not for a background only (EU AI Act Art. 50 from 2 Aug 2026, Meta AI labels). Final call: Runard
Save as: clips/angle1-03-root-a.mp4 (ad A, at least 1.8s)
Also in: ad B, 0:09.6-0:11.4
Also in: ad C, 0:09.8-0:11.6

[NEEDED CLIP #08 | 0:13.1-0:14.9 | The nail from the side | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: ROOT, shown while we hear "Een hele teennagel doet daar acht tot tien maanden over." (A whole toenail takes eight to ten months.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "The nail from the side" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-03-root-b.mp4 (ad A, at least 1.8s)
Also in: ad B, 0:11.4-0:13.2
Also in: ad C, 0:11.6-0:13.5

[NEEDED CLIP #09 | 0:14.9-0:16.6 | Hand clicks and twists Pen 2.0 | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: DEMO, shown while we hear "Klik, draai, en een dun laagje op de nagel." (Click, twist, and a thin layer on the nail.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. own footage: film it as above 2. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 3. stock: none, this must be the real thing 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. leave the shot out and hold the shot before it (free). Never fake a real person or result
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-04-demo-a.mp4 (ad A, at least 1.7s)
Also in: ad B, 0:13.2-0:14.9
Also in: ad C, 0:13.5-0:15.1

[NEEDED CLIP #10 | 0:16.6-0:18.2 | Pen 2.0 brushes a thin layer on the nail, close-up | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: DEMO, shown while we hear "Klik, draai, en een dun laagje op de nagel." (Click, twist, and a thin layer on the nail.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Pen 2.0 brushes a thin layer on the nail, close-up" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-04-demo-b.mp4 (ad A, at least 1.7s)
Also in: ad B, 0:14.9-0:16.6
Also in: ad C, 0:15.1-0:16.8

[NEEDED CLIP #11 | 0:18.2-0:20.1 | Hand clicks and twists Pen 2.0 | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: DEMO, shown while we hear "Tot aan de nagelriem. Twee keer per dag." (Up to the cuticle. Twice a day.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. own footage: film it as above 2. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 3. stock: none, this must be the real thing 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. leave the shot out and hold the shot before it (free). Never fake a real person or result
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-05-demo-a.mp4 (ad A, at least 1.9s)
Also in: ad B, 0:16.6-0:18.4
Also in: ad C, 0:16.8-0:18.7

[NEEDED CLIP #12 | 0:20.1-0:22.0 | Pen 2.0 brushes a thin layer on the nail, close-up | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: DEMO, shown while we hear "Tot aan de nagelriem. Twee keer per dag." (Up to the cuticle. Twice a day.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Pen 2.0 brushes a thin layer on the nail, close-up" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-05-demo-b.mp4 (ad A, at least 1.9s)
Also in: ad B, 0:18.4-0:20.3
Also in: ad C, 0:18.7-0:20.5

[NEEDED CLIP #13 | 0:22.0-0:23.8 | Feet in sandals, relaxed | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: CTA, shown while we hear "Bekijk via de link hoeveel pennen jij nodig hebt." (See through the link how many pens you need.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Feet in sandals, relaxed" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-06-cta-a.mp4 (ad A, at least 1.8s)
Also in: ad B, 0:20.3-0:22.1
Also in: ad C, 0:20.5-0:22.4

[NEEDED CLIP #14 | 0:23.8-0:25.6 | End card: pen, link and guarantee | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: CTA, shown while we hear "Bekijk via de link hoeveel pennen jij nodig hebt." (See through the link how many pens you need.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. made in the edit, no footage needed
Fallback (free first): 1. plain text on the shot before it, in the caption style (free)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/angle1-06-cta-b.mp4 (ad A, at least 1.8s)
Also in: ad B, 0:22.1-0:24.0
Also in: ad C, 0:22.4-0:24.2

[NEEDED CLIP #15 | 0:00.0-0:01.4 | Finger points at the nail | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: HOOK, shown while we hear "Waarom komt die kalknagel steeds terug?" (Why does that kalknagel keep coming back?)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Finger points at the nail" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/hook-a1-02-a.mp4 (ad B, at least 1.4s)

[NEEDED CLIP #16 | 0:01.4-0:02.8 | Same nail, a little closer | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: HOOK, shown while we hear "Waarom komt die kalknagel steeds terug?" (Why does that kalknagel keep coming back?)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Same nail, a little closer" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/hook-a1-02-b.mp4 (ad B, at least 1.4s)

[NEEDED CLIP #17 | 0:00.0-0:01.5 | The nail, with old tubes and bottles beside the foot | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: HOOK, shown while we hear "Al van alles geprobeerd tegen je kalknagel?" (Tried everything against your kalknagel already?)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "The nail, with old tubes and bottles beside the foot" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/hook-a1-03-a.mp4 (ad C, at least 1.5s)

[NEEDED CLIP #18 | 0:01.5-0:03.0 | Same nail, a little closer | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: HOOK, shown while we hear "Al van alles geprobeerd tegen je kalknagel?" (Tried everything against your kalknagel already?)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Same nail, a little closer" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/hook-a1-03-b.mp4 (ad C, at least 1.5s)
