"""Debt Doctor YouTube episode thumbnail, 1920x1080 (16:9; YouTube shows it down to 168x94).

Reference level (user, 18 Dec): big tight faces cropped by the frame, huge headline with a hard drop shadow,
textured lit background (curtain / glowing grid), crisp graded skin with a light rim, show logo.
Inputs are enhanced cut-outs from enhance.py + cutout.py (PREFIX_cut.png + PREFIX.json with the face box).

Layers: background -> per person (drop shadow, graded cut-out, rim light) -> optional red trend arrow ->
headline (white / client gold, hard offset shadow + soft shadow, optional red glow box) -> logo -> vignette.
Checks every text/logo box against each padded face box (+8 % sides, +10 % top, +15 % bottom): >= 20 px required.
Writes OUT.png, OUT.jpg and OUT_preview.png (full size next to 168x94 at 1x and 2x).

Usage: yt_thumb.py OPTION.json OUT_PREFIX
"""
import sys, json, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

R = '/home/user/joshua-reels'
ANTON = R + '/work/debtdoctor/cta/fonts/Anton.ttf'   # fontTools conversion of debtdoctor/assets/fonts/Anton.woff2
LOGO = R + '/debtdoctor/assets/logo.png'
W, H = 1920, 1080
GOLD = [(0, (255, 236, 170)), (.42, (255, 199, 64)), (1, (240, 150, 24))]
WHITE = [(0, (255, 255, 255)), (1, (232, 236, 242))]
RED = (226, 52, 58)
rng = np.random.default_rng(11)


def grid_xy():
    return np.mgrid[0:H, 0:W].astype(np.float32)


def rgba(arr, alpha=None):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    im = Image.fromarray(a)
    if alpha is not None:
        im.putalpha(Image.fromarray(np.clip(alpha, 0, 255).astype(np.uint8)))
    return im.convert('RGBA')


def background(b):
    yy, xx = grid_xy()
    if b['kind'] == 'curtain':          # navy velvet with a top spotlight (ref 1)
        x = xx / W
        folds = (0.55 * np.sin(x * 2 * np.pi * 9.3 + 0.6) + 0.30 * np.sin(x * 2 * np.pi * 17.1 + 1.9)
                 + 0.15 * np.sin(x * 2 * np.pi * 31.7 + 0.2))
        folds = (folds - folds.min()) / (folds.max() - folds.min())
        folds = folds ** 1.6
        spot = np.exp(-(((xx - b.get('spot_x', 960)) / 620) ** 2 + ((yy + 120) / 900) ** 2))
        lit = 0.18 + 0.82 * spot
        hi, lo = np.array(b.get('hi', [40, 110, 200]), np.float32), np.array(b.get('lo', [3, 9, 24]), np.float32)
        k = (folds * lit)[..., None]
        img = lo + (hi - lo) * k
        img += (np.exp(-(((xx - 960) / 380) ** 2 + ((yy - 520) / 420) ** 2)) * 26)[..., None] * np.array([0.4, 0.8, 1.0])
    else:                                # deep navy, faint grid, blue glow behind the headline (ref 2)
        base = np.array([5, 14, 30], np.float32)
        gx, gy = b.get('glow', [620, 560])
        glow = np.exp(-(((xx - gx) / 760) ** 2 + ((yy - gy) / 520) ** 2))
        img = base + glow[..., None] * np.array([18, 78, 150], np.float32)
        step = b.get('grid', 64)
        line = ((xx % step) < 1.5) | ((yy % step) < 1.5)
        img += (line * (0.05 + 0.10 * glow))[..., None] * np.array([150, 200, 255], np.float32)
    img += rng.normal(0, 1.8, (H, W, 1))
    return rgba(img)


def grade(im, g):
    rgb = im.convert('RGB')
    if g.get('clarity', 0): rgb = rgb.filter(ImageFilter.UnsharpMask(radius=22, percent=int(g['clarity']), threshold=0))
    if g.get('sharp', 0): rgb = rgb.filter(ImageFilter.UnsharpMask(radius=1.3, percent=int(g['sharp']), threshold=2))
    if g.get('contrast'): rgb = ImageEnhance.Contrast(rgb).enhance(g['contrast'])
    if g.get('bright'): rgb = ImageEnhance.Brightness(rgb).enhance(g['bright'])
    if g.get('sat'): rgb = ImageEnhance.Color(rgb).enhance(g['sat'])
    a = np.array(rgb).astype(np.float32)
    if g.get('red'): a[..., 0] *= g['red']
    if g.get('kill_blue'):                                       # neutralise saturated blue LED / screen glare
        r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
        m = np.clip((b_ - np.maximum(r_, g_) - 40) / 60, 0, 1)[..., None] * g['kill_blue']
        a = a * (1 - m) + a.mean(-1, keepdims=True) * 0.55 * m                       # tame ruddy webcam skin
    if g.get('cool_shadows'):                                    # pull shadows toward the navy scene
        l = a.mean(-1, keepdims=True) / 255
        a += (1 - l) ** 2 * np.array([-6, 0, 10]) * g['cool_shadows']
    out = rgba(a); out.putalpha(im.split()[3]); return out


