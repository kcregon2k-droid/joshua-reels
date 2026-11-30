# Video 3: "You shouldn't need a meal plan for the rest of your life"

Source: Google Drive file `1CYNTSLGSErZI6FOPBfhjkkbdvbKN8p7L` ("Video 3.mp4", 1080x1920, 30 fps, 97.43 s, editor rough cut).
Hook title (written by the user): "You shouldn't need / a meal plan for / the rest of your life".
Music: option A, Mixkit 282 "Sweet September" (Arulo), chosen by the user from A 282 / B 434 / C 101 / D 1094 / E 953.

## Reproduce
Layout as in video 1 (`raw/ fonts/ sfx/` in the repo root) but this video works in `work3/`.
1. `pip install faster-whisper` + **opencv-python-headless==4.10.0.84** (the latest OpenCV has no Haar API).
   faster-whisper's bundled PyAV can fail to open files: `transcribe.py` feeds it the raw float array instead.
2. Raw: `curl -sSL -o raw/video3.mp4 "https://drive.usercontent.google.com/download?id=1CYNTSLGSErZI6FOPBfhjkkbdvbKN8p7L&export=download&confirm=t"`
3. Fonts: plain `curl` (no browser UA) on `https://fonts.googleapis.com/css2?family=Tinos` and `css?family=Nunito:900` returns TTF URLs.
4. SFX ids (`sfx/<id>.mp3`, `.../active_storage/sfx/<id>/<id>-preview.mp3`): video-1 set plus 2354 (message pop), 2870 (correct tone),
   946 (wrong answer), 3194 (pencil), 2996 (paper crumple), 1484 (speeding swoosh), 2350 (sparkle whoosh). Music `music_282.mp3`.
5. In `work3/` (copy this folder's files there): `ffmpeg -i ../raw/video3.mp4 -ac 1 -ar 16000 -f f32le v3.f32`,
   `python3 transcribe.py medium v3_words_med.json`, `python3 scan.py` (fdiff.npy), `python3 cutaudio.py` (cut3.wav),
   `python3 build_v3.py plan`, `python3 build_v3.py stills 2.6 22 ...`, `python3 build_v3.py` → `../Joshua_Video3_v1_HD.mp4`, `python3 qc_v3.py`.

## Edit decisions
- Cut 1: source frames 2175–2376 (72.50–79.23 s), the first take of "These are things that you actually need to understand. Doesn't
  matter if you're eating at home ... restaurant." (he redoes it in full). 8-frame dissolve, 20 ms audio crossfade, both edges in silence.
- Cut 2: frames 2659–2708 (88.63–90.30 s), the false start "I don't want you spending the next year,". Audio cut half a frame earlier
  (88.617/90.283 s) so both crossfade edges sit in silence (−58 / −71 dB).
- 23 other hard editor splices (frame-diff spikes 6–15 vs median 1.3, all confirmed by eye) get 6-frame eased dissolves with frozen
  handles (no time removed, A/V stay locked). Joins at 32.03, 51.63, 60.33 s started straight out of silence into a word: 6 ms fade-in.
- Frozen-audio scan: steady-pitch candidates at 17.6, 44.8, 70.8, 71.1 s are held vowels (period self-similarity ~0.87; frozen ~0.99). None cut.
- Transcript: faster-whisper medium; large-v3 second pass added "you" (28.36 s, "you finish work") and "when" (56.10 s, "people when they're").
  "drive from here, from A to B" left as spoken (no pause before "from here" to cut in).
- Output 89.0 s.

## v1 proxy QC (qc_v3.txt)
Captions 20–40 ms after voice onsets; max scene score 0.102 (the end fade); 24 joins dissolved, largest join frame change 6.4
(source spikes 6.2–22.1); no frozen audio; overlays ≥29 px clear of the padded face box, title 100 px, captions 121 px;
-14.0 LUFS / -2.6 dBTP; music 26.8 dB under speech, 20.7 dB under his speaking level in pauses.

## Signature pieces (unique to this video)
Density (client note from video 2: ~15% fewer pop-ups): no pills on "lose fat, build muscle, live longer" and no scale pop on "lose weight".
No B-roll: the script has no training lines.
Title: box unfolds from a centre sliver, lines rise out of a mask one by one, yellow highlighter swipes behind "meal plan";
clipboard sticker gets a red X. Brand: BLACK/HEALTH/MAXING letter cascade + olive bar + 🫶🏿.
What to eat vs How to eat; MEAL PLAN notepad (rows write on + ticks), returns on "Your meal plan doesn't prepare you", stamped X and crumpled;
phone notifications (group chat / takeaway / Mum at Christmas); Instructions struck → Decisions ✓; A→B driving map with a car,
looping "every single time", C? pin and 😬 on "screwed"; FOOD 101 sticker; THE BASICS checklist; Work/Home/Mum's/Restaurant tiles
all ticked on "make it work"; 0→20 YEARS counter; "Following a diet" struck → "Feeding yourself" ✓.
