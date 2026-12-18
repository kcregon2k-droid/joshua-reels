"""Debt Doctor YouTube episode thumbnail (1280x720) from cut-out speakers on a studio background.

Layers: background (dark studio or navy) -> speaker cut-outs (rembg birefnet-portrait PNGs of raw frames, scaled by
their measured face box, with soft fades over any tile/edge cut) -> rim light -> Anton headline (line 1 white,
line 2 client gold gradient, red rule) -> optional logo.
Every option is checked: headline/logo boxes vs. padded face boxes (>= 20 px), and a 168x94 phone preview is written.

Usage: yt_thumb.py OPTION.json OUT_PREFIX   (writes OUT_PREFIX.png, OUT_PREFIX.jpg, OUT_PREFIX_preview.png)
OPTION.json keys:
  bg: "studio" | "navy"
  people: [{cut, erode: odd px matte choke (optional), face:[x,y,w,h] in source px, to:[cx,cy] face centre in thumb px, face_h: target face-box px,
            keep:[x0,x1] source x range to keep, fade_l/fade_r/fade_b: px of soft fade in thumb px, grade: {...}}]
  head: {lines:[l1,l2], x, y, size:[s1,s2], align:"left"|"center", gap}
  logo: {x, y, w} | null
"""
import sys, json, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

R = '/home/user/joshua-reels'
ANTON = R + '/work/debtdoctor/cta/fonts/Anton.ttf'   # converted from debtdoctor/assets/fonts/Anton.woff2
LOGO = R + '/debtdoctor/assets/logo.png'
W, H = 1280, 720
GOLD_TOP, GOLD_MID, GOLD_BOT = (255, 226, 166), (251, 188, 71), (242, 158, 31)
RED = (224, 57, 62)


def vgrad(h, stops):
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys[:, 0] >= p0) & (ys[:, 0] <= p1)
        k = ((ys[m, 0] - p0) / max(p1 - p0, 1e-6))[:, None]
        out[m] = np.array(c0) * (1 - k) + np.array(c1) * k
    return out


def background(kind):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    if kind == 'studio':      # near-black with a warm key spot behind the guest (right) and a cool edge left
        base = np.array([7, 8, 10], float)
        spot = np.exp(-(((xx - 930) / 520) ** 2 + ((yy - 260) / 420) ** 2))
        cool = np.exp(-(((xx - 120) / 420) ** 2 + ((yy - 640) / 360) ** 2))
        img = base + spot[..., None] * np.array([46, 40, 34]) + cool[..., None] * np.array([6, 10, 18])
    else:                     # Debt Doctor navy (logo/CTA family) with a soft centre lift
        top, bot = np.array([16, 30, 54], float), np.array([6, 12, 24], float)
        k = (yy / H)[..., None]
        img = top * (1 - k) + bot * k
        spot = np.exp(-(((xx - 640) / 640) ** 2 + ((yy - 230) / 360) ** 2))
        img = img + spot[..., None] * np.array([22, 34, 52])
    noise = np.random.default_rng(7).normal(0, 1.6, (H, W, 1))     # kill banding
    return Image.fromarray(np.clip(img + noise, 0, 255).astype(np.uint8)).convert('RGBA')


