"""Brock Morris Podcast ep.2 (Blake Togerson, Reacher Technologies) - interview thumbnail.
Same approved style as ep.1 (make_thumb_gold): yellow scene, Urbanist, tag, glossy red plate.
Guest left, Brock right (stills from the raw video), text centred.
usage: python3 make_thumb_ep2.py [E1] [proxy|hd]
"""
import os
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


def figure(base, path, crop, k, head_top, x_left, erase=(), glow=None, photo=False, red=False):
    """Paste a video-still cutout at scale k (output px per cutout px at 1x) with its hair top at head_top."""
    cut = Image.open(path).convert('RGBA')
    if erase:                                           # remove chair / matte debris along the real arm edge
        a0 = cut.getchannel('A')
        m = Image.new('L', cut.size, 0)
        for poly in erase:
            ImageDraw.Draw(m).polygon(poly, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(1.5))
        cut.putalpha(ImageChops.subtract(a0, m))
    hi = path.replace('.png', '_x4_esr.png')              # AI-upscaled still (Real-ESRGAN x4) when available
    sharp = (1.0, 60, 0.5, 40) if photo else (1.6, 125, 0.8, 110)
    if os.path.exists(hi):
        rgb4 = Image.open(hi).convert('RGB')
        fz = rgb4.width / cut.width                       # upscale factor of the enhanced still vs the cutout
        crop = tuple(int(c * fz) for c in crop)
        k = k / fz
        a4 = cut.getchannel('A').resize(rgb4.size, Image.LANCZOS).filter(ImageFilter.MinFilter(9))
        a4 = a4.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: max(0, min(255, int((v - 128) * 1.6 + 128))))
        cut = Image.merge('RGBA', (*rgb4.split(), a4))
        sharp = (1.2, 55, 0.6, 45)
    cut = cut.crop(crop)
    top = cut.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()[1]
    k = k * S
    cut = cut.resize((int(cut.width * k), int(cut.height * k)), Image.LANCZOS)
    a = cut.getchannel('A')
    if red:   # shared warm, slightly reddish grade (same settings for every figure that uses it)
        rgb = ImageEnhance.Color(cut.convert('RGB')).enhance(1.10)
        rgb = ImageChops.multiply(rgb, Image.new('RGB', rgb.size, (255, 243, 236)))
        rgb = ImageEnhance.Brightness(rgb).enhance(1.04)
    else:
        rgb = deredden(cut.convert('RGB'))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=sharp[0] * S, percent=sharp[1], threshold=2))
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=sharp[2] * S, percent=sharp[3], threshold=3))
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
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, cx=cx, sc=0.72)
    centre_stack(base, [
        ('txt', '22-Year-Old CEO', g.head(60), {}),
        ('box', '$250K', g.head(150, big=True), dict(padx=30, pady=22, tone='red', glow=1.0)),
        ('txt', 'In Debt', g.head(92), dict(fill=g.GOLD_TXT)),
    ], cx, 158 * S, 26)
    arrow(base, (474, 172), (452, 138), (424, 120), (396, 124), width=6, head=20, dash=9, gap=7, fade=0.7)
    return base


def e1b():
    """22-Year-Old CEO / $250K / In Debt  (transcript 11:52 'I'm 22 now', 12:37 'a quarter million dollars in debt')."""
    base = g.background()
    # even glow across the frame for a two-person layout
    glow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(glow).ellipse((-W * 0.15, -H * 0.1, W * 0.45, H * 0.9), fill=150)
    base.paste(Image.new('RGB', (W, H), g.BG_HI), (0, 0), glow.filter(ImageFilter.GaussianBlur(150 * S)))
    bottom_fade(base)
    top = H * 0.022                                     # both heads start at the same height, same size
    figure(base, 'cutouts/7597_full.png', (0, 0, 2316, 3088), 0.33, top, -W * 0.096, photo=True)
    figure(base, 'ep2/blake_b.png', (0, 0, 1300, 1490), 0.74, top, W * 0.501, photo=True)
    cx = int(W * 0.515)
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, cx=cx, sc=0.72)
    centre_stack(base, [
        ('txt', '22-Year-Old CEO', g.head(60), {}),
        ('box', '$250K', g.head(150, big=True), dict(padx=30, pady=22, tone='red', glow=1.0)),
        ('txt', 'In Debt', g.head(92), dict(fill=g.GOLD_TXT)),
    ], cx, 158 * S, 26)
    arrow(base, (844, 172), (868, 136), (902, 116), (938, 122), width=6, head=20, dash=9, gap=7, fade=0.7)
    return base


