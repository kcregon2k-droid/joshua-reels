---
name: sfv-edit
description: Edit a BlackHealthMaxxing short-form video (SFV) reel for Joshua Da Costa end to end, the way videos 1-4 were approved - source scan, cut list, word-synced captions, hook title, brand banner, right-lane overlays, emphasis zooms, B-roll, music shortlist and balance, render, strict QC, proxy, HD, covers, Drive. Use for any new "video N" in this repo, for client notes on a cut, or when asked how this series is edited.
---

# SFV editing playbook (BlackHealthMaxxing)

Learned from four approved videos and every client note on them. `CLAUDE.md` holds the hard rules. This file is the
**method**: the order of work, the judgement calls, and the mistakes not to repeat. The reusable code is `sfv/` (tested
against approved video 4: `tests/test_video4_regression.py`, `tests/smoke_video4.py`). Version history and the
lesson from each note: `references/client-feedback.md`.

## 0. Mindset
- The client's taste: **calm, premium, purposeful**. Every note so far has asked for *less*: no dissolves, no end fade,
  quieter music, smaller caption pop, ~15% fewer pop-ups, nothing over the face. When unsure, go subtler.
- Every number in a hand-off is **measured on the finished file**. Never write "should be". The QC report goes with every proxy.
- Each video must feel unique inside the template: its own music, title reveal, brand animation, 6-10 signature pieces.
- Stop after the proxy. Never move to HD, covers or Drive without the user's go-ahead.

## 1. Set up (about 5 min)
```bash
pip install faster-whisper opencv-python-headless==4.10.0.84   # 4.10: OpenCV 5 has no Haar face API
```
- Raw: `curl -sSL -o raw/videoN.mp4 "https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t"`
- Fonts (`fonts/`): plain `curl https://fonts.googleapis.com/css2?family=<Family>[:wght@900]` returns `.ttf` URLs.
  Tinos, Nunito (900), Inter Tight (900), Anton, Lora are used so far.
- SFX/music (`sfx/`): `https://assets.mixkit.co/active_storage/sfx/<id>/<id>-preview.mp3`, music `https://assets.mixkit.co/music/<id>/<id>.mp3`.
  Ids are in `sfv/audio.py:SFX_IDS`. Keystrokes: `template/make_keys.py`.
