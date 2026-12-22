"""Ep.2 v3 thumbnails: path-traced 3D layers (scene3d.py) + relit cutouts.
usage: python3 make_thumb_v3.py <A|B> [proxy|hd]     A = $250K in debt (two faces), B = 140 pitches
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
import make_thumb_gold as g
import make_thumb_ep2 as e
S, W, H = g.S, g.W, g.H


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), s) if s > 0 else x


def layer(name):
    im = cv2.imread(f'ep2/r3d/{name}.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 65535
    if im.shape[1] != W:
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    im = np.clip(im, 0, 1)
    return im[..., 2::-1], im[..., 3:4]


def hero(path, crop, k, top, xl, erase=(), hi=0.0, crisp=0.45, local=0.26, roll=0.0, grade='red', amin=0, bright=1.0, sat=1.0, minf=0):
    """Full-frame float RGB + alpha for one cutout. hi = share of the AI-upscaled still in the mix."""
    cut = Image.open(path).convert('RGBA')
    if erase:
        m = Image.new('L', cut.size, 0)
        for p in erase:
            ImageDraw.Draw(m).polygon(p, fill=255)
        cut.putalpha(ImageChops.subtract(cut.getchannel('A'), m.filter(ImageFilter.GaussianBlur(1.5))))
    a = cut.getchannel('A')
    t0 = a.crop(crop).point(lambda v: 255 if v > 128 else 0).getbbox()[1]
    size = (int((crop[2] - crop[0]) * k * S), int((crop[3] - crop[1]) * k * S))
    rgb = np.asarray(cut.convert('RGB').crop(crop).resize(size, Image.LANCZOS)).astype(np.float32)
    f = path.replace('.png', '_x4_esr.png')
    if hi and os.path.exists(f):
        im4 = Image.open(f).convert('RGB')
        z = im4.width / cut.width
        r4 = np.asarray(im4.crop([int(c * z) for c in crop]).resize(size, Image.LANCZOS)).astype(np.float32)
        rgb = rgb * (1 - hi) + r4 * hi
    al = np.asarray(a.crop(crop).resize(size, Image.LANCZOS)).astype(np.float32) / 255
    if minf:                                              # pull the matte in past the old background's light spill
        al = cv2.erode(al, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * minf + 1,) * 2))
        al = np.clip((blur(al, 0.9 * S) - 0.35) / 0.5, 0, 1)
        # edge colours come from inside the figure, not from the old wall
        core = cv2.erode(al, np.ones((3 * S + 1,) * 2, np.uint8))[..., None]
        den = blur(core[..., 0], 5 * S)[..., None] + 1e-4
        fill = blur(rgb * core, 5 * S) / den
        rgb = rgb * core + fill * (1 - core)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype('uint8'))
    if grade == 'red':
        im = ImageEnhance.Color(im).enhance(1.08)
        im = ImageChops.multiply(im, Image.new('RGB', im.size, (255, 244, 236)))
    else:
        im = ImageChops.multiply(e.deredden(im), Image.new('RGB', im.size, (255, 243, 226)))
    im = ImageEnhance.Color(im).enhance(sat)
    rgb = np.asarray(im).astype(np.float32) / 255 * bright
    if grade == 'x':                                      # video stills: purple cast in skin shadows -> neutral
        R_, G_, B_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        p = np.clip((0.88 * R_ - G_) / (0.10 * R_ + 1e-3), 0, 1) * np.clip((R_ - 0.16) / 0.10, 0, 1) * np.clip((B_ - 0.88 * G_) / (0.10 * G_ + 0.01), 0, 1)
        p = blur(p, 1.5 * S)
        rgb = np.dstack([R_ * (1 - 0.05 * p), G_ * (1 + 0.05 * p), B_ + (np.minimum(B_, 0.84 * G_) - B_) * p])
    if roll:                                              # soft shoulder: tames hot foreheads / noses, keeps mids
        Lm = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
        Ls = np.where(Lm > roll, roll + (1 - roll) * 0.62 * np.tanh((Lm - roll) / (0.62 * (1 - roll))), Lm)
        mx = rgb.max(-1)                                  # skin only: white shirts keep their white
        skin = np.clip(((mx - rgb.min(-1)) / (mx + 1e-3) - 0.10) / 0.14, 0, 1) * (rgb[..., 0] >= rgb[..., 2])
        skin = blur(skin.astype(np.float32), 2 * S)
        rgb = rgb * (1 + skin * (Ls / (Lm + 1e-4) - 1))[..., None]
    # local contrast on luminance only (no colour halos)
    Y = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    Y2 = Y + local * (Y - blur(Y, 14 * S)) + 0.30 * (Y - blur(Y, 3 * S)) + crisp * (Y - blur(Y, 1.1 * S))
    rgb = rgb * np.clip((Y2 + 0.02) / (Y + 0.02), 0.6, 1.5)[..., None]
    F, A = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
    x, y = int(xl), int(top - t0 * k * S)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + size[0]), min(H, y + size[1])
    F[y0:y1, x0:x1] = rgb[y0 - y:y1 - y, x0 - x:x1 - x]
    A[y0:y1, x0:x1] = al[y0 - y:y1 - y, x0 - x:x1 - x]
    return F, A


def relight(F, A, lights, shade=0.0, shade_dir=(1, 0)):
    """Rim/kicker lights from pseudo-normals of the matte. lights: (dx, dy, rgb, width px, gain)."""
    out = F.copy()
    pad = 60 * S
    Ap = cv2.copyMakeBorder(A, pad, pad, pad, pad, cv2.BORDER_REPLICATE)       # frame edge is not an outline
    Y = F.mean(-1)
    if shade:
        b = blur(Ap, 46 * S)
        gx, gy = cv2.Sobel(b, cv2.CV_32F, 1, 0), cv2.Sobel(b, cv2.CV_32F, 0, 1)
        t = (-(gx * shade_dir[0] + gy * shade_dir[1]))[pad:-pad, pad:-pad]
        t = np.clip(t / (np.percentile(np.abs(t[A > .5]), 98) + 1e-6), -1, 1)
        out *= (1 + shade * t)[..., None]
    for dx, dy, col, w, gain in lights:
        n = (dx * dx + dy * dy) ** 0.5
        r = np.zeros_like(A)
        for s_, wt in ((w * 0.45, 0.6), (w * 1.4, 0.4)):
            b = blur(Ap, s_ * S)
            gx, gy = cv2.Sobel(b, cv2.CV_32F, 1, 0, scale=1 / 8), cv2.Sobel(b, cv2.CV_32F, 0, 1, scale=1 / 8)
            d = -(gx * dx + gy * dy) / n * s_ * S * 2.5                         # ~1 at an outline facing the light
            r += wt * np.clip(d, 0, 1)[pad:-pad, pad:-pad] ** 1.5
        # light rides on the photo's own texture, so it reads as light and not as a stroke
        tex = np.clip(0.35 + 1.5 * (Y / (blur(Y, 9 * S) + 0.04)) * 0.5, 0.3, 1.7)
        c = np.array(col, np.float32)
        li = (r * gain * tex)[..., None] * c
        out = out * (1 + 1.3 * li) + 0.34 * li
    return np.clip(out, 0, 1.6)


def quilt(tile, shape, n, seed):
    """Random overlapping patches of a texture tile -> seamless field of the same statistics."""
    rng = np.random.default_rng(seed)
    t, a = np.zeros(shape, np.float32), np.zeros(shape, np.float32)
    w = np.outer(np.hanning(n), np.hanning(n)).astype(np.float32) + 1e-4
    for y in range(0, shape[0] - n, n // 3):
        for x in range(0, shape[1] - n, n // 3):
            py, px = rng.integers(0, tile.shape[0] - n), rng.integers(0, tile.shape[1] - n)
            p = tile[py:py + n, px:px + n]
            t[y:y + n, x:x + n] += (p if rng.random() < .5 else p[:, ::-1]) * w
            a[y:y + n, x:x + n] += w * w
    return t / np.sqrt(a + 1e-3)


def micro(F, Al, seed, pore=0.95, cloth=0.030, hair=0.5, crown=None, length=10, n=4000, shine=0.10):
    """Detail a 1080p video still cannot hold: skin pores (from Brock's own photo), hair separation, shirt weave."""
    b = np.asarray(Image.open('cutouts/7603_full.png').convert('RGB').crop((1200, 500, 1480, 645))).astype(np.float32) / 255
    b = cv2.resize(b.mean(-1), None, fx=0.62 * S / 2, fy=0.62 * S / 2, interpolation=cv2.INTER_AREA)
    tile = np.clip((b - blur(b, 2.0)) / (blur(b, 6) + 0.05), -0.09, 0.06)
    ys, xs = np.nonzero(Al > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    R, A_ = F[y0:y1, x0:x1].copy(), Al[y0:y1, x0:x1]
    Y = R.mean(-1)
    mx, mn = R.max(-1), R.min(-1)
    sat = (mx - mn) / (mx + 1e-3)
    skin = np.clip(blur(((sat > 0.24) & (R[..., 0] > R[..., 1] * 1.1) & (Y > 0.20)).astype(np.float32), 2.5 * S), 0, 1)
    dark = np.clip((0.22 - blur(Y, 2 * S)) / 0.14, 0, 1)
    top = np.clip((0.40 * H - np.arange(y0, y1)) / (0.05 * H), 0, 1)[:, None]
    hr = dark * top * (1 - skin)
    # hair: open the blacks and separate the strands that are there
    Yl = np.power(np.clip(Y, 0, 1), 0.80)
    st = Yl - blur(Yl, 3.0 * S)
    R = R * (1 + hr * (0.55 + 0))[..., None] + (hair * 1.5 * st * hr)[..., None] * np.array([1.0, 0.85, 0.72], np.float32)
    # two-radius sharpening on luminance
    L = R.mean(-1)
    d = 0.65 * (L - blur(L, 0.8 * S)) + 0.34 * (L - blur(L, 2.4 * S))
    d = np.clip(d, -0.09, 0.06)
    R *= np.clip((L + d + 0.02) / (L + 0.02), 0.6, 1.6)[..., None]
    if crown:                                             # hairs growing outward from the crown, catching a little top light
        rng = np.random.default_rng(seed + 7)
        q = 3
        D = np.zeros((Y.shape[0] * q, Y.shape[1] * q), np.float32)
        hy, hx = np.nonzero(hr > 0.35)
        cx, cy = crown[0] * S - x0, crown[1] * S - y0
        for i in rng.integers(0, len(hx), n):
            px, py = float(hx[i]), float(hy[i])
            a = np.arctan2(py - cy + 14 * S, px - cx) + rng.normal(0, 0.16)
            L_, bend = length * S / 2 * rng.uniform(0.6, 1.5), rng.normal(0, 0.05)
            pts = [(px, py)]
            for s_ in range(5):
                a += bend + 0.05 * np.sign(np.cos(a))
                pts.append((pts[-1][0] + np.cos(a) * L_ / 5, pts[-1][1] + np.sin(a) * L_ / 5))
            cv2.polylines(D, [np.round(np.array(pts) * q * 16).astype(np.int32)], False, float(rng.uniform(0.15, 1) ** 1.6), 3, cv2.LINE_AA, 4)
        D = cv2.resize(D, (Y.shape[1], Y.shape[0]), interpolation=cv2.INTER_AREA)
        clump = blur(rng.normal(0, 1, Y.shape).astype(np.float32), 7 * S)
        clump = np.clip(0.75 + 0.5 * clump / clump.std(), 0.15, 1.6)
        R += (shine * D * clump * hr)[..., None] * np.array([1.0, 0.80, 0.64], np.float32)
    # skin: pores, strongest where the still is smooth so eyes and lips stay clean
    e_ = blur(np.abs(Y - blur(Y, 2 * S)), 2 * S)
    R *= (1 + pore * quilt(tile, Y.shape, 34 * S // 2, seed) * skin * np.clip(1.2 - e_ / 0.05, 0.25, 1))[..., None]
    # shirts: fine knit
    rng = np.random.default_rng(seed + 1)
    k = blur(rng.normal(0, 1, Y.shape).astype(np.float32), 0.45 * S)
    k = k / k.std()
    cl = (1 - skin) * (1 - top) * (Y > 0.035)
    R *= (1 + cloth * k * cl * (0.5 + 0.9 * (Y < 0.5)))[..., None]
    out = F.copy()
    out[y0:y1, x0:x1] = np.clip(R, 0, 1.3)
    return out


def over(base, F, A, shadow=0.0, sblur=30, sdx=0):
    if shadow:
        sh = blur(A, sblur * S)
        if sdx:
            sh = np.roll(sh, int(sdx * S), 1)
        base = base * (1 - shadow * sh[..., None])
    return base * (1 - A[..., None]) + F * A[..., None]


def screen(a, b):
    return 1 - (1 - np.clip(a, 0, 1)) * (1 - np.clip(b, 0, 1))


def finish(x, bloom=0.35, thr=0.72, grain=0.006, seed=3, clean=None):
    x = np.clip(x, 0, 1.4)
    hot = np.clip(x - thr, 0, 1)
    b = 0.5 * blur(hot, 6 * S) + 0.35 * blur(hot, 22 * S) + 0.25 * blur(hot, 60 * S)
    x = screen(np.clip(x, 0, 1), b * bloom * 2)
    n = np.random.default_rng(seed).normal(0, 1, (H // S * 2 // 2, W // S * 2 // 2)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    L = x.mean(-1)
    amt = grain * (0.35 + 1.3 * np.sqrt(np.clip(L * (1 - L), 0, 1)))
    if clean is not None:                                 # type stays free of grain
        amt = amt * (1 - 0.9 * clean)
    x = x + (n * amt)[..., None]
    return Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype('uint8'))


def ramp(a, b, n, axis):
    v = np.clip((np.arange(n, dtype=np.float32) / S - a) / (b - a), 0, 1)
    v = v * v * (3 - 2 * v)
    return v[:, None] if axis == 0 else v[None, :]


def tag(img, cx=None, x=None, y=0, sc=0.6, key=(255, 214, 10), fill=(12, 10, 4)):
    o = g.GOLD, g.GOLD_TXT
    g.GOLD, g.GOLD_TXT = key, (255, 255, 255)
    g.chrome(img, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, cx=cx, x=x, y=y, sc=sc)
    g.GOLD, g.GOLD_TXT = o


FADE = [(486, 277), (499, 318), (511, 354), (521, 356), (528, 331), (541, 314), (557, 311), (567, 310),
        (571, 262), (568, 232), (540, 236), (517, 250), (492, 266)]              # Blake's faded side, cutout px


def fade_hair(F, Al, k, x, y, n=9000, amt=0.42, seed=11):
    """Grow short clipped hairs over the soft side of the haircut: along the growth direction, shorter toward the sideburn."""
    rnd = np.random.default_rng(seed)
    p = np.array(FADE, np.float32) * k * S + (x, y)
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [p.astype(np.int32)], 255)
    x0, y0 = np.maximum(p.min(0).astype(int) - 40, 0)
    x1, y1 = np.minimum(p.max(0).astype(int) + 40, (W, H))
    q = 4                                                                        # supersample
    D = np.zeros(((y1 - y0) * q, (x1 - x0) * q), np.float32)
    ys, xs = np.nonzero(m[y0:y1, x0:x1])
    top, bot = p[:, 1].min() - y0, p[:, 1].max() - y0
    fx0, fx1 = p[:, 0].min() - x0, p[:, 0].max() - x0
    for i in rnd.integers(0, len(xs), n):
        px, py = xs[i] + rnd.random(), ys[i] + rnd.random()
        t = (py - top) / (bot - top)                                             # 0 top of the fade, 1 sideburn
        u = (px - fx0) / (fx1 - fx0)
        L = (10 - 6 * t) * S / 2 * rnd.uniform(0.6, 1.5) * 1.35
        ang = np.radians(82 - 34 * u + rnd.normal(0, 9))                        # down at the temple, sweeping back behind the ear
        bend = rnd.normal(0, 0.06)
        pts = [(px, py)]
        for s_ in range(4):
            a = ang + bend * s_
            pts.append((pts[-1][0] + np.cos(a) * L / 4, pts[-1][1] + np.sin(a) * L / 4))
        light = rnd.random() < 0.40
        v = rnd.uniform(0.25, 1.0) * (1 if light else -1)
        cv2.polylines(D, [np.round(np.array(pts) * q * 16).astype(np.int32)], False, float(v), 3 if light else 4, cv2.LINE_AA, 4)
    D = cv2.resize(D, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    D = D - blur(D, 7 * S)
    w = blur(m.astype(np.float32) / 255, 6 * S)[y0:y1, x0:x1] * Al[y0:y1, x0:x1]
    R = F[y0:y1, x0:x1]
    g_ = R.mean(-1, keepdims=True)
    w = w * np.clip((0.46 - blur(g_[..., 0], 2.5 * S)) / 0.16, 0, 1)             # hair only: stays off the ear and the forehead
    tt = np.clip((np.arange(y1 - y0, dtype=np.float32) - top) / (bot - top), 0, 1)[:, None]
    fd = (0.20 * np.clip((tt - 0.35) / 0.65, 0, 1) * w)[..., None]               # skin shows through toward the sideburn
    R = R * (1 - fd) + np.array([0.60, 0.38, 0.29], np.float32) * fd
    warm = g_ * np.array([1.22, 0.96, 0.78], np.float32)                         # drop the purple stage tint in the fade
    R = R + (warm - R) * (0.70 * w * np.clip(1.5 - g_[..., 0] * 2.2, 0, 1))[..., None]
    lift = 0.075 * np.clip(D, 0, 1)[..., None] * np.array([1.0, 0.74, 0.54], np.float32)
    R = R * np.exp(np.clip(D, -1, 1) * amt * w)[..., None] + lift * w[..., None]
    F = F.copy()
    F[y0:y1, x0:x1] = R
    return F


def A():
    base = np.asarray(e.stage_bg()).astype(np.float32) / 255      # clean black studio, no haze or glow (client taste)
    # the interview, lit from above by the sign
    k = 0.300 * 1.0
    F, Al = hero('ep2/wide_757.png', (40, 100, 1900, 1020), k, 384 * S, (640 - 930 * k) * S, grade='x', bright=1.16, minf=2, crisp=0.25)
    F = relight(F, Al, [(0.15, -1, (1.0, 0.95, 0.88), 5, 0.25)])
    Al = Al * (1 - ramp(585, 650, H, 0))
    base = over(base, F, Al, 0.45, 14)
    # two hero faces, both rim-lit by the gold sign in the middle, cool kicker outside
    gold, cool = (1.0, 0.93, 0.84), (0.80, 0.88, 1.0)
    F, Al = hero('cutouts/7603_full.png', (0, 0, 2316, 3088), 0.64 * 1600 / 2316, H * 0.03, -W * 0.300, bright=0.92, crisp=0.75, roll=0.62, sat=1.12, minf=2)
    F = relight(F, Al, [(1, -0.25, gold, 10, 0.12), (-1, -0.5, cool, 7, 0.18)], shade=0.20)
    base = over(base, F, Al, 0.75, 34, 14)
    F, Al = hero('ep2/blake_organic.png', (0, 0, 976 * 3, 1120 * 3), 1.52 / 3, H * 0.03, W * 0.338, crisp=0.60, local=0.12, bright=0.92, roll=0.60)
    F = fade_hair(F, Al, 1.52, W * 0.338, H * 0.03 - 152 * 1.52 * S)
    F = relight(F, Al, [(-1, -0.25, gold, 10, 0.25), (1, -0.5, cool, 7, 0.18)], shade=0.20, shade_dir=(-1, 0))
    base = over(base, F, Al, 0.75, 34, -14)
    T, Ta = layer('debt_type')
    base = base * (1 - 0.75 * np.roll(blur(Ta[..., 0], 8 * S), 10 * S, 0))[..., None] * (1 - Ta) + T
    base = base * (1 - 0.8 * ramp(610, 720, H, 0))[..., None]
    img = finish(base, bloom=0.0, thr=0.9, clean=Ta[..., 0])
    cx = W // 2
    f1 = g.head(58)
    g.txt(img, int(cx - g.measure('22-YEAR-OLD CEO', f1)[0] / 2), 40 * S, '22-YEAR-OLD CEO', f1, (255, 255, 255))
    e.flat_box(img, 0, 298 * S, 'IN DEBT', g.head(62), (255, 214, 10), (12, 12, 12), padx=22, pady=12, cx=cx)
    tag(img, cx=cx, y=648 * S, sc=0.60)
    return img


def B():
    bg, _ = layer('wall')
    m = bg.mean(-1, keepdims=True)
    bg = np.clip((m + (bg - m) * 1.12) * 1.12 - 0.045, 0, 1)
    l_ = bg.mean(-1)
    bg = np.clip(bg * np.clip((l_ + 0.9 * (l_ - blur(l_, 0.9 * S)) + 0.35 * (l_ - blur(l_, 5 * S)) + 0.02) / (l_ + 0.02), 0.6, 1.7)[..., None], 0, 1)
    base = bg * (0.12 + 0.88 * ramp(270, 640, W, 1))[..., None]                 # type side falls to black
    red, cool = (1.0, 0.10, 0.07), (0.70, 0.80, 1.0)
    top = H * 0.07
    F, Al = hero('ep2/brock_740.png', (300, 180, 1400, 1340), 0.70, top, W * 0.515, hi=0.80, grade='x', minf=4, sat=1.08, crisp=0.8, roll=0.68, bright=1.07,
                 erase=[[(0, 860), (520, 900), (500, 1000), (462, 1040), (430, 1150), (440, 1230), (520, 1300), (520, 1340), (0, 1340)]])
    F = micro(F, Al, 21, crown=(1175, 62), length=11, n=5200, shine=0.13)
    F = relight(F, Al, [(1, -0.35, red, 9, 0.35), (-0.5, -1, red, 6, 0.25)], shade=0.18, shade_dir=(-1, -0.3))
    base = over(base, F, Al, 0.80, 30)
    F, Al = hero('ep2/blake_648.png', (330, 150, 1560, 1320), 0.648, top, W * 0.286, hi=0.80, grade='x', minf=4, sat=1.08, crisp=0.8, roll=0.68, bright=1.04,
                 erase=[[(1300, 1236), (1680, 1236), (1680, 1340), (1300, 1340)]])
    F = micro(F, Al, 31, crown=(600, 72), length=30, n=3000, shine=0.13)
    F = relight(F, Al, [(-1, -0.35, red, 9, 0.35), (0.5, -1, red, 6, 0.25)], shade=0.18, shade_dir=(1, -0.3))
    base = over(base, F, Al, 0.80, 30)
    base = base * (1 - 0.92 * ramp(560, 720, H, 0))[..., None]
    T, Ta = layer('pitch_type')
    base = base * (1 - 0.8 * np.roll(blur(Ta[..., 0], 9 * S), 10 * S, 0))[..., None] * (1 - Ta) + T
    img = finish(base, bloom=0.0, thr=0.9, grain=0.010, clean=Ta[..., 0])
    tag(img, x=58 * S, y=40 * S, sc=0.62, key=(236, 40, 36))
    return img


if __name__ == '__main__':
    k, mode = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else 'proxy')
    img = {'A': A, 'B': B}[k]()
    img.save(f'ep2/r3d/full_{k}.png')
    size = (640, 360) if mode == 'proxy' else (1280, 720)
    out = img.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=0.7, percent=45 if mode == 'proxy' else 60, threshold=2))
    name = f'out/thumb_ep2_v3{k}_' + ('360p_proxy' if mode == 'proxy' else 'HD') + '.jpg'
    out.save(name, quality=93 if mode == 'proxy' else 97, subsampling=0)
    print(name, out.size)
