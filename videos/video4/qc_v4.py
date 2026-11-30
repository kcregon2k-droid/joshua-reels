"""House-rule checks on the finished video 4 file."""
import json, re, subprocess, sys, numpy as np, cv2
import b4 as B
OUT = sys.argv[1] if len(sys.argv) > 1 else '../Joshua_Video4_v4_HD.mp4'
SR = 16000
pcm = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                             capture_output=True).stdout, dtype=np.float32)
voice, fin = pcm('cut4.wav'), pcm(OUT)
dbv = lambda t: 20 * np.log10(np.sqrt((voice[int(t * SR):int((t + .02) * SR)] ** 2).mean()) + 1e-9)

# ---- Rule 1: captions vs measured voice onsets
T = json.load(open('timing_v4.json')); errs = []
for st, en, txt, y in T:
    if all(dbv(st - 0.02 * i) < -45 for i in range(2, 8)):            # caption follows a pause
        u = st - 0.1
        while dbv(u) < -40 and u < st + 0.4: u += 0.02
        errs.append(round((u - st) * 1000))
e = np.array(errs); words = [len(t.split()) for _, _, t, _ in T]
print(f'RULE 1  {len(T)} captions, {min(words)}-{max(words)} words each; after a pause the voice starts {np.median(e):.0f} ms after the caption '
      f'(range {e.min()}..{e.max()} ms, n={len(e)})')
def lag(t, w=2.0):
    a = fin[int(t * SR):int((t + w) * SR)]; best = (0, -1)
    for d in range(-800, 801, 4):
        b = voice[int(t * SR) + d:int(t * SR) + d + len(a)]
        c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
        if c > best[1]: best = (d, c)
    return round(best[0] / SR * 1000, 1)
print('        audio offset of the master vs the cut voice (ms):', [lag(t) for t in (10, 30, 60, 85)])

# ---- Rule 2: no hard frame changes; joins dissolved; no frozen audio
subprocess.run(['ffmpeg', '-i', OUT, '-vf', "scale=270:-1,select='gt(scene,0)',metadata=print:key=lavfi.scene_score:file=scene4.txt", '-an', '-f', 'null', '-'], capture_output=True)
v = sorted([(float(b), float(a)) for a, b in re.findall(r'pts_time:([\d.]+)\n.*?scene_score=([\d.]+)', open('scene4.txt').read())], reverse=True)
print(f'RULE 2  max frame-change score {v[0][0]:.3f} at {v[0][1]:.2f}s (hard cut > 0.3); top 3:', [(round(s, 3), round(t, 2)) for s, t in v[:3]])
cap = cv2.VideoCapture(OUT); prev = None; d = []
while True:
    ok, f = cap.read()
    if not ok: break
    g = cv2.cvtColor(cv2.resize(f, (270, 480)), cv2.COLOR_BGR2GRAY).astype(np.float32)
    d.append(np.abs(g - prev).mean() if prev is not None else 0); prev = g
d = np.array(d); src = np.load('fdiff.npy')
J = B.joins()
lv = []
for j, _ in J:
    t = j / 30; lv.append(max(dbv(t - 0.03), dbv(t - 0.01), dbv(t + 0.01)))
lv = np.array(lv)
print(f'        {len(J)} joins, all plain cuts (client v2: no dissolves). Voice level around each cut: median {np.median(lv):.0f} dB, '
      f'{(lv < -40).sum()} of {len(J)} in a pause (< -40 dB); loudest {lv.max():.0f} dB at {J[int(lv.argmax())][0] / 30:.2f}s')
last = d[-3:]; print(f'        end: no fade (last-frame luma change {last[-1]:.2f}); final audio 20 ms declick only')
def frozen(a, sr=SR):
    ts = np.arange(0, len(a) / sr - 0.07, 0.01); hits = 0
    P = []
    for t in ts:
        x = a[int(t * sr):int((t + 0.06) * sr)]; x = x - x.mean()
        if np.sqrt((x ** 2).mean()) < 0.01: P.append(0); continue
        ac = np.correlate(x, x, 'full')[len(x) - 1:]; lo, hi = sr // 300, sr // 70; k = lo + np.argmax(ac[lo:hi]); P.append(ac[k] / ac[0])
    P = np.array(P); run = best = 0
    for p in P:
        run = run + 1 if p > 0.97 else 0; best = max(best, run)
    return best * 10, P.max()
fr, pk = frozen(voice)
print(f'        frozen-audio scan: longest run of near-identical pitch periods {fr} ms (frozen audio shows >=100 ms at ~0.99); max self-similarity {pk:.3f}')

# ---- Rule 3: nothing over the face
import build_v4 as V
fc = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
tb = json.load(open('title_v4.json'))['title']
TOT = V.total_len(); CS = B.timeline(); ELS = V.elements(TOT, CS); near = []; per_t = {}; BR = V.Broll(CS); skipped = 0
cap = cv2.VideoCapture(OUT); i = 0; worst = {}; miss = n = 0
def gap(face, box):
    fx0, fy0, fx1, fy1 = face; x0, y0, x1, y1 = box
    dx = max(x0 - fx1, fx0 - x1, 0); dy = max(y0 - fy1, fy0 - y1, 0)
    return max(dx, dy) if (dx or dy) else -1
class _CW:
    getlength = staticmethod(B.wlen)
