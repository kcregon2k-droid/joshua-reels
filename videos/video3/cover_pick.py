"""Rank sharp, closed-mouth frames in pauses (kept footage only)."""
import numpy as np, cv2, json, b3
SR = 16000; a = np.fromfile('v3.f32', np.float32)
db = lambda t, h=0.04: 20 * np.log10(np.sqrt((a[int(t * SR):int((t + h) * SR)] ** 2).mean()) + 1e-9)
F = {int(k): v for k, v in json.load(open('faces_src.json')).items()}
keep = set(b3.src_frames()); cap = cv2.VideoCapture(b3.SRC); i = 0; rows = []
while True:
    ok, f = cap.read()
    if not ok: break
    if i in F and i in keep and F[i][2] >= 230 and F[i][0] + F[i][2] / 2 < 620:
        t = i / 30
        quiet = max(db(t - 0.12), db(t - 0.06), db(t), db(t + 0.04)) < -45          # in a pause: mouth at rest
        if quiet:
            x, y, w, h = F[i]
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
            face = g[y:y + h, x:x + w]; sharp = cv2.Laplacian(face, cv2.CV_64F).var()
            m = g[y + int(h * 0.68):y + int(h * 0.86), x + int(w * 0.32):x + int(w * 0.68)]   # mouth region
            dark = (m < 45).mean(); teeth = (m > 190).mean()
            eyes = g[y + int(h * 0.30):y + int(h * 0.45), x + int(w * 0.2):x + int(w * 0.8)]
            rows.append(dict(i=i, t=round(t, 2), sharp=round(sharp, 1), dark=round(dark, 3), teeth=round(teeth, 3), eye_std=round(float(eyes.std()), 1), w=w))
    i += 1
for r in rows: r['score'] = r['sharp'] * (1 - 4 * r['dark']) * (1 - 6 * r['teeth']) * (r['eye_std'] / 40)
rows.sort(key=lambda r: -r['score'])
pick = []
for r in rows:
    if all(abs(r['i'] - p['i']) > 45 for p in pick): pick.append(r)
    if len(pick) == 12: break
json.dump(pick, open('cover_cands.json', 'w'), indent=1)
for p in pick: print(p)
ims = []
cap = cv2.VideoCapture(b3.SRC)
for p in pick:
    cap.set(cv2.CAP_PROP_POS_FRAMES, p['i']); ok, f = cap.read()
    x, y, w, h = F[p['i']]; c = f[max(y - 60, 0):y + h + 80, max(x - 60, 0):x + w + 60]
    c = cv2.resize(c, (300, int(300 * c.shape[0] / c.shape[1]))); c = cv2.resize(c, (300, 380))
    cv2.putText(c, f"{p['t']}s #{len(ims)}", (6, 24), 0, 0.7, (0, 255, 255), 2); ims.append(c)
cv2.imwrite('/tmp/claude-0/-home-user-joshua-reels/cd16dd57-6bac-54b6-ad1d-584cb7f15971/scratchpad/cands.jpg', np.vstack([np.hstack(ims[:6]), np.hstack(ims[6:12])]))
