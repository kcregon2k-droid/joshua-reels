"""Estimate the similarity transform (scale, tx, ty) mapping a speaker's gallery tile -> that speaker's solo view.
Uses frame pairs either side of each gallery<->solo switch; ORB + RANSAC on the static background.
Usage: view_transform.py SRC who(guest|host) t_switch1 [t_switch2 ...] -> prints JSON {s, tx, ty}"""
import sys, json, subprocess, numpy as np, cv2
src, who = sys.argv[1], sys.argv[2]
ts = [float(t) for t in sys.argv[3:]]
FPS = 24
def frame(t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.4f}', '-i', src, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920)
def seam(g):
    return np.abs(g[:, 960].astype(float) - g[:, 959]).mean() > 3 * max(np.abs(np.diff(g[:, 940:958].astype(float), axis=1)).mean(), 1)
orb = cv2.ORB_create(4000)
res = []
for t in ts:
    for dt in (0.0, 0.25, 0.5):
        a = frame(t - 2 / FPS - dt); b = frame(t + 1 / FPS + dt)
        gal, solo = (a, b) if seam(a) else (b, a)
        if not seam(gal) or seam(solo): continue
        tile = gal[:, 960:] if who == 'guest' else gal[:, :960]
        k1, d1 = orb.detectAndCompute(tile, None); k2, d2 = orb.detectAndCompute(solo, None)
        m = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(d1, d2)
        p1 = np.float32([k1[x.queryIdx].pt for x in m]); p2 = np.float32([k2[x.trainIdx].pt for x in m])
        M, inl = cv2.estimateAffinePartial2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if M is None: continue
        s = float(np.hypot(M[0, 0], M[1, 0]))
        res.append((s, float(M[0, 2]), float(M[1, 2]), int(inl.sum())))
        print(f't={t} dt={dt}: scale {s:.4f} tx {M[0, 2]:.1f} ty {M[1, 2]:.1f} inliers {int(inl.sum())}/{len(m)}', file=sys.stderr)
r = np.array(res)
out = {'s': round(float(np.median(r[:, 0])), 5), 'tx': round(float(np.median(r[:, 1])), 2), 'ty': round(float(np.median(r[:, 2])), 2)}
print(json.dumps(out))
