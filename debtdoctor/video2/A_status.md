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

## Round 6 (user review: 18 notes + music + "exact transitions and SFX like the reference")
- Edits: "you know" (0:05) cut; pause before "So true" trimmed; extra "And" cut; dead space + inaudible "you" before "30 days"
  cut; "risk is" kept whole (ends 342.50, 40 ms fade); five 0.4-0.5 s pauses tightened to ~0.22 s (all inside B-roll/at cuts).
- Sync: forced alignment was 90-270 ms late at mid-speech word boundaries. New engine `refine_mid` snaps caption starts to
  the measured dip->rise (voice level), bounded. Verified by hand on 9 words: -28..+22 ms. Audit (independent, voicing/energy
  on the voice stem): 93% of captions within 60 ms, 96% within 90 ms; after pauses 100% in window.
- Captions: stroke 0.035 x size + heavier shadow (alpha 1.6, sigma 0.10, offset 0.05); held through pauses; never across a cut;
  shot cuts snapped onto caption starts (`snap_layout.py`); minimal `soft` transition on all plain cuts.
- B-roll (Free licence, 1080p, men only): m778 carpenter marking, m39698 mitre saw, m39779 watch, m39824 clock, m1587 build
  sunset, m5291 derelict vacant house, m31380 lock pick (literal break-in, user asked). No free pipe/copper-theft clip exists.
- Guest framing in split centred (54/50/59/58 % vs 60-62 % before); limited by the gallery tile + logo/caption clearance.
- Music: user track "Two Wheels Good", cut by `music_bed.py` (bar-aligned splice into the recorded outro, no fade), gain -16,
  EQ dips, voice-ducked: ~27 dB under the voice in speech, ~21 dB in pauses.
- SFX: reference fingerprint -> swish (Glitch(1) + airy whoosh, band fit 3.4 dB) on wash/ghost, glitch tick on prism/end card;
  plain cuts silent (as in the reference). CTA: new card `debtdoctor/cta/` (real last frame, Bill portrait, Anton headline,
  ECG line, gold button), soft thumps/ticks.
- QC: A/V 13 ms; -14.2 LUFS, TP -2.3; 0 unexpected changes, 0 flash; reference face clearance PASS (cap 69, pill 28, logo 16).

## Round 7 (merged director engine fcca62e; client overrides as defaults)
- Engine: took the director's build_reel/text/fx; re-added (marked [A]) refine_mid, trans_style "mixed", music bed + SFX,
  end_fade, voice stem. A.json: trans_style mixed, cap_pull 0.15; every join start moved to <= 1 frame before the voice.
- QC: A/V 6 ms; sync after pauses -2..+8 ms (100%); audit 93% <= 60 ms, 96% <= 90 ms; coverage 100%; 0 unexpected, 0 flash;
  -14.1 LUFS / TP -2.3; reference face clearance PASS (cap 72, pill 27, logo 14). Length 45.96 s incl. 4.92 s CTA.

