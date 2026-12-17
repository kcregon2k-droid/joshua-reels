"""One-shot CTA end card for a Debt Doctor clip.

Usage: python3 debtdoctor/cta/make_cta.py debtdoctor/videoN/X.json [--avatar work/debtdoctor/cta/avatar.png]

1. renders the clip's last clean frame (before the end-card transition) at 1080x1920 with NO captions,
2. renders the CTA card over it (debtdoctor/cta/render_cta.py: HTML/CSS + Node Playwright, 24 fps, 4.92 s, quiet SFX),
3. points the clip's "endcard" at the new file: {"src": work/debtdoctor/cta/<X>_cta.mov, "from": 0, "to": 4.9167}.
Re-run it whenever the clip's last section changes (the card picks up from that exact frame).
Avatar: square host portrait. The default was cut from the episode at 336.5 s:
  ffmpeg -ss 336.5 -i raw/debtdoctor/v2_raw.mp4 -frames:v 1 -vf "crop=400:400:250:215" work/debtdoctor/cta/avatar.png
Fonts: work/debtdoctor/cta/fonts/Anton.woff2 (Latin subset from Google Fonts:
  https://fonts.gstatic.com/s/anton/v27/1Ptgg87LROyAm3Kz-C8.woff2).
"""
import argparse, json, os, subprocess, tempfile, sys, pathlib

R = pathlib.Path('/home/user/joshua-reels')
ap = argparse.ArgumentParser()
ap.add_argument('config'); ap.add_argument('--avatar', default='work/debtdoctor/cta/avatar.png')
a = ap.parse_args()
cfg_path = R / a.config if not a.config.startswith('/') else pathlib.Path(a.config)
C = json.load(open(cfg_path))
name = cfg_path.stem
FPS = C.get('fps', 24)
n_main = sum(round(b * FPS) - round(e * FPS) for e, b in C['segments'])
t_last = (n_main - 8) / FPS                     # last frame clear of the end-card transition
tmp = tempfile.mkdtemp()
empty = os.path.join(tmp, 'nowords.json'); open(empty, 'w').write('[]')
C2 = dict(C, words=empty); cfg2 = os.path.join(tmp, 'nocap.json'); json.dump(C2, open(cfg2, 'w'))
bg = os.path.join(tmp, 'last')
subprocess.run([sys.executable, str(R / 'debtdoctor/build_reel.py'), cfg2, bg, '--height', '1920', '--frames', f'{t_last:.3f}'],
               check=True, capture_output=True)
bg_png = f'{bg}_{t_last:06.2f}.png'
out = R / f'work/debtdoctor/cta/{name}_cta.mov'
subprocess.run([sys.executable, str(R / 'debtdoctor/cta/render_cta.py'), bg_png, str(R / a.avatar), str(out)], check=True)
C['endcard'] = {'src': str(out.relative_to(R)), 'from': 0.0, 'to': 4.9167}
json.dump(C, open(cfg_path, 'w'), indent=1); open(cfg_path, 'a').write('\n')
print(f'CTA ready: {out} (backdrop = caption-free frame at {t_last:.2f} s); {cfg_path.name} endcard updated.')
print('If the clip uses music, re-cut the bed to the new total: python3 debtdoctor/music_bed.py TRACK OUT.wav <main + 4.9167>')
