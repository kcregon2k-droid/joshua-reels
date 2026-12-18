---
name: debt-doctor-reel
description: Build a Debt Doctor Podcast (Bill Bymel) Instagram reel from a cutout of a raw 16:9 gallery-view podcast episode, in the client-approved look (split/full punch-ins with slow zooms, literal male-only stock cutaways, 2-3 word Inter captions with stroke, hook pill, logo, soft transitions, regular whoosh + shutter SFX, ducked music bed, liquid-glass CTA end card). Use for any Debt Doctor cutout, 360p proxy, HD master, cover or QC, and for directing per-clip child sessions.
---

# Debt Doctor reel pipeline

Client: Bill Bymel, "The Debt Doctor Podcast". **Not** Joshua Da Costa: none of the BlackHealthMaxxing rules apply
(no emoji, no Tinos/Nunito, no BlackHealthMaxxing brand). The reference reel (`The Debt Doctor Reel Sample.mp4`,
measured in `debtdoctor/style.md`) set the base look; the client's review rounds on clips A and F (17 Dec) changed parts
of it. **Where this file's "Approved look" says otherwise, it wins over the reference.**

User's bar: "No out of sync caption, no weird frames, no shit SFX, just match the reference." / "The caption, b-roll,
font everything needs to match." / "Focus on the text, frames and b-rolls." Deliver same day when asked.

**Approved templates (HD-approved 17 Dec, "I approve both"):** clip A = `debtdoctor/video2/A.json` @
`claude/debtdoctor-ep2-A` bc69a52; clip F = `debtdoctor/video2/F.json` @ `claude/debtdoctor-ep2-F` (after the
camera_shutter swap). Copy their keys for every new clip. Engine = `claude/festive-mayer-875ot4` (director branch).

## 0. Setup (fresh container)
```bash
pip install -q faster-whisper "opencv-python-headless<5" onnxruntime
mkdir -p raw/debtdoctor work/debtdoctor/stock work/debtdoctor/cta deliver/debtdoctor
# Drive files over 10 MB: the connector can't fetch them; use the direct link (it works through the proxy)
curl -L -o raw/debtdoctor/v2_raw.mp4 "https://drive.usercontent.google.com/download?id=1hAUu87h98niPxQx-HaUn0IX5Q4Q7kF_9&export=download&confirm=t"
curl -L -o raw/debtdoctor/sample.mp4 "https://drive.usercontent.google.com/download?id=1GQX8EG644yYXZF0AGqw4M48F_3PdG5Wb&export=download&confirm=t"
```
- Stock: Mixkit, `https://assets.mixkit.co/videos/{id}/{id}-1080.mp4` into `work/debtdoctor/stock/m{id}.mp4`. Find ids on
  tag pages `https://mixkit.co/free-stock-video/<tag>/` (the search parameter is ignored). **Licence check, every clip:**
  `curl -sL <page> | grep -o 'copyrightNotice":"[^"]*'` must read Free (`"Free"` or `"Mixkit Stock Video Free License"`).
  "Mixkit Restricted License" items (often 720p-only) are never allowed. Pages can rate-limit (429): wait and retry.
- Small shared assets live in git under `debtdoctor/assets/` (SFX, Anton font, Bill portrait, logo, CTA backgrounds;
  see `README_assets.md`). Fonts: Inter Display at `/usr/share/fonts/opentype/inter/InterDisplay-*.otf`.
- Music: the client supplies the track (attached in the session or in the Drive folder). pixabay.com is blocked here
  (403), so never promise to fetch a Pixabay track; ask the user to attach it.

## Approved look (what every clip must have)
**Captions** (`lib/text.py` STYLE, `caption_style` in config): Inter Display ExtraBold 98 px, tracking -0.04 em, host
white / guest gold, thin dark stroke (0.035, [12,10,8], alpha 0.9) under the fill plus a deeper offset drop shadow
(shadow_alpha 1.6, sigma 0.1, offset 0.05) on top of the reference halo. 2-3 words, instant swaps (no pop).
- Starts snapped to the measured voice onset; mid-speech starts snapped by refine_mid().
- Captions hold through pauses (`cap_hold` 2.0-2.5 s) and change exactly ON every picture change; the next caption is
  pulled onto a cut when its word follows within `cap_pull` (0.15 on A). They clear only at LAYOUT cuts.