def person(p):
    src = Image.open(os.path.join(R, p['cut'])).convert('RGBA')
    a = np.array(src)
    if 'keep' in p:                          # drop the other tile of a split frame
        x0, x1 = p['keep']; a[:, :x0, 3] = 0; a[:, x1:, 3] = 0
    src = Image.fromarray(a)
    if p.get('erode'):                       # defringe: pull the matte in to drop the bright source-wall halo
        r, g_, b, al0 = src.split(); src = Image.merge('RGBA', (r, g_, b, al0.filter(ImageFilter.MinFilter(p['erode'])).filter(ImageFilter.GaussianBlur(1))))
    fx, fy, fw, fh = p['face']
    s = p['face_h'] / fh
    src = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
    g = p.get('grade', {})
    rgb = src.convert('RGB')
    if g.get('sharpen'): rgb = rgb.filter(ImageFilter.UnsharpMask(radius=g['sharpen'][0], percent=g['sharpen'][1], threshold=2))
    if g.get('contrast'): rgb = ImageEnhance.Contrast(rgb).enhance(g['contrast'])
    if g.get('bright'): rgb = ImageEnhance.Brightness(rgb).enhance(g['bright'])
    if g.get('sat'): rgb = ImageEnhance.Color(rgb).enhance(g['sat'])
    rgb.putalpha(src.split()[3]); src = rgb
    ox = round(p['to'][0] - (fx + fw / 2) * s); oy = round(p['to'][1] - (fy + fh / 2) * s)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); layer.alpha_composite(src, (ox, oy)) if ox >= 0 and oy >= 0 else layer.paste(src, (ox, oy), src)
    al = np.array(layer.split()[3]).astype(float)
    xs = np.arange(W)[None, :]; ys = np.arange(H)[:, None]
    if 'keep' in p:                          # soft fade over the hard tile cut(s)
        lx = ox + p['keep'][0] * s; rx = ox + p['keep'][1] * s
        fl, fr = p.get('fade_l', 0), p.get('fade_r', 0)
        if fl: al *= np.clip((xs - lx) / fl, 0, 1)
        if fr: al *= np.clip((rx - xs) / fr, 0, 1)
    fb = p.get('fade_b', 0)
    if fb: al *= np.clip((H - ys) / fb, 0, 1) ** 1.3
    layer.putalpha(Image.fromarray(al.clip(0, 255).astype(np.uint8)))
    face_box = ((fx) * s + ox, (fy) * s + oy, (fx + fw) * s + ox, (fy + fh) * s + oy)
    return layer, face_box


def rim(layer, color, strength):
    """Thin light wrap on the cut-out edge so it sits in the scene instead of looking pasted."""
    al = layer.split()[3]
    edge = np.array(al.filter(ImageFilter.GaussianBlur(6))).astype(float) - np.array(al.filter(ImageFilter.MinFilter(9))).astype(float)
    edge = np.clip(edge, 0, 255) * strength
    glow = Image.new('RGBA', (W, H), color + (0,)); glow.putalpha(Image.fromarray(edge.astype(np.uint8)))
    return glow


def text_block(head):
    font_px = head['size']; lines = head['lines']
    fonts = [ImageFont.truetype(ANTON, s) for s in font_px]
    boxes = [f.getbbox(t) for f, t in zip(fonts, lines)]
    widths = [b[2] - b[0] for b in boxes]
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    y = head['y']; drawn = []
    for i, (f, t, b, w) in enumerate(zip(fonts, lines, boxes, widths)):
        x = head['x'] if head.get('align', 'left') == 'left' else head['x'] - w / 2
        x -= b[0]; top = y - b[1]
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((x, top), t, font=f, fill=255)
        if i == 0:
            fill = Image.new('RGBA', (W, H), (255, 255, 255, 255))
        else:
            gh = b[3] - b[1]; grad = vgrad(gh, [(0, GOLD_TOP), (.45, GOLD_MID), (1, GOLD_BOT)])
            g = np.zeros((H, W, 3)); y0 = max(0, int(y)); g[:, :] = GOLD_BOT
            g[y0:y0 + gh] = grad[:min(gh, H - y0), None, :]
            fill = Image.fromarray(g.astype(np.uint8)).convert('RGBA')
        fill.putalpha(m); layer.alpha_composite(fill)
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(m.point(lambda v: int(v * .75)))
        shadow.alpha_composite(sh.transform((W, H), Image.AFFINE, (1, 0, -3, 0, 1, -6)))
        drawn.append((x + b[0], y, x + b[2], y + b[3] - b[1]))
        y += (b[3] - b[1]) + head.get('gap', 14)
    if head.get('rule', True):
        rx = drawn[0][0] if head.get('align', 'left') == 'left' else head['x'] - 60
        ry = y + 6
        r = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(r)
        d.rounded_rectangle((rx, ry, rx + 120, ry + 7), 3, fill=RED + (255,))
        glow = r.filter(ImageFilter.GaussianBlur(7)); layer.alpha_composite(glow); layer.alpha_composite(r)
        drawn.append((rx, ry, rx + 120, ry + 7))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    return layer, shadow, drawn


