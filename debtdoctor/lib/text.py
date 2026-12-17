"""Caption / pill text rendering matched to the Debt Doctor reference (Inter Display, tight tracking, soft shadow)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONT_DIR = '/usr/share/fonts/opentype/inter/'
_fonts = {}
# caption look (captions only: pill text is drawn with shadow=False). The build updates this from config 'caption_style'.
# Defaults = the reference fit (no stroke; black halo alpha 0.95, sigma 0.086 x size, offset 0.031 x size).
STYLE = dict(stroke=0.0, stroke_color=(0, 0, 0), stroke_alpha=1.0,
             shadow_alpha=0.95, shadow_sigma=0.086, shadow_offset=0.031)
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
    pad = int(size * 0.45)
    W, H = int(width + 2 * pad) + 2, int(asc + desc + 2 * pad)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    sw = int(round(STYLE['stroke'] * size)) if shadow else 0
    if sw > 0:                                   # outline under every glyph first, so strokes never cover a neighbour's fill
        sl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sl)
        sc = tuple(STYLE['stroke_color']) + (int(255 * STYLE['stroke_alpha']),)
        for ch, cx in zip(text, xs):
            ds.text((pad + cx, pad), ch, font=f, fill=sc, stroke_width=sw, stroke_fill=sc)
    for ch, cx in zip(text, xs):
        d.text((pad + cx, pad), ch, font=f, fill=color + (255,))
    if sw > 0:
        sl.alpha_composite(layer); layer = sl
    cap_top = pad + asc - f.getbbox('H')[3] + f.getbbox('H')[1]  # top of capitals
    cap_top = pad + f.getbbox('H')[1]
    if shadow:
        a = layer.split()[3]
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        # fitted to the reference caption halo (darkening vs distance from the glyph, below vs above):
        # black, alpha 0.95, Gaussian sigma 0.086 x size, offset down 0.031 x size (mean error 7/255 on skin)
        sa = STYLE['shadow_alpha']
        sh.putalpha(a.point(lambda v: int(min(255, v * sa))))
        sh = sh.filter(ImageFilter.GaussianBlur(size * STYLE['shadow_sigma']))
        if sa > 1:                               # a denser halo: boost the blurred alpha (alpha > 1 = thicker shadow)
            sh.putalpha(sh.split()[3].point(lambda v: int(min(255, v * sa))))
        out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        out.alpha_composite(sh, (0, int(round(size * STYLE['shadow_offset']))))
        out.alpha_composite(layer)
        layer = out
    return layer, cap_top, width
