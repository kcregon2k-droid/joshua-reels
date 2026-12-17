---
name: debt-doctor-reel
description: Build a Debt Doctor Podcast (Bill Bymel) Instagram reel from a cutout of a raw 16:9 gallery-view podcast episode, matching the client's reference reel exactly (split/full punch-ins, stock cutaways, 2-3 word Inter captions, hook pill, logo, glitch into the sample end card, no music). Use for any Debt Doctor cutout, 360p proxy, HD master or QC.
---

# Debt Doctor reel pipeline

Client: Bill Bymel, "The Debt Doctor Podcast". **Not** Joshua Da Costa: none of the BlackHealthMaxxing rules apply
(no music, no emoji, no Tinos/Nunito, no push-in or emphasis zooms). The single source of truth for the look is
`debtdoctor/style.md` (measured from `The Debt Doctor Reel Sample.mp4`). **Match the reference; add nothing it doesn't have.**

User's bar: "No out of sync caption, no weird frames, no shit SFX, just match the reference." and (17 Dec)
"The caption, b-roll, font everything needs to match."

## 0. Setup (fresh container)
```bash
pip install -q faster-whisper "opencv-python-headless<5" onnxruntime
mkdir -p raw/debtdoctor work/debtdoctor/stock deliver/debtdoctor
# Drive files over 10 MB: the connector can't fetch them; use the direct link (it works through the proxy)
curl -L -o raw/debtdoctor/v2_raw.mp4 "https://drive.usercontent.google.com/download?id=1hAUu87h98niPxQx-HaUn0IX5Q4Q7kF_9&export=download&confirm=t"
curl -L -o raw/debtdoctor/sample.mp4 "https://drive.usercontent.google.com/download?id=1GQX8EG644yYXZF0AGqw4M48F_3PdG5Wb&export=download&confirm=t"
```
Stock: Mixkit, `https://assets.mixkit.co/videos/{id}/{id}-1080.mp4` into `work/debtdoctor/stock/m{id}.mp4`. Find ids on the
tag pages `https://mixkit.co/free-stock-video/<tag>/` (the search parameter is ignored). **Licence check, every clip:** open its
page and require the copyrightNotice to read Free (`curl -sL <page> | grep -o 'copyrightNotice":"[^"]*'`; the page may show just
`"Free"` or `"Mixkit Stock Video Free License"`).
Items marked "Mixkit Restricted License" (typically the 720p-only ones) are NOT cleared for this client's promo reels: never use them.
Fonts: Inter Display at `/usr/share/fonts/opentype/inter/InterDisplay-*.otf`. Logo: `debtdoctor/assets/logo.png`.

## Reference look (measured 17 Dec, frame by frame; the engine implements all of it, don't override)
- **Captions: Inter Display ExtraBold** (glyph fit vs the reference: IoU 0.825; Bold 0.805 is visibly too thin), 98 px,
  tracking -0.04 em, soft shadow, host white / guest gold. Captions swap instantly (no pop/scale animation).
  Hook pill text: Inter Display **Bold**, tracking -0.02. Logo has no shadow (matches the reference).
- **Intro**: frame 0 black with the logo as glitch strips; logo resolves by 0.17 s; pill opens from a thin line with
  horizontal motion blur (0.27 s); the first caption fades up over one frame. Pill blurs out at ~4.4 s.
- **Transitions** (`lib/fx.py`, applied to picture + captions + pill; the logo stays crisp except in the wash):
  the reference uses `wash` (milky flash, 2.6 s), `ghost` (RGB double exposure, 15.8 s) and `prism` (vertical rainbow
  streaks, one clean flicker frame, rainbow haze, chromatic blur settle, 31.0 s) on its first three split/full switches,
  hard cuts after that. The engine assigns them automatically in that order (`auto_trans`); override per section with
  `"trans": "wash|ghost|prism|settle|hard"`. B-roll entry gets a 2-frame `settle` zoom; B-roll exit and B-roll-to-B-roll are hard.
  The end card is entered with the same prism (rainbow frame last) plus a cool haze on the card's first frames.
- **B-roll**: bright, warm, polished, people in real finance / real-estate situations, *literal* to the spoken line
  (reference: bank counter queue on "regulated entity/bank", lender handing over a loan document on "private lenders").
  2.5-3 s each, often two back to back, centre-crop on the subject. Never dark, moody, empty or creepy shots.

## 1. Cutout
Pick 45-60 s self-contained stories from `debtdoctor/v2_words.json` (full-episode medium transcript).
Candidates live in `debtdoctor/video2/cutouts.json`. Show 360p previews (`render_cutouts.py`) and let the user pick.

