"""Cut a music track to an exact length the way a music editor would: groove body from a bar downbeat, then a
bar-aligned splice (30 ms crossfade) into the track's own outro, so the recorded ending lands on the last frame.
No artificial fade.

Usage: music_bed.py TRACK OUT.wav TOTAL_SECONDS [--body-from 16.0] [--outro-from 176.0]
"""
import argparse, subprocess, numpy as np, librosa

ap = argparse.ArgumentParser()
ap.add_argument('track'); ap.add_argument('out'); ap.add_argument('total', type=float)
ap.add_argument('--body-from', type=float, default=16.0, help='earliest body start (s); snapped to the next downbeat')
ap.add_argument('--outro-from', type=float, default=176.0, help='approximate outro start (s); snapped to a downbeat')
a = ap.parse_args()

SR = 48000
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.track, '-ac', '2', '-ar', str(SR), '-f', 's16le', '-'],
                     capture_output=True, check=True).stdout
y = np.frombuffer(raw, np.int16).astype(np.float32).reshape(-1, 2) / 32768
mono = librosa.resample(y.mean(1), orig_sr=SR, target_sr=22050)
_, bf = librosa.beat.beat_track(y=mono, sr=22050)
beats = librosa.frames_to_time(bf, sr=22050)
onset = librosa.onset.onset_strength(y=mono, sr=22050)
ot = librosa.frames_to_time(np.arange(len(onset)), sr=22050)
strength = np.interp(beats, ot, onset)
phase = int(np.argmax([strength[p::4].mean() for p in range(4)]))   # downbeat = strongest of the 4 beat phases
down = beats[phase::4]
bar = float(np.median(np.diff(down)))

b0 = float(down[np.searchsorted(down, a.body_from)])
o0 = float(down[np.argmin(np.abs(down - a.outro_from))])
end = len(y) / SR
# trim the dead tail of the recording (below -60 dB) so "the ending" means audible ending
env = 20 * np.log10(np.sqrt((y.mean(1)[:int(end * 100) * (SR // 100)].reshape(-1, SR // 100) ** 2).mean(1)) + 1e-9)
end = (np.where(env > -60)[0][-1] + 1) / 100
outro = end - o0
nb = max(1, int(np.floor((a.total - outro) / bar)))                 # whole bars of body
body = nb * bar
lead = a.total - outro - body                                       # partial bar before the first full one
start = b0 - lead
assert start >= 0, 'track too short before the body start'
xf = int(0.03 * SR)
A = y[int(start * SR): int((b0 + body) * SR) + xf]
B = y[int(o0 * SR): int(end * SR)]
r = np.linspace(0, 1, xf)[:, None]
mix = np.concatenate([A[:-xf], A[-xf:] * (1 - r) + B[:xf] * r, B[xf:]])
n = int(round(a.total * SR))
mix = np.pad(mix, ((0, max(0, n - len(mix))), (0, 0)))[:n]
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', a.out],
               input=mix.astype(np.float32).tobytes(), check=True)
print(f'tempo {60 / (bar / 4):.1f} BPM, bar {bar:.3f} s; body {start:.2f}-{b0 + body:.2f} s ({nb} bars + {lead:.2f} s lead-in), '
      f'outro {o0:.2f}-{end:.2f} s; splice at output {b0 + body - start:.2f} s; total {a.total:.3f} s -> {a.out}')