## CTA for other clips (F)
`python3 debtdoctor/cta/make_cta.py debtdoctor/videoN/X.json` renders the caption-free last frame, the CTA card over it
(`work/debtdoctor/cta/X_cta.mov`, 4.92 s, quiet SFX) and sets the clip's `endcard`. Needs `work/debtdoctor/cta/avatar.png`
(Bill, cut from the episode at 336.5 s) and `work/debtdoctor/cta/fonts/Anton.woff2` (commands in the script's docstring).
If the clip has music, re-cut the bed to main + 4.9167 s with `debtdoctor/music_bed.py`.

## Round 8 (user: remove SFX at 0:04/0:16/0:36/0:41; meaningful B-roll at 0:13/0:20; "risk is" fully; CTA without blurred bg)
- All SFX removed (transitions and CTA ticks). B-roll: C -> m1437 builders reviewing the project plans ("time ... cost
  consideration in these deals"), D1 -> m1442 site manager on the phone at his build ("It's going to take you six months");
  both Free licence (checked), 1080p, men only.
- "risk is": the "is" ends in a 120 ms hiss shared with "So" (342.47-342.59; the "o" starts 342.60). End moved to 342.583.
  ENGINE BUG found + fixed: loudnorm dropped its final partial 100 ms block, clipping the last word of every clip.
  Voice is now padded 0.25 s before loudnorm and trimmed back to the exact length. Second bug: `-shortest` dropped the last
  4 video frames; the mux now uses `-t` = exact picture length.
- CTA: solid charcoal card (no footage behind), no SFX (`render_cta.py --sfx off` is the default).
- QC: 1105 frames, A/V 25 ms; sync after pauses -2..+8 ms; audit 93% <= 60 ms; coverage 100%; 0 unexpected, 0 flash;
  -14.1 LUFS / TP -2.3; ref clearance PASS (cap 72, pill 27, logo 14).

## Round 8b (director engine fix 0fb53fd merged)
- Voice and end-card audio are now trimmed by sample count (a pts-based atrim after alimiter lost ~100 ms).
- Re-rendered proxy: A/V 1 ms (was 25), 1105 frames; voice stem runs to the last main frame (41.125 s), "is" sibilant
  energy present to 41.10 s; sync after pauses -2..+8 ms (100%); audit 93% <= 60 ms; coverage 100%; 0 unexpected cuts,
  0 flash; -14.1 LUFS, TP -2.3; reference face clearance PASS (cap 72, pill 27, logo 14).

## Round 9 (client notes on 8b)
- 0:17 caption restored to "And it is" (the audio says "And"; the word fix that hid it is gone, word starts re-timed).
- 0:38 lone "And" cut from audio and caption (339.5 -> 339.9583, a stutter "the" goes with it); 0:41 stray "So" removed from "that risk is".
- 0:36 and 0:38 switches use the soft transition; end card uses `soft_end` via the new `end_trans` key.
- Slow eased zooms (engine [A] opt-in, layout `zoom: [start, end]`): full shots alternate 1.00<->1.06 (1.07 on "it is imperative"),
  B-roll A out, D2 in, E in 1.08. Full shots scale about the face top, so the face grows away from the logo.
- Soft camera shutter (debtdoctor/assets/sfx/cam_soft.wav: 35 mm SLR shutter, 250 Hz-6 kHz band, ~23 dB under the voice) on 3 zoom
  cuts: 10.1 s, 22.0 s, 26.4 s. No SFX at 0:04 / 0:16 / 0:36 / 0:41 (client round 8).
- CTA rebuilt as liquid glass: frosted panels over slowly drifting gold/red/indigo light, specular rims, glass host capsule,
  gold glass button with shine, platform chips. No dip to black.
- QC: 1094 frames (45.583 s), A/V 0 ms; sync after pauses -2..+8 ms (100%); audit 93% <= 60 ms; coverage 100%; 0 unexpected, 0 flash;
  -14.1 LUFS, TP -2.3; reference face clearance PASS (cap 72, pill 27, logo 14); voice runs to the last main frame ("is" whole).

## Round 10 (client: "almost perfect")
- First caption starts uppercase ("Three of the") via word_fixes (client: always start the first caption with a capital).
- CTA: light sweeps removed (card sheen and button shine).
- Transition SFX, soft and faded: whoosh_soft.wav (Whoosh Light Short, 120 Hz-7 kHz, 80 ms in / 220 ms out fades, -24 dB,
  peak on the cut) at 4.9, 6.5, 12.4, 18.5, 23.2, 28.0 s; whoosh_smooth.wav (Smooth Woosh, -21 dB) into the end card;
  cam_soft.wav at 10.2, 22.1, 26.5, 31.4 s. Each ~23-25 dB under the voice.
- Music +3 dB (gain -16 -> -13): about 24 dB under the voice in speech and ~18 dB under in pauses (from the -16 measurement + 3 dB).
- QC: 1094 frames, A/V 0 ms; sync after pauses -2..+8 ms; coverage 100%; 0 unexpected, 0 flash; -14.1 LUFS, TP -2.2; face clearance PASS.

## Round 11
- Client: drop the soft whoosh and soft camera SFX; use a REGULAR whoosh and camera click on ~30 % of transitions.
- whoosh_regular.wav (Whoosh 2 - Fast, Airy, unfiltered, -21 dB, peak on the cut) at 4.9, 18.5, 31.4 s;
  camera_click.wav (PREMIUM Foley Camera Shutter 2, unfiltered, -15 dB, click on the cut) at 12.4, 26.5 s. 5 of 16 transitions,
  each ~18 dB under the voice. No SFX into the end card. whoosh_soft / whoosh_smooth / cam_soft removed.
- QC unchanged otherwise: A/V 0 ms, sync -2..+8 ms, coverage 100%, 0 unexpected, 0 flash, -14.1 LUFS / TP -2.2, face clearance PASS.

## Round 12
- Client: camera SFX must be the click only, without the initial button press. New camera_shutter.wav = camera_click.wav from
  0.235 s (button press at 0.08-0.20 s removed, 4 ms fade-in), offset -0.065 so the shutter lands on the cut, gain -15.
- Pattern now matches clip F (series standard): whoosh on layout changes (4.9, 26.5, 31.4 s), camera on B-roll entries (12.4, 18.5 s).
- QC unchanged: A/V 0 ms, sync -2..+8 ms, coverage 100%, 0 unexpected, 0 flash, -14.1 LUFS / TP -2.2, face clearance PASS.

## HD master (approved 2026-12-17)
- Engine HD render (--height 1920, crf 16) then the "4K look" finish (client request): debtdoctor/finish_4k.sh
  (nlmeans denoise, CAS 0.7, wide low unsharp, +3 % contrast, fine temporal grain; x264 slow crf 14; audio copied).
- deliver/debtdoctor/DebtDoctor_A_HD.mp4: 1080x1920, 24 fps, 45.583 s, 1094 frames, ~29 Mb/s, 168 MB.
- QC on the delivered HD file: A/V 0 ms; sync after pauses -2..+8 ms (100 %); audit 93 % <= 60 ms; coverage 100 %;
  0 unexpected changes, 0 flash; -14.1 LUFS, TP -2.2 dBTP; reference face clearance PASS (cap 78, pill 30, logo 14).
- Covers (debtdoctor/cover/cover.html, Anton, gold last line, red rule, dark fade; frames rendered without logo/captions so
  nothing is cut by the 4:5 grid crop y 285-1635; 4K-look finish applied):
  option 1 = 26.67 s, "THE COST / NOBODY / BUDGETS FOR"; option 2 = 37.30 s, "TIME IS / THE REAL / COST".
  Both closed-mouth, headline y 1200-1620 (inside the grid crop, below the chin).
- Client chose cover picture 1 with a TWO-line headline: "THE COST NOBODY" / "BUDGETS FOR" (gold), Anton 124 px, text y 1197-1506,
  ~75 px below the chin, inside the grid crop. deliver/debtdoctor/DebtDoctor_A_cover_HD.png (+ .jpg, + grid-crop preview).
