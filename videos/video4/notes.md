# Video 4: "You're not as lazy as you think you are"

Source: Google Drive file `1R1DQiYWE1txT5TYsbpAoe3yVBCDjipy7` ("Joshua Video 4.mp4", 1080x1920, 30 fps, 102.7 s, editor rough cut).
Hook title (opening line): "You're not as lazy / as you think / you are."
Music: Mixkit shortlist A 329 "Golden Gate Hip-Hop" / B 999 "Horns of Dilemma" / C 231 "Funky Hip Hop" / D 46 "Getting Ready" /
E 422 "Boulevard" (all ~88–98 BPM, warm, steady; levels checked per 2 s across the whole track). Chosen by the user: A 329 "Golden Gate Hip-Hop".

## Reproduce
Layout as in video 1 (`raw/ fonts/ sfx/ broll/` in the repo root); this video works in `work4/`.
1. `pip install faster-whisper opencv-python-headless==4.10.0.84`; Haar cascade from the 4.10.0.84 wheel into `work4/`.
2. Raw: `curl -sSL -o raw/video4.mp4 "https://drive.usercontent.google.com/download?id=1R1DQiYWE1txT5TYsbpAoe3yVBCDjipy7&export=download&confirm=t"`
3. Fonts and SFX as in video 3 (same Mixkit ids; `sfx/keys.npy` from `template/make_keys.py`). Music `sfx/music_<id>.mp3`
   from `https://assets.mixkit.co/music/<id>/<id>.mp3`. B-roll: `bash broll/make_clean_broll.sh` (clip C is used).
