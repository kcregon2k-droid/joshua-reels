"""Camera: slow 6% eased push-in for the whole video + emphasis zooms (+7%, 0.55 s ease in/out) on ~5 punchy lines.

Each zoom is centred on the MEDIAN tracked face of its window (steady, no drift) and stacks on top of the push-in.
Zooms enlarge the face: overlays shown during a zoom must still pass the 20 px face-clearance rule on the zoomed frames.
"""
import json
import numpy as np
from .paths import W, H, FPS

PUSH, ZOOM_AMT, ZOOM_RAMP = 0.06, 0.07, 0.55
CX, CY = 540, 620                     # push-in centre (between his eyes and chin in the usual framing)


def ease_io(u): return u * u * (3 - 2 * u)
def clamp(u): return max(0.0, min(1.0, u))


def face_track(P, faces_json=None, min_w=230, max_cx=620):
    """Output frame -> tracked face centre (nearest checked source frame). Filters false hits (small, or right of his face)."""
    F = {int(k): v for k, v in json.load(open(faces_json or P.wpath('faces_src.json'))).items()}
    ks = np.array(sorted(k for k, v in F.items() if v[2] >= min_w and v[0] + v[2] / 2 < max_cx))
    cxy = np.array([(F[k][0] + F[k][2] / 2, F[k][1] + F[k][3] / 2) for k in ks]); sf = P.src_frames()
    def at(k):
        j = np.searchsorted(ks, sf[k]); j = min(max(j, 1), len(ks) - 1)
        return cxy[j - 1] if abs(ks[j - 1] - sf[k]) < abs(ks[j] - sf[k]) else cxy[j]
    return at


def camera(P, windows, faces_json=None):
    """Returns M(i) -> 2x3 affine for output frame i. `windows` = [(t0, t1), ...] from caption word anchors:
    (find(word) - 0.3, find(word, end=True) + 0.3..0.35). Aim for ~5 windows, ~10% of runtime."""
    at = face_track(P, faces_json); nf = len(P.src_frames())
    centres = [np.median([at(k) for k in range(int(a * FPS), min(int(b * FPS), nf - 1))], axis=0) for a, b in windows]
    def M(i):
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + PUSH * u
        M1 = np.array([[s, 0, CX - s * CX], [0, s, CY - s * CY], [0, 0, 1]], np.float64)
        t = i / FPS; z = 0.0; c = None
        for (a, b), cc in zip(windows, centres):
            e = ease_io(clamp((t - a) / ZOOM_RAMP)) * ease_io(clamp((b - t) / ZOOM_RAMP))
            if e > z: z, c = e, cc
        if z > 0:
            p = M1 @ np.array([c[0], c[1], 1.0]); k = 1 + ZOOM_AMT * z
            M1 = np.array([[k, 0, p[0] - k * p[0]], [0, k, p[1] - k * p[1]], [0, 0, 1]]) @ M1
        return np.float32(M1[:2])
    return M


def zoom_share(windows, total):
    s = sum(b - a for a, b in windows); return s, s / total


def frames(P):
    """Yield (k, frame) output frames: source minus the cuts, every join a plain cut (client 30 Nov: no dissolves)."""
    import cv2
    keep = set(P.src_frames()); cap = cv2.VideoCapture(P.src); i = k = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if i in keep: yield k, f; k += 1
        i += 1
