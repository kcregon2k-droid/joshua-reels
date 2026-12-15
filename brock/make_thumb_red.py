"""Brock ep.1 (house hacking) - dark red premium podcast style (refs: BiggerPockets /
Knowledge Project). Montserrat, highlight boxes, tight face crop right, grid + rules + vignette.
usage: python3 make_thumb_red.py [R1|R2|R3]
"""
import sys
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops

S = 2
W, H = 1280 * S, 720 * S
FB = 'fonts/Montserrat-Black.ttf'
FX = 'fonts/Montserrat-ExtraBold.ttf'
FS = 'fonts/Montserrat-SemiBold.ttf'
WHITE = (255, 255, 255)
INK = (14, 6, 7)
RED_DEEP = (42, 4, 7)
RED_MID = (128, 14, 20)
RED_HI = (178, 28, 34)


def font(p, px):
    return ImageFont.truetype(p, int(px * S))


def radial(cx, cy, r, inner, outer):
    m = Image.radial_gradient('L').resize((int(r * 2), int(r * 2)))
    full = Image.new('L', (W, H), 255)
    full.paste(m, (int(cx - r), int(cy - r)))
    return Image.composite(Image.new('RGB', (W, H), outer), Image.new('RGB', (W, H), inner), full)


def background():
    base = radial(W * 0.62, H * 0.45, W * 0.75, RED_MID, RED_DEEP)
    # second warm pool behind the face
    hot = Image.new('L', (W, H), 0)
    ImageDraw.Draw(hot).ellipse((W * 0.55, -H * 0.1, W * 1.05, H * 0.95), fill=120)
    hot = hot.filter(ImageFilter.GaussianBlur(160 * S))
    base.paste(Image.new('RGB', (W, H), RED_HI), (0, 0), hot)
    # fine grid
    g = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(g)
    step = 64 * S
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=26, width=S)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=26, width=S)
    fade = Image.linear_gradient('L').rotate(90).resize((W, H))  # stronger on the left (text side)
    g = ImageChops.multiply(g, fade.point(lambda v: 255 - int(v * 0.6)))
    base.paste(Image.new('RGB', (W, H), (255, 120, 120)), (0, 0), g)
    # vignette
    v = Image.radial_gradient('L').resize((W, int(H * 1.6))).crop((0, int(H * 0.3), W, int(H * 1.3)))
    v = v.point(lambda p: int(max(0, p - 110) * 1.25))
    base.paste(Image.new('RGB', (W, H), (8, 0, 1)), (0, 0), v)
    # film grain
    random.seed(7)
    n = Image.effect_noise((W // 2, H // 2), 22).resize((W, H)).point(lambda p: int((p - 128) * 0.5 + 128))
    base = ImageChops.overlay(base, Image.merge('RGB', (n, n, n)))
    return base


def person(base, name, height, x_center, top, warm=True):
    cut = Image.open(f'cutouts/{name}.png').convert('RGBA')
    cut = cut.crop(cut.getchannel('A').getbbox())
    sc = height / cut.height
    cut = cut.resize((int(cut.width * sc), int(cut.height * sc)), Image.LANCZOS)
    rgb = cut.convert('RGB')
    rgb = ImageEnhance.Contrast(rgb).enhance(1.10)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.3)
    if warm:  # pull skin slightly toward the red grade so he sits in the scene
        rgb = Image.blend(rgb, ImageChops.multiply(rgb, Image.new('RGB', rgb.size, (255, 228, 222))), 0.35)
    a = cut.getchannel('A')
    pos = (int(x_center - cut.width / 2), int(top))
    # contact shadow to the left (separates from bg, no stroke)
    sh = Image.new('L', (W, H), 0)
    sh.paste(a, (pos[0] - 26 * S, pos[1] + 10 * S))
    sh = sh.filter(ImageFilter.GaussianBlur(40 * S)).point(lambda p: int(p * 0.75))
    base.paste(Image.new('RGB', (W, H), (6, 0, 1)), (0, 0), sh)
    # red rim light: edge of the matte, inside only, very soft
    edge = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(9 * S | 1)))
    edge = edge.filter(ImageFilter.GaussianBlur(3 * S)).point(lambda p: int(p * 0.45))
    rgb.paste(Image.new('RGB', rgb.size, (255, 90, 80)), (0, 0), edge)
    base.paste(rgb, pos, a)
    # bottom fade so he melts into the frame like the refs
    fade = Image.linear_gradient('L').resize((W, int(H * 0.22)))
    fm = Image.new('L', (W, H), 0)
    fm.paste(fade, (0, H - fade.height))
    base.paste(Image.new('RGB', (W, H), RED_DEEP), (0, 0), fm.point(lambda p: int(p * 0.55)))


def tw(d, s, f):
    b = d.textbbox((0, 0), s, font=f)
    return b[2] - b[0], b[3] - b[1], b


