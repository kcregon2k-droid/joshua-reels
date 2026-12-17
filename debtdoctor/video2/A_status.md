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

## Round 3 (merged director engine 2466f82: reference intro/transitions, ExtraBold, auto full framing, reference-standard QC)
- Conflicts resolved toward the director engine (onset, framing, QC); kept word_times, segment-start word snap, end declick,
  lone-word merge, and full_cap_top/cut_cap_top hooks (defaults 1318, unused by A now).
- Lean-in at 13.5-15.3 s covered by m4533 (woman working a calculator, "time in terms of a cost consideration in these deals",
  306.083-310.1, ss 8, cx 0.6). Return to split at 339.04 forced `hard` so ghost (40.7 s) and prism don't fire 1.2 s apart.
- QC (proxy): sync after pauses median +0 ms, range -28..+11 (n=9, 100%); 0 unexpected changes, 0 flash; -14.2 LUFS, TP -2.3;
  A/V 32 ms; face clearance (reference standard) PASS: caption >= 44 px, pill 112, logo 66; no build warnings.

## Round 4 (merged director 40e2856; captions at the reference position)
- Re-added after the merge: segment-start word snap ("that return") and 10 ms end declick. Removed full_cap_top / glitch_frames.
- QC: sync median +0 ms, range -9..+8 (n=10, 100%); 0 unexpected changes, 0 flash; -14.2 LUFS, TP -2.3; A/V 32 ms;
  reference face clearance PASS (caption >= 75 px, pill 112, logo 54); zero build warnings.

## Round 5 (licence swap)
- m49023 (plumber) is "Mixkit Restricted License" -> replaced by m4648 (developers in hard hats reviewing a tablet on site;
  Free licence, 1080p, ss 7.5 cx 0.35 = calmest 3.6 s window with no face in the caption band). All other clips verified Free.
  Rejected: m41280 (arm sweeps across the lens), m31372 (CCTV burglars: literal but creepy). Staying on the speaker isn't
  clean there (source join 33.7 s, hidden splice 35.6 s, biggest lean right after).
- QC unchanged: sync -9..+8 ms (100%); 0 unexpected, 0 flash; -14.2 LUFS / TP -2.3; A/V 32 ms; ref clearance cap 75, pill 112, logo 66; 0 warnings.