## 2. Words (sync is non-negotiable)
1. `python3 debtdoctor/transcribe.py <clip.wav> out.json large-v3`. Run it on the clip. medium misses words, and large-v3 timing is better.
2. Hand-correct the text into `videoN/X_text.txt`. Resolve disputed words by alignment score and by mic loudness:
   Bill's mic is ~20 dB quieter than the guest's. Hook a "Yeah"/"So true" to the right speaker by level.
3. `python3 debtdoctor/align.py X_words_in.json SRC T0 T1 videoN/X_words.json` forced-aligns the text (wav2vec2 CTC, 20 ms).
   Validate against true onsets after silences (target mean < +40 ms, max < 90 ms).
The source has a noise gate, so pauses are digital silence. That makes onsets easy to measure; use it.
The engine snaps each caption start to the real voice onset (forward if the aligned start is in silence, back up to
0.25 s if the aligner placed it late), never across the previous word. It uses the quiet run nearest the word that follows the
previous word, ignores breaths (a further >= 40 ms silence before the aligned word keeps the aligned time), and judges
Bill's quiet mic after the `gain_spans` lift. If the aligner put a word on a breath, fix it with
`word_times: [[src_s, "word", new_src_s]]`. Thresholds on the SOURCE envelope are -65 dB
quiet / -55 dB voice (`onset_quiet_db`, `onset_voice_db`): the guest mic can sit at -45 dB, so -50 would call him silent.

## 3. Views and splices
- `python3 debtdoctor/scan_views.py SRC T0 T1 work/debtdoctor/X_scan.json 12` classifies each frame as gallery
  (host left / guest right) or solo, and finds faces. The gallery tile is the centre 960 px of the solo frame (tx = 480).
  build_reel crops in camera coordinates, so view switches don't jump.
- **Scan for hidden source splices** (podcast editor cuts inside gallery view): mean abs diff per tile, frame to frame.
  A spike in both tiles at once is a splice. Put a layout boundary (cut to stock / split / full) exactly ON that frame,
  never 1-2 frames before it. (Clip A: splice at frame 7972 = 332.167 s.)

## 4. Config `videoN/X.json` (see `video2/A.json`)
- `segments`: kept source spans. Cut only in digital silence (verify -70 to -120 dB at each cut point). Trims hide
  pauses, stumbles and repeats. Plain cuts. Joins should fall under a layout change where possible.
- `layout`: alternate as the reference does: open on **split** (guest top, host bottom, white seam), keep split until the
  hook pill has gone, then **full** punch-in, short **cut** stock cutaways (1.5-4 s, straight cut in and out), split again
  every 10-15 s, and end on split. Full-frame framing is fitted automatically per section (face 0.26-0.42 of frame
  height, centre ~38 %) against every tracked face position, so the chin clears the caption and the brow clears the
  logo. Stray detections (bill portraits, posters, hands) are dropped before fitting. When the camera itself makes 1318
  unreachable (a guest who sits low in a full-height solo crop), the engine lowers THAT section's captions by the
  measured shortfall only (`info: captions lowered N px`, capped by `max_cap_drop` 120) and nudges the face right off
  the logo if needed. A build warning `full section N: overlay clearance short` means the shot can't be framed cleanly
  even so: shorten the full section or switch to split/B-roll there. Never ship with that warning.
  The fit keeps a 65 px margin (`cap_clear`) so QC's 40 px holds on leans between scan samples. Don't set clip-wide
  `cap_top`/`full_cap_top`/`logo_box`: they move every caption off the reference position. Per-section overrides:
  `face_frac`, `face_y`, `dx`, `trans`; splits: `split_top_face_frac/_y`, `top_dx`, `split_bot_face_frac/_y`.
  A solo-view span can still be a split with `bottom_from: <src time>` (listener panel borrowed from a gallery span
  where the other person is silently listening; it advances in real time).
- Stock windows must not show a face/portrait in the caption band (Haar flags a $100-bill Franklin) and must not
  strobe (fast bill-counting flips read as hard cuts in QC). People-in-finance shots, calm motion, like the reference.
- `hook`: `{"text": "...", "until": ~4.4, "blur": 0.4}`. Title Case, ≤ 5 words. It must only appear while in split.
- `speaker_overrides` / `gain_spans` lift Bill's lines (+18 dB) so both voices sit level.
- `endcard`: sample 64.733-69.636 reused as is (prism transition into it is automatic).

