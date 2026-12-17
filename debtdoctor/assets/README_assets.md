# Small Debt Doctor assets (committed so every clip session matches clip A)
- `sfx/ghost_sfx.wav`: transition swish = PREMIUM "Glitch & Flicker/Glitch (1).wav" (0.30-0.62 s, exp fade-in 0.20 s,
  fade-out 0.07 s, highpass 300 Hz) layered with "Whoosh 2 - Fast, Airy.wav" at -3 dB offset 0.15 s, normalised to -6 dBFS;
  fitted to the reference swish at 15.8 s (band error 3.4 dB). Engine: `"sfx": {"wash"|"ghost": [file, -8, -0.41]}`.
- `sfx/prism_glitch.wav`: PREMIUM "Glitch & Flicker/Glitch (3).wav" 0-0.25 s, fades, highpass 250 Hz. `"prism"|"endcard": [file, -15, -0.05|-0.10]`.
- `sfx/sub_drop.wav` (PREMIUM "Impact & Hit/Impact, Sub, Drop.wav") and `sfx/soft_click.mp3` (UI "digital-ui-soft-click..."):
  CTA card thumps/ticks (used by debtdoctor/cta/render_cta.py).
- `fonts/Anton.woff2`: https://fonts.gstatic.com/s/anton/v27/1Ptgg87LROyAm3Kz-C8.woff2 (Latin subset).
- `bill_portrait.png`: `ffmpeg -ss 336.5 -i raw/debtdoctor/v2_raw.mp4 -frames:v 1 -vf "crop=400:400:250:215" bill_portrait.png`.
- Music (NOT committed, 7.4 MB user upload): "two-wheels-good-endelos-main-version-41481-03-04.mp3". Cut per clip with
  `python3 debtdoctor/music_bed.py TRACK work/debtdoctor/X_music_bed.wav <main + 4.9167>`; engine
  `"music": {"src": "work/debtdoctor/X_music_bed.wav", "start": 0, "gain_db": -16, "duck_threshold": 0.02, "duck_ratio": 6}`.
Setup for a fresh container: `mkdir -p work/debtdoctor/sfx work/debtdoctor/cta/fonts && cp debtdoctor/assets/sfx/* work/debtdoctor/sfx/ &&
cp debtdoctor/assets/fonts/Anton.woff2 work/debtdoctor/cta/fonts/ && cp debtdoctor/assets/bill_portrait.png work/debtdoctor/cta/avatar.png`
