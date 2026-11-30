# Joshua Da Costa — Black Health Maxing reels

Instagram Reels for Joshua Da Costa (UK health coach and personal trainer, formerly "The Black Body Coach"),
series "Black Health Maxing": helping Black men and women lose fat, build muscle and live longer.
Footage arrives as rough-cut 1080x1920 30 fps talking-head clips in the client's Google Drive folder.

## Session layout
- This repo's main session is the series parent. Each video gets its own **child session** under it.
- Heavy media (raw footage, renders, fonts, SFX) stays out of git; work in `/home/user/joshua-reels/{raw,work,fonts,sfx}`.

## House rules (non-negotiable, verify on the finished file, report the numbers)
1. **Audio and captions perfectly synced.** Word timestamps from faster-whisper *medium* (small drops sentences),
   caption starts snapped to measured voice onsets, words revealed as spoken. Target 0–60 ms after a pause.
2. **No sudden frame changes.** No hard jump cuts or flash frames. Cuts go in pauses with a 20 ms audio crossfade and
   a 4–8 frame dissolve. Scan sources for hidden splices (frame-diff spikes) and frozen audio (unnaturally steady pitch).
3. **Captions and overlays never cover the face.** Track the face every 3rd frame and measure the visible pixels of
   every overlay, title and caption against a padded face box.
- Loudness: about -14 LUFS integrated, true peak at or below -1 dB (alimiter `level=disabled`).

## Template (approved on video 1)
- Slow 6% eased push-in. Hook title: white rounded box, black Tinos serif, 3 lines, soft drop shadow.
- Captions: Tinos 96 px white with soft shadow, tracking -1.6, **2–3 words per caption**, centred on the chest
  (y≈1150), dropping to y≈1340 while the title or brand reveal holds the chest.
- Overlays on the right side (x≈640–960), never over the face: emoji pops, "emoji + text" white pills,
  cream #F8F8CF text with olive #48432E outline stickers. **Dark skin-tone emojis** (💪🏿 ✊🏿 🏋🏿 🫶🏿 👶🏿).
- Brand moment on "Welcome to Black Health Maxing".
- Subtle Mixkit SFX on every element (about 20 dB under the voice), Mixkit music bed ducked about 5 dB under speech.
- **Every video must feel unique** inside the template: its own music track, title reveal, signature animations.

## Delivery workflow (every video)
1. 360p proxy for review, then stop.
2. HD master after approval.
3. Cover proxy.
4. HD cover + Instagram caption (hook, 2–4 short lines, comment-keyword CTA, 3–5 hashtags; UK audience).

## Template code
`template/` holds the video-1 pipeline: `build.py` (timing helpers), `build2.py` (2–3 word caption grouping),
`build4.py` (full build: cuts, splice repair, title, captions, overlays, SFX, music, render), `qc4.py` (house-rule checks),
`test4.py` (still previews), `make_keys.py` (keystroke SFX). Times, files and overlays inside are video-1 specific.