## 5. Build and QC
```bash
python3 debtdoctor/build_reel.py debtdoctor/videoN/X.json deliver/debtdoctor/DebtDoctor_X_proxy_360p.mp4 --height 640 --qc work/debtdoctor/X_qc.json
python3 debtdoctor/qc_reel.py deliver/debtdoctor/DebtDoctor_X_proxy_360p.mp4 work/debtdoctor/X_qc.json debtdoctor/videoN/X.json
```
QC must pass before anything is sent. Report the numbers:
- caption start vs voice onset after pauses: median ≈ 0, every one within -40…+80 ms; no caption < 0.2 s
- no unexpected hard changes, no flash frames, joins hidden or inaudible (designed transition frames are exempt)
- -14 LUFS integrated, **true peak ≤ -1 dBTP on the final AAC file** (limiter runs 4x oversampled at 0.75; if a
  transient still overs, lower the limit; never leave it)
- face clearance, **reference standard** (raw face box, measured from the sample's own shots): caption ≥ 40 px below the
  chin, pill ≥ 20 px, logo ≥ 10 px (the reference rests the logo on the hair just above the brow). PASS required, every
  checked frame. The padded-box line is printed for info only (it's Joshua's house rule, stricter than this reference).
- A/V length difference < 1 frame
Also eyeball stills at every section boundary (`--frames t1,t2,...`).

## 6. Delivery
360p proxy, then stop for review. HD master: `--height 1920`, crf ~16. Then covers (2 options, closed mouth).
Then a Drive upload when asked. Commit code and configs; media stays out of git.

## Client overrides (17 Dec, after the clip A review; these win over the reference)
- Captions: Inter Display ExtraBold + thin black stroke + deeper offset drop shadow on top of the reference halo
  (`lib/text.py` STYLE). Captions hold through pauses (`cap_hold` 2.5 s) and change exactly ON every picture change
  (source join or layout switch); the next caption appears on the cut when its word follows within `cap_pull` 0.6 s.
  Captions clear only at LAYOUT cuts (a join under B-roll is invisible). QC prints `Caption coverage` (target 99%+)
  and `dead air after the cut ... trim it`: trim those pauses. Mid-speech starts are snapped by refine_mid().
- Transitions (client, round 6: "exact transitions and SFX like the reference"): reference set on split<->full
  (`auto_trans` wash/ghost/prism) and into the end card, `soft` on B-roll in/out and every other cut
  = `trans_style: mixed` (A.json is the template; default `soft` = soft everywhere). SFX keyed per transition kind (`sfx` map). Music bed: `music` block (music_bed.py makes a bar-aligned bed; ducked under the voice).
  End card: original CTA from debtdoctor/cta/ (render_cta.py -> work/debtdoctor/cta/X_cta.mov). Clip A's A.json is
  the template for all of these keys.
- Framing: split speaker auto-centred (zooms in up to +0.10 while keeping the logo clear); full shots judged by where
  the face actually lands, so a guest who sits low gets a tighter crop at the ~38 % line (pushes wall signs out from
  behind the logo). A soft shade sits behind the logo (`logo_shade` 0.32).
- B-roll: MALE-ONLY people actually doing the work, literal to the line; Free licence only.
- End card: original CTA card, not the sample's. Liquid-glass card (debtdoctor/cta/cta.html, A round 10), no light
  sweeps, no blurred-frame background, no dip to black; into it use `end_trans: soft_end` (the client dislikes the
  rainbow prism; when softening one split<->full switch, set the next ones explicitly because auto_trans shifts prism on).

## Client standards (17 Dec, later rounds; these win over the section above)
- SFX STANDARD (client on clip F: "I like the SFXs used here, this will be the standard"): REGULAR sounds, not soft
  or filtered ones. `debtdoctor/assets/sfx/whoosh_regular.wav` (gain -21, offset -0.24, on layout changes) plus
  `camera_shutter.wav` (shutter click ONLY, no button press; gain -15, offset -0.065, on B-roll entries; client, A round 12), about 18 dB under the voice, on ~30% of transitions
  (5 of 14-16), never into the end card. Template: F.json @ claude/debtdoctor-ep2-F 418335e. The soft whoosh/camera
  sounds were rejected.
- First caption always starts with a capital letter (word_fixes if Whisper gives lowercase); otherwise small words
  ("because", "but", "and") stay lowercase mid-sentence.
- Slow zooms: layout `zoom: [z0, z1]` (>= 1.0, eased) on some full shots and B-roll; full shots anchor at the face top
  by default (keeps the logo clear); re-run face clearance after adding zooms.
- Music: ducked bed, audible but never over the voice (A -13 dB, F -18 dB on its own track); each clip may have its own track.
- Caption hold: never hold a caption across the other speaker's line in the other panel (client on F 0:02: reads as
  clutter); clear it in the pause instead (F uses `cap_hold` 2.0). A real pause may stay empty (coverage 99% is fine).
- Ending: the engine pads the voice before loudnorm and trims by sample count; check the last word ends whole and A/V <= 10 ms.
