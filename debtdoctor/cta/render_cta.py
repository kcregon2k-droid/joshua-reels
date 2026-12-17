"""Render the Debt Doctor CTA end card (cta.html) frame by frame with Playwright, plus its SFX track.

Usage: render_cta.py BG.png AVATAR.png OUT.mp4 [--fps 24] [--dur 4.9]
BG = the last frame of the conversation (the card picks up from it); AVATAR = square host portrait.
SFX (reference style, very quiet): sub thump on the logo, soft ticks on the headline, host row and button.
"""
import argparse, os, subprocess, tempfile, pathlib

ap = argparse.ArgumentParser()
ap.add_argument('bg'); ap.add_argument('avatar'); ap.add_argument('out')
ap.add_argument('--fps', type=int, default=24); ap.add_argument('--dur', type=float, default=4.9)
ap.add_argument('--root', default='/home/user/joshua-reels')
ap.add_argument('--sfx', default='off', choices=['on', 'off'], help='quiet thumps/ticks (client: off)')
a = ap.parse_args()
R = pathlib.Path(a.root); HERE = pathlib.Path(__file__).resolve().parent
html = (HERE / 'cta.html').read_text()
for k, v in {'ANTON_URL': R / 'work/debtdoctor/cta/fonts/Anton.woff2', 'BG_URL': pathlib.Path(a.bg).resolve(),
             'AVATAR_URL': pathlib.Path(a.avatar).resolve(), 'LOGO_URL': R / 'debtdoctor/assets/logo.png'}.items():
    html = html.replace(k, 'file://' + str(v))
tmp = tempfile.mkdtemp()
page_path = os.path.join(tmp, 'cta.html'); open(page_path, 'w').write(html)
n = round(a.dur * a.fps)
subprocess.run(['node', str(HERE / 'frames.js'), page_path, tmp, str(a.fps), str(n)], check=True)
S = R / 'work/debtdoctor/sfx'
# SFX cue sheet (seconds, file, gain dB): measured reference end card = soft low thumps + small ticks, ~25 dB under speech
cues = [(0.30, S / 'sub_drop.wav', -20), (0.66, S / 'soft_click.mp3', -22), (1.72, S / 'soft_click.mp3', -24),
        (2.08, S / 'sub_drop.wav', -24), (2.10, S / 'soft_click.mp3', -22)]
if a.sfx == 'off': cues = []
ins = []; fc = []
for j, (t, f, g) in enumerate(cues):
    ins += ['-i', str(f)]; ms = int(t * 1000)
    fc.append(f'[{j + 1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,adelay={ms}|{ms}[c{j}]')
if cues:
    fc.append(f'{"".join(f"[c{j}]" for j in range(len(cues)))}amix=inputs={len(cues)}:normalize=0,'
              f'apad,atrim=0:{n / a.fps:.4f}[aout]')
else:                                            # silent track (the engine concatenates the card's audio)
    ins += ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']
    fc.append(f'[1:a]atrim=0:{n / a.fps:.4f}[aout]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(a.fps), '-i', os.path.join(tmp, 'f%04d.png')] + ins +
               ['-filter_complex', ';'.join(fc), '-map', '0:v', '-map', '[aout]', '-c:v', 'libx264', '-crf', '14',
                '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', a.out],
               check=True)
print('wrote', a.out, n, 'frames')
