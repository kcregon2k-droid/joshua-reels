"""Video 4: "You're not as lazy as you think you are".
Template v5 (approved on video 1) with this video's own signature pieces: word-by-word title in a box that grows line by line
with a red marker under "not"; sloth -> flexed-arm flip; split-flap brand reveal with a filling bar; life report card with A+
stamps; a LAZY tag that swings and then falls off; THE PLAN day planner; sticky-note excuses blown away by a flipping calendar;
week planner (workouts drop in, Sunday review, a session moves); health/career balance scale; DM composer typing MAX."""
import json, math, random, subprocess, collections, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import b4 as B

W, H, FPS, SR = 1080, 1920, 30, 48000
FONTS, SFX = B.FONTS, B.SFX
AUDIO = 'cut4.wav'
OUT = '../Joshua_Video4_v7_HD.mp4'
MUSIC = 'music_329.mp3'
CX, CY = 540, 620                  # push-in centre
random.seed(44)

# ------------------------------------------------------------------ words
def total_len(): return len(B.src_frames()) / FPS

def find(cs, word, after=0.0):
    for c in cs:
        for w in c:
            if B.clean(w['raw']).lower().strip('?') == word.lower() and w['s'] >= after:
                return w['s']
    raise ValueError(word)

def find_end(cs, word, after=0.0):
    for c in cs:
        for w in c:
            if B.clean(w['raw']).lower().strip('?') == word.lower() and w['s'] >= after:
                return w['e']
    raise ValueError(word)

# ------------------------------------------------------------------ sprites
EMO = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109, layout_engine=ImageFont.Layout.RAQM)
NUN = lambda s: ImageFont.truetype(f'{FONTS}/Nunito.ttf', s, layout_engine=ImageFont.Layout.RAQM)
TIN = lambda s: ImageFont.truetype(f'{FONTS}/Tinos.ttf', s, layout_engine=ImageFont.Layout.RAQM)
CREAM, OLIVE, INK, WHITE = (248, 248, 207, 255), (72, 67, 46, 255), (17, 17, 17, 255), (255, 255, 255, 255)
GREY, RED, GREEN = (120, 120, 120, 255), (214, 48, 49, 255), (46, 160, 90, 255)

def emoji(s, size):
    c = Image.new('RGBA', (300, 160)); ImageDraw.Draw(c).text((10, 10), s, font=EMO, embedded_color=True)
    c = c.crop(c.getbbox()); k = size / c.height
    return c.resize((max(1, round(c.width * k)), size), Image.LANCZOS)