def person(p):
    meta = json.load(open(os.path.join(R, p['prefix'] + '.json')))
    src = Image.open(os.path.join(R, p['prefix'] + '_cut.png')).convert('RGBA')
    al = src.split()[3]
    if p.get('choke'): al = al.filter(ImageFilter.MinFilter(p['choke'])).filter(ImageFilter.GaussianBlur(1.2))
    a = np.array(al).astype(np.float32); xs = np.arange(src.width)[None, :]
    if p.get('fade_left'): a *= np.clip(xs / p['fade_left'], 0, 1)          # hide a tile cut on the crop's left edge
    if p.get('fade_right'): a *= np.clip((src.width - 1 - xs) / p['fade_right'], 0, 1)
    src.putalpha(Image.fromarray(a.astype(np.uint8)))
    fx, fy, fw, fh = meta['face']
    s = p['face_h'] / fh
    src = src.resize((round(src.width * s), round(src.height * s)), Image.LANCZOS)
    if p.get('neck_smooth'):                   # hide webcam compression blocks on the neck (edge-preserving)
        import cv2
        rgb = np.array(src.convert('RGB'))
        sm = cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 2.2 * s * 2)
        sm += np.random.default_rng(3).normal(0, 2.2, sm.shape[:2])[..., None]          # keep a little skin grain
        m = np.zeros(rgb.shape[:2], np.float32)
        cx_, top = (fx + fw / 2) * s, (fy + fh * 1.18) * s                               # below the jaw line
        cv2.ellipse(m, (int(cx_), int(top + fh * s * 0.38)), (int(fw * s * 0.42), int(fh * s * 0.42)), 0, 0, 360, 1, -1)
        m = cv2.GaussianBlur(m, (0, 0), fh * s * 0.12)[..., None] * p['neck_smooth']
        out_ = np.clip(rgb * (1 - m) + sm * m, 0, 255).round().astype(np.uint8)
        al_ = src.split()[3]; src = Image.fromarray(out_).convert('RGBA'); src.putalpha(al_)
    graded = grade(src, p.get('grade', {}))
    if p.get('body_mix') is not None:          # below the chin, blend back toward the ungraded image
        soft = grade(src, {k: v for k, v in p.get('grade', {}).items() if k not in ('clarity', 'sharp')})
        yb = (fy + fh * 0.92) * s; ramp = fh * s * 0.25
        k = np.clip((np.arange(src.height) - yb) / ramp, 0, 1)[:, None, None] * (1 - p['body_mix'])
        mix = np.array(graded).astype(np.float32) * (1 - k) + np.array(soft).astype(np.float32) * k
        graded = Image.fromarray(mix.round().astype(np.uint8), 'RGBA')
    src = graded
    ox = round(p['to'][0] - (fx + fw / 2) * s); oy = round(p['to'][1] - (fy + fh / 2) * s)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); layer.paste(src, (ox, oy), src)
    face = (fx * s + ox, fy * s + oy, (fx + fw) * s + ox, (fy + fh) * s + oy)
    return layer, face