def txt(base, x, y, s, f, fill=WHITE, shadow=True):
    """Draw text with its visual top-left at (x, y). Returns (x0, y0, x1, y1)."""
    d = ImageDraw.Draw(base)
    w, h, b = tw(d, s, f)
    ox, oy = x - b[0], y - b[1]
    if shadow:
        m = Image.new('L', (W, H), 0)
        ImageDraw.Draw(m).text((ox + 4 * S, oy + 6 * S), s, font=f, fill=200)
        m = m.filter(ImageFilter.GaussianBlur(10 * S))
        base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), m)
    d.text((ox, oy), s, font=f, fill=fill)
    return (x, y, x + w, y + h)


def boxed(base, x, y, s, f, box=INK, fill=WHITE, padx=26, pady=20, skew=0):
    d = ImageDraw.Draw(base)
    w, h, b = tw(d, s, f)
    bx = (x, y, x + w + 2 * padx * S, y + h + 2 * pady * S)
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).rectangle((bx[0] + 8 * S, bx[1] + 12 * S, bx[2] + 8 * S, bx[3] + 12 * S), fill=170)
    m = m.filter(ImageFilter.GaussianBlur(16 * S))
    base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), m)
    if skew:
        k = skew * S
        d.polygon([(bx[0] + k, bx[1]), (bx[2], bx[1]), (bx[2] - k, bx[3]), (bx[0], bx[3])], fill=box)
    else:
        d.rectangle(bx, fill=box)
    d.text((x + padx * S - b[0], y + pady * S - b[1]), s, font=f, fill=fill)
    return bx


def chrome(base, label):
    """Small label + thin rules (Knowledge Project style)."""
    d = ImageDraw.Draw(base)
    x0 = 64 * S
    f = font(FX, 24)
    txt(base, x0, 46 * S, label, f, fill=(255, 225, 225), shadow=False)
    d.line([(x0, 92 * S), (int(W * 0.56), 92 * S)], fill=(255, 150, 150), width=S)
    d.line([(x0, H - 70 * S), (int(W * 0.56), H - 70 * S)], fill=(255, 150, 150), width=S)


def stack(base, items, y, gap=22):
    """items: (kind, text, font, kwargs). Lays lines top-down with an even gap."""
    x0 = 64 * S
    out = []
    for kind, s, f, kw in items:
        bb = (boxed if kind == 'box' else txt)(base, x0, y, s, f, **kw)
        out.append(bb)
        y = bb[3] + gap * S
    return out


def block_height(items, gap=22):
    d = ImageDraw.Draw(Image.new('L', (8, 8)))
    h = 0
    for kind, s, f, kw in items:
        th = tw(d, s, f)[1]
        if kind == 'box':
            th += 2 * kw.get('pady', 20) * S
        h += th + gap * S
    return h - gap * S


def layout(base, items, gap=24):
    top, bot = 110 * S, H - 86 * S  # between the two rules
    y = top + (bot - top - block_height(items, gap)) // 2
    return stack(base, items, y, gap)


def r1():
    """Numbers: $5,190 mortgage -> I pay $1,720."""
    base = background()
    person(base, '7596', H * 1.42, W * 0.775, H * 0.02)
    chrome(base, 'HOUSE HACKING  ·  SOLO EPISODE')
    f1 = font(FX, 76)
    bbs = layout(base, [
        ('txt', '$5,190 Mortgage', f1, {}),
        ('txt', 'I Only Pay', f1, {}),
        ('box', '$1,720', font(FB, 176), dict(box=WHITE, fill=(150, 12, 18), padx=30, pady=26)),
    ])
    d = ImageDraw.Draw(base)
    b = bbs[0]
    nw = tw(d, '$5,190', f1)[0]
    ym = (b[1] + b[3]) // 2
    d.line([(b[0] - 6 * S, ym + 5 * S), (b[0] + nw + 6 * S, ym - 5 * S)], fill=(255, 64, 64), width=10 * S)
    return base


def r2():
    """Story: bought a duplex at 21."""
    base = background()
    person(base, '7597', H * 1.38, W * 0.77, H * 0.03)
    chrome(base, 'HOUSE HACKING  ·  SOLO EPISODE')
    layout(base, [
        ('txt', 'Bought a Duplex', font(FX, 84), {}),
        ('box', 'At 21', font(FB, 200), dict(box=INK, fill=WHITE, padx=32, pady=28)),
        ('txt', 'Now I Live for $2K/mo', font(FX, 52), dict(fill=(255, 222, 222))),
    ], gap=26)
    return base


def r3():
    """Premium hook: my tenants pay 67% of my mortgage."""
    base = background()
    person(base, '7609', H * 1.40, W * 0.775, H * 0.03)
    chrome(base, 'HOUSE HACKING  ·  SOLO EPISODE')
    f1 = font(FX, 84)
    layout(base, [
        ('txt', 'My Tenants Pay', f1, {}),
        ('box', '67%', font(FB, 200), dict(box=WHITE, fill=(150, 12, 18), padx=32, pady=26)),
        ('txt', 'Of My Mortgage', f1, {}),
    ], gap=26)
    return base


if __name__ == '__main__':
    k = sys.argv[1] if len(sys.argv) > 1 else 'R1'
    img = {'R1': r1, 'R2': r2, 'R3': r3}[k]()
    out = img.resize((1280, 720), Image.LANCZOS)
    out.save(f'out/thumb_{k}.png')
    out.save(f'out/thumb_{k}.jpg', quality=95)
    print('saved', k)
