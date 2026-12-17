# Clip E status: "The $220K Deal I Killed" (360p proxy sent for review, 17 Dec)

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

## Layout (reference rhythm: split / full+cutaways / split / full / split)
split(hook) 0-3.25 | full 3.25-7.4 | cut m18262 bills | full | cut m241 contract | split 20.7-36.0 (Bill's "Wow") | full |
cut m3417 suburbs ("takes it to market") | split 44.2-59.0 | cut m34431 handshake ("sold it… 290", hides the last join) | split to end.
Stock: all Mixkit free-licence 1080p (the 720p-only items are "personal use only" — avoid them).

## Lessons for the series (this guest's camera)
1. 985-1003.9 is a SOLO guest view: a true split is impossible, so the opening split borrows ~3 s of Bill silently listening
   from 960.0 (same story's lead-in, not used elsewhere) — `bottom_from` in the layout.
2. Gallery spans can't be full-frame: the tile already spans the full camera height and his face sits mid-frame, so the chin
   lands on a caption at 1318. Use splits for gallery spans.
3. Solo full shots: no framing clears BOTH the top-left logo and a caption at 1318 (the reference puts the logo over the guest's
   hair; our zero-tolerance rule forbids that). Full/cut captions sit at y=1480 for this clip (`cap_top`), framing per section
   (full_face_frac ~0.38, face_y 0.43-0.46, dx +0.08), logo nudged 20 px left (`logo_box` [85,161,159]).
4. Haar finds Ben Franklin on $100 bills: pick stock windows with no portrait under the caption band.
5. Fast "counting bills" close-ups strobe (every flip is a near-hard change) — prefer calmer money shots.

## Builder/QC changes (shared code)
section_for on the frame grid (a typed 1028.667 missed frame 24688); onset snap uses real >=120 ms pauses (not in-word dips);
captions don't merge across sentence ends, repeats start their own caption, 3+1 orphans rebalance to 2+2, held captions clear at
joins; per-section framing overrides, `cap_top`, `logo_box`, `cap_gap`; QC pause detection fixed the same way and `qc_min_face`.
align.py: optional 'say' (spoken form, e.g. 220 -> "two twenty").

## v3 (engine 93e3bef, director's folded engine; 17 Dec) — sent to the user
Layout: split-b hook | full 3.3 s (wash in) | m4813 "330-ish… ARV" | split-b "there's no margin here" | m4526 "killed the deal" |
split-b | m241 contract | split (Bill's "Wow") | m313 "we don't see eye to eye in these ARVs" | split | full "roll the dice…
loan amount's 200" (ghost in) | m8729 sunny house + buyers "takes it to market" | split | m34431 handshake "sold it… 290" | split.
Full shots kept only where the guest doesn't gesture across the frame (his hand sweeps trip the hard-change check).
All clips' pages: copyrightNotice "Mixkit Stock Video Free License".
QC: 0 warnings; sync n=22 median -3 ms, range -10..+3, 100 %; 0 unexpected, 0 flash; -14.1 LUFS / TP -2.2;
reference clearance PASS (caption >= 64, pill 112, logo 32); A/V 41 ms.
