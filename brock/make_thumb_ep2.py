"""Brock Morris Podcast ep.2 (Blake Togerson, Reacher Technologies) - interview thumbnail.
Same approved style as ep.1 (make_thumb_gold): yellow scene, Urbanist, tag, glossy red plate.
Guest left, Brock right (stills from the raw video), text centred.
usage: python3 make_thumb_ep2.py [E1] [proxy|hd]
"""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
import make_thumb_gold as g

S, W, H = g.S, g.W, g.H


def deredden(rgb):
    """Pull flushed skin back to a natural tone: red hues lose saturation and lean slightly toward orange."""
    import numpy as np
    hsv = np.asarray(rgb.convert('HSV')).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    d = np.where(h > 128, (255 - h) * 0.45, h)       # distance from red; pinks/magentas count as close
    wgt = np.clip(1 - (d - 8) / 22, 0, 1) * np.clip((s - 40) / 60, 0, 1)   # strong on saturated reds/pinks
    hue = np.where(h > 128, h - 255, h)
    hue = hue + wgt * (17 - hue) * 0.85                # lean toward warm orange (hue ~16)
    hsv[..., 0] = np.mod(hue, 255)
    hsv[..., 1] = np.where(wgt > 0, np.minimum(s, s * (1 - 0.30 * wgt) * 0 + (105 + 0.25 * (s - 105)) * wgt + s * (1 - wgt)), s)
    hsv[..., 2] = np.clip(v * (1 + 0.05 * wgt), 0, 255)
    return Image.fromarray(hsv.astype('uint8'), 'HSV').convert('RGB')


def figure(base, path, crop, k, head_top, x_left, erase=(), glow=None):
    """Paste a video-still cutout at scale k (output px per cutout px at 1x) with its hair top at head_top."""
    cut = Image.open(path).convert('RGBA')
    if erase:                                           # remove chair / matte debris along the real arm edge
        a0 = cut.getchannel('A')
        m = Image.new('L', cut.size, 0)
        for poly in erase:
            ImageDraw.Draw(m).polygon(poly, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(1.5))
        cut.putalpha(ImageChops.subtract(a0, m))
    cut = cut.crop(crop)
    top = cut.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()[1]
    k = k * S
    cut = cut.resize((int(cut.width * k), int(cut.height * k)), Image.LANCZOS)
    a = cut.getchannel('A')
    rgb = deredden(cut.convert('RGB'))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.6 * S, percent=125, threshold=2))
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=0.8 * S, percent=110, threshold=3))
    rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', rgb.size, (255, 246, 228))), 0.12)
    pos = (int(x_left), int(head_top - top * k))
    sh = Image.new('L', (W, H), 0)
    sh.paste(a, (pos[0], pos[1] + 10 * S))
    base.paste(Image.new('RGB', (W, H), (2, 1, 0)), (0, 0),
               sh.filter(ImageFilter.GaussianBlur(40 * S)).point(lambda p: int(p * 0.7)))
    if glow:   # soft coloured bloom behind the outline
        full = Image.new('L', (W, H), 0)
        full.paste(a, pos)
        col = Image.new('RGB', (W, H), glow)
        base.paste(col, (0, 0), full.filter(ImageFilter.MaxFilter(13 * S | 1)).filter(ImageFilter.GaussianBlur(24 * S)).point(lambda p: int(p * 0.40)))
        base.paste(col, (0, 0), full.filter(ImageFilter.MaxFilter(5 * S | 1)).filter(ImageFilter.GaussianBlur(7 * S)).point(lambda p: int(p * 0.30)))
    base.paste(rgb, pos, a)


def bottom_fade(base):
    f = Image.linear_gradient('L').resize((W, int(H * 0.26)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(f, (0, H - f.height))
    base.paste(Image.new('RGB', (W, H), g.BG_DEEP), (0, 0), fm.point(lambda p: int(p * 0.75)))


def centre_stack(base, items, cx, y, gap):
    """Centred stack. Plates (and their glow) are drawn first so every text line sits in front of the glow."""
    placed = []
    for kind, s, f, kw in items:
        w, h, _ = g.measure(s, f)
        if kind == 'box':
            w += 2 * kw.get('padx', 30) * S
            h += 2 * kw.get('pady', 24) * S
        placed.append((kind, s, f, kw, int(cx - w / 2), y))
        y += h + gap * S
    for kind, s, f, kw, x, yy in placed:
        if kind == 'box':
            g.boxed(base, x, yy, s, f, **kw)
    for kind, s, f, kw, x, yy in placed:
        if kind != 'box':
            g.txt(base, x, yy, s, f, **kw)


def arrow(base, p0, p1, p2, p3, width=7, color=(255, 255, 255), head=26, dash=15, gap=11, fade=0.0):
    """Dotted swoosh arrow: cubic bezier (1x-720p coords) drawn as round-capped dashes, head at p3."""
    import math
    pts = []
    for i in range(241):
        u = i / 240
        c = [(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3]
        pts.append(tuple(sum(ci * p[j] for ci, p in zip(c, (p0, p1, p2, p3))) * S for j in (0, 1)))
    acc = [0.0]
    for q0, q1 in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.hypot(q1[0] - q0[0], q1[1] - q0[1]))
    total = acc[-1]
    dx, dy = pts[-1][0] - pts[-6][0], pts[-1][1] - pts[-6][1]
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    hl, hw = head * S * 1.35, head * S * 0.40                      # long, narrow, pointy head
    tip = (pts[-1][0] + ux * hl * 0.5, pts[-1][1] + uy * hl * 0.5)
    bx, by = tip[0] - ux * hl, tip[1] - uy * hl
    notch = (tip[0] - ux * hl * 0.80, tip[1] - uy * hl * 0.80)      # swept-back head
    tri = [tip, (bx - uy * hw, by + ux * hw), notch, (bx + uy * hw, by - ux * hw)]
    period = (dash + gap) * S
    end = total - hl * 0.55
    k = max(1, round((end + gap * S) / period))
    period = (end + gap * S) / k                                   # whole dashes, last one meets the head
    segs = [[] for _ in range(k)]
    for q, s_ in zip(pts, acc):
        if s_ > end:
            break
        i, r = divmod(s_, period)
        if r <= period - gap * S and int(i) < k:
            segs[int(i)].append(q)

    r = width * S / 2
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    for i, sg in enumerate(segs):                                   # fades in from the tail
        if len(sg) < 2:
            continue
        al = int(255 * min(1.0, ((i + 0.5) / k) / fade)) if fade else 255
        d.line(sg, fill=al, width=width * S, joint='curve')
        for e in (sg[0], sg[-1]):
            d.ellipse((e[0] - r, e[1] - r, e[0] + r, e[1] + r), fill=al)
    d.polygon(tri, fill=255)
    sh = Image.new('L', (W, H), 0)
    sh.paste(m, (3 * S, 6 * S))
    base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0),
               sh.filter(ImageFilter.GaussianBlur(6 * S)).point(lambda v: int(v * 0.85)))
    base.paste(Image.new('RGB', (W, H), color), (0, 0), m)


