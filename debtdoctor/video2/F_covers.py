"""Clip F cover options (from caption-free 1080x1920 frames rendered with build_reel.py --frames, words=[] and no hook).
A (no logo: the grid crop would slice it, and Bill's face fills its corner): Bill's solo punch-in at 25.85 s (mouth closed, eyes to lens) + two-line Anton headline, white / gold, low on his shirt.
B: split at 29.0 s (guest mouth closed, Bill listening) + the reel's own white hook pill on the seam.
Text stays inside the 4:5 profile-grid crop (y 285-1635) and >= 40 px from every detected face box.
Writes cover_A.png / cover_B.png (1080x1920) and *_preview.jpg (cover next to its 4:5 grid crop).
Usage: F_covers.py FRAME_A.png FRAME_B.png OUTDIR"""
import sys, os, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
from text import text_layer

R = '/home/user/joshua-reels'
ANTON = R + '/work/debtdoctor/cta/fonts/Anton.ttf'
GOLD, WHITE = (251, 188, 71), (255, 255, 255)
GRID = (285, 1635)
if sys.argv[1] == '--a-only':          # template A on any frame: F_covers.py --a-only FRAME.png OUT.png
    fa, fb, out = sys.argv[2], None, os.path.dirname(os.path.abspath(sys.argv[3])); A_NAME = os.path.basename(sys.argv[3])
else:
    fa, fb, out = sys.argv[1:4]; A_NAME = 'cover_A.png'

def faces(img):
    g = cv2.cvtColor(np.array(img.convert('RGB')), cv2.COLOR_RGB2GRAY)
    det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    fs = det.detectMultiScale(g, 1.1, 6, minSize=(150, 150))
    return [tuple(map(int, f)) for f in fs]

def clearance(boxes, fs):
    gap = 1e9
    for x0, y0, x1, y1 in boxes:
        for fx, fy, fw, fh in fs:
            dx = max(fx - x1, x0 - (fx + fw), 0); dy = max(fy - y1, y0 - (fy + fh), 0)
            gap = min(gap, np.hypot(dx, dy) if (dx or dy) else -1)
    return gap

def preview(img, name):
    crop = img.crop((0, GRID[0], 1080, GRID[1])).resize((540, 675))
    full = img.resize((540, 960))
    p = Image.new('RGB', (540 + 40 + 540, 960), (18, 18, 22)); p.paste(full, (0, 0)); p.paste(crop, (580, 142))
    d = ImageDraw.Draw(p); d.text((582, 120), '4:5 profile grid', fill=(200, 200, 200))
    p.save(os.path.join(out, name), quality=92)

# ---- A: Anton headline over Bill's shirt, soft bottom shade for legibility
a = Image.open(fa).convert('RGBA')
fsA = faces(a)
shade = Image.new('L', (1080, 1920), 0)
sd = ImageDraw.Draw(shade)
for y in range(1050, 1920): sd.line([(0, y), (1080, y)], fill=int(min(1, (y - 1050) / 420) * 150))
a.alpha_composite(Image.merge('RGBA', [Image.new('L', (1080, 1920), 0)] * 3 + [shade]))
f = ImageFont.truetype(ANTON, 176)
lay = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
lines = [('PRICE IT RIGHT', WHITE), ('DAY ONE.', GOLD)]
y = 1195; boxesA = []
for t, col in lines:
    bb = d.textbbox((0, 0), t, font=f); w = bb[2] - bb[0]
    x = (1080 - w) // 2 - bb[0]
    d.text((x, y), t, font=f, fill=col + (255,))
    boxesA.append((x + bb[0], y + bb[1], x + bb[2], y + bb[3])); y += 190
sh = lay.split()[3].filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .55))
a.alpha_composite(Image.merge('RGBA', [Image.new('L', (1080, 1920), 0)] * 3 + [sh]), (0, 8)); a.alpha_composite(lay)
a = a.convert('RGB'); a.save(os.path.join(out, A_NAME))
gA = clearance(boxesA, fsA); inA = all(GRID[0] <= b[1] and b[3] <= GRID[1] for b in boxesA)
print('A faces', fsA, 'text', boxesA, 'face gap', round(gA), 'inside 4:5', inA)
preview(a, A_NAME.rsplit('.', 1)[0] + '_preview.jpg')
if fb is None: sys.exit()

# ---- B: the reel's white hook pill on the seam
b = Image.open(fb).convert('RGBA')
fsB = faces(b)
L, ct, w = text_layer('Price It Right Day One', 74, 'Bold', (20, 20, 20), -0.02, False, 1.0)
pw, ph = int(round(w + 2 * 40)), 132
pill = Image.new('RGBA', (pw + 80, ph + 80), (0, 0, 0, 0)); pd = ImageDraw.Draw(pill)
pd.rounded_rectangle([40, 40, 40 + pw, 40 + ph], radius=22, fill=(255, 255, 255, 255))
shp = pill.split()[3].filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * .45))
px, py = (1080 - pill.width) // 2, 907 - pill.height // 2
b.alpha_composite(Image.merge('RGBA', [Image.new('L', pill.size, 0)] * 3 + [shp]), (px, py + 10))
b.alpha_composite(pill, (px, py))
tx = px + 40 + (pw - L.width) // 2; ty = py + 40 + ph // 2 - round(74 * 0.727 / 2) - ct
b.alpha_composite(L, (tx, ty))
boxB = [(px + 40, py + 40, px + 40 + pw, py + 40 + ph)]
logo = Image.open(R + '/debtdoctor/assets/logo.png').convert('RGBA'); logo = logo.resize((round(logo.width * 140 / logo.height), 140), Image.LANCZOS)
b.alpha_composite(logo, (60, 310)); boxB.append((60, 310, 60 + logo.width, 450))      # fully inside the 4:5 grid
b = b.convert('RGB'); b.save(os.path.join(out, 'cover_B.png'))
print('B faces', fsB, 'pill', boxB, 'face gap', round(clearance(boxB, fsB)), 'inside 4:5', GRID[0] <= boxB[0][1] and boxB[0][3] <= GRID[1])
preview(b, 'cover_B_preview.jpg')
