"""Brock Morris podcast ep. 1 (house hacking) - YouTube thumbnail, 2 options.
Renders at 2x (2560x1440) and downsamples to 1280x720.
usage: python3 make_thumb.py [A|B] [preview|hd]
"""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

S = 2
W, H = 1280 * S, 720 * S
F_ANTON = 'fonts/Anton-Regular.ttf'
F_ARCH = 'fonts/ArchivoBlack-Regular.ttf'


def font(path, px):
    return ImageFont.truetype(path, int(px * S))


def gradient(c1, c2, vertical=False):
    g = Image.linear_gradient('L').rotate(0 if vertical else 90).resize((W, H))
    return Image.composite(Image.new('RGB', (W, H), c2), Image.new('RGB', (W, H), c1), g)


def glow(base, cx, cy, r, color, alpha):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(r * 0.45))
    base.paste(Image.new('RGB', (W, H), color), (0, 0), m)


def person(name, height, x_center, top, crop_bottom=True):
    cut = Image.open(f'cutouts/{name}.png').convert('RGBA')
    bb = cut.getchannel('A').getbbox()
    cut = cut.crop(bb)
    sc = height / cut.height
    cut = cut.resize((int(cut.width * sc), int(cut.height * sc)), Image.LANCZOS)
    # gentle pop: a touch more contrast/saturation on the subject
    from PIL import ImageEnhance
    rgb = ImageEnhance.Contrast(cut.convert('RGB')).enhance(1.08)
    rgb = ImageEnhance.Color(rgb).enhance(1.06)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.25)
    cut = Image.merge('RGBA', (*rgb.split(), cut.getchannel('A')))
    return cut, (int(x_center - cut.width / 2), int(top))


def paste_person(base, cut, pos, rim=(255, 255, 255), rim_px=7, shadow=True):
    a = cut.getchannel('A')
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('L', (W, H), 0)
        sh.paste(a, (pos[0] + 18 * S // 2, pos[1] + 14 * S // 2))
        sh = sh.filter(ImageFilter.GaussianBlur(22 * S)).point(lambda v: int(v * 0.55))
        base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), sh)
    if rim_px:
        m = Image.new('L', (W, H), 0)
        m.paste(a, pos)
        m = m.filter(ImageFilter.MaxFilter(rim_px * S * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2 * S))
        base.paste(Image.new('RGB', (W, H), rim), (0, 0), m)
    layer.paste(cut, pos, cut)
    base.paste(layer, (0, 0), layer)


def text(base, xy, s, f, fill, stroke=0, stroke_fill=(0, 0, 0), anchor='la', shadow=12):
    if shadow:
        sh = Image.new('L', (W, H), 0)
        ImageDraw.Draw(sh).text((xy[0] + shadow * S * 0.5, xy[1] + shadow * S * 0.6), s, font=f,
                                fill=170, anchor=anchor, stroke_width=stroke, stroke_fill=170)
        sh = sh.filter(ImageFilter.GaussianBlur(shadow * S * 0.6))
        base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), sh)
    d = ImageDraw.Draw(base)
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)
    return d.textbbox(xy, s, font=f, anchor=anchor, stroke_width=stroke)


def rrect(base, box, r, fill, shadow=10):
    if shadow:
        sh = Image.new('L', (W, H), 0)
        b = [box[0] + 6 * S, box[1] + 8 * S, box[2] + 6 * S, box[3] + 8 * S]
        ImageDraw.Draw(sh).rounded_rectangle(b, r, fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(shadow * S))
        base.paste(Image.new('RGB', (W, H), (0, 0, 0)), (0, 0), sh)
    ImageDraw.Draw(base).rounded_rectangle(box, r, fill=fill)


def duplex_icon(base, x, y, w, color, line):
    """Simple two-door duplex pictogram (outline), top-left at x,y."""
    d = ImageDraw.Draw(base)
    h = w * 0.78
    lw = int(line)
    roof = [(x, y + h * 0.42), (x + w / 2, y), (x + w, y + h * 0.42)]
    d.line(roof, fill=color, width=lw, joint='curve')
    d.rectangle([x + w * 0.1, y + h * 0.36, x + w * 0.9, y + h], outline=color, width=lw)
    d.line([(x + w / 2, y + h * 0.36), (x + w / 2, y + h)], fill=color, width=lw)
    for cx in (0.3, 0.7):
        d.rectangle([x + w * (cx - 0.07), y + h * 0.66, x + w * (cx + 0.07), y + h], outline=color, width=lw)


