# Clip E status: "The $220K Deal I Killed" (v2 proxy on the reference engine, 17 Dec)

## Edit (source v2_raw.mp4, 24 fps) — 67.96 s main + 4.9 s sample end card = 72.8 s
Kept: 985.458-988.708 | 989.25-997.375 | 998.0-1003.917 | 1004.583-1005.708 | 1011.042-1034.083 | 1049.042-1051.792 |
1053.167-1070.667 | 1075.833-1082.083. Every cut is on a frame inside digital silence (-77..-120 dB at the joins) and under a
layout change or cutaway. Removed: a 1 s pause, a 0.6 s pause, "uh", the "So I have a conversation… here's the deal" digression,
"And so, okay. Sounds good. Do the deal.", the kitchen-remodel aside (director's cut), a stumbled "and," and the self-correction
"like three, um, no, I want to say it was" (-> "…and I want to say it was 290.").

## Speakers (verified by mouth motion on gallery frames, not just level)
- Bill: "Wow." (1017.79-1018.45) and "So he lost money on it." (1077.04-1078.28); captions white, reaction style in the split.
- Guest: everything else incl. both "Yeah"s and "Right." The quiet "right" at 1064.5 is ambiguous (both mouths), left uncaptioned.
- Text: large-v3 + window re-passes, hand-corrected (E_text.txt), CTC-aligned; Bill's quiet line gets large-v3 window timings (E_postfix.py).

## v2 (director's reference engine c69caf9 + E_engine_patch.diff)
The guest's SOLO camera can't be framed full-frame at the reference caption height (engine fit: short by 283 px; his face
sits mid-frame), and full/cut cap-top must stay 1318. So every solo span is a split whose listener panel is BORROWED
from silent, neutral Bill gallery footage outside the reel (960.0, 1118.0, 1128.0, 1131.3), alternating with bright,
literal people B-roll so Bill's pose never jumps. Gallery spans are real splits. No full shots remain.
Layout: split-b(hook) | m4813 meeting "220 grand" | split-b | m4526 frustrated paperwork "killed the deal" | split-b |
m241 contract "for financing / under contract" | split 15.7 s (Bill's "Wow") | m4547 office meeting "money behind you" |
split-b | m3417 suburbs "takes it to market" | split 14.8 s | m34431 handshake "sold it" | split to the end card.
B-roll 2.7-3.0 s, all Mixkit free-licence 1080p, crops placed so stock faces clear caption and logo.
word_times pins two late aligner starts (and 1053.24, He 1065.94) to measured onsets.

## Engine patch (E_engine_patch.diff, sent to the director; the proxy was rendered with it)
section_for on the frame grid; `bottom_from` borrowed listener for splits over a solo view; per-section split framing
(split_top_face_frac/_y, top_dx); caption grouping: no merge across sentence ends, repeats start a new caption, 3+1 -> 2+2,
held captions clear at joins; `cap_gap`.

## QC (360p proxy, v2)
0 build warnings. Sync n=22: median -3 ms, range -10..+3 ms, 100 % in window; no caption < 0.2 s. Hard changes: 0 unexpected,
0 flash. -14.1 LUFS, TP -2.2 dBTP. Reference clearance PASS (caption >= 67 px, pill 112, logo 38). A/V 41 ms (< 1 frame).

## Lessons
- Haar sees Ben Franklin on $100 bills and stock people's faces: QC counts stock faces, so place B-roll crops accordingly.
- Fast paper/bill motion trips the hard-change check; start B-roll after the motion.
- Mixkit 720p-only items are "personal use only".
