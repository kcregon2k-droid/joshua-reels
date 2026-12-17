# Clip A status
360p proxy rendered and QC-passed (2026-12-17); sent for review. Next after approval: HD master (`--height 1920`), 2 covers.

## QC (deliver/debtdoctor/DebtDoctor_A_proxy_360p.mp4, 51.25 s incl. 4.9 s end card)
- Caption sync after pauses (n=11): median +10 ms, range +1..+23 ms, 100% within -40..+60. No caption < 0.2 s.
- Hard changes: 11, all intended; flash frames: none; all 4 source joins hidden under a layout change/cutaway,
  every cut point in source digital silence (<= -92 dB at the cut frame; the QC's -41 dB at 30.58 is speech 20+ ms away).
- -14.1 LUFS, true peak -2.3 dBTP (final AAC). A/V diff 35 ms (< 1 frame). No end fade.
- Face clearance: min 29 px, 0 overlap frames (captions, pill, logo).

## What changed vs the handed-over config
- Guest's face sits low in his camera (chin at ~70-74% of camera height) and he leans in at ~8, 15, 28, 36 s:
  at the reference caption height (1318) no crop clears both caption and logo. Fix: full punch-in 0.36 (0.345 on the
  first full shot for logo room), `full_cap_top` 1410 (92 px under the reference), and the layout re-balanced so lean-ins
  fall under cutaways/split (first cutaway now 298.833, m31375 burglar moved to 320.875-326.625 "risk... vacant property",
  ss 1.6 cx 0.38, split from 332.167 to the end). Split share now ~45%, closer to the reference.
- "you 30 days": aligner put "you" on a breath (unvoiced); `word_times` moves it to 316.37.
- build_reel.py: onset snap uses the pause closest to the word and after the previous word; skips breaths;
  judges onsets at the lifted level for gain_spans (Bill); lone-word captions merge back across a comma (not a full stop);
  per-section `face_frac`/`face_y`; `full_cap_top`/`cut_cap_top`; `word_times`.
- qc_reel.py: onset measured from the pause closest to the word (was the last dip, which flagged 3 false "early");
  face detections must match the tracked speaker's size/position (ignores the cartoon on the guest's poster).