def option_a():
    """Shock + the numbers: $5,190 mortgage -> I pay $1,720."""
    base = gradient((10, 18, 32), (16, 40, 52))
    glow(base, int(W * 0.75), int(H * 0.40), int(H * 0.62), (52, 150, 135), 200)
    glow(base, int(W * 0.75), int(H * 0.30), int(H * 0.30), (120, 200, 185), 90)
    glow(base, int(W * 0.18), int(H * 0.5), int(H * 0.5), (20, 60, 70), 90)
    cut, pos = person('7596', H * 1.22, W * 0.75, H * 0.03)
    paste_person(base, cut, pos, rim_px=0)

    x0 = 70 * S
    lab = font(F_ARCH, 40)
    rrect(base, (x0, 70 * S, x0 + 360 * S, 132 * S), 14 * S, (255, 214, 0), shadow=8)
    ImageDraw.Draw(base).text((x0 + 180 * S, 101 * S), 'MY MORTGAGE', font=lab, fill=(15, 15, 15), anchor='mm')

    big = font(F_ANTON, 150)
    bb = text(base, (x0 - 4 * S, 140 * S), '$5,190', big, (235, 235, 235), stroke=0, shadow=14)
    # red strike-through, slightly angled
    d = ImageDraw.Draw(base)
    ym = (bb[1] + bb[3]) / 2 + 12 * S
    d.line([(bb[0] - 10 * S, ym + 16 * S), (bb[2] + 10 * S, ym - 16 * S)], fill=(235, 40, 40), width=18 * S)

    lab2 = font(F_ARCH, 44)
    text(base, (x0, 368 * S), 'I PAY', lab2, (255, 255, 255), shadow=8)
    huge = font(F_ANTON, 205)
    text(base, (x0 - 6 * S, 398 * S), '$1,720', huge, (60, 230, 110), stroke=4 * S, stroke_fill=(8, 60, 30), shadow=16)
    return base


def option_b():
    """Confident + the story: bought a duplex at 21."""
    base = gradient((255, 206, 0), (255, 150, 0), vertical=True)
    glow(base, int(W * 0.72), int(H * 0.4), int(H * 0.6), (255, 240, 170), 170)
    # large faint duplex behind him for context
    ghost = Image.new('RGB', (W, H), (0, 0, 0))
    gm = Image.new('L', (W, H), 0)
    duplex_icon_mask = ImageDraw.Draw(gm)
    tmp = Image.new('RGB', (W, H), (0, 0, 0))
    duplex_icon(tmp, W * 0.5, H * 0.14, W * 0.46, (255, 255, 255), 26 * S)
    gm = tmp.convert('L').point(lambda v: int(v * 0.22))
    base.paste(Image.new('RGB', (W, H), (255, 255, 255)), (0, 0), gm)

    cut, pos = person('7597', H * 1.0, W * 0.735, H * 0.06)
    paste_person(base, cut, pos, rim_px=0)

    x0 = 66 * S
    f1 = font(F_ANTON, 112)
    text(base, (x0, 70 * S), 'BOUGHT A', f1, (20, 20, 20), shadow=0)
    text(base, (x0, 200 * S), 'DUPLEX', f1, (20, 20, 20), shadow=0)
    f2 = font(F_ANTON, 250)
    text(base, (x0 - 6 * S, 318 * S), 'AT 21', f2, (255, 255, 255), stroke=6 * S, stroke_fill=(20, 20, 20), shadow=14)
    # pill: the payoff
    rrect(base, (x0, 628 * S, x0 + 470 * S, 690 * S), 31 * S, (20, 20, 20), shadow=6)
    ImageDraw.Draw(base).text((x0 + 235 * S, 659 * S), 'NOW I LIVE FOR $2K/MO', font=font(F_ARCH, 30),
                              fill=(255, 214, 0), anchor='mm')
    return base


def option_c():
    """Premium minimal: cream, black type, one green data bar. Hook: tenants pay 67% of the mortgage
    ($2,570 bottom unit + $900 spare room = $3,470 of $5,190)."""
    base = gradient((244, 240, 230), (232, 226, 212))
    glow(base, int(W * 0.76), int(H * 0.38), int(H * 0.6), (255, 252, 244), 220)
    cut, pos = person('7609', H * 1.12, W * 0.765, H * 0.05)
    paste_person(base, cut, pos, rim_px=0)

    ink = (18, 18, 18)
    green = (22, 163, 74)
    x0 = 72 * S
    text(base, (x0, 92 * S), 'MY TENANTS PAY', font(F_ANTON, 84), ink, shadow=0)
    text(base, (x0 - 8 * S, 168 * S), '67%', font(F_ANTON, 300), green, shadow=0)
    text(base, (x0, 520 * S), 'OF MY MORTGAGE', font(F_ANTON, 84), ink, shadow=0)
    # data bar: 67% filled
    d = ImageDraw.Draw(base)
    bx0, by0, bx1, by1 = x0, 636 * S, x0 + 560 * S, 664 * S
    d.rounded_rectangle((bx0, by0, bx1, by1), 14 * S, fill=(205, 198, 182))
    d.rounded_rectangle((bx0, by0, bx0 + int((bx1 - bx0) * 0.67), by1), 14 * S, fill=green)
    return base


if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'A'
    img = {'A': option_a, 'B': option_b, 'C': option_c}[which]()
    out = img.resize((1280, 720), Image.LANCZOS)
    out.save(f'out/thumb_{which}.png')
    out.save(f'out/thumb_{which}.jpg', quality=95)
    print('saved', which)