def rim(layer, color, strength, width=10):
    al = layer.split()[3]
    inner = al.filter(ImageFilter.MinFilter(2 * (width // 2) + 1))
    e = np.array(al).astype(np.float32) - np.array(inner).astype(np.float32)
    e = np.array(Image.fromarray(np.clip(e, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)
    g = Image.new('RGBA', (W, H), tuple(color) + (0,)); g.putalpha(Image.fromarray(np.clip(e * strength, 0, 255).astype(np.uint8)))
    return g


def outer_glow(layer, color, strength, blur):
    al = layer.split()[3].filter(ImageFilter.GaussianBlur(blur))
    g = Image.new('RGBA', (W, H), tuple(color) + (0,))
    g.putalpha(al.point(lambda v: int(v * strength)))
    return g


def gradient_fill(mask, y0, y1, stops):
    ys = np.clip((np.arange(H) - y0) / max(y1 - y0, 1), 0, 1)
    col = np.zeros((H, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (ys >= p0) & (ys <= p1); k = ((ys[m] - p0) / max(p1 - p0, 1e-6))[:, None]
        col[m] = np.array(c0) * (1 - k) + np.array(c1) * k
    img = np.broadcast_to(col[:, None, :], (H, W, 3))
    out = rgba(img); out.putalpha(mask); return out


def fit_font(text, height=None, width=None):
    """Anton size whose cap height == height (or whose ink width == width, whichever is smaller)."""
    best = None
    for size in range(40, 600, 2):
        f = ImageFont.truetype(ANTON, size); b = f.getbbox(text)
        if (height and b[3] - b[1] > height) or (width and b[2] - b[0] > width):
            break
        best = f
    return best


def headline(hd):
    """hd: {lines:[{text, color:'white'|'gold', h|w, box:bool}], x, y, align, gap, shadow:[dx,dy]}"""
    txt = Image.new('RGBA', (W, H), (0, 0, 0, 0)); under = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    boxes = []; y = hd['y']
    for ln in hd['lines']:
        f = fit_font(ln['text'], ln.get('h'), ln.get('w'))
        b = f.getbbox(ln['text']); tw, th = b[2] - b[0], b[3] - b[1]
        pad = ln.get('pad', [34, 26]) if ln.get('box') else [0, 0]
        bw = tw + 2 * pad[0]
        x = hd['x'] if hd.get('align', 'left') == 'left' else hd['x'] - bw / 2
        tx, ty = x + pad[0] - b[0], y + pad[1] - b[1]
        if ln.get('box'):
            bx0, by0, bx1, by1 = x, y, x + bw, y + th + 2 * pad[1]
            bm = Image.new('L', (W, H), 0); ImageDraw.Draw(bm).rounded_rectangle((bx0, by0, bx1, by1), 18, fill=255)
            glow = Image.new('RGBA', (W, H), RED + (0,)); glow.putalpha(bm.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * .85)))
            under.alpha_composite(glow)
            box = gradient_fill(bm, by0, by1, [(0, (246, 86, 86)), (1, (196, 30, 38))])
            under.alpha_composite(box)
            hl = Image.new('L', (W, H), 0); ImageDraw.Draw(hl).rounded_rectangle((bx0 + 3, by0 + 3, bx1 - 3, by1 - 3), 16, outline=255, width=3)
            hi = Image.new('RGBA', (W, H), (255, 160, 160, 0)); hi.putalpha(hl.point(lambda v: int(v * .55))); under.alpha_composite(hi)
            boxes.append((bx0 - 10, by0 - 10, bx1 + 10, by1 + 10))
            stops = WHITE
        else:
            stops = GOLD if ln.get('color') == 'gold' else WHITE
            boxes.append((tx + b[0], ty + b[1], tx + b[2] + hd.get('shadow', [10, 12])[0], ty + b[3] + hd.get('shadow', [10, 12])[1]))
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((tx, ty), ln['text'], font=f, fill=255)
        if not ln.get('box'):                    # hard offset shadow (ref 1) + soft wide shadow
            dx, dy = hd.get('shadow', [10, 12])
            soft = Image.new('RGBA', (W, H), (0, 0, 0, 0)); soft.putalpha(m.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * .7)))
            under.alpha_composite(soft)
            hard = Image.new('RGBA', (W, H), (2, 4, 10, 0)); hard.putalpha(m)
            for k in range(1, 4):
                under.alpha_composite(hard.transform((W, H), Image.AFFINE, (1, 0, -dx * k / 3, 0, 1, -dy * k / 3)))
        else:
            sh = Image.new('RGBA', (W, H), (90, 0, 0, 0)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * .6)))
            txt.alpha_composite(sh.transform((W, H), Image.AFFINE, (1, 0, -3, 0, 1, -4)))
        txt.alpha_composite(gradient_fill(m, ty + b[1], ty + b[3], stops))
        y += th + 2 * pad[1] + hd.get('gap', 18)
    return under, txt, boxes


def trend_arrow(a):
    """Glowing red falling chart line with an arrowhead: a = {pts:[[x,y],...], width}."""
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    pts = [tuple(p) for p in a['pts']]; w = a.get('width', 18)
    d.line(pts, fill=255, width=w, joint='curve')
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    ang = np.arctan2(y1 - y0, x1 - x0); L = w * 3.2
    tip = (x1 + np.cos(ang) * L * .6, y1 + np.sin(ang) * L * .6)
    l = (x1 + np.cos(ang + 2.35) * L, y1 + np.sin(ang + 2.35) * L); r = (x1 + np.cos(ang - 2.35) * L, y1 + np.sin(ang - 2.35) * L)
    d.polygon([tip, l, r], fill=255)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    g = Image.new('RGBA', (W, H), RED + (0,)); g.putalpha(m.filter(ImageFilter.GaussianBlur(24)).point(lambda v: int(v * a.get('glow', .9))))
    out.alpha_composite(g)
    c = Image.new('RGBA', (W, H), (255, 70, 74, 0)); c.putalpha(m.point(lambda v: int(v * a.get('alpha', 1))))
    out.alpha_composite(c)
    return out


def clearance(boxes, faces):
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
    if cfg.get('arrow') and cfg['arrow'].get('behind_people'): img.alpha_composite(trend_arrow(cfg['arrow']))
    faces = []
    for p in cfg['people']:
        layer, face = person(p); faces.append(face)
        if p.get('glow'): img.alpha_composite(outer_glow(layer, p['glow'][:3], p['glow'][3], p['glow'][4]))
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh.putalpha(layer.split()[3].point(lambda v: int(v * .6)))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26)).transform((W, H), Image.AFFINE, (1, 0, p.get('shadow_dx', 14), 0, 1, -6)))
        img.alpha_composite(layer)
        if p.get('rim'): img.alpha_composite(rim(layer, p['rim'][:3], p['rim'][3], p['rim'][4] if len(p['rim']) > 4 else 10))
    if cfg.get('floor'):
        y0, y1, a = cfg['floor']; ys = np.arange(H, dtype=np.float32)
        al = (np.clip((ys - y0) / (y1 - y0), 0, 1) ** 1.4 * a * 255)[:, None] * np.ones((1, W))
        img.alpha_composite(rgba(np.zeros((H, W, 3)) + [3, 7, 16], al))
    if cfg.get('arrow') and not cfg['arrow'].get('behind_people'): img.alpha_composite(trend_arrow(cfg['arrow']))
    under, txt, boxes = headline(cfg['head'])
    img.alpha_composite(under); img.alpha_composite(txt)
    if cfg.get('logo'):
        L = cfg['logo']; lg = Image.open(LOGO).convert('RGBA')
        lg = lg.resize((round(lg.width * L['h'] / lg.height), L['h']), Image.LANCZOS)
        x = L['x'] - lg.width // 2 if L.get('center') else L['x']
        sh = Image.new('RGBA', lg.size, (0, 0, 0, 0)); sh.putalpha(lg.split()[3].point(lambda v: int(v * .8)))
        pad = Image.new('RGBA', (W, H), (0, 0, 0, 0)); pad.paste(sh, (x + 4, L['y'] + 6), sh)
        if L.get('backdrop'):                    # soft dark pool so the gold logo reads over busy shirts
            bd = Image.new('L', (W, H), 0); cx_, cy_ = x + lg.width / 2, L['y'] + lg.height / 2
            ImageDraw.Draw(bd).ellipse((cx_ - lg.width * .95, cy_ - lg.height * .75, cx_ + lg.width * .95, cy_ + lg.height * .75), fill=255)
            pool = Image.new('RGBA', (W, H), (2, 5, 12, 0)); pool.putalpha(bd.filter(ImageFilter.GaussianBlur(50)).point(lambda v: int(v * L['backdrop'])))
            img.alpha_composite(pool)
        img.alpha_composite(pad.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(lg, (x, L['y']))
        boxes.append((x, L['y'], x + lg.width, L['y'] + lg.height))
    yy, xx = grid_xy()
    v = 1 - cfg.get('vignette', .32) * ((((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / 2) ** 1.2
    final = Image.fromarray(np.clip(np.array(img.convert('RGB')).astype(np.float32) * v[..., None], 0, 255).astype(np.uint8))
    final.save(out + '.png'); final.save(out + '.jpg', quality=94, subsampling=0, optimize=True)
    small = final.resize((168, 94), Image.LANCZOS)
    pw = 1280; full = final.resize((pw, 720), Image.LANCZOS)
    pv = Image.new('RGB', (pw + 40 + 336, 720), (24, 24, 28)); pv.paste(full, (0, 0))
    pv.paste(small, (pw + 20, 40)); pv.paste(small.resize((336, 188), Image.NEAREST), (pw + 20, 190))
    d = ImageDraw.Draw(pv); d.text((pw + 20, 20), '168x94 (actual)', fill=(210, 210, 210)); d.text((pw + 20, 170), '168x94 at 2x', fill=(210, 210, 210))
    pv.save(out + '_preview.png')
    print(json.dumps({'out': out, 'clearance_px': round(clearance(boxes, faces), 1), 'ok': clearance(boxes, faces) >= 20,
                      'faces': [[round(v) for v in f] for f in faces], 'boxes': [[round(v) for v in b] for b in boxes]}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