def black_bg():
    """Black studio with a wall of 140 pitch cards: 120 dim "no" cards, 20 lit red "yes" cards (the 20 investors)."""
    import random
    base = Image.new('RGB', (W, H), (5, 5, 7))
    def pool(box, color, alpha, blur):
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).ellipse(box, fill=alpha)
        base.paste(Image.new('RGB', (W, H), color), (0, 0), m.filter(ImageFilter.GaussianBlur(blur * S)))
    pool((W * 0.15, -H * 0.5, W * 0.95, H * 0.9), (26, 26, 32), 255, 200)        # soft charcoal lift
    pool((W * 0.36, H * 0.02, W * 1.04, H * 1.05), (120, 16, 16), 170, 120)     # red backlight behind the people
    cols, rows = 14, 10
    rnd = random.Random(140)
    yes = set(rnd.sample(range(cols * rows), 20))
    cw, ch = W / cols, H / rows
    wall = Image.new('RGB', (W, H), (0, 0, 0))
    wm = Image.new('L', (W, H), 0)
    dw, dm = ImageDraw.Draw(wall), ImageDraw.Draw(wm)
    for i in range(cols * rows):
        cx_, cy_ = (i % cols + 0.5) * cw, (i // cols + 0.5) * ch
        bx = (cx_ - cw * 0.40, cy_ - ch * 0.38, cx_ + cw * 0.40, cy_ + ch * 0.38)
        r = 7 * S
        u = min(cw, ch) * 0.17
        if i in yes:
            dw.rounded_rectangle(bx, r, fill=(214, 30, 28))
            dm.rounded_rectangle(bx, r, fill=235)
            dw.line([(cx_ - u * 1.1, cy_), (cx_ - u * 0.25, cy_ + u * 0.85), (cx_ + u * 1.2, cy_ - u * 0.8)],
                    fill=(255, 255, 255), width=4 * S, joint='curve')
        else:
            dw.rounded_rectangle(bx, r, fill=(30, 30, 36), outline=(92, 92, 104), width=int(1.5 * S))
            dm.rounded_rectangle(bx, r, fill=150)
            dw.line([(cx_ - u, cy_ - u), (cx_ + u, cy_ + u)], fill=(110, 110, 122), width=3 * S)
            dw.line([(cx_ - u, cy_ + u), (cx_ + u, cy_ - u)], fill=(110, 110, 122), width=3 * S)
    # glow from the lit cards
    lit = Image.new('L', (W, H), 0)
    dl = ImageDraw.Draw(lit)
    for i in yes:
        cx_, cy_ = (i % cols + 0.5) * cw, (i // cols + 0.5) * ch
        dl.ellipse((cx_ - cw * 0.7, cy_ - ch * 0.7, cx_ + cw * 0.7, cy_ + ch * 0.7), fill=120)
    base.paste(Image.new('RGB', (W, H), (220, 30, 26)), (0, 0), lit.filter(ImageFilter.GaussianBlur(26 * S)))
    base.paste(wall.filter(ImageFilter.GaussianBlur(0.8 * S)), (0, 0), wm)
    # vignette to black
    v = Image.radial_gradient('L').resize((int(W * 1.25), int(H * 1.9)))
    v = v.crop((int(W * 0.125), int(H * 0.45), int(W * 1.125), int(H * 1.45))).point(lambda p: int(max(0, p - 90) * 1.5))
    base.paste(Image.new('RGB', (W, H), (2, 2, 3)), (0, 0), v)
    n = Image.effect_noise((W // 2, H // 2), 18).resize((W, H)).point(lambda p: int((p - 128) * 0.4 + 128))
    return ImageChops.overlay(base, Image.merge('RGB', (n, n, n)))


def e2():
    """Black theme. 140 / Pitches / 20 Investors (transcript 10:46). Text left, both people together on the right."""
    base = black_bg()
    top = H * 0.07
    rim = (255, 64, 54)
    # left-edge falloff first, so the card wall stays visible behind the people but type sits on clean black
    figure(base, 'ep2/brock_740.png', (300, 180, 1400, 1340), 0.70, top, W * 0.515,
           erase=[[(0, 860), (520, 900), (500, 1000), (462, 1040), (430, 1150), (440, 1230), (520, 1300), (520, 1340), (0, 1340)]])
    figure(base, 'ep2/blake_648.png', (330, 150, 1560, 1320), 0.648, top, W * 0.280,
           erase=[[(1300, 1236), (1680, 1236), (1680, 1340), (1300, 1340)]])
    # floor fade to black so both bodies sink into the frame
    f = Image.linear_gradient('L').resize((W, int(H * 0.20)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(f, (0, H - f.height))
    base.paste(Image.new('RGB', (W, H), (4, 4, 6)), (0, 0), fm.point(lambda p: int(p * 0.85)))
    # left-edge falloff keeps the type on clean black
    lf = Image.linear_gradient('L').rotate(-90).resize((W, H)).point(lambda v: min(215, max(0, int((v - 135) * 2.4))))
    base.paste(Image.new('RGB', (W, H), (5, 5, 7)), (0, 0), lf)

    x0 = 60 * S
    gold, gold_txt = g.GOLD, g.GOLD_TXT
    g.GOLD, g.GOLD_TXT = (236, 40, 36), (255, 255, 255)       # tag in the black/red palette
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, sc=0.62)
    g.GOLD, g.GOLD_TXT = gold, gold_txt
    b1 = g.txt(base, x0 - 6 * S, 118 * S, '140', g.head(250), (255, 255, 255))
    b2 = g.txt(base, x0, b1[3] + 22 * S, 'PITCHES', g.head(92), (255, 255, 255))
    g.boxed(base, x0, b2[3] + 30 * S, '20 Investors', g.head(60), padx=26, pady=18, tone='red', glow=0.9)
    # red underline accent under the big number
    d = ImageDraw.Draw(base)
    return base


def e2b():
    """Black theme. 140 / Pitches / 20 Investors (transcript 10:46). Text left, both people together on the right."""
    base = black_bg()
    top = H * 0.07
    rim = (255, 64, 54)
    # left-edge falloff first, so the card wall stays visible behind the people but type sits on clean black
    figure(base, 'cutouts/7609_full.png', (0, 0, 2316, 3088), 0.28, top, W * 0.586, photo=True)
    figure(base, 'ep2/blake_b.png', (0, 0, 1300, 1490), 0.684, top, W * 0.253, photo=True)
    # floor fade to black so both bodies sink into the frame
    f = Image.linear_gradient('L').resize((W, int(H * 0.20)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(f, (0, H - f.height))
    base.paste(Image.new('RGB', (W, H), (4, 4, 6)), (0, 0), fm.point(lambda p: int(p * 0.85)))
    # left-edge falloff keeps the type on clean black
    lf = Image.linear_gradient('L').rotate(-90).resize((W, H)).point(lambda v: min(215, max(0, int((v - 135) * 2.4))))
    base.paste(Image.new('RGB', (W, H), (5, 5, 7)), (0, 0), lf)

    x0 = 60 * S
    gold, gold_txt = g.GOLD, g.GOLD_TXT
    g.GOLD, g.GOLD_TXT = (236, 40, 36), (255, 255, 255)       # tag in the black/red palette
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, sc=0.62)
    g.GOLD, g.GOLD_TXT = gold, gold_txt
    b1 = g.txt(base, x0 - 6 * S, 118 * S, '140', g.head(250), (255, 255, 255))
    b2 = g.txt(base, x0, b1[3] + 22 * S, 'PITCHES', g.head(92), (255, 255, 255))
    g.boxed(base, x0, b2[3] + 30 * S, '20 Investors', g.head(60), padx=26, pady=18, tone='red', glow=0.9)
    # red underline accent under the big number
    d = ImageDraw.Draw(base)
    return base


def flat_box(base, x, y, s, f, box, fill, padx=22, pady=14, cx=None):
    """Flat colour label (reference style): solid box, text inside. Returns the box."""
    w, h, b = g.measure(s, f)
    bw, bh = w + 2 * padx * S, h + 2 * pady * S
    if cx is not None:
        x = int(cx - bw / 2)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rectangle((x + 6 * S, y + 10 * S, x + bw + 6 * S, y + bh + 10 * S), fill=170)
    base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), m.filter(ImageFilter.GaussianBlur(12 * S)))
    ImageDraw.Draw(base).rectangle((x, y, x + bw, y + bh), fill=box)
    g.draw_text(ImageDraw.Draw(base), x + padx * S - b[0], y + pady * S - b[1], s, f, fill)
    return (x, y, x + bw, y + bh)


def anton(px):
    from PIL import ImageFont
    return ImageFont.truetype('fonts/Anton-Regular.ttf', int(px * S))


def stage_bg():
    """Pure black with a soft grey spotlight in the middle."""
    base = Image.new('RGB', (W, H), (3, 3, 4))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * 0.26, H * 0.12, W * 0.74, H * 0.80), fill=120)
    base.paste(Image.new('RGB', (W, H), (30, 30, 34)), (0, 0), m.filter(ImageFilter.GaussianBlur(110 * S)))
    # pure black toward the floor so a faded cutout melts into it
    f = Image.linear_gradient('L').resize((W, int(H * 0.40)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(f, (0, H - f.height))
    base.paste(Image.new('RGB', (W, H), (3, 3, 4)), (0, 0), fm)
    return base


def paste_cut(base, path, crop, width, x, y, fade_bottom=0.0, fade_right=0.0, dim=1.0):
    """Paste an RGBA cutout scaled to width (1x px) at x,y (1x px), optional fades to transparent."""
    cut = Image.open(path).convert('RGBA').crop(crop)
    sc = width * S / cut.width
    cut = cut.resize((int(cut.width * sc), int(cut.height * sc)), Image.LANCZOS)
    a = cut.getchannel('A')
    if fade_bottom:
        f = Image.linear_gradient('L').resize(cut.size).point(lambda v: 255 - max(0, min(255, int((v - 255 * (1 - fade_bottom)) / fade_bottom))))
        a = ImageChops.multiply(a, f)
    if fade_right:
        f = Image.linear_gradient('L').rotate(90).resize(cut.size).point(lambda v: max(0, min(255, int((v - 255 * (1 - fade_right)) / fade_right))))
        a = ImageChops.multiply(a, ImageChops.invert(f))
    rgb = deredden(cut.convert('RGB'))
    rgb = ImageEnhance.Contrast(rgb).enhance(1.08)
    if dim != 1.0:
        rgb = ImageEnhance.Brightness(rgb).enhance(dim)
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.0 * S, percent=60, threshold=2))
    base.paste(rgb, (int(x * S), int(y * S)), a)


def e3():
    """Reference style 1: two big faces at the edges, the real interview shot in the middle, caps headline on top."""
    base = stage_bg()
    paste_cut(base, 'ep2/wide_757.png', (40, 100, 1900, 1020), 640, 320, 326, fade_bottom=0.20)
    # floor fade under the chairs
    f = Image.linear_gradient('L').resize((W, int(H * 0.16)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(f, (0, H - f.height))
    base.paste(Image.new('RGB', (W, H), (3, 3, 4)), (0, 0), fm.point(lambda p: int(p * 0.9)))
    top = H * 0.03
    figure(base, 'cutouts/7603_full.png', (0, 0, 2316, 3088), 0.64 * 1600 / 2316, top, -W * 0.300, photo=True, red=True)
    figure(base, 'ep2/blake_user_cut_m.png', (0, 0, 976, 1120), 1.52, top, W * 0.338, photo=True, red=True)
    cx = W // 2
    f1 = g.head(60)
    w1 = g.measure('22-YEAR-OLD CEO', f1)[0]
    b1 = g.txt(base, int(cx - w1 / 2), 46 * S, '22-YEAR-OLD CEO', f1, (255, 255, 255))
    flat_box(base, 0, b1[3] + 20 * S, '$250K IN DEBT', g.head(70), (255, 214, 10), (12, 12, 12), padx=22, pady=14, cx=cx)
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, cx=cx, sc=0.55, y=644 * S)
    return base


def e4(face='d'):
    """Reference style 2: big face right, concept image upper left (Blake pitching), condensed caps bottom left."""
    base = Image.new('RGB', (W, H), (2, 2, 3))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * 0.04, -H * 0.10, W * 0.46, H * 0.66), fill=140)
    base.paste(Image.new('RGB', (W, H), (46, 46, 54)), (0, 0), m.filter(ImageFilter.GaussianBlur(90 * S)))
    paste_cut(base, 'ep2/blake_c.png', (150, 60, 900, 1060), 372, 92, 18, fade_bottom=0.30, fade_right=0.30, dim=0.92)
    faces = {'d': ('ep2/blake_d.png', (0, 0, 800, 730), 1.70, 0.312),             # facing camera, closed mouth
             'a': ('ep2/blake_event.png', (0, 0, 1000, 1064), 1.37, 0.362),       # smiling
             'b': ('ep2/blake_user_cut_m.png', (0, 0, 976, 1120), 1.53, 0.258)}   # arms crossed, looking aside
    p, crop, k, xl = faces[face]
    figure(base, p, crop, k, H * 0.03, W * xl, photo=True, red=True)
    x0 = 44 * S
    fa = anton(118)
    b1 = g.txt(base, x0, 446 * S, '140 PITCHES', fa, (255, 255, 255), track=0.0)
    gold, gold_txt = g.GOLD, g.GOLD_TXT
    g.GOLD, g.GOLD_TXT = (255, 214, 10), (255, 214, 10)
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, sc=0.55, x=x0, y=396 * S)
    g.GOLD, g.GOLD_TXT = gold, gold_txt
    flat_box(base, x0, b1[3] + 22 * S, '20 INVESTORS', anton(96), (255, 214, 10), (12, 12, 12), padx=20, pady=16)
    return base


