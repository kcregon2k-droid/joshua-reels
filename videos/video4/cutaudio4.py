"""cut3.wav: source audio (48 kHz mono) with the two removals joined by 20 ms equal-power-ish (triangular) crossfades.
Length is preserved exactly like ffmpeg acrossfade with +/-10 ms handles."""
import numpy as np, subprocess, wave
import b4 as b3
SR = 48000
a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', b3.SRC, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
a = a[:int(b3.NSRC / b3.FPS * SR)]
# de-click the editor's hard joins: where audio jumps straight out of near-silence, fade in over 6 ms
fixed = []
for sp in b3.SPLICES:
    c = int(sp / b3.FPS * SR); w0 = c - int(0.03 * SR)
    d = np.abs(np.diff(a[w0:c + int(0.03 * SR)])); k = w0 + int(np.argmax(d))
    pre = a[k - int(0.01 * SR):k - 24]
    if 20 * np.log10(np.sqrt((pre ** 2).mean()) + 1e-9) < -55 and d.max() > 0.006:
        r = int(0.006 * SR); s0 = k - 48
        a[s0:s0 + r] *= np.sin(np.linspace(0, np.pi / 2, r)) ** 2; fixed.append(round(sp / b3.FPS, 2))
print('de-clicked joins at', fixed)
# head trim: the output starts at the end of the first removal, with a 10 ms fade-in (no click, no audible fade)
CUTS = list(b3.CUTS)
if CUTS[0][0] <= 0:
    s0 = int(round(CUTS[0][1] * SR)); off = CUTS[0][1]
    a = a[s0:].copy(); fi = int(0.01 * SR); a[:fi] *= np.linspace(0, 1, fi)
    CUTS = [(ta - off, tb - off) for ta, tb in CUTS[1:]]
x = int(0.02 * SR); h = x // 2
ramp = np.linspace(0, 1, x, dtype=np.float32)
y = a[:int(round(CUTS[0][0] * SR)) + h].copy()
for k, (ta, tb) in enumerate(CUTS):
    ib = int(round(tb * SR))
    nxt = int(round(CUTS[k + 1][0] * SR)) + h if k + 1 < len(CUTS) else len(a)
    B = a[ib - h:nxt]
    y[-x:] = y[-x:] * (1 - ramp) + B[:x] * ramp
    y = np.concatenate([y, B[x:]])

w = wave.open('cut4.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print('cut audio', round(len(y) / SR, 4), 's; expected', round(len(b3.src_frames()) / b3.FPS, 4))