def e1():
    """22-Year-Old CEO / $250K / In Debt  (transcript 11:52 'I'm 22 now', 12:37 'a quarter million dollars in debt')."""
    base = g.background()
    # even glow across the frame for a two-person layout
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse((-W * 0.15, -H * 0.1, W * 0.45, H * 0.9), fill=150)
    base.paste(Image.new('RGB', (W, H), g.BG_HI), (0, 0), glow.filter(ImageFilter.GaussianBlur(150 * S)))
    bottom_fade(base)
    top = H * 0.022                                     # both heads start at the same height, same size
    figure(base, 'ep2/blake_1260.png', (200, 150, 1400, 1320), 0.72, top, -W * 0.150)
    figure(base, 'ep2/brock_757.png', (400, 180, 1250, 1340), 0.778, top, W * 0.522,
           erase=[[(0, 840), (502, 890), (478, 985), (457, 1015), (452, 1110), (467, 1195), (497, 1234), (497, 1340), (0, 1340)]])
    cx = int(W * 0.515)
    g.chrome(base, 'FOUNDER STORY  ·  EP 2', rule=False, cx=cx, sc=0.72)
    centre_stack(base, [
        ('txt', '22-Year-Old CEO', g.head(60), {}),
        ('box', '$250K', g.head(150, big=True), dict(padx=30, pady=22, tone='red', glow=1.0)),
        ('txt', 'In Debt', g.head(92), dict(fill=g.GOLD_TXT)),
    ], cx, 158 * S, 26)
    arrow(base, (474, 172), (452, 138), (424, 120), (396, 124), width=6, head=20, dash=9, gap=7, fade=0.7)
    return base


def e2():
    """He Pitched / 140x / For 20 Investors  (transcript 10:46 'done one hundred and forty pitches and have 20 investors')."""
    base = g.background()
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse((-W * 0.15, -H * 0.1, W * 0.45, H * 0.9), fill=150)
    base.paste(Image.new('RGB', (W, H), g.BG_HI), (0, 0), glow.filter(ImageFilter.GaussianBlur(150 * S)))
    bottom_fade(base)
    top = H * 0.022
    figure(base, 'ep2/blake_740.png', (300, 150, 1560, 1320), 0.72, top, -W * 0.13)
    figure(base, 'ep2/brock_740.png', (300, 180, 1400, 1340), 0.778, top, W * 0.446,
           erase=[[(0, 860), (520, 900), (500, 1000), (462, 1040), (430, 1150), (440, 1230), (520, 1300), (520, 1340), (0, 1340)]])
    cx = int(W * 0.515)
    g.chrome(base, 'FOUNDER STORY  ·  EP 2', rule=False, cx=cx, sc=0.72)
    f1 = g.head(60)
    centre_stack(base, [
        ('txt', 'He Pitched', f1, {}),
        ('box', '140×', g.head(150, big=True), dict(padx=34, pady=22, tone='red', glow=1.0)),
        ('txt', 'For 20 Investors', g.head(48), dict(fill=g.GOLD_TXT)),
    ], cx, 158 * S, 26)
    x0 = cx / S - g.measure('He Pitched', f1)[0] / S / 2
    arrow(base, (x0 + 22, 172), (x0 - 4, 140), (x0 - 40, 124), (x0 - 74, 128), width=6, head=20, dash=9, gap=7, fade=0.7)
    return base


if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else 'E1'
    mode = sys.argv[2] if len(sys.argv) > 2 else 'proxy'
    img = {'E1': e1, 'E2': e2}[k]()
    size = (640, 360) if mode == 'proxy' else (1280, 720)
    out = img.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=0.7, percent=55, threshold=3))
    tag = f'ep2_{k}_360p_proxy' if mode == 'proxy' else f'ep2_{k}_HD'
    out.save(f'out/thumb_{tag}.jpg', quality=92 if mode == 'proxy' else 97, subsampling=0)
    if mode != 'proxy':
        out.save(f'out/thumb_{tag}.png')
    print('saved', tag, out.size)