- B-roll: `bash broll/make_clean_broll.sh` (never the originals: they have burned-in text).
- Create `videos/videoN/project.json` (copy video 4's, empty `cuts`/`splices`/`break_after`) and set `work` to `workN`.

## 2. Read the source before deciding anything
```bash
python3 -m sfv.scan transcribe videos/videoN/project.json          # medium; small drops sentences
python3 -m sfv.scan repeats    videos/videoN/project.json          # restarts, doubled words, re-takes
python3 -m sfv.scan splices    videos/videoN/project.json          # hidden editor splices
python3 -m sfv.scan frozen     videos/videoN/project.json          # frozen / stuttered audio
python3 -m sfv.scan faces      videos/videoN/project.json          # face track + safe lanes
python3 -m sfv.scan recheck    videos/videoN/project.json 29.4-33   # large-v3 on low-confidence spans
```
- **Transcript**: read it in full, like a script. Fix mis-hearings in `fixes` (large-v3 settled "yep"→"yet", "MAX", "you", "when").
  Before an odd word goes into `fixes`, re-check it with large-v3.
- **Splices**: on video 4 the detector found all 30 verified joins and flagged 2 extras. Check each candidate by eye
  (export frames j-1 and j). A real splice is a one-frame pose jump. A fast gesture spreads over several frames.
- **Frozen audio**: a run of at least 100 ms at ~0.99 self-similarity is frozen. Held vowels peak at 0.87-0.94; leave those.
- **Faces**: he sits left of centre (padded box right edge ≲ 640 px). The overlay lane is x ≈ 650-1060. Note any lean
  (video 4 at 57 s) and any framing change (video 4 goes wider from 72.4 s).

## 3. The cut list (what to remove)
Cut: a repeated take (keep the last, complete one), a false start or restart ("yet because you struggle, … yet because you
struggle to go"), a doubled word ("because of because of"), a stumble ("to drive from here, from A to B" → "to drive from A to B"),
a breath before the first word (`head_trim`), and frozen audio.
Don't cut: natural pauses inside a thought, a held vowel, or anything that changes his meaning. If a stumble has no pause to
cut in, leave it as spoken and say so in the notes.

**Placement**: both edges of every cut must sit in silence (below -55 dB, ideally below -70 dB). Use `sfv.scan pauses` near each
proposed time. If the frame grid puts an edge on a word, move the *audio* cut by half a frame (`audio_shift: -0.5/30`). Picture
and sound stay locked because the 20 ms crossfade uses ±10 ms handles. Every join is a **plain cut**, including the editor's
own splices (client, 30 Nov). A cut that jumps straight out of silence into a word gets a 6 ms de-click fade-in (automatic).

Check after cutting: `P.total()` equals the cut-audio length to 0.1 ms, and every edge level is in silence (`audio.cut_edge_levels`).

## 4. Captions (rule 1)
`Captioner(P, style).timeline()` groups 2-3 words, never across a sentence or a pause over 0.3 s, and never wider than 860 px.
It snaps each group start to the measured voice onset. Add `break_after` entries wherever a phrase reads badly when split, e.g.
to keep "BlackHealthMaxxing" alone or to split before a list. Read the full caption list once, out loud.
- Font sizes differ between PIL and libass, so calibrate with `render.calibrate_ass_size` (Inter Tight Black 84 px → ASS 113).
- Chest y 1150. While the hook title holds the chest, captions sit at y 1340 and then rise into place.
- Approved styles: Tinos 96 / tracking -1.6 (videos 1-2), Lora Medium 90 (video 3), Inter Tight Black 84 word-pop / tracking -3 / gap 24
  (video 4, the user's reference). Pop 96→101.5→100%. The client cut the pop twice, from 72→110 to 92→103 to this.

## 5. Picture design
**Hook title** (first ~7 s): white rounded box, black Tinos, 3 lines, centred, soft drop shadow, box measured from the rendered
text. Each video gets its own reveal: typewriter (1), box unfolds and lines rise with a highlighter (3), box grows line by line,
words as spoken, marker under one word (4). Hold the title until the hook sentence ends. Client notes moved it twice: "through
'of their life'", "rise from 'and still'". Anchor the end to a word, never to a number of seconds.

**Brand moment** ("Welcome to BlackHealthMaxxing"): one word, `BlackHealthMaxxing`, across the top band. Visible pixels must stay
inside y 220-315, above the padded face box. Nunito Black / Anton ~70-86 px, cream #F8F8CF with an olive #48432E outline. Animate it
differently every time (letter drop, split-flap with gold double-x, ...), then add a light sweep and a dark-tone emoji. Captions stay
on the chest during the banner.

**Overlays** (right lane, x ≈ 650-1060): one idea per beat, about 15% fewer than feels natural. Never on every sentence, and none on
"lose fat, build muscle, live longer" (shown too often). Good pieces turn the line's *idea* into an object: a report card stamped A+,
a planner filled in as he lists, sticky-note excuses blown away, a balance scale, a DM composer typing the CTA keyword. Use dark
skin-tone emojis (💪🏿 ✊🏿 🏋🏿 🫶🏿 👶🏿). An emoji with no skin tone (🤔) gets recoloured (`dark_tone`). Fluent 3D icons are in `assets3d/`.
Every element has a subtle SFX ~20 dB under the voice. Anchor every time with `find(cs, P, word, after)`.
The last card stays to the final frame. Nothing fades out at the end.

**Camera**: 6% eased push-in, plus ~5 emphasis zooms (+7%, 0.55 s ramps, ~10-11% of runtime) on the punchiest lines. Each zoom is
centred on the median face of its window. Zooms enlarge the face, so overlays in a zoom window are where face QC fails. Plan the
lane margins for the zoomed face.

**B-roll**: only on a training or gym line, 1-2 cutaways of ~2-3 s, plain cut in and out. Voice and captions continue; no overlays
over the cutaway. Clip C (rack deadlift, sharp 4K) first; see `broll/README.md` for usable ranges.

## 6. Music
Shortlist ~5 Mixkit tracks in the client's lane: **mid-tempo (90-105 BPM) warm, smooth, bass-led hip-hop / lo-fi, steady level,
no drops**. They passed over the bright "motivational" options twice. Check each track's level every 2 s across its whole length
(no build-ups) and never reuse a track (used: 738, 281, 400, 282, 329). Offer listenable 30 s clips (or full proxies) at the same
loudness. `audio.music_bed` applies the house balance. Target: ~27 dB under the voice in speech, ~19-22 dB under his speaking
level in pauses. `trim` is the "music -10%" control.

## 7. Render → QC → proxy
`render.render(...)` does cut picture → camera → cutaway → overlays → libass captions, then H.264 CRF 17 + AAC 192k with the house
limiter (`level=disabled`). Use stills (`stills` in the video builds) for a quick look at every overlay, at its own time and at its
zoomed peak, before any full render.

QC (`sfv.qc.Report`) runs on the finished file and must pass every line:
| Rule | Pass |
|---|---|
| 1 captions | voice 0-60 ms after the caption after pauses (we land 20-40); 0 overlapping captions; 1-3 words |
| A/V | offset of master vs cut voice ≈ 0 ms (we get -1 ms) |
| 2 cuts | every join in a pause (< -40 dB, median ≈ -68); no dissolves; no end fade (last-frame change ≈ 0.4); no frozen audio |
| 3 face | **every 3rd final frame, visible pixels ≥ 20 px from the padded face box (+8% sides, +10% top, +15% bottom), 0 frames under**; report per zoom window |
| audio | -14 LUFS ±0.5, true peak ≤ -1 dBTP; music ~27 / ~19 dB under; SFX peaks ~20 dB under the voice |
| brand | banner visible y 220-315 |

If anything fails, fix and re-render. Never hand over a failing file. Then make the 360p proxy (`render.proxy`) and send it with
the QC lines and a short list of what is unique in this video.

## 8. After approval
1. HD master (same render, already CRF 17).
2. Two cover proxies: sharp **closed-mouth** frames in pauses (lowest mouth-dark score, then by eye). Text inside the 4:5 grid crop
   (y 285-1635), clear of the face box and the chest mic/emblem. Show each beside its grid crop. Pattern: `videos/video4/covers4.py`.
3. HD cover(s) of the pick (the user has chosen both before). No Instagram caption.
4. Drive: "Edited/Dec video N. <title>". The connector cannot take ~100 MB videos, so upload the covers and tell the user to
   upload the mp4 by hand.
5. Update `videos/videoN/notes.md` (decisions, QC numbers, version history) and `brief/status.md`, then commit and push.

## 9. Handling client notes
- Restate each note as a concrete change ("title holds through 'of their life' (7.30 s), fades by 7.60 s").
- If a note is about taste (music, density, pop, cuts), check whether it should become a series rule. If it should, update
  `CLAUDE.md` and `references/client-feedback.md` in the same commit, then apply it to earlier videos only if asked.
- Each new version: change only what was asked, re-run the full QC, and list the before and after numbers.
