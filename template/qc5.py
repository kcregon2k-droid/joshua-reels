"""House-rule checks on the finished v3 file."""
import json, re, subprocess, numpy as np, cv2
OUT, CUTF = '../Joshua_Video1_v5_HD.mp4', 'cut3.mov'
SR = 16000
pcm = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                             capture_output=True).stdout, dtype=np.float32)
voice, fin = pcm(CUTF), pcm(OUT)
dbv = lambda t: 20 * np.log10(np.sqrt((voice[int(t * SR):int((t + .02) * SR)] ** 2).mean()) + 1e-9)

# ---- Rule 1
T = json.load(open('timing_v5.json'))
errs = []
for st, en, txt, y in T:
    if all(dbv(st - 0.02 * i) < -45 for i in range(2, 8)):
        u = st - 0.1
        while dbv(u) < -40 and u < st + 0.4: u += 0.02
        errs.append(round((u - st) * 1000))
e = np.array(errs)
words = [len(t.split()) for _, _, t, _ in T]
print(f'RULE 1  {len(T)} captions, words per caption {min(words)}-{max(words)}; after a pause the voice starts {np.median(e):.0f} ms after the caption (range {e.min()}..{e.max()} ms)')
def lag(t, w=2.0):
    a = fin[int(t * SR):int((t + w) * SR)]; best = (0, -1)
    for d in range(-800, 801, 4):
        b = voice[int(t * SR) + d:int(t * SR) + d + len(a)]
        c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
        if c > best[1]: best = (d, c)
    return round(best[0] / SR * 1000, 1)
print('        audio offset vs voice track (ms):', [lag(t) for t in (10, 30, 60, 85)])

# ---- Rule 2
subprocess.run(['ffmpeg', '-i', OUT, '-vf', "scale=270:-1,select='gt(scene,0)',metadata=print:key=lavfi.scene_score:file=scene5.txt", '-an', '-f', 'null', '-'], capture_output=True)
v = sorted([(float(b), float(a)) for a, b in re.findall(r'pts_time:([\d.]+)\n.*?scene_score=([\d.]+)', open('scene5.txt').read())], reverse=True)
print(f'RULE 2  max frame-change score {v[0][0]:.3f} at {v[0][1]:.2f}s (hard cut > 0.3); top 3:', [(round(s, 3), round(t, 2)) for s, t in v[:3]])
bx = json.load(open('boxes_v5.json')); jj = bx['splice']
cap = cv2.VideoCapture(OUT); cap.set(cv2.CAP_PROP_POS_FRAMES, jj - 6); prev = None; ds = []
for k in range(12):
    ok, f = cap.read(); g = cv2.cvtColor(cv2.resize(f, (270, 480)), cv2.COLOR_BGR2GRAY).astype(float)
    if prev is not None: ds.append(round(np.abs(g - prev).mean(), 2))
    prev = g
print(f'        old splice at frame {jj}: frame-to-frame change around it {ds} (source had a 5.8 spike)')

# frozen tone gone? pitch wobble right before "is that whilst"
def wobble(s, e):
    p = []
    for t in np.arange(s, e, 0.01):
        x = voice[int(t * SR):int((t + 0.04) * SR)]; x = x - x.mean(); ac = np.correlate(x, x, 'full')[len(x) - 1:]
        lo, hi = SR // 300, SR // 70; k = lo + np.argmax(ac[lo:hi])
        if ac[k] / (ac[0] + 1e-9) > 0.5: p.append(SR / k)
    p = np.array(p); return len(p), 100 * p.std() / p.mean() if len(p) else 0
n, wb = wobble(17.80, 18.00)
print(f'        steady (frozen) voiced frames left before "is": {n} frames, pitch wobble {wb:.1f}%')

# ---- Rule 3
fc = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
tb = json.load(open('title_v5.json'))['title']
import build5 as V3
TOT, CS = V3.timeline(); ELS = V3.elements(TOT, CS); near = []
cap = cv2.VideoCapture(OUT); i = 0; worst = {}; miss = n = 0
def gap(face, box):
    fx0, fy0, fx1, fy1 = face; x0, y0, x1, y1 = box
    dx = max(x0 - fx1, fx0 - x1, 0); dy = max(y0 - fy1, fy0 - y1, 0)
    return max(dx, dy) if (dx or dy) else -1
while True:
    ok, f = cap.read()
    if not ok: break
    if i % 3 == 0:
        t = i / 30; n += 1
        fs = fc.detectMultiScale(cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(80, 80))
        if not len(fs): miss += 1
        else:
            x, y, w, h = [int(v) * 2 for v in max(fs, key=lambda r: r[2] * r[3])]
            face = (x - w * 0.08, y - h * 0.1, x + w * 1.08, y + h * 1.15)
            boxes = {}
            if t < tb[4]: boxes['title box'] = tb[:4]
            for st, en, txt, yy in T:
                if st <= t < en: boxes[f'caption y={yy}'] = (40, yy - 55, 1000, yy + 55)
            for k, b in boxes.items(): worst[k] = min(worst.get(k, 9999), gap(face, b))
            # overlays: measure the actually visible pixels (alpha > 0.25) against the face box
            z0 = np.zeros((1920, 1080, 3), np.uint8); z1 = np.full((1920, 1080, 3), 255, np.uint8)
            for e in ELS: e.render(z0, t); e.render(z1, t)
            cov = (255 - (z1.astype(int) - z0.astype(int)).min(2)) / 255.0 > 0.25
            if cov.any():
                fx0, fy0, fx1, fy1 = [int(round(v)) for v in face]
                ys, xs = np.nonzero(cov)
                inside = cov[max(fy0, 0):fy1, max(fx0, 0):fx1].sum()
                dx = np.maximum(np.maximum(fx0 - xs, xs - fx1), 0); dy = np.maximum(np.maximum(fy0 - ys, ys - fy1), 0)
                g = -int(inside) if inside else int(np.sqrt(dx ** 2 + dy ** 2).min())
                worst['overlays (visible pixels)'] = min(worst.get('overlays (visible pixels)', 9999), g)
                if g < 30: near.append((round(t, 1), g))
    i += 1
print(f'RULE 3  frames checked {n}, face not found {miss}. Smallest clearance (px, padded boxes; negative = overlap):')
for k, g in sorted(worst.items(), key=lambda kv: kv[1])[:10]: print(f'        {k:26s} {g:.0f}')
print('        closest overlay moments (t, px; negative = pixels on the face):', sorted(near, key=lambda x: x[1])[:8])

# ---- audio
r = subprocess.run(['ffmpeg', '-nostats', '-i', OUT, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
print('AUDIO  ', ' '.join(x.strip() for x in r.splitlines() if re.match(r'\s+(I:|Peak:)', x))[:80])
mus = np.load('music5.npy'); s = np.load('sfx5.npy'); mix = np.fromfile('mix5.f32', np.float32).reshape(-1, 2)
n_ = min(len(mix), len(mus), len(s)); vn = mix[:n_, 0] - mus[:n_, 0] - s[:n_]; m = mus[:n_, 0]
voice = vn
rms = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-12)
print(f'        music bed RMS {rms(m):.1f} dBFS vs voice RMS {rms(voice):.1f} dBFS (after loudness); loudest effect peak {20*np.log10(np.abs(s).max()):.1f} dBFS')
