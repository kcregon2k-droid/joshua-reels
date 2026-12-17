"""Render clip F's liquid-glass end card (F_cta_glass.html) frame by frame with the shared debtdoctor/cta/frames.js.
Silent (the user asked for no SFX on the end card). Usage: python3 debtdoctor/video2/F_cta_glass.py OUT.mov [--still T_ms PNG]"""
import argparse, os, pathlib, subprocess, tempfile

R = pathlib.Path('/home/user/joshua-reels'); HERE = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--fps', type=int, default=24); ap.add_argument('--dur', type=float, default=4.9167)
a = ap.parse_args()
html = (HERE / 'F_cta_glass.html').read_text()
for k, v in {'ANTON_URL': R / 'work/debtdoctor/cta/fonts/Anton.woff2', 'AVATAR_URL': R / 'work/debtdoctor/cta/avatar.png',
             'LOGO_URL': R / 'debtdoctor/assets/logo.png'}.items():
    html = html.replace(k, 'file://' + str(v))
tmp = tempfile.mkdtemp(); page = os.path.join(tmp, 'cta.html'); open(page, 'w').write(html)
n = round(a.dur * a.fps)
subprocess.run(['node', str(R / 'debtdoctor/cta/frames.js'), page, tmp, str(a.fps), str(n)], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(a.fps), '-i', os.path.join(tmp, 'f%04d.png'),
                '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-map', '0:v', '-map', '1:a', '-t', f'{n / a.fps:.6f}',
                '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'pcm_s16le', a.out], check=True)
print('wrote', a.out, n, 'frames')