- **Never hold a caption across the other speaker's line** in the other panel (client: clutter). Clear it in the
  pause (F uses `cap_hold` 2.0). An empty real pause is fine (coverage 99%).
- First caption always starts with a capital letter (`word_fixes` if Whisper gives lowercase). Mid-sentence small
  words ("because", "but", "and", "at", "take") stay lowercase. Questions keep their "?" (word_fix with a trailing
  zero-width space; the engine strips end punctuation otherwise).
- A listener's audible reaction ("So true", Bill's echo) gets its own white caption in his panel (`speaker_overrides`).
- Disputed words: alignment score + all Whisper passes, then ask the user (they chose "whether" over "like" on F 0:33).

**Hook pill**: Title Case, ≤ 5 words, Inter Display Bold, only while in split, gone (blur 0.4) BEFORE the first B-roll cut.

**Framing**: open on split (guest top, host bottom, white seam), full punch-ins, short stock cutaways, split again
every 10-15 s, end on split. Split speaker auto-centred (zoom up to +0.10, logo kept clear); full shots fitted by
where the face actually lands (~38 % line). Soft logo shade (`logo_shade` 0.32). See section 4 for the knobs.
**Slow zooms** (client asked): layout `"zoom": [z0, z1]` (≥ 1.0, smoothstep over the section) on ~5-9 full shots and
some B-roll, 1.05-1.08. Full shots scale about the face TOP by default (face grows away from the logo; the
face-centre anchor failed logo clearance on A); `"zoom_anchor": "face"` is opt-in. B-roll scales about
`zoom_cx`/`zoom_cy` (0.5/0.45). Re-run face clearance after adding zooms.

**Transitions**: `trans_style: "mixed"` (soft on cuts and B-roll in/out, wash/ghost on split<->full). The client
dislikes the rainbow **prism**: set split<->full switches explicitly (`"trans": "soft"` / wash / ghost) because
`auto_trans` moves prism onto the next switch when you soften one, and use `"end_trans": "soft_end"` into the end card.

