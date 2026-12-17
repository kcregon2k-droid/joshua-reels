"""Transition / reveal effects measured frame-by-frame from the Debt Doctor reference reel.

All effects work on the finished composite (video + captions + pill + logo), exactly like the reference,
where captions and the logo smear together with the picture. Timings are given at the reference's 30 fps
and resampled to the output fps by `sequence()`.

Reference map (sample.mp4, 30 fps):
  wash   2.60-2.77 s  split->full: outgoing lifts to a milky white wash with a slight push-in, incoming
                       starts washed + soft and clears over ~4 frames.
  ghost 15.80-15.90 s full->split: outgoing gets an RGB fringe, incoming is a double exposure (1.12x zoomed
                       copy) with RGB split, haze and blur, clearing over 3 frames.
  prism 31.03-31.30 s split->full and 64.53-64.73 s into the end card: zoom + RGB fringe, two frames of
                       vertical rainbow streak smear, ONE clean flicker frame, a full rainbow haze frame,
                       then a chromatic blur that settles over 3-4 frames.
  settle  7.30 s      cut into B-roll: 3-4 % zoom that settles in 2 frames (otherwise a hard cut).
  intro  0.00-0.23 s  first frame black with the logo as glitch strips; logo resolves by ~0.17 s; the hook
                       pill opens from a thin line with horizontal motion blur; first caption fades up in 1 frame.
"""
import math
import numpy as np
import cv2

# ---- per-frame recipes at 30 fps: list of (side, params). side 'o' = outgoing section, 'n' = incoming ----
RECIPES = {
    'wash': [('o', dict(wash=0.20, zoom=1.01)), ('o', dict(wash=0.42, zoom=1.02, blur=0.002)),
             ('n', dict(wash=0.38, blur=0.004, zoom=1.02)), ('n', dict(wash=0.30, blur=0.002, zoom=1.01)),
             ('n', dict(wash=0.22)), ('n', dict(wash=0.15)), ('n', dict(wash=0.08))],
    'ghost': [('o', dict(fringe=0.5)), ('o', dict(fringe=1.0, zoom=1.02)),
              ('n', dict(ghost=0.5, fringe=1.0, wash=0.28, blur=0.002, zoom=1.03)),
              ('n', dict(ghost=0.3, fringe=0.6, wash=0.12, blur=0.001, zoom=1.01)),
              ('n', dict(fringe=0.25))],
    'prism': [('o', dict(fringe=0.6, blur=0.008, zoom=1.04)), ('o', dict(prism=1.0, zoom=1.06)),
              ('o', dict(prism=0.9, zoom=1.06)), ('n', dict()), ('n', dict(prism=1.0, rainbow=1.0, zoom=1.10)),
              ('n', dict(blur=0.016, fringe=1.0, wash=0.10, zoom=1.22)), ('n', dict(blur=0.008, fringe=0.8, zoom=1.12)),
              ('n', dict(blur=0.003, fringe=0.5, zoom=1.05)), ('n', dict(fringe=0.25, zoom=1.01))],
    # into the client end card (sample 64.53-64.73 s): same prism, the rainbow frame sits on the last main frame,
    # then the card opens under a cool haze
    'endcard': [('o', dict(fringe=0.6, blur=0.008, zoom=1.04)), ('o', dict(prism=1.0, zoom=1.06)),
                ('o', dict(prism=0.9, zoom=1.06)), ('o', dict()), ('o', dict(prism=1.0, rainbow=1.0, zoom=1.10)),
                ('n', dict(wash=0.45)), ('n', dict(wash=0.15))],
    'settle': [('n', dict(zoom=1.035)), ('n', dict(zoom=1.012))],
    # client (17 Dec): "minimal soft transition" at every layout cut instead of the reference's glitch set:
    # a breath of softness on the outgoing frame, the new shot eases in from a 2.5 % push with blur clearing
    'soft': [('o', dict(blur=0.002)),
             ('n', dict(blur=0.004, zoom=1.025)), ('n', dict(blur=0.0015, zoom=1.010)), ('n', dict(zoom=1.003))],
    'soft_end': [('o', dict(blur=0.003, zoom=1.01)), ('o', dict(blur=0.006, zoom=1.02)),
                 ('n', dict(blur=0.004, zoom=1.02)), ('n', dict(blur=0.0015, zoom=1.008))],
}


def sequence(kind, fps):
    """Resample a 30 fps recipe to `fps`. Returns (outgoing_list, incoming_list) of param dicts,
    outgoing ordered oldest->newest (last one is the frame just before the boundary)."""
    rec = RECIPES[kind]
    o = [p for s, p in rec if s == 'o']; n = [p for s, p in rec if s == 'n']
    def rs(lst):
        if not lst: return []
        m = max(1, math.ceil(len(lst) * fps / 30 - 1e-9))
        if m == 1 or len(lst) == 1: return [lst[-1]] if m == 1 else lst[:m]
        # keep both ends (the frames touching the cut carry the signature look), drop from the middle
        return [lst[round(i * (len(lst) - 1) / (m - 1))] for i in range(m)]
    # keep the single clean flicker frame of the prism on the incoming side
    return rs(o), rs(n)


