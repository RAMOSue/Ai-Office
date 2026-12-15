# Rebuild the edit in CapCut desktop: 2026-12-09-needed-clip-test
Made by `python agent.py pack` on 2026-12-09. Redo the pack after the shot list or the voice changes.
**The voice is a free stand-in. Don't publish it.**
**NOT CLEARED TO PUBLISH: 4 open points. Run check with --final to see them.**

## What is in pack/
| File | What it is for |
|---|---|
| HOW-TO.md | these steps |
| edit.md | beat sheet and cut list of every ad: which clip, where, from which second, zoom |
| needed-clips.md | the full NEEDED CLIP cards, the same as below |
| music.mp3 | the music bed at full volume (placeholder). Lower it under the voice |
| click.mp3 | sound effect, placed at the time in the ad table |
| needed/01-l1-talk.mp4 | placeholder showing NEEDED CLIP #01, for the timeline until the real clip is there |
| needed/04-l2-b.mp4 | placeholder showing NEEDED CLIP #04, for the timeline until the real clip is there |
| needed/05-l3-a.mp4 | placeholder showing NEEDED CLIP #05, for the timeline until the real clip is there |
| safe-area_9x16.png | see-through guide for 9:16, top track only, hide it before export |
| safe-area_4x5.png | see-through guide for 4:5, top track only, hide it before export |
| A_voice.m4a | clean voice of ad A, starts at 0:00 |
| A_captions.srt | captions of ad A, timed to that voice |
Clips you already have are not copied: they stay in the job's clips/ folder, named in the cut list in edit.md.

## Each ad
| Ad | Length | Voice | Captions | Effect |
|---|---|---|---|---|
| A | 8.2s | A_voice.m4a | A_captions.srt | click at 0:04.5 |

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
    - 9:16: 1080x1920, 30 fps, file `2026-12-09-needed-clip-test_<ad>_9x16.mp4`
    - 4:5: 1080x1350, 30 fps, file `2026-12-09-needed-clip-test_<ad>_4x5.mp4`. Switch the project ratio to 4:5 first, then check every shot is still framed and the captions sit inside the picture
12. Hand back: save the exports in the job's renders/capcut/ folder and paste your notes (what you changed, what looks wrong) in chat or in fixes.md. Then the Producer runs `python agent.py check <job>`, and `--final` before anything is called final. Nothing is posted anywhere.

## Needed clips
[NEEDED CLIP #01 | 0:00.0-0:01.3 | Creator talks to the camera and holds the pen up next to their face, kitchen in the background | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the creator, no window behind them | purpose: HOOK: a real person opens the ad and says the line to camera, with the product in hand]
How to film it: camera: phone on a stand at eye height, vertical, the creator looks into the lens; distance: about 60 cm: head and chest in frame, the pen at chest height in the middle third; movement: camera still; the creator lifts the pen into frame on the first word and holds it still; takes: 5 takes of the whole line with 1 second of silence before and after, plus 2 silent takes holding the pen
Where to source it: 1. own footage: film it as above 2. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 3. stock: none, this must be the real thing 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. Runard or a colleague films it on a phone (free) 2. voice-over on a real close-up of the pen in a hand (free) 3. AI presenter (HeyGen) saying the line, only if Runard agrees (credits)
AI label: option 3 uses a realistic AI person or voice: label likely needed (EU AI Act Art. 50 from 2 Aug 2026, Meta AI labels). Final call: Runard
Save as: clips/l1-talk.mp4 (ad A, at least 1.3s)

[NEEDED CLIP #04 | 0:03.4-0:04.3 | Person typing on a laptop at a desk | 9:16 vertical, subject inside 4:5 | soft daylight from a window in front of the subject, no light behind it | purpose: MOMENT, shown while we hear "Even zitten bij het raam." (Sitting by the window for a moment.)]
How to film it: camera: phone at the subject's eye height, on a stand or held with both elbows in, back camera, vertical; distance: close enough that the subject fills the middle of the frame; movement: none: hold still and let the action happen; takes: 3 takes of at least 5 seconds
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md 2. own footage: film it as above 3. stock search: "Person typing on a laptop at a desk" 4. reuse: an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. another clip of the same subject from the client library, closer up (free) 2. film it with any phone in daylight (free) 3. a stock clip from the search terms (may cost money: ask Runard)
AI label: none from this card, no option uses AI. Final call: Runard
Save as: clips/l2-b.mp4 (ad A, at least 0.8s)

[NEEDED CLIP #05 | 0:04.3-0:05.9 | Close-up: a hand clicks the pen twice, then brushes the tip over a toenail | 9:16 vertical, subject inside 4:5 | soft daylight from a window beside the hand, plain light background, no hard shadows | purpose: DEMO: show the click and the brush on the nail clearly, so viewers see how it is used]
How to film it: camera: phone on a small stand at the height of the foot, back camera, vertical, focus locked on the pen tip; distance: about 20 cm: the pen and the nail fill the middle of the frame, the whole pen visible; movement: camera still; the hand clicks twice, waits one second, then brushes slowly over the nail; takes: 4 takes of about 6 seconds, plus 1 take of only the click, close to the phone for the sound
Where to source it: 1. client library: clients/supplend/assets/ and the folders in clients/supplend/links.md (look for a pen-on-nail demo) 2. own footage: film it as above with the real pen 3. stock search: none, it must be the real product 4. reuse: the pen shot of an earlier job of this client, only with Runard's OK for that clip
Fallback (free first): 1. the client's packshot video of the pen, held 2 seconds (free) 2. film only the click in a hand, without the nail (free) 3. AI product still of the pen on the nail, animated with Kling after Runard approves the still and the quote (credits)
AI label: option 3 shows the product made or changed by AI: label likely needed, and a claims risk if it looks better than the real product (EU AI Act Art. 50 from 2 Aug 2026, Meta AI labels). Final call: Runard
Save as: clips/l3-a.mp4 (ad A, at least 1.7s)