def shadow(img, blur=10, off=(0, 8), alpha=110, pad=36):
    base = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad))
    sh = Image.new('RGBA', base.size); a = img.split()[3].point(lambda v: v * alpha // 255)
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base = Image.alpha_composite(base, sh); base.alpha_composite(img, (pad, pad)); return base

def pill(emo, text, h=84, fs=40, bg=WHITE, fg=INK, outline=None, sh=True):
    f = NUN(fs); e = emoji(emo, int(h * 0.6)) if emo else None
    tw = int(f.getlength(text)); pad = int(h * 0.3); gap = 14 if e else 0
    w = pad + (e.width if e else 0) + gap + tw + pad
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=bg, outline=outline, width=5 if outline else 0)
    x = pad
    if e: c.alpha_composite(e, (x, (h - e.height) // 2)); x += e.width + gap
    d.text((x, h / 2), text, font=f, fill=fg, anchor='lm')
    return shadow(c, blur=12, off=(0, 8), alpha=90) if sh else c

def sticker(text, fs, tilt=0, emo=None):
    f = NUN(fs); w = int(f.getlength(text)) + 60
    c = Image.new('RGBA', (w + (fs + 20 if emo else 0), int(fs * 1.5))); d = ImageDraw.Draw(c)
    d.text((20, fs * 0.12), text, font=f, fill=CREAM, stroke_width=max(5, fs // 14), stroke_fill=OLIVE)
    if emo: c.alpha_composite(emoji(emo, int(fs * 0.95)), (w - 10, int(fs * 0.2)))
    c = c.crop(c.getbbox())
    if tilt: c = c.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return shadow(c, blur=8, off=(3, 7), alpha=120)

def check_badge(size=46):
    s = 4; c = Image.new('RGBA', (size * s, size * s)); d = ImageDraw.Draw(c)
    d.ellipse((0, 0, size * s - 1, size * s - 1), fill=GREEN)
    p = [(0.27, 0.53), (0.44, 0.69), (0.74, 0.35)]
    d.line([(x * size * s, y * size * s) for x, y in p], fill=WHITE, width=int(size * s * 0.12), joint='curve')
    return c.resize((size, size), Image.LANCZOS)

def red_x(size=160, width=0.16):
    s = 3; c = Image.new('RGBA', (size * s, size * s)); d = ImageDraw.Draw(c); m = size * s * 0.1; lw = int(size * s * width)
    for a, b in (((m, m), (size * s - m, size * s - m)), ((size * s - m, m), (m, size * s - m))):
        d.line([a, b], fill=RED, width=lw)
        for p in (a, b): d.ellipse((p[0] - lw / 2, p[1] - lw / 2, p[0] + lw / 2, p[1] + lw / 2), fill=RED)
    return c.resize((size, size), Image.LANCZOS)

def np_sprite(im):
    a = np.array(im).astype(np.float32); return a[..., :3][..., ::-1].copy(), a[..., 3:4] / 255.0

# ------------------------------------------------------------------ animation maths
def ease_back(u): c1 = 1.70158; return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2
def ease_out(u): return 1 - (1 - u) ** 3
def ease_io(u): return u * u * (3 - 2 * u)
def clamp(u): return max(0.0, min(1.0, u))

def pop_state(t, t0, t1, wobble=False):
    if not (t0 <= t < t1): return None
    ui, uo = (t - t0) / 0.28, (t1 - t) / 0.16
    if ui < 1: sc, al = max(ease_back(ui), 0.02), min(1, ui * 3)
    elif uo < 1: sc, al = 0.6 + 0.4 * uo, uo
    else: sc, al = 1.0, 1.0
    bob = 5 * math.sin((t - t0) * 2 * math.pi / 1.8)
    rot = 2.5 * math.sin((t - t0) * 2 * math.pi / 2.4) if wobble else 0
    return sc, al, bob, rot

def draw(frame, bgr, al, cx, cy, sc=1.0, alpha=1.0, rot=0.0, flip=False):
    if alpha <= 0.003 or sc <= 0.01: return
    h, w = bgr.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, sc)
    if flip: M[0, :2] *= -1; M[0, 2] = cv2.getRotationMatrix2D((w / 2, h / 2), rot, sc)[0, 2] + sc * w * math.cos(math.radians(rot))
    M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    corners = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float32) @ M.T
    x0, y0 = np.floor(corners.min(0)).astype(int); x1, y1 = np.ceil(corners.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    rgb = cv2.warpAffine(bgr, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=0)
    a = cv2.warpAffine(al[..., 0], M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=0)[..., None] * alpha
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (roi * (1 - a) + rgb * a).clip(0, 255).astype(np.uint8)

def shine(bgr, al, u):
    h, w = bgr.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
    p = -0.3 * w + u * 1.8 * w
    band = np.clip(1 - np.abs(xx + 0.45 * yy - p) / 46, 0, 1)[..., None] * 0.8 * (al > 0.5)
    return bgr + (255 - bgr) * band

def line(frame, p0, p1, color, th, alpha):
    if alpha <= 0.003: return
    x0, y0 = int(min(p0[0], p1[0]) - th - 2), int(min(p0[1], p1[1]) - th - 2)
    x1, y1 = int(max(p0[0], p1[0]) + th + 3), int(max(p0[1], p1[1]) + th + 3)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    roi = frame[y0:y1, x0:x1]; ov = roi.copy()
    cv2.line(ov, (int(p0[0] - x0), int(p0[1] - y0)), (int(p1[0] - x0), int(p1[1] - y0)), color, th, cv2.LINE_AA)
    cv2.addWeighted(ov, alpha, roi, 1 - alpha, 0, roi)

# ------------------------------------------------------------------ elements
class Pop:
    def __init__(self, img, t0, t1, cx, cy, sfx='pop', wobble=False):
        self.bgr, self.al = np_sprite(img); self.t0, self.t1, self.cx, self.cy, self.wob, self.sfx = t0, t1, cx, cy, wobble, sfx
        self.w, self.h = img.size
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1, self.wob)
        if s: draw(f, self.bgr, self.al, self.cx, self.cy + s[2], s[0], s[1], s[3])
    def sounds(self): return [(self.t0, self.sfx), (self.t1 - 0.16, 'out')]

class Stack:
    """Pills pop in one by one, left-aligned at `left` (clear of the face), and leave together."""
    def __init__(self, items, t_end, left, y0, gap=100, sfx='pop', pad=36):
        self.items = [(t, *np_sprite(img), img.size) for t, img in items]; self.t1, self.left, self.y0, self.gap, self.sfx, self.pad = t_end, left, y0, gap, sfx, pad
    def cx_of(self, size): return self.left - self.pad + size[0] / 2
    def render(self, f, t):
        for i, (t0, bgr, al, size) in enumerate(self.items):
            s = pop_state(t, t0, self.t1)
            if s: draw(f, bgr, al, self.cx_of(size), self.y0 + i * self.gap + s[2] * 0.5, s[0], s[1], -2 + i * 2)
    def sounds(self): return [(t0, self.sfx) for t0, *_ in self.items] + [(self.t1 - 0.16, 'out')]