def e4p():
    """Podcast-only version of the second design: Blake from the interview (white tee) big on the left,
    the interview wide shot upper right, condensed caps bottom right."""
    base = Image.new('RGB', (W, H), (2, 2, 3))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((W * 0.52, -H * 0.12, W * 1.02, H * 0.62), fill=120)
    base.paste(Image.new('RGB', (W, H), (30, 30, 34)), (0, 0), m.filter(ImageFilter.GaussianBlur(90 * S)))
    m2 = Image.new('L', (W, H), 0)                      # soft light behind his head so dark hair separates from black
    ImageDraw.Draw(m2).ellipse((-W * 0.08, -H * 0.25, W * 0.42, H * 0.70), fill=170)
    base.paste(Image.new('RGB', (W, H), (52, 52, 60)), (0, 0), m2.filter(ImageFilter.GaussianBlur(80 * S)))
    paste_cut(base, 'ep2/wide_757.png', (40, 100, 1900, 1020), 470, 770, 78, fade_bottom=0.30)
    figure(base, 'ep2/blake_648.png', (330, 150, 1560, 1320), 1.15, H * 0.03, -W * 0.222, red=True)
    fa, fb2 = anton(118), anton(96)
    xr = W - 44 * S
    w1 = g.measure('140 PITCHES', fa, 0.0)[0]
    b1 = g.txt(base, xr - w1, 446 * S, '140 PITCHES', fa, (255, 255, 255), track=0.0)
    w2 = g.measure('20 INVESTORS', fb2)[0] + 2 * 20 * S
    flat_box(base, xr - w2, b1[3] + 22 * S, '20 INVESTORS', fb2, (255, 214, 10), (12, 12, 12), padx=20, pady=16)
    gold, gold_txt = g.GOLD, g.GOLD_TXT
    g.GOLD, g.GOLD_TXT = (255, 214, 10), (255, 214, 10)
    g.chrome(base, 'EPISODE #21  ·  WITH BLAKE TOGERSON', rule=False, sc=0.55, x=xr - w1, y=396 * S)
    g.GOLD, g.GOLD_TXT = gold, gold_txt
    return base


