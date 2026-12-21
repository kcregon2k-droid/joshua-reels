"""Brock ep.1 (house hacking) - premium dark-gold podcast thumbnails (G1-G3).
Fonts: Bricolage Grotesque (headline, display optical size), Archivo Expanded (label).
Expressive mid-motion photos: 7596 shock, 7600 lean-in, 7603 raised brows.
usage: python3 make_thumb_gold.py [G1|G2|G3]
"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops

S = int(os.environ.get('THUMB_S', 2))   # 2 -> 2560x1440 master, 3 -> 3840x2160
W, H = 1280 * S, 720 * S
F_BRIC = 'fonts/Bricolage.ttf'
F_ARCH = 'fonts/Archivo.ttf'
WHITE = (255, 255, 255)
INK = (16, 12, 4)
GOLD = (255, 204, 0)        # highlight box
GOLD_TXT = (255, 214, 10)   # gold type on dark
BG_DEEP = (30, 22, 0)
BG_MID = (158, 116, 0)
BG_HI = (250, 196, 0)


def bric(px, wght=800, wdth=100):
    f = ImageFont.truetype(F_BRIC, int(px * S))
    f.set_variation_by_axes([96, wght, wdth])
    return f


HEAD = 'shoulders'   # headline face: 'shoulders' (Big Shoulders Display 900) or 'dela' (Dela Gothic One)


def head(px, big=False, wght=900):
    f = ImageFont.truetype('fonts/Urbanist.ttf', int(px * S))
    f.set_variation_by_axes([wght])
    return f


def arch(px, wght=650, wdth=125):
    f = ImageFont.truetype(F_ARCH, int(px * S))
    f.set_variation_by_axes([wght, wdth])
    return f


def soft(mask_draw_fn, blur):
    m = Image.new('L', (W, H), 0)
    mask_draw_fn(ImageDraw.Draw(m))
    return m.filter(ImageFilter.GaussianBlur(blur))


def background():
    base = Image.new('RGB', (W, H), BG_DEEP)
    # broad warm pool, right-centre (behind the head)
    base.paste(Image.new('RGB', (W, H), BG_MID), (0, 0),
               soft(lambda d: d.ellipse((W * 0.30, -H * 0.35, W * 1.15, H * 1.10), fill=255), 240 * S))
    base.paste(Image.new('RGB', (W, H), BG_HI), (0, 0),
               soft(lambda d: d.ellipse((W * 0.56, -H * 0.05, W * 0.98, H * 0.70), fill=215), 150 * S))
    # diagonal light beam from the top-right (studio feel)
    beam = soft(lambda d: d.polygon([(W * 0.70, -10), (W * 0.86, -10), (W * 0.52, H), (W * 0.30, H)], fill=60), 60 * S)
    base.paste(Image.new('RGB', (W, H), (255, 224, 90)), (0, 0), beam)
    # left side stays dark for type
    base.paste(Image.new('RGB', (W, H), BG_DEEP), (0, 0),
               Image.linear_gradient('L').rotate(90).resize((W, H)).point(lambda v: int(max(0, v - 135) * 1.15)))
    # vignette
    v = Image.radial_gradient('L').resize((int(W * 1.2), int(H * 1.9)))
    v = v.crop((int(W * 0.1), int(H * 0.45), int(W * 1.1), int(H * 1.45))).point(lambda p: int(max(0, p - 100) * 1.4))
    base.paste(Image.new('RGB', (W, H), (4, 3, 0)), (0, 0), v)
    # fine film grain
    n = Image.effect_noise((W // 2, H // 2), 20).resize((W, H)).point(lambda p: int((p - 128) * 0.45 + 128))
    return ImageChops.overlay(base, Image.merge('RGB', (n, n, n)))


def person(base, name, height, x_center, top):
    cut = Image.open(f'cutouts/{name}.png').convert('RGBA')
    cut = cut.crop(cut.getchannel('A').getbbox())
    sc = height / cut.height
    cut = cut.resize((int(cut.width * sc), int(cut.height * sc)), Image.LANCZOS)
    a = cut.getchannel('A')
    rgb = cut.convert('RGB')
    rgb = ImageEnhance.Contrast(rgb).enhance(1.14)
    rgb = ImageEnhance.Color(rgb).enhance(1.04)
    # detail pass: fine unsharp for skin/eyes/hair, then a wider low-amount one for punch
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.0 * S, percent=85, threshold=6))
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=5 * S, percent=18, threshold=3))
    # gold grade: warm the mids, keep skin natural
    rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', rgb.size, (255, 242, 215))), 0.28)
    # darken the far-left side of the body a touch (key light from the right)
    side = Image.linear_gradient('L').rotate(90).resize(rgb.size).point(lambda v: int(max(0, 150 - v) * 0.5))
    rgb.paste(Image.new('RGB', rgb.size, (10, 7, 0)), (0, 0), side)
    pos = (int(x_center - cut.width / 2), int(top))
    sh = Image.new('L', (W, H), 0)
    sh.paste(a, (pos[0] - 30 * S, pos[1] + 12 * S))
    base.paste(Image.new('RGB', (W, H), (2, 1, 0)), (0, 0),
               sh.filter(ImageFilter.GaussianBlur(44 * S)).point(lambda p: int(p * 0.8)))
    # gold rim light on the matte edge (inside only, soft)
    edge = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(9 * S | 1)))
    rgb.paste(Image.new('RGB', rgb.size, (255, 200, 90)), (0, 0),
              edge.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda p: int(p * 0.5)))
    base.paste(rgb, pos, a)
    # bottom fade
    f = Image.linear_gradient('L').resize((W, int(H * 0.24)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(f, (0, H - f.height))
    base.paste(Image.new('RGB', (W, H), BG_DEEP), (0, 0), fm.point(lambda p: int(p * 0.6)))


TRACK = -0.025  # headline tracking (em)


def _layout(s, f, track=None):
    """Per-glyph x positions with kerning + tracking."""
    tr = f.size * (TRACK if track is None else track)
    xs, x = [], 0.0
    for i, ch in enumerate(s):
        xs.append(x)
        if i + 1 < len(s):
            x += f.getlength(s[i:i + 2]) - f.getlength(s[i + 1]) + tr
    return xs


def draw_text(d, ox, oy, s, f, fill, track=None):
    for ch, x in zip(s, _layout(s, f, track)):
        d.text((ox + x, oy), ch, font=f, fill=fill)


def measure(s, f, track=None):
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    xs = _layout(s, f, track)
    full = d.textbbox((0, 0), s, font=f)
    x0 = d.textbbox((0, 0), s[0], font=f)[0]
    x1 = xs[-1] + d.textbbox((0, 0), s[-1], font=f)[2]
    b = (x0, full[1], int(x1), full[3])
    return b[2] - b[0], b[3] - b[1], b


def txt(base, x, y, s, f, fill=WHITE, shadow=True, track=None):
    w, h, b = measure(s, f, track)
    ox, oy = x - b[0], y - b[1]
    if shadow:
        m = Image.new('L', (W, H), 0)
        draw_text(ImageDraw.Draw(m), ox + 3 * S, oy + 6 * S, s, f, 210, track)
        base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), m.filter(ImageFilter.GaussianBlur(12 * S)))
    draw_text(ImageDraw.Draw(base), ox, oy, s, f, fill, track)
    return (x, y, x + w, y + h)


def vgrad(size, stops):
    """Vertical multi-stop gradient. stops: [(pos 0..1, rgb), ...]"""
    w, h = size
    col = Image.new('RGB', (1, h))
    px = col.load()
    for yy in range(h):
        t = yy / max(1, h - 1)
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                k = (t - p0) / max(1e-6, p1 - p0)
                px[0, yy] = tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))
                break
    return col.resize((w, h))


TONES = {
    'gold': dict(glow=(255, 208, 0), stops=[(0, (255, 240, 120)), (0.42, (255, 210, 0)), (0.58, (255, 196, 0)), (1, (226, 150, 0))],
                 hi=(255, 252, 220), lo=(150, 92, 0), lip=(255, 236, 130), lip_dy=2.5, ink=INK),
    'red': dict(glow=(170, 20, 16), stops=[(0, (226, 70, 60)), (0.42, (190, 24, 22)), (0.58, (170, 16, 16)), (1, (112, 6, 8))],
                hi=(255, 190, 180), lo=(70, 2, 4), lip=(96, 4, 6), lip_dy=3.5, ink=WHITE),
    'green': dict(glow=(20, 150, 70), stops=[(0, (64, 190, 108)), (0.42, (18, 152, 70)), (0.58, (12, 136, 60)), (1, (4, 92, 40))],
                  hi=(170, 232, 192), lo=(2, 56, 24), lip=(3, 84, 38), lip_dy=3.5, ink=WHITE),
}


def boxed(base, x, y, s, f, box=GOLD, fill=None, padx=30, pady=24, radius=16, tone='gold', glow=0.0):
    T = TONES[tone]
    fill = fill or T['ink']
    """Glossy yellow plate: gradient body, glass highlight, bevel edges, glow + crisp shadow."""
    w, h, b = measure(s, f)
    bw, bh, r = w + 2 * padx * S, h + 2 * pady * S, radius * S
    bx = (x, y, x + bw, y + bh)
    # ambient yellow glow
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((bx[0] - 6 * S, bx[1] - 6 * S, bx[2] + 6 * S, bx[3] + 6 * S), r, fill=120 if tone == 'gold' else 80)
    base.paste(Image.new('RGB', (W, H), T['glow']), (0, 0), m.filter(ImageFilter.GaussianBlur(34 * S)))
    if glow:   # extra luminous halo in the plate's own colour
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle((bx[0] - 10 * S, bx[1] - 10 * S, bx[2] + 10 * S, bx[3] + 10 * S), r, fill=min(255, int(255 * glow)))
        hot = tuple(min(255, int(c * 1.5) + 40) for c in T['glow'])
        base.paste(Image.new('RGB', (W, H), hot), (0, 0), m.filter(ImageFilter.GaussianBlur(30 * S)))
        if glow > 0.8:   # brighter tight core for a strong glow
            base.paste(Image.new('RGB', (W, H), (255, 70, 50)), (0, 0),
                       m.filter(ImageFilter.GaussianBlur(12 * S)).point(lambda v: int(v * 0.75)))
    # soft far shadow + tight contact shadow
    for off, blur, al in ((22, 26, 150), (6, 5, 170)):
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle((bx[0], bx[1] + off * S, bx[2], bx[3] + off * S), r, fill=al)
        base.paste(Image.new('RGB', (W, H), (10, 6, 0)), (0, 0), m.filter(ImageFilter.GaussianBlur(blur * S)))
    rr = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(rr).rounded_rectangle((0, 0, bw - 1, bh - 1), r, fill=255)
    plate = vgrad((bw, bh), T['stops'])
    # glass highlight: upper half, curved lower edge, fading down
    gl = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(gl).ellipse((-bw * 0.25, -bh * 1.05, bw * 1.25, bh * 0.50), fill=255)
    fade = Image.linear_gradient('L').resize((bw, bh)).point(lambda v: max(0, (135 if tone == 'gold' else 80) - int(v * 1.1)))
    plate.paste(Image.new('RGB', (bw, bh), (255, 255, 255)), (0, 0), ImageChops.multiply(gl, fade))
    # bevel: bright top edge, darker bottom edge
    e = Image.new('L', (bw, bh), 0)
    ImageDraw.Draw(e).rounded_rectangle((S, S, bw - 1 - S, bh - 1 - S), r - S, outline=255, width=int(2.5 * S))
    top = ImageChops.multiply(e, Image.linear_gradient('L').resize((bw, bh)).point(lambda v: max(0, 230 - v * 3)))
    bot = ImageChops.multiply(e, Image.linear_gradient('L').resize((bw, bh)).point(lambda v: max(0, (v - 150) * 2)))
    plate.paste(Image.new('RGB', (bw, bh), T['hi']), (0, 0), top)
    plate.paste(Image.new('RGB', (bw, bh), T['lo']), (0, 0), bot.point(lambda v: int(v * 0.7)))
    base.paste(plate, (bx[0], bx[1]), rr)
    # debossed type: light lip under the ink
    ox, oy = x + padx * S - b[0], y + pady * S - b[1]
    d = ImageDraw.Draw(base)
    draw_text(d, ox, oy + int(T['lip_dy'] * S), s, f, T['lip'])
    draw_text(d, ox, oy, s, f, fill)
    return bx


def chrome(base, label, rule=True, cx=None, sc=1.0, x=None, y=None):
    """Top tag: dark glass pill, yellow keyline, yellow dot + 'HOUSE HACKING' | 'SOLO EPISODE'."""
    left, right = [p.strip() for p in label.split('·')]
    f1, f2 = arch(27 * sc, 900, 122), arch(27 * sc, 600, 122)
    tr = 0.06
    w1, h1, b1 = measure(left, f1, tr)
    w2, h2, b2 = measure(right, f2, tr)
    x0, y0, ph = 66 * S, 34 * S, int(60 * S * sc)
    dot, gap, pad = int(14 * S * sc), int(16 * S * sc), int(24 * S * sc)
    pw = pad + dot + gap + w1 + gap + 2 * S + gap + w2 + pad
    if x is not None:
        x0 = int(x)
    if y is not None:
        y0 = int(y)
    if cx is not None:
        x0 = int(cx - pw / 2)
    box = (x0, y0, x0 + pw, y0 + ph)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((box[0], box[1] + 8 * S, box[2], box[3] + 8 * S), 10 * S, fill=170)
    base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), m.filter(ImageFilter.GaussianBlur(12 * S)))
    d = ImageDraw.Draw(base)
    d.rounded_rectangle(box, 10 * S, fill=(22, 16, 2), outline=GOLD, width=int(2.5 * S))
    cy = y0 + ph // 2
    x = x0 + pad
    d.ellipse((x, cy - dot // 2, x + dot, cy + dot // 2), fill=GOLD)
    x += dot + gap
    draw_text(d, x - b1[0], cy - h1 // 2 - b1[1], left, f1, WHITE, tr)
    x += w1 + gap
    d.line([(x, cy - int(13 * S * sc)), (x, cy + int(13 * S * sc))], fill=(150, 116, 20), width=2 * S)
    x += 2 * S + gap
    draw_text(d, x - b2[0], cy - h2 // 2 - b2[1], right, f2, GOLD_TXT, tr)
    if rule:
        d.line([(66 * S, H - 66 * S), (int(W * 0.50), H - 66 * S)], fill=(214, 166, 20), width=S)


def layout(base, items, gap=24):
    hs = []
    for kind, s, f, kw in items:
        h = measure(s, f)[1] + (2 * kw.get('pady', 24) * S if kind == 'box' else 0)
        hs.append(h)
    total = sum(hs) + gap * S * (len(items) - 1)
    top, bot = 112 * S, H - 80 * S
    y = top + (bot - top - total) // 2
    out = []
    for (kind, s, f, kw) in items:
        bb = (boxed if kind == 'box' else txt)(base, 66 * S, y, s, f, **kw)
        out.append(bb)
        y = bb[3] + gap * S
    return out


def g1():
    base = background()
    person(base, '7596_full', H * 1.70, W * 0.760, -H * 0.012)
    chrome(base, 'HOUSE HACKING  ·  SOLO EPISODE')
    f1 = head(84)
    bbs = layout(base, [
        ('txt', '$5,190 Mortgage', f1, {}),
        ('txt', 'I Only Pay', f1, dict(fill=GOLD_TXT)),
        ('box', '$1,720', head(186, big=True), dict(padx=34, pady=26, tone='red')),
    ], gap=24)
    b = bbs[0]
    nw = measure('$5,190', f1)[0]
    # grey out the dead price, then slash it
    d = ImageDraw.Draw(base)
    draw_text(d, b[0] - measure('$5,190 Mortgage', f1)[2][0], b[1] - measure('$5,190 Mortgage', f1)[2][1], '$5,190', f1, (255, 255, 255))
    ym = (b[1] + b[3]) // 2 + 2 * S
    p0, p1 = (b[0] - 16 * S, ym + 13 * S), (b[0] + nw + 16 * S, ym - 13 * S)

    def slash(dr, width, fill):
        dr.line([p0, p1], fill=fill, width=width)
        for p in (p0, p1):
            dr.ellipse((p[0] - width // 2, p[1] - width // 2, p[0] + width // 2, p[1] + width // 2), fill=fill)
    m = Image.new('L', (W, H), 0)
    slash(ImageDraw.Draw(m), 14 * S, 255)
    base.paste(Image.new('RGB', (W, H), (255, 30, 20)), (0, 0), m.filter(ImageFilter.GaussianBlur(12 * S)).point(lambda v: int(v * 0.5)))
    sh = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sh).line([(p0[0], p0[1] + 7 * S), (p1[0], p1[1] + 7 * S)], fill=150, width=12 * S)
    base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), sh.filter(ImageFilter.GaussianBlur(5 * S)))
    d = ImageDraw.Draw(base)
    slash(d, 12 * S, (240, 28, 24))
    d.line([(p0[0] + 4 * S, p0[1] - 3 * S), (p1[0] - 4 * S, p1[1] - 3 * S)], fill=(255, 120, 100), width=2 * S)
    return base


def house_layer(base, x, width, bottom):
    """Cut-out duplex (Wikimedia Commons, CC0), warm-graded, standing on the bottom edge behind the subject."""
    cut = Image.open('assets/duplex_cut.png').convert('RGBA')
    # hide the street numbers of the real house
    for cx, cy in ((362, 662), (942, 642)):
        box = (cx - 50, cy - 22, cx + 50, cy + 22)
        cut.paste(cut.crop(box).filter(ImageFilter.GaussianBlur(14)), box)
    cut = cut.crop(cut.getchannel('A').getbbox())
    cut = cut.resize((int(width), int(cut.height * width / cut.width)), Image.LANCZOS)
    a = cut.getchannel('A')
    rgb = ImageEnhance.Color(cut.convert('RGB')).enhance(1.75)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.22)
    rgb = ImageEnhance.Brightness(rgb).enhance(1.10)
    rgb = ImageChops.multiply(rgb, Image.new('RGB', rgb.size, (255, 246, 218)))      # warm, sits in the yellow scene
    rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.2 * S, percent=70, threshold=3))
    # darken toward the ground so it melts into the frame
    fade = Image.linear_gradient('L').resize(rgb.size).point(lambda v: max(0, int((v - 190) * 1.2)))
    rgb.paste(Image.new('RGB', rgb.size, BG_DEEP), (0, 0), fade)
    pos = (int(x), int(bottom - cut.height))
    glow = Image.new('L', (W, H), 0)
    glow.paste(a, pos)
    base.paste(Image.new('RGB', (W, H), (255, 214, 60)), (0, 0),
               glow.filter(ImageFilter.GaussianBlur(46 * S)).point(lambda v: int(v * 0.6)))
    base.paste(rgb, pos, a)


def g2():
    base = background()
    chrome(base, 'HOUSE HACKING  ·  SOLO EPISODE', rule=False)
    house_layer(base, x=W * 0.045, width=W * 0.58, bottom=H * 1.11)
    person(base, '7597_full', H * 1.64, W * 0.78, H * 0.015)
    x0 = 66 * S
    t = txt(base, x0, 122 * S, 'Bought a Duplex', head(82), {} or WHITE)
    boxed(base, x0, t[3] + 22 * S, 'At 21', head(132, big=True), padx=30, pady=20, tone='red')
    return base


def g3():
    base = background()
    person(base, '7603', H * 1.50, W * 0.775, H * 0.0)
    chrome(base, 'HOUSE HACKING  ·  SOLO EPISODE')
    f1 = bric(86)
    layout(base, [
        ('txt', 'My Tenants Pay', f1, {}),
        ('box', '67%', bric(210, 800), dict(padx=34, pady=22)),
        ('txt', 'Of My Mortgage', f1, {}),
    ], gap=26)
    return base


if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else 'G1'
    HEAD = sys.argv[3] if len(sys.argv) > 3 else 'shoulders'
    mode = sys.argv[2] if len(sys.argv) > 2 else 'hd'   # proxy = 640x360, hd = 1280x720
    img = {'G1': g1, 'G2': g2, 'G3': g3}[k]()
    size = (640, 360) if mode == 'proxy' else (1280, 720)
    out = img.resize(size, Image.LANCZOS)
    out = out.filter(ImageFilter.UnsharpMask(radius=0.7, percent=55, threshold=3))  # output sharpen after downscale
    tag = f'{k}_360p_proxy' if mode == 'proxy' else f'{k}_HD'
    out.save(f'out/thumb_{tag}.jpg', quality=92 if mode == 'proxy' else 97, subsampling=0)
    if mode != 'proxy':
        out.save(f'out/thumb_{tag}.png')
    print('saved', tag, out.size)
