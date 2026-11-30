"""Video 4 cover options (closed-mouth frames), each checked against the padded face box and the chest emblem,
and kept inside the 4:5 profile-grid crop (y 285-1635)."""
import cv2, numpy as np, json, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FONTS = '/home/user/joshua-reels/fonts'
TIN = lambda s: ImageFont.truetype(f'{FONTS}/Tinos.ttf', s)
INT = lambda s: ImageFont.truetype(f'{FONTS}/InterTight.ttf', s)
ANT = lambda s: ImageFont.truetype(f'{FONTS}/Anton.ttf', s)
CREAM, OLIVE, NAVY, GOLD, RED = (248, 248, 207, 255), (72, 67, 46, 255), (27, 35, 64, 255), (236, 184, 60, 255), (214, 48, 49, 255)
F = {int(k): v for k, v in json.load(open('faces_src.json')).items()}

def frame(i):
    cap = cv2.VideoCapture('../raw/video4.mp4'); cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read()
    return Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)).convert('RGBA')

def shadowed(layer, blur=14, off=(0, 10), alpha=110):
    a = layer.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', layer.size); sh.paste((0, 0, 0, 255), off, a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    return Image.alpha_composite(sh, layer)

def brand_tag(layer, cy):
    f = ANT(60); t = 'BlackHealthMaxxing'; w = f.getlength(t)
    d = ImageDraw.Draw(layer); x = 540 - w / 2; xs = []
    for k, ch in enumerate(t):
        gold = ch == 'x'
        d.text((x, cy), ch, font=f, fill=GOLD if gold else CREAM, stroke_width=5, stroke_fill=OLIVE, anchor='ls'); x += f.getlength(ch)

def cover_a():
    img = frame(594); L = Image.new('RGBA', img.size)
    lines = ["You're not as lazy", 'as you think', 'you are.']; f = TIN(84); lh = 94
    ws = [f.getlength(l) for l in lines]; bw = int(max(ws) + 80); bh = lh * 3 + 60
    x0, y0 = 540 - bw // 2, 1200
    box = Image.new('RGBA', img.size); ImageDraw.Draw(box).rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=26, fill=(255, 255, 255, 255))
    L = Image.alpha_composite(L, shadowed(box, 18, (8, 14), 120)); d = ImageDraw.Draw(L)
    for k, l in enumerate(lines): d.text((540, y0 + 30 + lh * k + lh / 2), l, font=f, fill=(17, 17, 17, 255), anchor='mm')
    # red marker under "not"
    pre = "You're "; xs = 540 - ws[0] / 2 + f.getlength(pre); xe = xs + f.getlength('not'); yy = y0 + 30 + lh * 0.5 + 40
    d.line((xs - 4, yy + 2, xe + 6, yy - 2), fill=RED, width=9)
    brand_tag(L, 1614)
    return img, L

def cover_b():
    img = frame(2775); L = Image.new('RGBA', img.size)
    f = INT(98); lines = [("You're", None), ('not as', None), ('', 'lazy'), ('as you', None), ('think.', None)]; lh = 104
    cw = 440; x0, y0 = 620, 330; ch = lh * len(lines) + 70
    card = Image.new('RGBA', img.size); ImageDraw.Draw(card).rounded_rectangle((x0, y0, x0 + cw, y0 + ch), radius=34, fill=NAVY)
    L = Image.alpha_composite(L, shadowed(card, 18, (6, 14), 130)); d = ImageDraw.Draw(L)
    for k, (a, b) in enumerate(lines):
        y = y0 + 35 + lh * k + lh / 2; x = x0 + 34
        d.text((x, y), a, font=f, fill=(255, 255, 255, 255), anchor='lm')
        if b: d.text((x + f.getlength(a), y), b, font=f, fill=GOLD, anchor='lm')
        assert x + f.getlength(a + (b or '')) <= x0 + cw - 24, ('text overflows card', a, b)
    brand_tag(L, 1600)
    return img, L

def check(name, L, fid):
    x, y, w, h = F[fid]; face = (x - w * 0.08, y - h * 0.10, x + w * 1.08, y + h * 1.15)
    a = np.array(L)[..., 3] > 64; ys, xs = np.nonzero(a)
    dx = np.maximum(np.maximum(face[0] - xs, xs - face[2]), 0); dy = np.maximum(np.maximum(face[1] - ys, ys - face[3]), 0)
    inside = ((dx == 0) & (dy == 0)).sum(); clear = np.sqrt(dx ** 2 + dy ** 2).min()
    print(f'{name}: frame {fid}, text/graphics y {ys.min()}-{ys.max()} (grid 285-1635), face clearance {clear:.0f} px, pixels on face {inside}')
    return ys.min(), ys.max()

if __name__ == '__main__':
    out = {}
    for name, fn, fid in (('A', cover_a, 594), ('B', cover_b, 2775)):
        img, L = fn(); check(name, L, fid)
        comp = Image.alpha_composite(img, L).convert('RGB')
        comp.save(f'../video4_review/Cover_{name}_HD.png' if 'hd' in sys.argv else f'cover_{name}_full.png')
        grid = comp.crop((0, 285, 1080, 1635))
        prev = Image.new('RGB', (540 + 20 + 540, 960), (24, 24, 24))
        prev.paste(comp.resize((540, 960)), (0, 0)); g = grid.resize((540, 675)); prev.paste(g, (560, (960 - 675) // 2))
        prev.save(f'../video4_review/Cover_{name}_proxy.jpg', quality=88)