4. In `work4/` (copy this folder's files there): `ffmpeg -i ../raw/video4.mp4 -ac 1 -ar 16000 -f f32le v4.f32`,
   `python3 transcribe.py medium v4_words_med.json`, `python3 large_pass.py` (second pass on uncertain spots), `python3 scan.py` (fdiff.npy),
   `python3 cutaudio4.py` (cut4.wav), `python3 build_v4.py plan`, `python3 build_v4.py stills 2.6 ...`, `python3 build_v4.py`
   → `../Joshua_Video4_v1_HD.mp4`, `python3 qc_v4.py`.
   `build_v4.py` is assembled from `_head.py + _mid.py + (title constants) + _tail2.py` by `assemble.py`; edit the parts, not the output.

## Edit decisions
- Cut 1: source frames 62–199 (2.05–6.65 s), the first take of "I find it really interesting how somebody can be incredibly successful
  in every area of their life." (he says it again in full). Audio cut half a frame early so both crossfade edges sit in silence (−72 / −70 dB).
- Cut 2: frames 904–931 (30.12–31.05 s), the restart "yet because you struggle," → "none of those things are easy, yet because you
  struggle to go to the gym". Edges at −89 / −70 dB.
- Cut 3: frames 1196–1213 (39.87–40.47 s), the doubled "because of". Edges at −89 / −81 dB.
- All three: 8-frame eased dissolve + 20 ms audio crossfade.
- 26 other editor splices (frame-diff spikes 4.2–18.2 vs median 1.2, all checked by eye: pose jumps; from 72.4 s the camera is wider)
  get 6-frame eased dissolves with frozen handles (no time removed). Join at 94.9 s started straight out of silence: 6 ms fade-in.
- Transcript: faster-whisper medium; large-v3 second pass confirmed "yet because you struggle" was said twice ("yep" = "yet"),
  "Am I motivated", "MAX". Output 96.6 s.

## Signature pieces (unique to this video)
Density: no pills on "lose fat, build muscle, live longer"; nothing on "Don't spend another week telling yourself that you're a failure".
- Title: box grows down line by line, words appear as he says them, red marker underline under "not". Hook sticker: a sleepy 🦥 (zz)
  card-flips into 💪🏿 on "think you are".
- Brand: BLACK / HEALTH / MAXING split-flap tiles (cream/olive) fall into place one after another, bar fills underneath, ✊🏿.
- LIFE REPORT card: Career / Paying bills / Raising kids / Leading a team, each stamped A+.
- LAZY / no willpower tag swings on a pin on "problem with discipline or willpower"; the string snaps on "not sure that's always true".
- THE PLAN day planner: 8:30 Work, 1st Bills out, 3:15 School run, written in as he lists them.
- "Am I motivated?" 🤔 thought bubble bursts on "You just get up and do it".
- Sticky-note excuses (Gym... if I've got time / Eat better... if I'm not busy / Lose weight... when work calms) slap on, then a gust
  blows them away on "be honest"; a tear-off calendar flips BUSY month after month, faster and faster, 🙄.
- B-roll: one cutaway (clip C, rack deadlift, 2.6 s in) on "Put three workouts in your calendar", 7-frame dissolves in/out.
- MY WEEK planner: three 🏋🏿 sessions drop in (Mon/Wed/Fri), Before/Lunch/After chips light up, 🎯 target, Sunday lights up with a
  ⏱ 10m review, then on "change the plan" Wednesday's session slides to Thursday.
- Balance scale: Career's pan full and down; on "same structure" three bricks drop into Health's pan and the beam settles level.
- CTA: DM composer types MAX (keystrokes) and sends it as a purple bubble, "Sent ✓".

## v1 proxy QC (qc_v4.txt)
Captions 20 ms (−20..40) after voice onsets after pauses; max scene score 0.098 (the end fade); 29 joins dissolved, largest join frame
change 10.7 (source spikes up to 18.2); no frozen audio; overlays ≥20 px clear of the padded face box, title 28 px, captions 140 px;
−13.9 LUFS / −2.6 dBTP; music 26.7 dB under speech, 21.4 dB under his speaking level in pauses. Fixed before handover: brand tiles moved
below the chin, title box lowered, sticky notes moved right (his lean at 57.4 s), B-roll dissolves lengthened to 10 frames.

## v2 (client feedback relayed from the main session)
Joins are plain cuts (no dissolves) with the 20 ms audio crossfade; B-roll cuts in and out; no fade at the end (20 ms audio declick
only); the DM card stays to the last frame. `PLAIN_CUTS = True` in the build. QC: all 29 cuts land in pauses (voice median −68 dB,
loudest −42 dB); A/V offset −1 ms; the only scene scores above 0.3 are the two B-roll cuts (0.57 / 0.60, by design); overlays ≥22 px
clear of the padded face box; −13.9 LUFS / −2.6 dBTP; music 26.7 dB under speech, 21.4 dB under his level in pauses.

## v3 (client: brand is "BlackHealthMaxxing", one word)
Caption token merged ("Black Health Maxing" → BlackHealthMaxxing, start of Black to end of Maxing). Brand moment replaced by a one-word
top banner (`TopBrand`): Nunito 900 70 px cream/olive letters split-flap in left to right, the double x lands gold, a light sweep, then ✊🏿;
measured visible pixels y 226–310 (allowed 220–315). Captions stay at chest height during it. All other QC unchanged from v2
(overlays ≥22 px clear of the padded face box, A/V −1 ms, 29 cuts in pauses, −13.9 LUFS / −2.6 dBTP, music 26.7 / 21.4 dB).

## v4 (user notes + main-session notes)
- Captions: Inter Tight Black (user's reference font), 84 px em (ASS size 113, calibrated against PIL ink width), tracking -3,
  24 px word gaps; each word placed at its own x and pops in as spoken (72% → 110% → 100%, 90 ms fade). No grey/white highlight.
- Brand banner font: Anton 70 px (visible y 220–315). Thinking face in the "Am I motivated?" bubble recoloured to the 💪🏿 dark tone
  (`dark_tone`, 🤔 has no skin-tone variant).
- Emphasis zooms (+7%, 0.55 s ease, median face per window, on top of the push-in), 10.8 s ≈ 11% of runtime:
  8.34–11.02 "lazy person just because they're overweight", 32.73–34.64 "I'm not sure that's always true",
  50.63–52.20 "You just get up and do it", 64.49–66.57 "work actually calmed down for you?", 90.24–92.84 "same structure ... career".
- QC (strict rule 3, final frames): min clearance 20 px over 830 checked frames, 0 under 20; per zoom window 218 / 167 / 150 / 83 / 26 px.

## v5 (user notes on v4)
- Caption pop reduced by 70%: 92% → 103% → 100% (was 72% → 110% → 100%).
- Title holds until he finishes "area" (6.52 s) and fades out by 6.82 s (`HOOK_END = 6.82`).
- QC: strict face clearance min 20 px over 829 frames, 0 under 20; zoom windows 219 / 173 / 152 / 85 / 26 px; title box 25 px;
  captions 20 ms after onsets; 29 plain cuts in pauses, A/V −1 ms; −13.9 LUFS / −2.6 dBTP; music 26.7 / 21.4 dB.

## v6 (user notes on v5)
- Caption pop halved again: 96% → 101.5% → 100%.
- Title holds through "of their life" (ends 7.30 s) and fades out by 7.60 s (`HOOK_END = 7.60`).
- QC: strict face clearance min 20 px over 827 frames, 0 under 20; zooms 214 / 171 / 150 / 79 / 28 px; title box 27 px;
  captions 20 ms after onsets; 29 plain cuts in pauses, A/V −1 ms; −13.9 LUFS / −2.6 dBTP; music 26.7 / 21.4 dB.

## v7 (user notes on v6)
- Head trim: source frames 0–5 (0.2 s breath) removed; output opens on "You're" (voice in by ~0.05 s), 10 ms audio fade-in only.
  Everything after shifts 0.2 s earlier (output 96.37 s). `HEAD_TRIM` in b4.py; cutaudio4.py handles a cut at 0.
- Title fades 6.80–7.10 s; captions rise to the chest from "and still" (`HOOK_END = 7.10`, busy until HOOK_END − 0.06).
- Music 10% lower (×0.9 on the -16 dB base): measured 27.7 dB under speech, 22.2 dB under his level in pauses.
- Sticky notes moved a further 14 px right (one sampled frame at 57.2 s measured 16 px).
- QC: strict face clearance min 22 px over 829 frames, 0 under 20; zooms 218 / 175 / 148 / 83 / 26 px; title 26 px;
  captions 20 ms after onsets; 29 plain cuts in pauses, A/V −1 ms; −13.9 LUFS / −2.8 dBTP; banner y 220–315.

## v8 (user note on v7)
- Hook emoji swap synced to the picture: sloth through output frame 55, 💪🏿 from frame 56 (the first frame after the cut at 1.87 s),
  settling with a small pop. Tied to `B.joins()[0]`. Verified on the rendered file. QC otherwise unchanged from v7 (min 22 px).

## Delivery
- v8 APPROVED. HD master `Joshua_Video4_v8_HD.mp4` (copied as `video4_review/Joshua_Video4_HD.mp4`), QC as in v8.
- Cover proxies (`covers4.py`, each beside its 4:5 grid crop y 285–1635):
  A: frame 594 (0:19.8 source, close, arms crossed, closed mouth), white title-style box with black Tinos "You're not as lazy /
     as you think / you are." + red marker under "not", BlackHealthMaxxing tag (Anton); graphics y 1200–1625, 380 px clear of the
     padded face box, ~40 px below the chest mic.
  B: frame 2775 (1:32.5 source, wider shot, closed mouth), navy card on the right with Inter Tight Black "You're / not as / lazy /
     as you / think." (lazy in gold) + tag; graphics y 330–1611, 33 px clear of the padded face box.
  Waiting for the pick; then `python3 covers4.py hd` writes the HD PNGs.
- Covers: user chose BOTH. HD PNGs (1080x1920) uploaded to Drive "Edited/Dec video 4. Not Lazy" (folder 1_1YjVYNltquNPyeOTNcqRipQyeA3SiNT):
  "Video 4 Cover A.png" (1,198,326 B), "Video 4 Cover B.png" (1,272,863 B). HD video not uploaded (103 MB; Drive connector limit ~3 MB per call).
