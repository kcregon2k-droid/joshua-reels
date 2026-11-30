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
- 22 other hard editor splices (frame-diff spikes 6–15 vs median 1.3, all confirmed by eye) get 6-frame eased dissolves with frozen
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

## v2 (client notes on v1)
- 0:08: brand reveal now leaves the chest 0.3 s before "Black men", so that caption sits on the chest instead of y 1340.
- 0:13 and all pills in this video: new video-3 "menu tag" look: rounded card (radius 18) with a fine inner rule, Lora SemiBold;
  plain = cream on olive text, emphasised = olive with cream text. Phone notifications in Inter SemiBold.
- Captions: Lora Medium 90 px (was Tinos 96), same shadow and tracking; caption widths re-measured with Lora.
- Subtle emphasis zooms (+7%, 0.55 s eased in/out, centred on the tracked face) on 5 lines, 9.8 s total (11%): "massive difference",
  "meal plan doesn't prepare you for that", "somewhere else you're screwed", "learn how food actually works", "feeding yourself".
- 0:20 MEAL PLAN card smaller (Lora 26, 60 px rows) and fully inside the frame; icons are 3D renders.
- All icons in this video use Microsoft Fluent Emoji 3D (MIT licence, `assets3d/`, fetched from raw.githubusercontent.com/microsoft/fluentui-emoji):
  egg, poultry leg, fish recoloured to salmon (`salmon_fish.png`), fire, memo, clipboard, brain, plate, cut of meat, bowl, pizza, briefcase,
  house, woman (dark skin tone) for Mum's, busts, scooter, Christmas tree, spaghetti, burger, car, grimace, hourglass, heart hands (dark), apple.
  Real photo cut-outs were not possible from the cloud environment: stock sites blocked by network policy, Wikimedia/Openverse rate-limited.
- Map card: contents now fade with the card on exit (they vanished early in v1); 3D car tilts at most ±22°.
- QC (qc_v3.txt): captions 20–40 ms; max scene 0.097; overlays ≥31 px clear of the face; -14.0 LUFS / -2.5 dBTP; music 26.8 / 20.7 dB under.

## v3 (client feedback relayed by the main session: plain cuts, no end fade)
- All 24 joins (22 editor splices + 2 cuts) are plain cuts in pauses (`DISSOLVE = False`); 20 ms audio crossfades kept
  (audio ±10 ms handles, nets to zero), A/V offset re-measured at -1 ms. No video or audio fade at the end, only a 20 ms declick.
- QC: scene score peaks 0.166 at the 72.50 s cut (intended; 23 of 24 joins read as a one-frame change); no other jumps
  (largest non-join change 9.4 = the MEAL PLAN card popping back in); captions 20–40 ms; overlays ≥29 px clear;
  -14.0 LUFS / -2.5 dBTP; music 26.8 / 20.7 dB under.

## v4 (client brand rule relayed by the main session: "BlackHealthMaxxing", one word)
- Captions: spoken "Black Health Maxing" merged into one token "BlackHealthMaxxing" (start of "Black" to end of "Maxing"), its own caption.
- Brand moment: one-word top banner "BlackHealthMaxxing" in Nunito Black 72 cream/olive, letters drop in one by one (8 px, no overshoot),
  light sweep, then 3D dark-skin heart hands; fade-only exit. Visible pixels over the whole animation y 223–309 (target 220–315).
- Captions stay on the chest during the brand moment (only the hook title pushes them to y 1340).
- QC as v3 (plain cuts, -1 ms A/V, no end fade); overlays ≥29 px clear of the face; -14.0 LUFS / -2.5 dBTP; music 26.8 / 20.7 dB under.

## v5 (user notes on v4)
- 0:45: removed the "from here" stumble: "to drive [from here] from A to B" → "to drive from A to B". Source frames 1336–1356
  (44.533–45.233 s, 21 frames = 0.70 s), audio cut 10 ms earlier (44.523/45.223 s): the A edge sits in the quiet start of the
  first "from" (−46..−49 dB), the B edge in silence before the second "from" (−87 dB). Plain cut + 20 ms crossfade. Output 88.3 s.
  `b3.T()` maps the v1–v4 output-time anchors (find(..., after), caption break windows) onto the new timeline.
- 0:56, 1:21: two captions overlapped when a caption's start was snapped later than its 2nd word's model time: each word now
  appears no earlier than its caption's start. QC now parses the Cap layer: 0 moments with two captions on screen.
- 1:28: the 20 YEARS counter and the Following-a-diet / Feeding-yourself tags stay on screen to the last frame (no exit).
- Brand banner at the updated template size (Nunito Black 86, fitted): visible y 222–311, x 94–993.
- QC: captions 20–40 ms; 25 plain cuts; A/V −1 ms; overlays ≥29 px clear of the face; −14.0 LUFS / −2.4 dBTP; music 26.8 / 20.6 dB under.

## APPROVED (v5) → HD + cover proxies
- HD master: `Joshua_Video3_v5_HD.mp4` (1080x1920, 30 fps, 88.3 s, H.264 CRF 17, AAC 192k), the approved v5 render; QC in qc_v3.txt.
- Covers (`make_cover.py`; frames picked by `cover_pick.py`: in pauses, sharpest face, lowest dark/teeth mouth score, then checked by eye):
  - A: source frame 2818 (93.9 s, closer framing, mouth closed, brows raised). Series white box, Tinos 80, highlighter on "meal plan",
    BlackHealthMaxxing tag. Graphics y 1206–1613; 324 px clear of the padded face box; 36 px clear of the chest mic.
  - B: source frame 472 (15.7 s, wide, mouth closed). Hook "written" on the whiteboard in Lora SemiBold 60/78 with the highlighter,
    3D memo with red X, BlackHealthMaxxing tag. Graphics y 302–1600; 56 px clear of the face box; 306 px clear of the chest mic.
  Both inside the 4:5 grid crop (y 285–1635). Previews: `video3_review/Video3_cover_option{A,B}_proxy.jpg` (each next to its grid crop).

## Drive
Folder "Edited/Dec video 3. Meal Plan" (id 1DCKfZltWRdlF_nYH4sOqIoUUSigV7k1n): Cover 1.png (= option A, cover_A.png), Cover 2.png (= option B, cover_B.png),
1080x1920 PNG. The HD video (93.5 MB) is over the Drive connector's 10 MB upload limit and must be uploaded by hand as "3. Meal Plan.mp4".
