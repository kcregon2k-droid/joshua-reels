"""Caption / pill text rendering matched to the Debt Doctor reference (Inter Display, tight tracking, soft shadow)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT_DIR = '/usr/share/fonts/opentype/inter/'
_fonts = {}
# caption finish; the build overrides from the clip config ('caption_style')
STYLE = dict(stroke=0.035, stroke_rgb=(0, 0, 0), drop=0.85, drop_sigma=0.05, drop_offset=0.07)
def font(weight, size):
    k = (weight, size)
    if k not in _fonts:
        _fonts[k] = ImageFont.truetype(f'{FONT_DIR}InterDisplay-{weight}.otf', size)
    return _fonts[k]

def text_layer(text, size, weight='Bold', color=(255, 255, 255), tracking=-0.03, shadow=True, scale=1.0):
    """RGBA image of the text with its cap-top at y=pad and a soft shadow. Returns (img, cap_top_offset, width_of_ink)."""
    size = max(6, round(size * scale))
    f = font(weight, size)
    tr = tracking * size
    # advance with kerning: getlength of pairs
    xs, x = [], 0.0
    for i, ch in enumerate(text):
        xs.append(x)
        nxt = text[i + 1] if i + 1 < len(text) else ''
        adv = f.getlength(ch + nxt) - f.getlength(nxt) if nxt else f.getlength(ch)
        x += adv + tr
    width = x - tr
    asc, desc = f.getmetrics()
    pad = int(size * 0.55)
    W, H = int(width + 2 * pad) + 2, int(asc + desc + 2 * pad)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    sw = round(size * STYLE['stroke']) if shadow else 0
    if sw:   # outline first for every glyph, fills on top, so strokes never cut into a neighbour
        for ch, cx in zip(text, xs):
            d.text((pad + cx, pad), ch, font=f, fill=STYLE['stroke_rgb'] + (255,), stroke_width=sw, stroke_fill=STYLE['stroke_rgb'] + (255,))
    for ch, cx in zip(text, xs):
        d.text((pad + cx, pad), ch, font=f, fill=color + (255,))
    cap_top = pad + asc - f.getbbox('H')[3] + f.getbbox('H')[1]  # top of capitals
    cap_top = pad + f.getbbox('H')[1]
    if shadow:
        a = layer.split()[3]
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        # fitted to the reference caption halo (darkening vs distance from the glyph, below vs above):
        # black, alpha 0.95, Gaussian sigma 0.086 x size, offset down 0.031 x size (mean error 7/255 on skin)
        # client (17 Dec): stroke + thicker drop shadow on top of that halo: a tight dark halo plus a deeper,
        # offset drop shadow so gold text reads on busy plaid and bright B-roll
        sh.putalpha(a.point(lambda v: int(v * 0.95)))
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.086))
        out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        if STYLE['drop']:
            dr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            dr.putalpha(a.point(lambda v: int(v * STYLE['drop'])))
            dr = dr.filter(ImageFilter.GaussianBlur(size * STYLE['drop_sigma']))
            o = int(round(size * STYLE['drop_offset']))
            out.alpha_composite(dr, (o // 3, o))
        out.alpha_composite(sh, (0, int(round(size * 0.031))))
        out.alpha_composite(layer)
        layer = out
    return layer, cap_top, width
