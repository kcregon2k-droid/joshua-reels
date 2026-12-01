# Joshua Da Costa — Black Health Maxing reels

Instagram Reels for Joshua Da Costa (UK health coach and personal trainer, formerly "The Black Body Coach"),
series **BlackHealthMaxxing** (client spelling: ONE word, double x; never "Black Health Maxing"): helping Black men and women lose fat, build muscle and live longer.
Footage arrives as rough-cut 1080x1920 30 fps talking-head clips in the client's Google Drive folder.

## Session layout
- This repo's main session is the series parent. Each video gets its own **child session** under it.
- Heavy media (raw footage, renders, fonts, SFX) stays out of git; work in `/home/user/joshua-reels/{raw,work,fonts,sfx}`.

## House rules (non-negotiable, verify on the finished file, report the numbers)
1. **Audio and captions perfectly synced.** Word timestamps from faster-whisper *medium* (small drops sentences),
   caption starts snapped to measured voice onsets, words revealed as spoken. Target 0–60 ms after a pause.
2. **Cuts, not fades (client: Joshua, 30 Nov).** Joins between his messages (removed stumbles, repeats, source splices)
   are plain CUTS, with no dissolves, xfades or frame blends. Cut in natural pauses. Keep an inaudible 20 ms audio crossfade at each
   join (click prevention only), with video segments exact and audio extended 10 ms either side so A/V stays locked
   (verify ~0 ms). **No fade at the end**, video or audio; the video ends on its last frame (≤20 ms audio declick OK).
   B-roll cutaways also cut in and out. Still no flash frames or accidental jumps: scan sources for hidden splices
   and frozen audio (unnaturally steady pitch) and cut them out cleanly.
3. **Captions and overlays never cover the face — STRICT, zero tolerance (client re-emphasised).** Track the face on the
   FINAL rendered frames (after push-in, emphasis zooms and B-roll) every 3rd frame, and measure the visible pixels
   (alpha > 0.25, including shadows/outlines) of every caption, title, banner, pill, emoji and logo against a padded face
   box (+8% sides, +10% top for hair, +15% bottom for beard). Required: **≥ 20 px clearance on every checked frame, 0 overlap
   frames.** Zooms enlarge the face, so re-check every zoom window; if anything comes closer than 20 px, move/shrink the
   overlay or shorten/re-centre the zoom and re-render. Never deliver a file that fails this; report the minimum in QC.
4. **Music is reduced in volume, balanced, and never overwhelms the main audio** (client house rule, set in the video 2 session).
   Measure it: ~27 dB under the voice while he speaks, ~19 dB under his speaking level in pauses (see Template → music balance).
- Loudness: about -14 LUFS integrated, true peak at or below -1 dB (alimiter `level=disabled`).

## Client taste (learned from their choices — use it to shortlist)
- **Music:** picks so far — video 1: Mixkit 281 "Complicated" (smooth hip-hop groove, ~103 BPM, very steady level);
  video 2: Mixkit 400 "C.B.P.D" (warm, bass-led hip-hop, ~96 BPM, steady). Both times the brighter/faster "motivational"
  options were passed over. Shortlist **mid-tempo (≈90–105 BPM) chill / lo-fi hip-hop grooves: warm, smooth, low dynamics,
  no big drops or busy leads**. Still give ~5 options, mostly in this lane, and never reuse a track another video already uses.
- **Animation density:** on video 2 the client asked for ~15% fewer emoji/text pop-ups. Keep overlays purposeful — one idea per
  beat, nothing on every sentence.

## B-roll (Joshua training footage)
See `broll/README.md`. Clean clips are rebuilt with `broll/make_clean_broll.sh` (burned-in text cropped out; never use
the originals). Use B-roll **only where it is a must** (training/gym lines), 1–2 short cutaways per video, cut
straight in and out (no dissolves), voice continuous, captions kept.

## Template (approved on video 1)
- Slow 6% eased push-in. **Emphasis zooms in and out (client liked video 3's — use on video 4 onwards):** +7% scale, 0.55 s
  ease-in/ease-out ramps, centred on the median tracked face of the window (steady centre, no drift), on ~5 punchy lines
  (~10% of runtime), stacked on top of the push-in. Reference: `videos/video3/build_v3.py` (`zoom_windows`, `camera`).
  Pick each video's own lines; overlays during a zoom must still pass rule 3 on the zoomed frames.
- Hook title: white rounded box, black Tinos serif, 3 lines, soft drop shadow.
- Captions: Tinos 96 px white with soft shadow, tracking -1.6, **2–3 words per caption**, centred on the chest
  (y≈1150), dropping to y≈1340 while the title or brand reveal holds the chest.
- Overlays on the right side (x≈640–960), never over the face: emoji pops, "emoji + text" white pills,
  cream #F8F8CF text with olive #48432E outline stickers. **Dark skin-tone emojis** (💪🏿 ✊🏿 🏋🏿 🫶🏿 👶🏿).
- Brand moment on "Welcome to BlackHealthMaxxing": the brand shown as **one word, `BlackHealthMaxxing`, across the TOP of the
  frame** (inside y≈220–315, above the padded face box; Nunito Black ~86 px, cream with olive outline). Each video animates it
  its own way. Spoken "Black Health Maxing" is merged into ONE caption token `BlackHealthMaxxing`. Covers/tags use the same spelling.
- Subtle Mixkit SFX on every element (about 20 dB under the voice).
- **Music balance (client rule: music must never overwhelm the voice):** loudnorm the track to -14, EQ dips -6 dB @1.8 kHz and
  -5 dB @3.5 kHz, base gain -16 dB, duck a further 8 dB while he speaks. Measured target: ~27 dB under the voice during speech,
  ~19 dB under his speaking level in pauses. Offer the client several tracks as listenable 30 s clips (same loudness) to choose from.
- Title box is measured from the rendered text (libass) so it hugs it evenly; title lines centre-aligned; soft drop shadow.
- Captions fade/rise into place whenever their position changes (e.g. moving up to the chest).
- **Every video must feel unique** inside the template: its own music track, title reveal, signature animations.

## Delivery workflow (every video)
1. 360p proxy for review, then stop.
2. HD master after approval.
3. Cover proxies (2 options): a sharp **closed-mouth** frame, text kept inside the 4:5 profile-grid crop (y 285–1635),
   clear of the face and the chest emblem; show each next to its grid crop.
4. HD cover of the chosen option. The Instagram caption is NOT needed (Joshua writes his own).
5. Upload the HD video/cover to the client's Drive folder "Edited/Dec video N. <title>" when asked.

## How to edit (playbook + shared code)
- **Playbook:** `.claude/skills/sfv-edit/SKILL.md` (order of work, judgement calls, QC table) and
  `.claude/skills/sfv-edit/references/client-feedback.md` (every client note → the rule it became). Read both before a new video.
- **Shared code:** `sfv/` (project cut map, `python3 -m sfv.scan …` source analysis, captions, audio/music balance, camera,
  render, house-rule QC). Each video only needs `videos/videoN/project.json` + its own overlays. Verified against approved
  video 4: `python3 tests/test_video4_regression.py` (identical cut audio and captions) and `tests/smoke_video4.py` (render + full QC).

## Template code
`template/` holds the video-1 pipeline (`build5.py` is the latest approved build; logo PNGs for the AI tiles): `build.py` (timing helpers), `build2.py` (2–3 word caption grouping),
`build4.py` (full build: cuts, splice repair, title, captions, overlays, SFX, music, render), `qc4.py` (house-rule checks),
`test4.py` (still previews), `make_keys.py` (keystroke SFX). Times, files and overlays inside are video-1 specific.