def _zoom(f, z):
    if abs(z - 1) < 1e-4: return f
    h, w = f.shape[:2]
    M = np.array([[z, 0, (1 - z) * w / 2], [0, z, (1 - z) * h / 2]], np.float32)
    return cv2.warpAffine(f, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def _rainbow(w, phase, cycles=3.0):
    x = np.linspace(0, 1, w, dtype=np.float32) * cycles + phase
    t = 2 * math.pi
    return np.stack([0.5 + 0.5 * np.sin(t * x), 0.5 + 0.5 * np.sin(t * (x + 1 / 3)), 0.5 + 0.5 * np.sin(t * (x + 2 / 3))], -1) * 255


def apply(img, p, seed=0):
    """img uint8 RGB. p: dict of wash, zoom, blur (fraction of width), fringe (0-1), ghost (0-1), prism (0-1), rainbow (0-1)."""
    if not p: return img
    h, w = img.shape[:2]
    f = img.astype(np.float32)
    f = _zoom(f, p.get('zoom', 1.0))
    if p.get('ghost'):
        g = _zoom(f, 1.20)
        f = f * (1 - p['ghost']) + g * p['ghost']
    if p.get('prism'):
        k = p['prism']; rbw = p.get('rainbow', 0)
        ky = max(3, int(h * 0.14 * k)) | 1
        sm = cv2.blur(f, (max(1, int(w * 0.010)) | 1, ky))          # vertical streak smear
        d = int(w * 0.025 * k)
        sm = np.dstack([np.roll(sm[..., 0], d, 1), sm[..., 1], np.roll(sm[..., 2], -d, 1)])
        gray = cv2.cvtColor(np.clip(sm, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
        edge = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)) + np.abs(cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3))
        edge = cv2.blur(edge, (max(3, int(w * 0.03)) | 1, ky))
        edge = np.clip(edge / (np.percentile(edge, 97) + 1e-3), 0, 1)[..., None]
        if rbw:   # full rainbow haze frame: very soft image under broad saturated colour bands
            sm = cv2.GaussianBlur(sm, (0, 0), w * 0.035)
            rb = _rainbow(w, 0.05, cycles=1.4)[None, :, :] * np.array([1.0, 0.72, 0.95], np.float32)   # warm: pink/orange/violet
            sm = sm * (1 - 0.42 * rbw) + (0.5 * sm + 0.5 * rb + 30) * 0.42 * rbw
        else:
            rb = _rainbow(w, seed * 0.37, cycles=3.0)[None, :, :]
            mix = np.clip(edge * 0.45 * k, 0, 0.6)
            sm = sm * (1 - mix) + (sm * 0.35 + rb * 0.65) * mix
        sm = sm * (1 - 0.12 * k) + 255 * 0.12 * k
        f = sm
    if p.get('blur'):
        f = cv2.GaussianBlur(f, (0, 0), max(0.5, w * p['blur']))
    if p.get('fringe'):
        d = max(1, int(w * 0.012 * p['fringe']))
        f = np.dstack([np.roll(f[..., 0], d, 1), f[..., 1], np.roll(f[..., 2], -d, 1)])
    if p.get('wash'):
        a = p['wash']
        f = f * (1 - a) + np.array([222, 226, 240], np.float32) * a     # cool milky haze, as in the reference
    return np.clip(f, 0, 255).astype(np.uint8)


# ---- intro reveals ----
def logo_reveal(logo_rgba, t, fps):
    """Logo glitch-in: horizontal slice displacement + squash that resolves by ~0.17 s. Returns RGBA ndarray or None."""
    if t >= 0.17: return logo_rgba
    k = 1 - t / 0.17                       # 1 at start -> 0
    a = logo_rgba.copy()
    h, w = a.shape[:2]
    rng = np.random.default_rng(int(t * fps) + 7)
    n = 6
    for j in range(n):
        y0, y1 = h * j // n, h * (j + 1) // n
        a[y0:y1] = np.roll(a[y0:y1], int(rng.integers(-1, 2) * w * 0.25 * k), axis=1)
    if k > 0.6:                             # very first frame(s): only thin strips visible
        mask = np.zeros(h, bool)
        for j in range(n):
            if j % 2 == 0: mask[h * j // n: h * j // n + max(1, h // 14)] = True
        a[~mask, :, 3] = 0
        a[..., 3] = (a[..., 3] * 0.7).astype(np.uint8)
    return a


def pill_reveal_params(t):
    """Hook pill opens from a thin line: returns (scale_x, scale_y, motion_blur_frac, alpha) or None when settled."""
    T = 0.27
    if t >= T: return None
    u = max(0.0, (t - 0.02) / (T - 0.02))
    e = 1 - (1 - u) ** 3                    # ease-out
    sy = 0.06 + 0.94 * min(1, e * 1.35)
    sx = 0.62 + 0.38 * e
    return sx, sy, 0.05 * (1 - e), min(1.0, 0.35 + u * 2)