def gap(boxes, faces):
    best = 1e9
    for x0, y0, x1, y1 in boxes:
        for f in faces:
            fw, fh = f[2] - f[0], f[3] - f[1]
            px0, py0, px1, py1 = f[0] - .08 * fw, f[1] - .10 * fh, f[2] + .08 * fw, f[3] + .15 * fh
            dx = max(px0 - x1, x0 - px1, 0); dy = max(py0 - y1, y0 - py1, 0)
            best = min(best, float(np.hypot(dx, dy)) if (dx or dy) else -1.0)
    return best


def main(cfg_path, out):
    cfg = json.load(open(cfg_path))
    img = background(cfg['bg'])
    faces = []
    for p in cfg['people']:
        layer, fb = person(p); faces.append(fb)
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(layer.split()[3].point(lambda v: int(v * .55)))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)).transform((W, H), Image.AFFINE, (1, 0, 10, 0, 1, -4)))
        img.alpha_composite(layer)
        if p.get('rim'): img.alpha_composite(rim(layer, tuple(p['rim'][:3]), p['rim'][3]))
    if cfg.get('floor'):      # dark floor under the headline
        f = np.zeros((H, W, 4), np.uint8); y0, y1, a = cfg['floor']
        ys = np.arange(H)
        f[..., 3] = (np.clip((ys - y0) / max(y1 - y0, 1), 0, 1) * a * 255).astype(np.uint8)[:, None]
        f[..., :3] = (5, 8, 14); img.alpha_composite(Image.fromarray(f))
    if cfg.get('side'):       # dark wash behind a side headline
        f = np.zeros((H, W, 4), np.uint8); x0, x1, a = cfg['side']
        xs = np.arange(W)
        f[..., 3] = (np.clip((x1 - xs) / max(x1 - x0, 1), 0, 1) * a * 255).astype(np.uint8)[None, :]
        f[..., :3] = (6, 7, 9); img.alpha_composite(Image.fromarray(f))
    tl, ts, boxes = text_block(cfg['head'])
    img.alpha_composite(ts); img.alpha_composite(tl)
    if cfg.get('logo'):
        lg = Image.open(LOGO).convert('RGBA'); L = cfg['logo']
        lg = lg.resize((L['w'], round(lg.height * L['w'] / lg.width)), Image.LANCZOS)
        img.alpha_composite(lg, (L['x'], L['y'])); boxes.append((L['x'], L['y'], L['x'] + lg.width, L['y'] + lg.height))
    # mild global finish: vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    v = 1 - .28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2
    a = np.array(img.convert('RGB')).astype(float) * v[..., None]
    final = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    final.save(out + '.png'); final.save(out + '.jpg', quality=93, subsampling=0, optimize=True)
    g = gap(boxes, faces)
    # preview: full size next to the 168x94 phone-feed size (shown 1:1 and 2x)
    small = final.resize((168, 94), Image.LANCZOS)
    pv = Image.new('RGB', (W + 40 + 336, H), (24, 24, 28)); pv.paste(final, (0, 0))
    pv.paste(small, (W + 20, 40)); pv.paste(small.resize((336, 188), Image.NEAREST), (W + 20, 180))
    d = ImageDraw.Draw(pv); d.text((W + 20, 20), '168x94 (actual)', fill=(210, 210, 210)); d.text((W + 20, 160), '168x94 at 2x', fill=(210, 210, 210))
    pv.save(out + '_preview.png')
    print(json.dumps({'out': out, 'text_face_gap_px': round(g, 1), 'faces': [[round(v) for v in f] for f in faces], 'text_boxes': [[round(v) for v in b] for b in boxes]}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
