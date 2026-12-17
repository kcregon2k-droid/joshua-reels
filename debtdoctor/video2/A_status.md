# Clip A status
360p proxy rendered and QC-passed (2026-12-17); sent for review. Next after approval: HD master (`--height 1920`), 2 covers.

## Round 2 (user: "caption lacks drop shadow, cut words and repetitive words"; director: bright finance B-roll)
- Caption shadow fitted to the reference halo: black, alpha 0.95, blur sigma 0.086 x size, offset 0.031 x size (lib/text.py).
  Caption weight Inter Display ExtraBold 98 px, tracking -0.04; pill tracking -0.02.
- Cut words fixed: ending "So time" removed (ends on "...that risk is." at 342.458, 10 ms declick); "property" no longer clipped
  (join moved to the -44 dB dip at 324.583). Words starting <= 40 ms before a segment snap into it (caption "that return" kept).
- Repeats removed: "that impacts [that,] that return" (cut 319.167 -> 319.583), "[You just have,] you just have things happening"
  (337.292 -> 337.833). New joins hidden under layout changes; no clicks (HF peak <= context).
- B-roll (all bright, people/finance, literal): m18302 bills (cost), m1436 builders (doing this, doing that), m4806 woman planning
  schedule (six months), m2847 calendar circled (30 days), m42648 presenter with charts (risk / vacant property), m49023 plumber at
  copper pipes (steal the pipe, the copper; 720p source, only literal option).
- QC: sync after pauses median +10 ms (range +1..+20, 100%); 15 hard changes all intended, 0 flash frames; -14.2 LUFS, TP -2.3 dBTP;
  A/V 32 ms; face clearance min 28 px, 0 overlaps. Length 50.2 s incl. end card.