if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else 'E1'
    mode = sys.argv[2] if len(sys.argv) > 2 else 'proxy'
    img = {'E1': e1, 'E2': e2, 'E1B': e1b, 'E2B': e2b, 'E3': e3, 'E4': e4, 'E4A': lambda: e4('a'), 'E4B': lambda: e4('b'), 'E4P': e4p}[k]()
    if mode == 'hd':                                     # 1280x720 for YouTube + a 2560x1440 master
        big = img.filter(ImageFilter.UnsharpMask(radius=1.0, percent=35, threshold=2))
        name = '4K' if S == 3 else '1440p'
        for q in (93, 90, 87, 84, 80):                  # stay under YouTube's 2 MB thumbnail limit
            big.save(f'out/thumb_ep2_{k}_{name}.jpg', quality=q, subsampling=0, optimize=True)
            if os.path.getsize(f'out/thumb_ep2_{k}_{name}.jpg') < 1_950_000:
                break
        print('saved', f'ep2_{k}_{name}', big.size, 'q', q)
    size = (640, 360) if mode == 'proxy' else (1280, 720)
    out = img.resize(size, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=0.7, percent=55, threshold=3))
    tag = f'ep2_{k}_360p_proxy' if mode == 'proxy' else f'ep2_{k}_HD'
    out.save(f'out/thumb_{tag}.jpg', quality=92 if mode == 'proxy' else 97, subsampling=0)
    if mode != 'proxy':
        out.save(f'out/thumb_{tag}.png')
    print('saved', tag, out.size)