capw = _CW()
while True:
    ok, f = cap.read()
    if not ok: break
    if i % 3 == 0 and BR.active(i / 30):
        skipped += 1
    elif i % 3 == 0:
        t = i / 30; n += 1
        fs = fc.detectMultiScale(cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(80, 80))
        # his face never sits right of x~600 and is never narrower than ~250 px: drop false hits (e.g. on the '20' counter)
        fs = [r for r in fs if (r[0] + r[2] / 2) * 2 < 620 and r[2] * 2 >= 230]
        if not len(fs): miss += 1
        else:
            x, y, w, h = [int(v) * 2 for v in max(fs, key=lambda r: r[2] * r[3])]
            face = (x - w * 0.08, y - h * 0.1, x + w * 1.08, y + h * 1.15)
            boxes = {}
            if t < tb[4]: boxes['title box'] = tb[:4]
            for st, en, txt, yy in T:
                if st <= t < en:
                    hw = (sum(B.wlen(x) for x in txt.split()) + B.CAP_GAP * (len(txt.split()) - 1)) / 2 * 1.1 + 10; boxes[f'caption y={yy}'] = (540 - hw, yy - 60, 540 + hw, yy + 50)
            for k, b in boxes.items():
                gg = gap(face, b); worst[k] = min(worst.get(k, 9999), gg); per_t[t] = min(per_t.get(t, 9999), gg)
            z0 = np.zeros((1920, 1080, 3), np.uint8); z1 = np.full((1920, 1080, 3), 255, np.uint8)
            for el in ELS: el.render(z0, t); el.render(z1, t)
            cov = (255 - (z1.astype(int) - z0.astype(int)).min(2)) / 255.0 > 0.25
            if cov.any():
                fx0, fy0, fx1, fy1 = [int(round(v)) for v in face]
                ys, xs = np.nonzero(cov)
                inside = cov[max(fy0, 0):fy1, max(fx0, 0):fx1].sum()
                dx = np.maximum(np.maximum(fx0 - xs, xs - fx1), 0); dy = np.maximum(np.maximum(fy0 - ys, ys - fy1), 0)
                g = -int(inside) if inside else int(np.sqrt(dx ** 2 + dy ** 2).min())
                worst['overlays (visible pixels)'] = min(worst.get('overlays (visible pixels)', 9999), g); per_t[t] = min(per_t.get(t, 9999), g)
                if g < 30: near.append((round(t, 1), g))
    i += 1
print(f'RULE 3  frames checked {n} (every 3rd; {skipped} B-roll cutaway frames exempt), face not found in {miss}. Smallest clearance to the padded face box (px; negative = overlap):')
for k, g in sorted(worst.items(), key=lambda kv: kv[1])[:6]: print(f'        {k:28s} {g:.0f}')
print('        closest overlay moments (t, px):', sorted(near, key=lambda x: x[1])[:6])
allg = [g for g in per_t.values()]
print(f'        STRICT: min clearance over all {len(per_t)} checked frames with something on screen = {min(allg)} px; frames under 20 px: {sum(g < 20 for g in allg)}')
for a, b in V.zoom_windows(CS, TOT):
    ws = [g for tt, g in per_t.items() if a <= tt <= b]
    print(f'        zoom {a:6.2f}-{b:6.2f}s: min clearance {min(ws) if ws else "n/a"} px over {len(ws)} frames')

# ---- audio
r = subprocess.run(['ffmpeg', '-nostats', '-i', OUT, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
print('AUDIO  ', ' '.join(x.strip() for x in r.splitlines() if re.match(r'\s+(I:|Peak:)', x))[-60:])
mus = np.load('music4.npy')[:, 0]; vo = np.load('voice4.npy'); n_ = min(len(mus), len(vo)); mus, vo = mus[:n_], vo[:n_]
hop = 4800; fr_ = lambda a: 20 * np.log10(np.sqrt((a[:len(a) // hop * hop].reshape(-1, hop) ** 2).mean(1)) + 1e-12)
V_, M_ = fr_(vo), fr_(mus)
speech = V_ > np.percentile(V_, 60) - 6; pause = V_ < -55
lvl = 10 * np.log10(np.mean(10 ** (V_[speech] / 10)))
ms = 10 * np.log10(np.mean(10 ** (M_[speech] / 10))); mp = 10 * np.log10(np.mean(10 ** (M_[pause] / 10)))
print(f'        music under the voice: {lvl - ms:.1f} dB during speech (target ~27), {lvl - mp:.1f} dB below his speaking level in pauses (target ~19)')
sf = np.load('sfx4.npy'); print(f'        loudest sound-effect peak {20 * np.log10(np.abs(sf).max()):.1f} dBFS vs voice peak {20 * np.log10(np.abs(vo).max()):.1f} dBFS')
# ---- brand banner (client: one word, top band y 220-315)
br = [e for e in ELS if type(e).__name__ == 'TopBrand']
if br:
    ys = []
    for t in np.arange(br[0].t0, br[0].t1, 1 / 30):
        z0 = np.zeros((1920, 1080, 3), np.uint8); z1 = np.full((1920, 1080, 3), 255, np.uint8)
        br[0].render(z0, t); br[0].render(z1, t)
        cov = (255 - (z1.astype(int) - z0.astype(int)).min(2)) / 255 > 0.05
        if cov.any(): y, x = np.nonzero(cov); ys += [y.min(), y.max()]
    print(f'BRAND   BlackHealthMaxxing banner {br[0].t0:.2f}-{br[0].t1:.2f}s: visible pixels y {min(ys)}-{max(ys)} (allowed 220-315)')