**B-roll**: MALE-ONLY, people visibly doing the work the line describes (builders reviewing plans, a site manager on the
phone, men passing deal papers, a man pointing at an income statement), literal to the spoken line, 2.5-3 s, bright and
polished. Free licence only. A man must be recognisable in the 9:16 crop: a slim arm with a bracelet reads as a woman
(m42650 was rejected for that). No faces/portraits in the caption band (a $100 bill's Franklin trips QC), no strobe.

**SFX standard** (client on F: "I like the SFXs used here, this will be the standard"): REGULAR, unfiltered sounds on
~30 % of transitions (5 of 14-16), about 18 dB under the voice, NONE into the end card:
- `debtdoctor/assets/sfx/whoosh_regular.wav`, gain -21, offset -0.24 → on layout changes (split<->full)
- `debtdoctor/assets/sfx/camera_shutter.wav` (shutter click only, NO button press), gain -15, offset -0.065 → on B-roll entries
Config: `"sfx": {"events": [[t_out_s + offset, path, gain_db], ...]}`. Rejected: soft/filtered whooshes and camera
sounds, and the old camera_click.wav with its button press.

**Music**: client-supplied track per clip (A and F use different tracks). `music_bed.py` cuts a bar-aligned bed to the
clip length; config `"music": {"src", "start", "gain_db", "duck_threshold": 0.02, "duck_ratio": 6}`. Audible but never
over the voice: A -13 dB ("a little louder, not overwhelming"), F -18 dB.

**End card**: original liquid-glass CTA card (`debtdoctor/cta/cta.html` → `render_cta.py` → `work/debtdoctor/cta/X_cta.mov`,
or `python3 debtdoctor/cta/make_cta.py debtdoctor/videoN/X.json`): navy, frosted glass panel, no light sweeps / sheen,
no blurred-frame background, no dip to black, silent (`--sfx on` only if asked). Config
`"endcard": {"src": "work/debtdoctor/cta/X_cta.mov", "from": 0, "to": 4.9167}`. F's variant: `video2/F_cta_glass.*`.

**Ending**: video ends on its last frame; `end_fade` 0.04 audio declick only. The engine pads the voice before loudnorm
and trims voice and end-card audio by sample count, and muxes with an exact `-t`. Check the last word ends whole.

## 1. Cutout
Pick 45-60 s self-contained stories from `debtdoctor/v2_words.json` (full-episode medium transcript).
Candidates live in `debtdoctor/video2/cutouts.json` (A 290.95-342.75, B, C, D, F 1130.80-1189.75, G, H; E retired).
Show 360p previews (`render_cutouts.py`) and let the user pick.

## 2. Words (sync is non-negotiable)
1. `python3 debtdoctor/transcribe.py <clip.wav> out.json large-v3`. Run it on the clip. medium misses words, and large-v3 timing is better.
2. Hand-correct the text into `videoN/X_text.txt`. Resolve disputed words by alignment score and by mic loudness:
   Bill's mic is ~9-20 dB quieter than the guest's. Hook a "Yeah"/"So true" to the right speaker by level.
3. `python3 debtdoctor/align.py X_words_in.json SRC T0 T1 videoN/X_words.json` forced-aligns the text (wav2vec2 CTC, 20 ms;
   optional `say` field = spoken form used for alignment only). Validate against true onsets after silences.
The source has a noise gate, so pauses are digital silence; onsets are easy to measure. The engine snaps each caption
start to the real voice onset (back-snap after a ≥ 9-frame gap; the breath guard applies only when the earlier sound is
> 15 dB below the word), never across the previous word. Fix a word placed on a breath with
`word_times: [[src_s, "word", new_src_s]]`. Thresholds: `onset_quiet_db` -65, `onset_voice_db` -55.

## 3. Views and splices
- `python3 debtdoctor/scan_views.py SRC T0 T1 work/debtdoctor/X_scan.json 12` classifies each frame as gallery
  (host left / guest right) or solo, and finds faces. Gallery tile = centre 960 px of the solo frame (tx = 480).
- **Scan for hidden source splices**: mean abs diff per tile, frame to frame; a spike in both tiles at once is a
  splice. Put a layout boundary exactly ON that frame. (Clip A: splice at frame 7972 = 332.167 s.)

## 4. Config `videoN/X.json` (copy A.json / F.json)
- `segments`: kept source spans. Cut only in digital silence (verify -70 to -120 dB at each cut), keeping consonant
  releases (F: the final "t" of "point" sits ~40 ms after the envelope seems to end). Trim pauses, stumbles, repeats,
  filler ("you know", stray "And"/"you") and dead air the QC flags (`dead air after the cut ... trim it`).
- `layout`: sections with `mode` split / full / cut (stock: `clip`, `ss`, `cx`). Per-section knobs: `face_frac`,
  `face_y`, `dx`, `trans`, `zoom`, `zoom_anchor`, `zoom_cx/_cy`; splits: `split_top_face_frac/_y`, `top_dx`,
  `split_bot_face_frac/_y`, `bottom_from: <src time>` (borrow a listener panel from a gallery span).
  Full-shot fitting is automatic (65 px `cap_clear`, outlier faces dropped, per-section caption drop when the camera
  makes the line unreachable, capped by `max_cap_drop`). A warning `full section N: overlay clearance short` must
  never ship: shorten that section or switch it to split/B-roll. Don't set clip-wide `cap_top`/`logo_box`.
- `hook`, `speaker_overrides`, `gain_spans` (lift Bill's lines so both voices sit level), `word_fixes`, `word_times`.
- `caption_style`, `cap_hold`, `cap_pull`, `trans_style`, `end_trans`, `sfx`, `music`, `endcard`, `end_fade`: as above.

## 5. Build and QC
```bash
python3 debtdoctor/build_reel.py debtdoctor/videoN/X.json deliver/debtdoctor/DebtDoctor_X_proxy_360p.mp4 --height 640 --qc work/debtdoctor/X_qc.json
python3 debtdoctor/qc_reel.py deliver/debtdoctor/DebtDoctor_X_proxy_360p.mp4 work/debtdoctor/X_qc.json debtdoctor/videoN/X.json
```
QC must pass before anything is sent. Report the numbers:
- build `warnings: []`
- caption start vs voice onset after pauses (measured on the voice stem): median ≈ 0, all within -40…+60 ms;
  full word audit ≥ 90 % within 60 ms; no caption < 0.2 s; captions on a cut are counted separately
- caption coverage ≥ 99 %, no dead-air prompts
- 0 unexpected hard changes, 0 flash frames
- -14 LUFS integrated, true peak ≤ -1 dBTP on the final AAC file
- face clearance, reference standard (raw face box): caption ≥ 40 px, pill ≥ 20 px, logo ≥ 10 px, PASS on every
  checked frame (including zoom windows)
- frames = n_main + n_end, A/V ≤ 10 ms, last word whole
Then a contact sheet (`ffmpeg -i out.mp4 -vf "fps=1.5,scale=180:-1,tile=11x6" -frames:v 1 sheet.png`) and LOOK at it:
text (case, stray words, overlap with the other speaker), frames (logo on face, wall signs, black edges) and B-roll
(men only, literal, no pill on stock).

## 6. Delivery
1. 360p proxy, then stop for review. Iterate per the user's notes (config/assets only where possible).
2. After the user approves: HD master from the approved commit, unchanged: `--height 1920`, crf ~16,
   `deliver/debtdoctor/DebtDoctor_X_HD.mp4`, then the client's "4K look" finish as a post-pass:
   `debtdoctor/finish_4k.sh` (nlmeans, CAS 0.7, wide unsharp, +3 % contrast, +4 % saturation, fine grain; x264 slow
   crf 14, audio copied; ~7 min per 45 s; ~29 Mb/s; the standard for every clip; F was re-finished with it
   so both clips match). Run the full QC on the FINISHED file itself; grain can lift a B-roll motion frame over the cut threshold
   (one "unexpected" on F at 6.71 s): confirm against the plain HD's frame diffs before calling it a cut.
3. Covers: template `debtdoctor/cover/cover.html`. 2 options, a sharp closed-mouth frame, a short headline (A: "The cost
   nobody budgets for") at y 1200-1620, inside the 4:5 grid crop (y 285-1635) and below the chin, no logo (it sits
   above y 285). Show each next to its grid crop; then the HD cover of the chosen one. Client-chosen style (A):
   two-line ALL-CAPS headline in Anton ~124 px, line 1 white, line 2 gold ("THE COST NOBODY" / "BUDGETS FOR"),
   ~75 px below the chin; deliver PNG + JPG (`DebtDoctor_X_cover_HD.*`) plus a grid-crop preview.
   Frame choice (client on F): composed and professional, centred; an engaged half-smile reads best (laughing =
   "too much emotion", neutral = "bored"). F's cover pairs guest and host (`video2/F_cover_frame.py`, `F_covers.py`).
4. Drive upload only when asked. Commit code and configs; media stays out of git (small shared assets excepted).

## 7. Directing child sessions (one per clip)
- The director owns the engine (`build_reel.py`, `qc_reel.py`, `lib/`). Children change config/assets only and send
  any engine change to the director BEFORE pushing; the director reviews, tests on every clip, merges and announces
  the commit. Parallel edits of the same feature (both A and F added `zoom`) cost a merge; avoid them.
- Messages cross: before acting on a child's report, check its branch contains the latest engine commit
  (`git merge-base --is-ancestor <engine> origin/<child-branch>`); a proxy rendered on an old engine must be redone.
- Relay every client rule a child learns to the other children and record it here.
- Verify children's claims (licence page, a frame grab of new B-roll, a local rebuild + QC) before telling the user.

## 8. YouTube thumbnails (episode, 1920x1080)
Code and steps: `debtdoctor/thumbs/README.md` (enhance -> cutout -> yt_thumb.py).
Standard the user set on 18 Dec (references: the "Spotlight with Sandalina" two-shot and a "3% RATE for life?" finance thumbnail).
Match that edit level:
- Faces big and tight, cropped by the frame (face box ~40-46 % of the height), eyes to the lens, closed-lip half-smile.
- Upscale and restore faces but keep real skin texture, with no plastic or posterised patches. Check full-res close-ups for webcam blocks (neck).
- Headline ≤ 5 words, huge (fills ~60 % of the height), Anton, white then client gold, hard offset shadow; a red glow box is allowed.
  It is placed beside or between the faces, never on them (≥ 20 px from the padded face box).
- Textured, lit background (navy curtain with a spotlight, or a glowing navy grid). Rim light and glow separate people from it.
- Debt Doctor logo small (solo layout) or bottom centre (two-shot). Nothing in the bottom-right corner (YouTube's duration badge).
- Always show 2 options at full size next to 168x94. Deliver at 1920x1080 with the 4K-look finish (`thumbs/finish_still.sh`), PNG + JPG, in `Edited/N. Episode N YouTube Thumbnails`.
