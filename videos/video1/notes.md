# Video 1: Mission

Hook: "What's the point of building a life you're not healthy enough to enjoy?"
Source: Google Drive file `1vzZ-V12x46HdABkkJDlT6gxQuxR2dbzz` ("1. Mission.mp4", 1080x1920, 30 fps, 93.8 s).
State: **v4** approved for review as a 360p proxy. The client has not yet signed off. Next steps: their notes → HD → cover proxy → HD cover + caption.

## Reproduce v4 exactly
The scripts assume this layout (the repo checkout is `/home/user/joshua-reels`):
```
raw/video1.mp4   work/<these files>   fonts/{Tinos,Nunito}.ttf   sfx/<mixkit files, keys.npy>
```
1. `pip install faster-whisper opencv-python-headless`
2. Download raw: `curl -sSL -o raw/video1.mp4 "https://drive.usercontent.google.com/download?id=1vzZ-V12x46HdABkkJDlT6gxQuxR2dbzz&export=download&confirm=t"`
3. Fonts: Google Fonts CSS (desktop UA) → TTF for `Tinos` (400) and `Nunito` (wght 900) into `fonts/Tinos.ttf`, `fonts/Nunito.ttf`.
4. SFX (into `sfx/<id>.mp3`): `https://assets.mixkit.co/active_storage/sfx/<id>/<id>-preview.mp3` for ids
   2533 1386 2537 2364 2357 2356 3005 1113 1117 1133 1489 1490; music `https://assets.mixkit.co/music/738/738.mp3` → `sfx/music_738.mp3`.
   Then `cd sfx && python3 ../work/make_keys.py`.
5. Haar cascade: `pip download --no-deps opencv-python-headless==4.10.0.84` and extract
   `cv2/data/haarcascade_frontalface_default.xml` into `work/` (OpenCV 5 ships without it).
6. Copy this folder's files into `work/`, then in `work/`:
   `ffmpeg -i ../raw/video1.mp4 -ac 1 -ar 16000 -f f32le v1.f32`
   `python3 build4.py plan cut` (makes cut3.mov), then `python3 build4.py` → `../Joshua_Video1_v4_HD.mp4`, then `python3 qc4.py`.
7. 360p proxy: `ffmpeg -i ../Joshua_Video1_v4_HD.mp4 -vf scale=360:640:flags=lanczos -c:v libx264 -crf 26 -c:a aac -b:a 96k -movflags +faststart ../Joshua_Video1_v4_proxy360.mp4`

## What v4 contains
- Cuts: frozen audio 17.88–18.07 s (4-frame dissolve); repeated line 66.66–69.78 s (8-frame dissolve); splice at 18.40 s smoothed.
- Title: white box + black Tinos typewriter, 3 lines, drop shadow. HOT TAKE 🌶️ sticker 0.25–5.6 s, chili catches 🔥 at 4.0 s.
- Brand reveal BLACK/HEALTH/MAXING stamp + light sweep + ✊🏿; 💪🏿 at "muscle"; gold underline + ✨ on "live longer";
  Black Body Coach photo card (`bbc_photo.png`, @theblackbodycoach); better job/house/life pills; PRIORITIES list (Health pushed
  to the bottom, then flagged red); 👶🏿 rocking on "grandchildren"; Eat/Train/Lose weight pills; 🤖 on AI; 📈 on investment.
- Music: Mixkit 738 "Hip Hop 02", 0.9 × -14 dB under loudnormed voice, ducked 5 dB in speech.
- QC at handover: captions 0–40 ms after voice onset, max scene score 0.106, overlays ≥21 px clear of padded face box, -14.1 LUFS / -1.6 dBTP.

## Client notes history
v1 → v2: serif font (Tinos), typewriter title, HOT TAKE sticker, SFX. v2 → v3: 2–3 words per caption, chest captions,
white title box, brand reveal, dark skin-tone emojis, list animation, glitch fix, music. v3 → v4: tighter title box + shadow,
fire on chili, "live longer" animation, real BBC photo, baby emoji, music -10%.
