---
name: debt-doctor-reel
description: Build a Debt Doctor Podcast (Bill Bymel) Instagram reel from a cutout of a raw 16:9 gallery-view podcast episode, matching the client's reference reel exactly (split/full punch-ins, stock cutaways, 2-3 word Inter captions, hook pill, logo, glitch into the sample end card, no music). Use for any Debt Doctor cutout, 360p proxy, HD master or QC.
---

# Debt Doctor reel pipeline

Client: Bill Bymel, "The Debt Doctor Podcast". **Not** Joshua Da Costa: none of the BlackHealthMaxxing rules apply
(no music, no emoji, no Tinos/Nunito, no push-in or emphasis zooms). The single source of truth for the look is
`debtdoctor/style.md` (measured from `The Debt Doctor Reel Sample.mp4`). **Match the reference; add nothing it doesn't have.**

User's bar: "No out of sync caption, no weird frames, no shit SFX, just match the reference."

## 0. Setup (fresh container)
```bash
pip install -q faster-whisper "opencv-python-headless<5" onnxruntime
mkdir -p raw/debtdoctor work/debtdoctor/stock deliver/debtdoctor
# Drive files over 10 MB: the connector can't fetch them; use the direct link (it works through the proxy)
curl -L -o raw/debtdoctor/v2_raw.mp4 "https://drive.usercontent.google.com/download?id=1hAUu87h98niPxQx-HaUn0IX5Q4Q7kF_9&export=download&confirm=t"
curl -L -o raw/debtdoctor/sample.mp4 "https://drive.usercontent.google.com/download?id=1GQX8EG644yYXZF0AGqw4M48F_3PdG5Wb&export=download&confirm=t"
```
Stock: Mixkit (free licence), `https://assets.mixkit.co/videos/{id}/{id}-1080.mp4` (fallback `-720.mp4`) into
`work/debtdoctor/stock/m{id}.mp4`. Find ids on the tag pages `https://mixkit.co/free-stock-video/<tag>/` (the search parameter is ignored).
Fonts: Inter Display at `/usr/share/fonts/opentype/inter/InterDisplay-*.otf`. Logo: `debtdoctor/assets/logo.png`.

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
  every 10-15 s, and end on split. `full_face_frac` 0.33 keeps the chin clear of the caption.
- `hook`: `{"text": "...", "until": ~4.4, "blur": 0.4}`. Title Case, ≤ 5 words. It must only appear while in split.
- `speaker_overrides` / `gain_spans` lift Bill's lines (+18 dB) so both voices sit level.
- `endcard`: sample 64.733-69.636 reused as is; `glitch_frames` 4.

## 5. Build and QC
```bash
python3 debtdoctor/build_reel.py debtdoctor/videoN/X.json deliver/debtdoctor/DebtDoctor_X_proxy_360p.mp4 --height 640 --qc work/debtdoctor/X_qc.json
python3 debtdoctor/qc_reel.py deliver/debtdoctor/DebtDoctor_X_proxy_360p.mp4 work/debtdoctor/X_qc.json debtdoctor/videoN/X.json
```
QC must pass before anything is sent. Report the numbers:
- caption start vs voice onset after pauses: median ≈ 0, every one within -40…+80 ms; no caption < 0.2 s
- no unexpected hard changes, no flash frames, joins hidden or inaudible
- -14 LUFS integrated, **true peak ≤ -1 dBTP on the final AAC file** (limiter runs 4x oversampled at 0.75; if a
  transient still overs, lower the limit; never leave it)
- face clearance ≥ 20 px, 0 overlap frames, for captions, pill and logo (logo may sit over the guest's wall sign, as in the reference)
- A/V length difference < 1 frame
Also eyeball stills at every section boundary (`--frames t1,t2,...`).

## 6. Delivery
360p proxy, then stop for review. HD master: `--height 1920`, crf ~16. Then covers (2 options, closed mouth).
Then a Drive upload when asked. Commit code and configs; media stays out of git.
