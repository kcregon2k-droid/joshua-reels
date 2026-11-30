"""Video 3 covers. A: series white title box (Tinos) + highlighter + brand tag. B: hook written on the whiteboard (Lora) + 3D memo with X.
Text stays inside the 4:5 grid crop (y 285-1635), clear of the padded face box and the chest mic."""
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
F = '/home/user/joshua-reels/fonts'; A3D = '/home/user/joshua-reels/assets3d'
TIN = lambda s: ImageFont.truetype(f'{F}/Tinos.ttf', s); LOR = lambda s: ImageFont.truetype(f'{F}/Lora-SemiBold.ttf', s)
NUN = lambda s: ImageFont.truetype(f'{F}/Nunito.ttf', s)
CREAM, OLIVE, INK, HL = (248, 248, 207, 255), (72, 67, 46, 255), (17, 17, 17, 255), (255, 230, 125, 215)
LINES = ["You shouldn't need", "a meal plan for", "the rest of your life"]

def shadowed(layer, blur=16, off=(0, 10), alpha=110):
    a = layer.split()[3].point(lambda v: v * alpha // 255); sh = Image.new('RGBA', layer.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 255), off, a); return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)), layer)

def brand_tag(fs=50):
    f = NUN(fs); t = 'BlackHealthMaxxing'; w = int(f.getlength(t)) + 30
    c = Image.new('RGBA', (w, int(fs * 1.5))); d = ImageDraw.Draw(c); d.text((15, 6), t, font=f, fill=CREAM, stroke_width=5, stroke_fill=OLIVE)
    return c.crop(c.getbbox())

def text_block(draw_fn, size):
    L = Image.new('RGBA', size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(L), L); return L

def cover_A(src):
    im = Image.open(src).convert('RGBA'); W, H = im.size
    f = TIN(80); lh = 93; tr = -1.5
    widths = [f.getlength(l) + tr * (len(l) - 1) for l in LINES]
    # measure ink to hug the box
    tmp = Image.new('L', (1080, 400)); d = ImageDraw.Draw(tmp)
    for i, l in enumerate(LINES): d.text((540, 20 + i * lh), l, font=f, fill=255, anchor='ma')
    x0, y0, x1, y1 = tmp.getbbox(); padx, pady = 40, 30
    bw, bh = x1 - x0 + 2 * padx, y1 - y0 + 2 * pady; top = 1206
    L = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(L)
    d.rounded_rectangle((540 - bw / 2, top, 540 + bw / 2, top + bh), radius=26, fill=(255, 255, 255, 255))
    L = shadowed(L, blur=22, off=(8, 16), alpha=105); d = ImageDraw.Draw(L)
    ty = top + pady - (y0 - 20)
    # highlighter behind "meal plan" (line 2)
    pre = 'a '; x_line = 540 - f.getlength(LINES[1]) / 2; hx0 = x_line + f.getlength(pre); hx1 = hx0 + f.getlength('meal plan')
    hy = ty + lh + 52; d.rounded_rectangle((hx0 - 10, hy - 26, hx1 + 10, hy + 18), radius=10, fill=HL)
    for i, l in enumerate(LINES): d.text((540, ty + i * lh), l, font=f, fill=INK, anchor='ma')
    tag = brand_tag(52); L.alpha_composite(shadowed(Image.new('RGBA', tag.size), 1, (0, 0), 0), (0, 0))
    tl = Image.new('RGBA', (W, H)); tl.alpha_composite(tag, (int(540 - tag.width / 2), int(top + bh + 24)))
    L = Image.alpha_composite(L, shadowed(tl, blur=6, off=(3, 6), alpha=130))
    return Image.alpha_composite(im, L), dict(text_box=(540 - bw / 2, top, 540 + bw / 2, top + bh + 24 + tag.height + 12))

def cover_B(src):
    im = Image.open(src).convert('RGBA'); W, H = im.size
    lines = ["You shouldn't", "need a", "meal plan", "for the rest", "of your life"]
    left, right = 646, 1040                                       # clear whiteboard, right of the padded face box and shoulder
    fs = 80
    while max(LOR(fs).getlength(l) for l in lines if l != 'meal plan') > right - left: fs -= 2
    fbs = fs + 18
    while LOR(fbs).getlength('meal plan') > right - left - 14: fbs -= 2
    f = LOR(fs); fb = LOR(fbs); y = 428; print('cover B font', fs, fbs)
    L = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(L)
    boxes = []
    for l in lines:
        ff = fb if l == 'meal plan' else f; bb = d.textbbox((left, y), l, font=ff)
        if l == 'meal plan':
            d.rounded_rectangle((bb[0] - 12, bb[1] + (bb[3] - bb[1]) * 0.42, bb[2] + 12, bb[3] + 12), radius=12, fill=HL)
        d.text((left, y), l, font=ff, fill=INK); boxes.append(d.textbbox((left, y), l, font=ff))
        y += (int(fbs * 1.17) if l == 'meal plan' else int(fs * 1.16))
    L = shadowed(L, blur=4, off=(0, 3), alpha=60)
    memo = Image.open(f'{A3D}/memo.png').convert('RGBA').resize((150, 150), Image.LANCZOS)
    xs = Image.new('RGBA', (150, 150)); dx = ImageDraw.Draw(xs)
    for a_, b_ in (((22, 22), (128, 128)), ((128, 22), (22, 128))): dx.line([a_, b_], fill=(214, 48, 49, 255), width=20)
    memo.alpha_composite(xs); ml = Image.new('RGBA', (W, H)); ml.alpha_composite(memo.rotate(-8, resample=Image.BICUBIC, expand=True), (870, 288))
    L = Image.alpha_composite(L, shadowed(ml, blur=10, off=(4, 10), alpha=110))
    tag = brand_tag(56); tl = Image.new('RGBA', (W, H)); tl.alpha_composite(tag, (int(540 - tag.width / 2), 1530))
    L = Image.alpha_composite(L, shadowed(tl, blur=6, off=(3, 6), alpha=140))
    xy = np.array([b for b in boxes]); return Image.alpha_composite(im, L), dict(text_box=(xy[:, 0].min(), 300, 1040, xy[:, 3].max()))

def sheet(cov, name):
    g = cov.crop((0, 285, 1080, 1635)); a = cov.resize((540, 960), Image.LANCZOS); b = g.resize((540, 675), Image.LANCZOS)
    s = Image.new('RGB', (540 + 40 + 540, 960 + 60), (245, 245, 240)); d = ImageDraw.Draw(s)
    s.paste(a.convert('RGB'), (0, 60)); s.paste(b.convert('RGB'), (580, 60 + (960 - 675) // 2))
    d.text((0, 14), f'{name}: full 9:16 cover', font=NUN(26), fill=INK); d.text((580, 14), 'profile grid crop (4:5)', font=NUN(26), fill=INK)
    return s

if __name__ == '__main__':
    out = {}
    for name, fn, src in (('A', cover_A, 'cover_src_2818.png'), ('B', cover_B, 'cover_src_472.png')):
        cov, info = fn(src); cov.convert('RGB').save(f'cover_{name}.png'); out[name] = info
        sheet(cov, f'Option {name}').save(f'../video3_review/Video3_cover_option{name}_proxy.jpg', quality=88)
    json.dump({k: [float(x) for x in v['text_box']] for k, v in out.items()}, open('cover_boxes.json', 'w')); print(out)
