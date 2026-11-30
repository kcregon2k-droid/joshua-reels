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

def card_base(w, h, title, emo, band=OLIVE, fg=CREAM, ruled=0, row_h=66, top=74):
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=22, fill=WHITE)
    d.rounded_rectangle((0, 0, w - 1, top), radius=22, fill=band); d.rectangle((0, top - 22, w - 1, top), fill=band)
    e = emoji(emo, 40); f = NUN(32); tw = f.getlength(title); x = (w - tw - e.width - 12) / 2
    c.alpha_composite(e, (int(x), int(top / 2 - e.height / 2))); d.text((x + e.width + 12, top / 2), title, font=f, fill=fg, anchor='lm')
    for i in range(ruled):
        y = top + (i + 1) * row_h; d.line((22, y, w - 22, y), fill=(222, 226, 232, 255), width=2)
    return c


NAVY = (27, 35, 64, 255)
GOLD = (236, 184, 60, 255)
STICKY = (255, 226, 120, 255)

def rounded(w, h, r, fill, outline=None, width=0):
    c = Image.new('RGBA', (w, h)); ImageDraw.Draw(c).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=fill, outline=outline, width=width)
    return c

def text_sprite(text, font, fill, stroke=0, stroke_fill=None, pad=8):
    l, t, r, b = font.getbbox(text, stroke_width=stroke)
    c = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad))
    ImageDraw.Draw(c).text((pad - l, pad - t), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return c

# ------------------------------------------------------------------ hook: sloth flips into a flexed arm
class SlothFlip:
    def __init__(self, t0, t_flip, t1, cx, cy):
        self.t0, self.tf, self.t1, self.cx, self.cy = t0, t_flip, t1, cx, cy
        self.a = np_sprite(shadow(emoji('\U0001F9A5', 190)))
        self.b = np_sprite(shadow(emoji('\U0001F4AA\U0001F3FF', 190)))
        zz = Image.new('RGBA', (120, 90)); d = ImageDraw.Draw(zz)
        d.text((0, 30), 'z', font=NUN(40), fill=CREAM, stroke_width=4, stroke_fill=OLIVE)
        d.text((40, 4), 'Z', font=NUN(54), fill=CREAM, stroke_width=5, stroke_fill=OLIVE)
        self.zz = np_sprite(shadow(zz, blur=5, off=(2, 4), alpha=110, pad=16))
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1, True)
        if not s: return
        sc, al, bob, rot = s
        u = (t - self.tf) / 0.36
        if u < 0:                                               # sleepy sway + zz
            draw(f, *self.a, self.cx, self.cy + bob, sc, al, rot)
            uz = ((t - self.t0) % 1.4) / 1.4
            draw(f, *self.zz, self.cx + 90 + 20 * uz, self.cy - 110 - 50 * uz, sc * (0.7 + 0.3 * uz), al * math.sin(uz * math.pi))
            return
        # card-flip around the vertical axis: x-scale 1 -> 0 (sloth), 0 -> 1 (arm), with a little lift
        u = clamp(u); lift = -26 * math.sin(u * math.pi)
        if u < 0.5: draw_xs(f, *self.a, self.cx, self.cy + bob + lift, sc, max(1 - 2 * u, 0.02) * sc, al)
        else:
            k = ease_back(clamp((u - 0.5) * 2)); draw_xs(f, *self.b, self.cx, self.cy + bob + lift, sc * (1 + 0.08 * (1 - abs(1 - k))), max(k, 0.02) * sc, al)
    def sounds(self): return [(self.t0, 'pop'), (self.tf, 'swipe'), (self.tf + 0.18, 'shine'), (self.t1 - 0.16, 'out')]

def draw_xs(f, bgr, al, cx, cy, sy, sx, alpha, rot=0.0):
    """draw with independent x / y scale (flip effects)."""
    if sx <= 0.01 or sy <= 0.01: return
    h, w = bgr.shape[:2]
    nb = cv2.resize(bgr, (max(1, int(w * sx / sy)), h), interpolation=cv2.INTER_AREA)
    na = cv2.resize(al[..., 0], (nb.shape[1], h), interpolation=cv2.INTER_AREA)[..., None]
    draw(f, nb, na, cx, cy, sy, alpha, rot)

# ------------------------------------------------------------------ brand: split-flap words + a bar that fills to 100%
class FlapBrand:
    def __init__(self, t0, t1, cx, cy):
        self.t0, self.t1, self.cx, self.cy = t0, t1, cx, cy
        self.words = []
        for i, w in enumerate(('BLACK', 'HEALTH', 'MAXING')):
            f = NUN(88); tw = int(f.getlength(w)) + 56
            c = rounded(tw, 116, 18, CREAM, outline=OLIVE, width=6)
            d = ImageDraw.Draw(c); d.line((12, 58, tw - 12, 58), fill=(214, 212, 170, 255), width=3)     # the flap hinge line
            d.text((tw / 2, 60), w, font=f, fill=OLIVE, anchor='mm')
            self.words.append(np_sprite(shadow(c, blur=10, off=(0, 8), alpha=110, pad=28)))
        self.gap = 124; self.step = 0.16
        self.fist = np_sprite(shadow(emoji('✊\U0001F3FF', 112)))
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        out = clamp((self.t1 - t) / 0.25)
        for i, (bgr, al) in enumerate(self.words):
            u = (t - self.t0 - i * self.step) / 0.42
            if u <= 0: continue
            y = self.cy + (i - 1) * self.gap
            # flap: falls from the top edge (y-scale 0 -> 1 with overshoot), dark until it lands
            k = ease_back(clamp(u)); sy = max(k, 0.02)
            shade = 0.55 + 0.45 * clamp(u * 1.6)
            b2 = bgr * shade
            draw_ys(f, b2, al, self.cx, y - (1 - min(k, 1)) * 58, sy, clamp(u * 4) * out)
        uf = (t - self.t0 - 3 * self.step - 0.95) / 0.3
        if uf > 0:
            draw(f, *self.fist, self.cx + 300, self.cy - self.gap - 20 + 5 * math.sin((t - self.t0) * 3), max(ease_back(clamp(uf)), 0.02),
                 clamp(uf * 3) * out, 10 * math.sin((t - self.t0) * 2.3))
    def sounds(self):
        return ([(self.t0 - 0.2, 'sparkle')] + [(self.t0 + i * self.step + 0.12, 'flap') for i in range(3)] +
                [(self.t0 + 3 * self.step + 0.95, 'pop'), (self.t1 - 0.2, 'out')])

def draw_ys(f, bgr, al, cx, cy, sy, alpha):
    if sy <= 0.01: return
    h, w = bgr.shape[:2]; nh = max(1, int(h * sy))
    nb = cv2.resize(bgr.astype(np.float32), (w, nh), interpolation=cv2.INTER_AREA)
    na = cv2.resize(al[..., 0], (w, nh), interpolation=cv2.INTER_AREA)[..., None]
    draw(f, nb, na, cx, cy, 1.0, alpha)

# ------------------------------------------------------------------ generic card with rows that slide in and get a badge
def grade_stamp(text='A+', size=92):
    s = 3; c = Image.new('RGBA', (size * s, size * s)); d = ImageDraw.Draw(c)
    d.ellipse((6 * s, 6 * s, size * s - 6 * s, size * s - 6 * s), outline=RED, width=5 * s)
    d.text((size * s / 2, size * s / 2 + 2 * s), text, font=NUN(int(size * 0.42) * s), fill=RED, anchor='mm')
    return c.resize((size, size), Image.LANCZOS).rotate(-12, resample=Image.BICUBIC)

class RowCard:
    """Header band + rows. Each row slides in from the right as it is said; an optional badge (grade stamp) slams onto it."""
    def __init__(self, title, emo, rows, t0, t1, top_y, band=NAVY, fg=CREAM, badge=None, chip_w=0):
        self.row_h, self.top = 70, 76
        spr = []
        for _, e, txt, chip in rows:
            spr.append(self.row_img(e, txt, chip, chip_w))
        w = int(max(max(r.width for r in spr) + 22 + (84 if badge else 16), NUN(32).getlength(title) + 40 + 12 + 60))
        self.w = w; hh = self.top + self.row_h * len(rows) + 16; self.hh = hh
        self.cx = LANE_L + w / 2; self.cy = top_y + hh / 2
        self.base = np_sprite(shadow(card_base(w, hh, title, emo, band, fg, ruled=len(rows) - 1, row_h=self.row_h, top=self.top), blur=14, off=(0, 10), alpha=110, pad=30))
        self.rows = [(r[0], np_sprite(sp)) for r, sp in zip(rows, spr)]
        self.badge = np_sprite(badge) if badge else None
        self.t0, self.t1 = t0, t1
    @staticmethod
    def row_img(e, txt, chip, chip_w, h=70):
        f = NUN(30); x = 0; parts = []
        c = Image.new('RGBA', (700, h)); d = ImageDraw.Draw(c)
        if chip:
            cw = chip_w or int(NUN(24).getlength(chip)) + 26
            c.alpha_composite(rounded(cw, 40, 20, OLIVE), (0, (h - 40) // 2)); d.text((cw / 2, h / 2), chip, font=NUN(24), fill=CREAM, anchor='mm'); x = cw + 12
        if e:
            em = emoji(e, 38); c.alpha_composite(em, (x, (h - em.height) // 2)); x += em.width + 12
        d.text((x, h / 2), txt, font=f, fill=INK, anchor='lm'); x += int(f.getlength(txt)) + 6
        return c.crop((0, 0, x, h))
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        u = clamp((t - self.t0) / 0.3); o = clamp((self.t1 - t) / 0.2)
        sc = max(ease_back(u), 0.02) * (0.7 + 0.3 * o); al = clamp(u * 3) * o
        draw(f, *self.base, self.cx, self.cy, sc, al)
        if sc < 0.97: return
        for i, (tr, (bgr, a)) in enumerate(self.rows):
            ur = (t - tr) / 0.32
            if ur <= 0: continue
            ry = self.cy - self.hh / 2 + self.top + self.row_h * (i + 0.5)
            rx = self.cx - self.w / 2 + 22 + bgr.shape[1] / 2 + 60 * (1 - ease_out(clamp(ur)))
            draw(f, bgr, a, rx, ry, 1.0, clamp(ur * 2.5) * al)
            if self.badge:
                ub = (t - tr - 0.38) / 0.2
                if ub > 0:
                    draw(f, *self.badge, self.cx + self.w / 2 - 50, ry, 1.7 - 0.7 * ease_out(clamp(ub)), clamp(ub * 3) * al)
    def sounds(self):
        s = [(self.t0, 'pop')]
        for tr, _ in self.rows:
            s.append((tr, 'slide_s'))
            if self.badge: s.append((tr + 0.38, 'stamp_s'))
        return s + [(self.t1 - 0.2, 'out')]

# ------------------------------------------------------------------ LAZY tag: swings on a string, then the string snaps and it falls
class LazyTag:
    def __init__(self, t0, t_snap, t1, px, py):
        self.t0, self.ts, self.t1, self.px, self.py = t0, t_snap, t1, px, py
        w, h = 230, 290
        c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
        d.polygon([(0, 46), (w / 2, 0), (w - 1, 46), (w - 1, h - 1), (0, h - 1)], fill=CREAM, outline=OLIVE, width=5)  # tag, point up
        d.ellipse((w / 2 - 12, 26, w / 2 + 12, 50), fill=(200, 196, 170, 255), outline=OLIVE, width=3)
        d.text((w / 2, 140), 'LAZY', font=NUN(68), fill=RED, anchor='mm')
        d.line((34, 186, w - 34, 186), fill=(214, 212, 170, 255), width=3)
        d.text((w / 2, 224), 'no willpower', font=NUN(28), fill=OLIVE, anchor='mm')
        self.tag = np_sprite(shadow(c, blur=10, off=(4, 8), alpha=110, pad=26))
        self.L = 70                                                                                   # string length
        self.th = self.tag[0].shape[0]
        self.pin = np_sprite(shadow(emoji('\U0001F4CC', 54), blur=4, off=(2, 3), alpha=90, pad=10))
    def angle(self, t):
        return 22 * math.exp(-1.1 * (t - self.t0)) * math.sin((t - self.t0) * 2 * math.pi / 1.3)
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        u = clamp((t - self.t0) / 0.25); al = clamp(u * 3)
        a = math.radians(self.angle(min(t, self.ts)))
        # pendulum: the string from the pin, the tag hanging below its end
        ex, ey = self.px + self.L * math.sin(a), self.py + self.L * math.cos(a)
        cx, cy = ex + (self.th / 2 - 62) * math.sin(a), ey + (self.th / 2 - 62) * math.cos(a)
        rot = -math.degrees(a)
        if t < self.ts:
            dy = -260 * (1 - ease_out(u))                                                              # drops in from above
            line(f, (self.px, self.py + dy), (ex, ey + dy), (60, 60, 60), 3, 0.9 * al)
            draw(f, *self.tag, cx, cy + dy, 1.0, al, rot)
            draw(f, *self.pin, self.px + 6, self.py - 14 + dy, 1.0, al)
        else:
            k = t - self.ts; g = 2600 * k * k; spin = rot + 160 * k * k + 40 * k
            fade = clamp(1 - k / 0.75)
            line(f, (self.px, self.py), (self.px + 8 * math.sin(k * 20), self.py + self.L * 0.35 * fade), (60, 60, 60), 3, 0.9 * fade)
            draw(f, *self.tag, cx + 120 * k, cy + g, 1.0, fade, spin)
            draw(f, *self.pin, self.px + 6, self.py - 14, 1.0, clamp(1 - k / 0.4))
    def sounds(self): return [(self.t0, 'swing'), (self.ts, 'snap'), (self.ts + 0.05, 'fall'), (self.t1 - 0.2, 'out')]


def dark_tone(img):
    """Recolour a yellow Noto smiley (e.g. 🤔, which has no skin-tone variant) to the same dark tone as 💪🏿 (base 112,83,74; shade 70,46,36)."""
    a = np.array(img).astype(np.float32); rgb = a[..., :3]
    mx, mn = rgb.max(2), rgb.min(2); sat = (mx - mn) / (mx + 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue_ok = (r >= g) & (g >= b * 0.9) & (r > 150)                # yellow / orange skin incl. shading and highlights
    Y = 0.3 * r + 0.59 * g + 0.11 * b
    t = np.clip((Y - 125) / 110, 0, 1)[..., None]
    shade, base, hi = np.array([70, 46, 36.]), np.array([112, 83, 74.]), np.array([150, 116, 104.])
    skin = np.where(t < 0.75, shade + (base - shade) * (t / 0.75), base + (hi - base) * ((t - 0.75) / 0.25))
    feat = (mx < 110) & (sat > 0.4)                               # brown eyes / brows / mouth -> near black
    out = rgb.copy(); out[hue_ok] = skin[hue_ok]; out[feat] = np.array([28, 18, 14.])
    a[..., :3] = out
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')

# ------------------------------------------------------------------ "Am I motivated?" thought bubble that pops
class Bubble:
    def __init__(self, t0, t_pop, cx, cy):
        self.t0, self.tp, self.cx, self.cy = t0, t_pop, cx, cy
        w, h = 300, 150; c = Image.new('RGBA', (w, h + 60)); d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=70, fill=WHITE)
        d.ellipse((40, h + 4, 70, h + 34), fill=WHITE); d.ellipse((16, h + 40, 34, h + 58), fill=WHITE)
        e = dark_tone(emoji('\U0001F914', 68)); c.alpha_composite(e, (26, (h - e.height) // 2))   # client: dark-skin thinking face
        d.text((108, h / 2 - 20), 'Am I', font=NUN(32), fill=GREY, anchor='lm'); d.text((108, h / 2 + 20), 'motivated?', font=NUN(32), fill=INK, anchor='lm')
        self.b = np_sprite(shadow(c, blur=12, off=(0, 8), alpha=90))
        self.parts = [np_sprite(emoji('✨', 46))]
    def render(self, f, t):
        if t < self.t0: return
        if t < self.tp:
            u = clamp((t - self.t0) / 0.3)
            draw(f, *self.b, self.cx, self.cy + 4 * math.sin((t - self.t0) * 3), max(ease_back(u), 0.02), clamp(u * 3), 2 * math.sin((t - self.t0) * 2))
        else:
            k = (t - self.tp) / 0.3
            if k < 1:
                draw(f, *self.b, self.cx, self.cy, 1 + 0.25 * k, (1 - k) ** 2)
                for j in range(6):
                    ang = j * math.pi / 3 + 0.4; r = 60 + 170 * ease_out(k)
                    draw(f, *self.parts[0], self.cx + r * math.cos(ang), self.cy + r * math.sin(ang), 1 - 0.5 * k, 1 - k)
    def sounds(self): return [(self.t0, 'pop'), (self.tp, 'burst')]
    @property
    def t1(self): return self.tp + 0.3

# ------------------------------------------------------------------ sticky-note excuses, then a calendar flipping month after month
def sticky(line1, line2, w=290, h=210, tilt=0):
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rectangle((0, 16, w - 1, h - 1), fill=STICKY); d.polygon([(w - 36, h - 1), (w - 1, h - 37), (w - 1, h - 1)], fill=(232, 196, 84, 255))
    d.rectangle((w / 2 - 50, 0, w / 2 + 50, 32), fill=(255, 255, 255, 170))                           # tape
    d.text((22, 74), line1, font=NUN(34), fill=INK, anchor='lm')
    d.text((22, 136), line2, font=NUN(30), fill=RED, anchor='lm')
    if tilt: c = c.rotate(tilt, expand=True, resample=Image.BICUBIC)
    return shadow(c, blur=10, off=(3, 8), alpha=100, pad=26)

class Stickies:
    """Notes slap onto the lane one by one; on 'be honest' a gust blows them off to the right."""
    def __init__(self, items, t_blow, pos):
        self.items = [(t, np_sprite(img)) for t, img in items]; self.tb, self.pos = t_blow, pos
        self.t1 = t_blow + 0.6
    def render(self, f, t):
        for i, ((t0, spr), (x, y)) in enumerate(zip(self.items, self.pos)):
            if t < t0 or t >= self.t1: continue
            u = clamp((t - t0) / 0.18)
            sc = 1.15 - 0.15 * ease_out(u)                                                               # slap down
            k = clamp((t - self.tb - i * 0.07) / 0.45)
            dx = 620 * ease_io(k) ** 1.5; dy = -90 * math.sin(k * math.pi) ; rr = 35 * k
            draw(f, *spr, x + dx, y + dy, sc, clamp(u * 3) * (1 - k ** 3), rr)
    def sounds(self): return [(t0, 'slap') for t0, _ in self.items] + [(self.tb, 'gust')]

class FlipCalendar:
    """Tear-off desk calendar: month pages flip away faster and faster ('when was the last time work calmed down?')."""
    MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
    def __init__(self, t0, t1, cx, cy):
        self.t0, self.t1, self.cx, self.cy = t0, t1, cx, cy
        self.pages = []
        for k, m in enumerate(self.MONTHS):
            c = Image.new('RGBA', (250, 270)); d = ImageDraw.Draw(c)
            d.rounded_rectangle((0, 0, 249, 269), radius=22, fill=WHITE)
            d.rounded_rectangle((0, 0, 249, 78), radius=22, fill=RED); d.rectangle((0, 56, 249, 78), fill=RED)
            d.text((125, 42), m, font=NUN(44), fill=WHITE, anchor='mm')
            d.text((125, 162), 'BUSY', font=NUN(54), fill=INK, anchor='mm')
            d.text((125, 222), 'work calm? nope', font=NUN(26), fill=GREY, anchor='mm')
            for rx in (60, 190): d.ellipse((rx - 9, -9 + 12, rx + 9, 9 + 12), fill=(90, 20, 20, 255))
            self.pages.append(np_sprite(c))
        self.back = np_sprite(shadow(rounded(254, 274, 22, (230, 230, 230, 255)), blur=14, off=(0, 10), alpha=110, pad=30))
        self.face = np_sprite(shadow(emoji('\U0001F644', 96)))
        d = t1 - t0 - 0.6; self.flips = []; tt = t0 + 0.45; gap = 0.42
        while tt < t1 - 0.45 and len(self.flips) < len(self.MONTHS) - 1:
            self.flips.append(tt); tt += gap; gap = max(0.12, gap * 0.78)
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1)
        if not s: return
        sc, al, bob, _ = s
        draw(f, *self.back, self.cx + 4, self.cy + 6 + bob, sc, al)
        n = sum(1 for x in self.flips if t >= x + 0.2)
        if sc < 0.97:
            draw(f, *self.pages[0], self.cx, self.cy + bob, sc, al); return
        draw(f, *self.pages[min(n + 1, 11)], self.cx, self.cy + bob, 1.0, al)       # next page underneath
        for x in self.flips:
            if x <= t < x + 0.2:                                                    # current page flips up over the top edge
                k = (t - x) / 0.2; i = self.flips.index(x)
                bgr, a = self.pages[i]
                draw_ys(f, bgr * (1 - 0.4 * k), a, self.cx, self.cy + bob - 135 * ease_io(k), max(1 - ease_io(k), 0.02), al)
                break
        else:
            if n < len(self.pages): draw(f, *self.pages[n], self.cx, self.cy + bob, 1.0, al)
        uf = (t - self.flips[-1] - 0.2) / 0.28 if self.flips else -1
        if uf > 0: draw(f, *self.face, self.cx + 150, self.cy - 150 + bob, max(ease_back(clamp(uf)), 0.02), clamp(uf * 3) * al, 8 * math.sin(t * 3))
    def sounds(self): return [(self.t0, 'pop')] + [(x, 'flip') for x in self.flips] + [(self.flips[-1] + 0.2, 'pop'), (self.t1 - 0.16, 'out')]

# ------------------------------------------------------------------ week planner
class WeekPlanner:
    """Mon-Sun board: three workouts drop in, time-of-day chips light up as he lists them, a target lands,
    Sunday gets a 10-minute review, then on 'change the plan' Wednesday's session slides to Thursday."""
    DAYS = ['M', 'T', 'W', 'T', 'F', 'S', 'S']
    def __init__(self, t0, t_drop, chips, t_target, t_sun, t_10, t_change, t1, left, top):
        self.t0, self.td, self.chips_t, self.tt, self.tsun, self.t10, self.tc, self.t1 = t0, t_drop, chips, t_target, t_sun, t_10, t_change, t1
        self.cw, self.ch = 54, 150; self.W = 7 * self.cw + 2 * 22; self.H = 76 + 34 + self.ch + 22 + 64 + 24
        self.left, self.top = left, top; self.cx = left + self.W / 2; self.cy = top + self.H / 2
        c = card_base(self.W, self.H, 'MY WEEK', '\U0001F5D3️', NAVY, CREAM)
        d = ImageDraw.Draw(c)
        for i, dn in enumerate(self.DAYS):
            x = 22 + i * self.cw
            d.text((x + self.cw / 2, 76 + 20), dn, font=NUN(26), fill=GREY, anchor='mm')
            d.rounded_rectangle((x + 4, 76 + 36, x + self.cw - 4, 76 + 36 + self.ch), radius=10, fill=(242, 243, 246, 255))
        self.base = np_sprite(shadow(c, blur=14, off=(0, 10), alpha=110, pad=30))
        blk = rounded(self.cw - 10, 64, 10, OLIVE); e = emoji('\U0001F3CB\U0001F3FF', 40); blk.alpha_composite(e, ((blk.width - e.width) // 2, 12))
        self.block = np_sprite(blk)
        self.sun = np_sprite(rounded(self.cw - 4, self.ch + 30, 12, (255, 236, 170, 255)))
        tag = Image.new('RGBA', (self.cw - 10, 70)); dd = ImageDraw.Draw(tag); dd.rounded_rectangle((0, 0, tag.width - 1, 69), radius=10, fill=GOLD)
        ee = emoji('⏱️', 30); tag.alpha_composite(ee, ((tag.width - ee.width) // 2, 6)); dd.text((tag.width / 2, 52), '10m', font=NUN(20), fill=INK, anchor='mm')
        self.tag10 = np_sprite(tag)
        self.target = np_sprite(shadow(emoji('\U0001F3AF', 92)))
        self.swap = np_sprite(shadow(emoji('\U0001F504', 64)))
        self.chip_spr = []
        for e, txt in (('\U0001F305', 'Before'), ('\U0001F96A', 'Lunch'), ('\U0001F319', 'After')):
            on = pill(e, txt, h=52, fs=22, bg=CREAM, fg=OLIVE, outline=OLIVE, sh=False); off = pill(e, txt, h=52, fs=22, bg=(236, 236, 236, 255), fg=GREY, sh=False)
            self.chip_spr.append((np_sprite(on), np_sprite(off), on.size))
        self.days_with = [0, 2, 4]
    def col_x(self, i): return self.left + 22 + i * self.cw + self.cw / 2
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        u = clamp((t - self.t0) / 0.3); o = clamp((self.t1 - t) / 0.2)
        sc = max(ease_back(u), 0.02) * (0.7 + 0.3 * o); al = clamp(u * 3) * o
        draw(f, *self.base, self.cx, self.cy, sc, al)
        if sc < 0.97: return
        col_top = self.top + 76 + 36
        us = (t - self.tsun) / 0.3                                                    # Sunday highlight under the blocks
        if us > 0: draw(f, *self.sun, self.col_x(6), col_top + self.ch / 2, 1.0, clamp(us * 2) * al * 0.95)
        for k, day in enumerate(self.days_with):
            ub = (t - self.td - k * 0.16) / 0.3
            if ub <= 0: continue
            x = self.col_x(day); y = col_top + 44
            if day == 2 and t > self.tc:                                              # Wednesday's session moves to Thursday
                um = ease_io(clamp((t - self.tc) / 0.45)); x += self.cw * um; y -= 26 * math.sin(um * math.pi)
            draw(f, *self.block, x, y - 120 * (1 - ease_out(clamp(ub))), 1.0, clamp(ub * 3) * al)
        u10 = (t - self.t10) / 0.3
        if u10 > 0: draw(f, *self.tag10, self.col_x(6), col_top + self.ch - 44, max(ease_back(clamp(u10)), 0.02), clamp(u10 * 3) * al)
        uc = (t - self.tc) / 0.3
        if 0 < uc and t < self.tc + 1.2:
            draw(f, *self.swap, self.col_x(3) + 4, self.top + 76 + 36 + 44 - 64, max(ease_back(clamp(uc)), 0.02), clamp(uc * 3) * al * clamp((self.tc + 1.2 - t) / 0.2), -200 * (t - self.tc))
        # chips row
        cy = col_top + self.ch + 22 + 32; x = self.left + (self.W - sum(c[2][0] for c in self.chip_spr) - 12) / 2
        for i, ((on, off, size), tc) in enumerate(zip(self.chip_spr, self.chips_t)):
            w = size[0]; lit = clamp((t - tc) / 0.2) if t >= tc else 0
            pulse = 1 + 0.12 * math.sin(clamp((t - tc) / 0.3) * math.pi) if t >= tc else 1
            draw(f, *off, x + w / 2, cy, 1.0, al * (1 - lit))
            if lit: draw(f, *on, x + w / 2, cy, pulse, al * lit)
            x += w + 6
        ut = (t - self.tt) / 0.3
        if ut > 0: draw(f, *self.target, self.left + self.W - 52, self.top - 8, max(ease_back(clamp(ut)), 0.02), clamp(ut * 3) * al, 8 * math.sin((t - self.tt) * 2.5))
    def sounds(self):
        s = [(self.t0, 'pop')] + [(self.td + k * 0.16 + 0.2, 'thud') for k in range(3)] + [(c, 'tick') for c in self.chips_t]
        return s + [(self.tt, 'dart'), (self.tsun, 'shine'), (self.t10, 'pop'), (self.tc, 'slide'), (self.t1 - 0.2, 'out')]

# ------------------------------------------------------------------ balance scale: career heavy -> health gets the same structure -> level
class Balance:
    """Scale: Career's pan is full (3 bricks) and down; on 'same structure' bricks drop into Health's pan and the beam settles level."""
    def __init__(self, t0, t_blocks, t_level, t1, cx, cy):
        self.t0, self.tb, self.tl, self.t1, self.cx, self.cy = t0, t_blocks, t_level, t1, cx, cy
        self.arm, self.hang = 150, 150
        self.labels = {k: np_sprite(pill(e, txt, h=56, fs=26)) for k, (e, txt) in enumerate((('\u2764\uFE0F', 'Health'), ('\U0001F4BC', 'Career')))}
        b = Image.new('RGBA', (64, 34)); ImageDraw.Draw(b).rounded_rectangle((0, 0, 63, 33), radius=7, fill=OLIVE, outline=CREAM, width=3)
        self.brick = np_sprite(b)
        dish = Image.new('RGBA', (150, 40)); dd = ImageDraw.Draw(dish)
        dd.chord((0, -40, 149, 38), 0, 180, fill=CREAM, outline=OLIVE, width=4)
        self.dish = np_sprite(shadow(dish, blur=6, off=(0, 4), alpha=90, pad=14))
        st = Image.new('RGBA', (150, 230)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle((63, 0, 87, 210), radius=10, fill=NAVY); sd.rounded_rectangle((10, 204, 140, 228), radius=10, fill=NAVY)
        self.stand = np_sprite(shadow(st, blur=8, off=(2, 6), alpha=100, pad=18))
    def tilt(self, t):
        if t < self.tl: return 15 + 1.2 * math.sin((t - self.t0) * 4)
        k = clamp((t - self.tl) / 0.9)
        return 15 * math.exp(-4 * k) * math.cos(k * 9)
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1)
        if not s: return
        sc, al, bob, _ = s
        draw(f, *self.stand, self.cx, self.cy + 112, sc, al)
        if sc < 0.97: return
        a = math.radians(self.tilt(t))                                          # +: right (career) side down
        ends = [(self.cx - self.arm * math.cos(a), self.cy - self.arm * math.sin(a)), (self.cx + self.arm * math.cos(a), self.cy + self.arm * math.sin(a))]
        for k, (px, py) in enumerate(ends):
            dy = py + self.hang
            line(f, (px, py), (px - 64, dy - 8), (90, 90, 90), 3, al); line(f, (px, py), (px + 64, dy - 8), (90, 90, 90), 3, al)
            nb = 3 if k == 1 else (0 if t < self.tb else min(3, 1 + int((t - self.tb) / 0.22)))
            for j in range(nb):
                drop = 0 if k == 1 else 140 * (1 - ease_out(clamp((t - self.tb - j * 0.22) / 0.2)))
                draw(f, *self.brick, px + (j - 1) * 0, dy - 22 - j * 32 - drop, 1.0, al * (1 if drop < 139 else 0))
            draw(f, *self.dish, px, dy + 6, 1.0, al)
            draw(f, *self.labels[k], px, dy + 58, 1.0, al)
        line(f, ends[0], ends[1], (60, 170, 225), 12, al)
        cv2.circle(f, (int(self.cx), int(self.cy)), 13, (64, 35, 27), -1, cv2.LINE_AA)
    def sounds(self): return [(self.t0, 'pop')] + [(self.tb + j * 0.22 + 0.2, 'thud') for j in range(3)] + [(self.tl, 'shine'), (self.t1 - 0.16, 'out')]

# ------------------------------------------------------------------ CTA: DM composer types MAX and sends it
class DMSend:
    def __init__(self, t0, t_type, t_send, t1, cx, cy):
        self.t0, self.tt, self.tsend, self.t1, self.cx, self.cy = t0, t_type, t_send, t1, cx, cy
        self.w = 380
        self.bar = [np_sprite(self.compose(txt)) for txt in ('', 'M', 'MA', 'MAX')]
        b = Image.new('RGBA', (170, 84)); d = ImageDraw.Draw(b); d.rounded_rectangle((0, 0, 169, 83), radius=42, fill=(124, 58, 237, 255))
        d.text((85, 43), 'MAX', font=NUN(40), fill=WHITE, anchor='mm')
        self.sent = np_sprite(shadow(b, blur=10, off=(0, 6), alpha=90))
        self.seen = np_sprite(text_sprite('Sent ✓', NUN(22), (235, 235, 235, 255), stroke=3, stroke_fill=(40, 40, 40, 200)))
    def compose(self, txt):
        w, h = self.w, 92; c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, w - 1, h - 1), radius=46, fill=WHITE, outline=(220, 220, 220, 255), width=3)
        if txt: d.text((34, h / 2), txt, font=NUN(38), fill=INK, anchor='lm'); cx = 34 + NUN(38).getlength(txt) + 4
        else: d.text((34, h / 2), 'Message...', font=NUN(32), fill=(170, 170, 170, 255), anchor='lm'); cx = 34
        d.line((cx, 28, cx, h - 28), fill=(124, 58, 237, 255), width=3)
        d.ellipse((w - 78, 12, w - 12, 80), fill=(124, 58, 237, 255) if txt == 'MAX' else (205, 205, 210, 255))
        d.polygon([(w - 60, 30), (w - 26, 46), (w - 60, 62), (w - 54, 46)], fill=WHITE)
        return shadow(c, blur=12, off=(0, 8), alpha=90)
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1)
        if not s: return
        sc, al, bob, _ = s
        n = 0 if t < self.tt else min(3, 1 + int((t - self.tt) / 0.11))
        if t >= self.tsend: n = 0
        draw(f, *self.bar[n], self.cx, self.cy + 150, sc, al)
        us = (t - self.tsend) / 0.4
        if us > 0:
            y = self.cy + 150 - 150 * ease_out(clamp(us)); x = self.cx + 80 + 20 * (1 - ease_out(clamp(us)))
            draw(f, *self.sent, x, y, 0.6 + 0.4 * ease_back(clamp(us)), clamp(us * 3) * al)
            uk = (t - self.tsend - 0.45) / 0.25
            if uk > 0: draw(f, *self.seen, x + 20, y + 62, 1.0, clamp(uk) * al)
    def sounds(self): return [(self.t0, 'pop')] + [(self.tt + k * 0.11, 'key') for k in range(3)] + [(self.tsend, 'send'), (self.t1 - 0.16, 'out')]

LANE_L = 650      # left edge of right-lane cards (face never comes right of x~640)
RX = 820          # right-lane centre

def elements(total, cs):
    el = []
    # hook: sloth -> flexed arm on "think you are"
    el.append(SlothFlip(0.3, find(cs, 'think', 1.0) + 0.05, B.HOOK_END - 0.1, 845, 560))
    # brand: split-flap
    tw = find(cs, 'welcome')
    el.append(TopBrand(find(cs, 'blackhealthmaxxing', 11) - 0.05, find(cs, 'lose', 12) + 0.15))
    # life report card (no pills on lose fat / build muscle / live longer: client wants fewer pop-ups)
    st = grade_stamp('A+', 86)
    el.append(RowCard('LIFE REPORT', '\U0001F4CB', [(find(cs, 'career') - 0.15, '\U0001F4BC', 'Career', None),
                                                   (find(cs, 'bills', 16) - 0.25, '\U0001F4B7', 'Paying bills', None),
                                                   (find(cs, 'kids') - 0.15, '\U0001F476\U0001F3FF', 'Raising kids', None),
                                                   (find(cs, 'team') - 0.2, '\U0001F465', 'Leading a team', None)],
                      find(cs, 'managed') - 0.1, find(cs, 'easy', 24) + 0.35, 360, badge=st))
    # LAZY tag
    el.append(LazyTag(find(cs, 'problem', 30) - 0.1, find(cs, 'true', 33) + 0.05, find(cs, 'true', 33) + 0.85, 850, 330))
    # THE PLAN: day planner fills as he lists it
    el.append(RowCard('THE PLAN', '\U0001F5D3️', [(find(cs, 'work', 41.5) - 0.2, '\U0001F4BC', 'Work', '8:30'),
                                                     (find(cs, 'bills', 42) - 0.15, '\U0001F4B7', 'Bills out', '1st'),
                                                     (find(cs, 'children', 44) - 0.2, '\U0001F3EB', 'School run', '3:15')],
                      find(cs, 'plan', 38) - 0.1, find(cs, "it's", 46) + 0.1, 380, chip_w=78))
    # "Am I motivated?" bubble bursts on "You just get up and do it"
    el.append(Bubble(find(cs, 'am', 49) - 0.08, find(cs, 'get', 50.5) - 0.02, RX + 10, 560))
    # sticky-note excuses, blown off by "be honest", then the calendar
    el.append(Stickies([(find(cs, 'gym', 55) - 0.1, sticky('Gym...', "if I've got time", tilt=-4)),
                        (find(cs, 'eat', 57) - 0.05, sticky('Eat better...', "if I'm not busy", tilt=5)),
                        (find(cs, 'losing', 59) - 0.15, sticky('Lose weight...', 'when work calms', tilt=-3))],
                       find(cs, 'honest', 62) - 0.05, [(862, 440), (910, 640), (862, 840)]))
    el.append(FlipCalendar(find(cs, 'when', 63) - 0.05, find(cs, 'so', 66) - 0.12, RX + 20, 560))
    # week planner (after the B-roll cutaway on "Put three workouts in your calendar")
    t_week = find(cs, 'before', 68.5) - 0.1
    el.append(WeekPlanner(t_week, t_week + 0.25,
                          [find(cs, 'before', 70.5) - 0.05, find(cs, 'lunch') - 0.05, find(cs, 'after', 73) - 0.05],
                          find(cs, 'target') - 0.1, find(cs, 'sunday') - 0.1, find(cs, '10') - 0.05, find(cs, 'change', 82) - 0.02,
                          find(cs, "don't", 83) + 0.2, LANE_L - 10, 330))
    # balance scale
    el.append(Balance(find(cs, 'health', 89) - 0.15, find(cs, 'structure', 90) - 0.05, find(cs, 'career', 91) - 0.05,
                      find(cs, 'and', 92.3) - 0.05, RX + 30, 420))
    # DM CTA
    el.append(DMSend(find(cs, 'send', 94) - 0.1, find(cs, 'max', 95) - 0.05, find(cs, 'for', 95.4) + 0.1, total + 1.0, RX + 20, 420))   # stays to the last frame
    return el

BROLL = '../broll/clean/C_rack_deadlift_clean.mp4'
def broll_window(cs):
    """Cutaway on 'Put three workouts in your calendar': output [t0, t1), clip start, dissolve frames."""
    t0 = find(cs, 'put', 66.5) - 0.12; t1 = find(cs, 'before', 68.5) - 0.12
    return t0, t1, 2.6, 0

# ------------------------------------------------------------------ brand (client, 30 Nov): ONE word across the top, y 220-315
class TopBrand:
    """BlackHealthMaxxing as one word in a thin band above his head: letters split-flap in left to right (dark until they land),
    the double x lands gold, a light sweep runs across, then a small ✊🏿 pops at the end of the word."""
    Y0, Y1 = 220, 315
    def __init__(self, t0, t1, text='BlackHealthMaxxing', fs=70):
        self.t0, self.t1 = t0, t1; f = ImageFont.truetype(f'{FONTS}/Anton.ttf', fs); sw = 5   # Anton (client: different font)
        self.fist = np_sprite(shadow(emoji('✊\U0001F3FF', 62), blur=4, off=(1, 3), alpha=110, pad=10))
        fw = self.fist[0].shape[1]
        total = f.getlength(text) + 14 + fw
        x = 540 - total / 2; self.letters = []
        self.cy = (self.Y0 + self.Y1) / 2 - 4
        asc, desc = f.getmetrics()
        for k, ch in enumerate(text):
            gold = text[k:k + 1] == 'x' and 'xx' in text[max(k - 1, 0):k + 2]
            c = Image.new('RGBA', (int(fs * 1.2), asc + desc + 2 * sw)); d = ImageDraw.Draw(c)
            d.text((sw, sw), ch, font=f, fill=GOLD if gold else CREAM, stroke_width=sw, stroke_fill=OLIVE)
            spr = shadow(c, blur=3, off=(1, 3), alpha=120, pad=8)
            adv = f.getlength(ch)
            # sprite centre in x maps to letter's advance centre; in y the text block is centred on the band
            ox = (8 + sw + adv / 2) - spr.width / 2
            self.letters.append((np_sprite(spr), x + adv / 2 - ox, k)); x += adv
        self.n = len(text); self.step = 0.028
        self.fx = x + 14 + fw / 2
        self.span = (540 - total / 2, x)
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        out = clamp((self.t1 - t) / 0.25)
        sweep = (t - self.t0 - self.n * self.step - 0.1) / 0.5
        for (bgr, al), x, k in self.letters:
            u = (t - self.t0 - k * self.step) / 0.26
            if u <= 0: continue
            k_ = ease_back(clamp(u)); sy = max(min(k_, 1.04), 0.02)
            b2 = bgr * (0.5 + 0.5 * clamp(u * 1.6))
            if 0 < sweep < 1:                                       # light sweep across the word
                p = self.span[0] + sweep * (self.span[1] - self.span[0] + 200) - 100
                b2 = b2 + (255 - b2) * 0.55 * max(0.0, 1 - abs(x - p) / 70)
            draw_ys(f, b2, al, x, self.cy, sy, clamp(u * 4) * out)
        uf = (t - self.t0 - self.n * self.step - 0.55) / 0.28
        if uf > 0:
            draw(f, *self.fist, self.fx, self.cy + 2, min(max(ease_back(clamp(uf)), 0.02), 1.05), clamp(uf * 3) * out, 10 * math.sin((t - self.t0) * 2.3))
    def sounds(self):
        return ([(self.t0 - 0.15, 'sparkle')] + [(self.t0 + k * self.step * 6, 'flap') for k in range(3)] +
                [(self.t0 + self.n * self.step + 0.1, 'shine'), (self.t0 + self.n * self.step + 0.55, 'pop'), (self.t1 - 0.2, 'out')])

# ------------------------------------------------------------------ ASS: title + captions
TITLE = ["You're not as lazy", "as you think", "you are."]
T_FS, T_TRACK, T_PADX, T_PADY = 66, -1.4, 34, 24
T_TOP = 905
CAP_LOW, CAP_CHEST = 1340, 1150
HL = ("You're not as lazy", 'not')            # red marker under "not" (line 1)

def _hdr(fs=T_FS):
    return (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: T,Tinos,{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,{T_TRACK},0,1,0,0,8,0,0,0,1\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")

def _ink(text):
    open('title_measure.ass', 'w').write(_hdr() + f"Dialogue: 0,0:00:00.00,0:00:01.00,T,,0,0,0,,{{\\an8\\pos(540,1000)}}{text}\n")
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color=black:s={W}x{H}:d=0.1', '-vf', f'ass=title_measure.ass:fontsdir={FONTS}',
                          '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    g = np.frombuffer(raw, np.uint8).reshape(H, W); ys, xs = np.nonzero(g > 40)
    return xs.min(), ys.min(), xs.max(), ys.max()

def title_geometry():
    """Measure the rendered title (and each line, and the highlighted words) with libass so the box hugs the ink."""
    full = '\\N'.join(TITLE); ix0, iy0, ix1, iy1 = _ink(full)
    bw, bh = int(ix1 - ix0 + 2 * T_PADX), int(iy1 - iy0 + 2 * T_PADY)
    shift = T_TOP + T_PADY - iy0                                  # move ink so it sits T_PADY under the box top
    geo = dict(x0=int((ix0 + ix1) / 2 - bw / 2), y0=T_TOP, bw=bw, bh=bh, tx=540 + int(540 - (ix0 + ix1) / 2), ty=1000 + shift)
    # line bands: render the block with only line i visible
    bands = []
    for i in range(len(TITLE)):
        parts = [(l if j == i else '{\\alpha&HFF&}' + l + '{\\alpha&H00&}') for j, l in enumerate(TITLE)]
        x0, y0, x1, y1 = _ink('\\N'.join(parts)); bands.append((y0 + shift, y1 + shift))
    geo['bands'] = bands
    # highlighter span: only "meal plan" in line 2 visible
    li = TITLE.index(HL[0]); pre, word = HL[0].split(HL[1])[0], HL[1]; post = HL[0][len(pre) + len(word):]
    parts = []
    for j, l in enumerate(TITLE):
        if j == li: parts.append('{\\alpha&HFF&}' + pre + '{\\alpha&H00&}' + word + '{\\alpha&HFF&}' + post + '{\\alpha&H00&}')
        else: parts.append('{\\alpha&HFF&}' + l + '{\\alpha&H00&}')
    hx0, hy0, hx1, hy1 = _ink('\\N'.join(parts)); dx = geo['tx'] - 540
    geo['hl'] = (hx0 + dx, bands[li][0], hx1 + dx, bands[li][1])
    return geo

def rrect(w, h, r):
    return (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")

def ass(total, cs, busy):
    ts = B.ts; ev = []
    g = title_geometry(); end = B.HOOK_END
    x0, y0, bw, bh = g['x0'], g['y0'], g['bw'], g['bh']; cx = x0 + bw / 2
    ms = lambda a: int(a * 1000)
    # word times of the spoken hook (title words revealed as he says them)
    hook = [w for c in cs for w in c][:sum(len(l.split()) for l in TITLE)]
    wt = [max(0.12, w['s'] - 0.04) for w in hook]
    nl = [len(l.split()) for l in TITLE]; first = [sum(nl[:i]) for i in range(len(TITLE))]
    # 1. box grows downward one line at a time (clip bottom follows the newest line), with its soft shadow
    bot = [g['bands'][i][1] + T_PADY + 2 for i in range(len(TITLE))]; bot[-1] = y0 + bh + 2
    for li in range(len(TITLE)):
        a = wt[first[li]] - 0.06; b_ = wt[first[li + 1]] - 0.06 if li + 1 < len(TITLE) else end
        prev = (bot[li - 1] if li else y0 + 6)
        clip0 = f"\\clip({x0 - 60},{y0 - 60},{x0 + bw + 60},{prev + (30 if li else 0)})"
        clip1 = f"\\t(0,220,0.6,\\clip({x0 - 60},{y0 - 60},{x0 + bw + 60},{bot[li] + (30 if li < len(TITLE) - 1 else 60)}))"
        fad = '\\fad(0,300)' if li == len(TITLE) - 1 else ''
        fin = '\\fad(140,0)' if li == 0 else ''
        ev.append(f"Dialogue: 0,{ts(a)},{ts(b_)},Box,,0,0,0,,{{\\an7\\pos({x0 + 8},{y0 + 16})\\p1\\bord0\\shad0\\1c&H000000&\\1a&H50&\\blur18{clip0}{clip1}{fad}{fin}}}{rrect(bw, bh, 22)}{{\\p0}}")
        ev.append(f"Dialogue: 1,{ts(a)},{ts(b_)},Box,,0,0,0,,{{\\an7\\pos({x0},{y0})\\p1\\bord0\\shad0\\1c&HFFFFFF&{clip0}{clip1}{fad}{fin}}}{rrect(bw, bh, 22)}{{\\p0}}")
    # 2. words appear as spoken: each new word fades + unblurs in place; the rest of the block stays laid out but invisible
    words = [w for l in TITLE for w in l.split()]
    line_of = [i for i, l in enumerate(TITLE) for _ in l.split()]
    line_times = [wt[k] for k in first]
    for k in range(len(words)):
        a = wt[k]; b_ = wt[k + 1] if k + 1 < len(words) else end
        lines = []
        for li in range(len(TITLE)):
            toks = []
            for j, wd in enumerate(words):
                if line_of[j] != li: continue
                if j < k: toks.append(wd)
                elif j == k: toks.append('{\\alpha&HFF&\\blur4\\t(0,180,\\alpha&H00&\\blur0)}' + wd + '{\\alpha&HFF&\\blur0}')
                else: toks.append(wd)
            # words after k hidden: alpha FF from the first hidden one
            out = ''; hidden = False
            for j, tok in zip([j for j in range(len(words)) if line_of[j] == li], toks):
                sep = ' ' if out else ''
                if j > k and not hidden: out += sep + '{\\alpha&HFF&}' + tok; hidden = True
                else: out += sep + tok
            lines.append(('{\\alpha&HFF&}' if li > line_of[k] else '') + out + '{\\alpha&H00&}')
        fad = '\\fad(0,300)' if k == len(words) - 1 else ''
        ev.append(f"Dialogue: 2,{ts(a)},{ts(b_)},Title,,0,0,0,,{{\\an8\\pos({g['tx']},{g['ty']}){fad}}}" + '\\N'.join(lines))
    # 3. red marker underline under "not" once the line is complete
    hx0, hy0, hx1, hy1 = g['hl']; t_hl = wt[first[1]] - 0.1
    uy = hy1 - 13; ww = hx1 - hx0 - 2
    ev.append(f"Dialogue: 3,{ts(t_hl)},{ts(end)},Box,,0,0,0,,{{\\an7\\pos({hx0 - 8},{uy})\\p1\\bord0\\shad0\\1c&H3130D6&\\frz-2"
              f"\\clip({hx0 - 10},{uy - 20},{hx0 - 9},{uy + 30})\\t(0,{ms(0.28)},0.7,\\clip({hx0 - 10},{uy - 20},{hx1 + 12},{uy + 30}))\\fad(0,300)}}"
              f"m 0 4 b {ww * 0.3} 0 {ww * 0.7} 0 {ww} 3 l {ww} 11 b {ww * 0.7} 8 {ww * 0.3} 9 0 12{{\\p0}}")
    timing = []
    for k, c in enumerate(cs):
        start = c[0]['s'] - 0.03; end_c = c[-1]['e'] + 0.25
        if k + 1 < len(cs):
            ns = cs[k + 1][0]['s'] - 0.03
            end_c = ns if ns - c[-1]['e'] < 0.6 else min(end_c, ns)
        end_c = min(end_c, total)
        texts = [B.clean(w['raw']) for w in c]
        y = CAP_LOW if any(a < end_c and start < b for a, b in busy) else CAP_CHEST
        moved = bool(timing) and timing[-1][3] != y
        timing.append((start, end_c, ' '.join(texts), y))
        # word-pop captions (video 4): each word is placed at its own x (so nothing shifts) and pops in as he says it
        xs = []; tot = B.width(c); x = 540 - tot / 2; sp = B.CAP_GAP
        for tx in texts:
            wl = B.wlen(tx); xs.append(x + wl / 2); x += wl + sp
        dy = (34 if (moved and y < timing[-2][3]) else -34) if moved else 0
        for i in range(len(c)):
            a = start if i == 0 else c[i]['s'] - 0.03
            if end_c <= a: continue
            for layer, style, al, off in ((3, 'CapSh', '&H78&', 4), (4, 'Cap', '&H00&', 0)):
                px, py = xs[i] + off, y + off
                el_ = a - start                                   # words joining a group that is still rising follow the same path
                if moved and el_ < 0.26:
                    rem = 1 - el_ / 0.26; pos = f"\\move({px},{py + dy * rem:.1f},{px},{py},0,{int(260 * rem)})"
                else: pos = f"\\pos({px},{py})"
                pop = "\\fscx96\\fscy96\\t(0,90,\\fscx101.5\\fscy101.5)\\t(90,170,\\fscx100\\fscy100)"
                fade = "\\fad(90,0)"
                ev.append(f"Dialogue: {layer},{ts(a)},{ts(end_c)},{style},,0,0,0,,{{\\an5{pos}{pop}{fade}\\alpha{al}{'\\blur6' if layer == 3 else ''}}}{texts[i]}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Box,Tinos,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Title,Tinos,{T_FS},&H00111111,&H00111111,&H00000000,&H00000000,0,0,0,0,100,100,{T_TRACK},0,1,0,0,8,0,0,0,1
Style: Cap,Inter Tight Black,{B.CAP_ASS},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,{B.CAP_SP},0,1,0,0,5,0,0,0,1
Style: CapSh,Inter Tight Black,{B.CAP_ASS},&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,{B.CAP_SP},0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open('v4.ass', 'w').write(head + '\n'.join(ev) + '\n')
    json.dump(timing, open('timing_v4.json', 'w'))
    json.dump(dict(title=[x0, y0, x0 + bw, y0 + bh, end]), open('title_v4.json', 'w'))
    return line_times, t_hl, timing

# ------------------------------------------------------------------ sound
def load(name, start=0.0, dur=None):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', name, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                     capture_output=True).stdout, dtype=np.float32).copy()
    return a[:int(dur * SR)] if dur else a

def norm(a): return a / (np.abs(a).max() + 1e-9)
def db(x): return 10 ** (x / 20)

def sfx_bed(total, line_times, t_hl, els):
    bed = np.zeros(int((total + 1) * SR), np.float32)
    def place(sig, t, g):
        i = int(max(t, 0) * SR); j = min(i + len(sig), len(bed))
        if i < len(bed): bed[i:j] += sig[:j - i] * db(g)
    S = lambda n, s=0.0, d=None: norm(load(f'{SFX}/{n}.mp3', s, d))
    fade = lambda a: a * np.linspace(1, 0, len(a)) ** 1.5
    lib = dict(pop=(S('3005'), -22), out=(S('3005') * 0.6, -31), click=(S('1117', 0.09), -22), stamp=(S('2364'), -21),
               shine=(S('2357'), -27), slide=(fade(S('1489', 0.25, 0.9)), -28), swipe=(fade(S('1490', 0.25, 0.6)), -28),
               notif=(S('2354'), -23), tick=(fade(S('2870', 0.0, 0.6)), -29), wrong=(fade(S('946', 0.0, 0.7)), -31),
               pencil=(fade(S('3194', 0.15, 0.5)), -24), crumple=(S('2996'), -24), car=(fade(S('1484', 0.3, 1.2)), -29),
               sparkle=(fade(S('2350', 0.0, 1.4)), -27),
               flap=(S('1117', 0.09), -24), slide_s=(fade(S('1489', 0.25, 0.5)), -32), stamp_s=(S('2364'), -25),
               swing=(fade(S('1490', 0.25, 0.5)), -33), snap=(S('1133'), -26), fall=(fade(S('1489', 0.2, 0.7)), -30),
               burst=(S('3005'), -24), slap=(S('2364'), -27), gust=(fade(S('1484', 0.3, 0.9)), -30), flip=(fade(S('2996', 0.0, 0.18)), -30),
               thud=(S('2364'), -29), dart=(S('2356'), -25), send=(fade(S('1490', 0.25, 0.6)), -27),
               key=(None, -24))
    keys = np.load(f'{SFX}/keys.npy'); kk = [0]
    def keysig():
        kk[0] += 1; return keys[(kk[0] * 7) % len(keys)]
    for t in line_times: place(lib['slide_s'][0], t - 0.05, -33)
    place(lib['pencil'][0], t_hl, -27)
    for e in els:
        for t, kind in e.sounds():
            sig, g = lib[kind]
            place(keysig() if kind == 'key' else sig, t, g)
    return bed

def load_filtered(path, dur):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-t', str(dur), '-af',
                                      'highpass=f=70,equalizer=f=1800:t=q:w=1.0:g=-6,equalizer=f=3500:t=q:w=1.0:g=-5,loudnorm=I=-14:TP=-2',
                                      '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32)
    return a.reshape(-1, 2).copy()

def music_bed(total, voice):
    """House rule: loudnorm -14, EQ dips, -16 dB base, a further -8 dB while he speaks."""
    m = load_filtered(f'{SFX}/{MUSIC}', total + 0.5)
    env = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same')
    speaking = np.clip((20 * np.log10(env + 1e-9) + 50) / 15, 0, 1)
    speaking = np.convolve(speaking, np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same')
    gain = db(-16) * 0.9 * db(-8 * speaking)          # user (v6 notes): music 10% lower
    n = min(len(m), len(gain)); m = m[:n] * gain[:n, None]
    fi, fo = int(0.8 * SR), int(1.5 * SR)
    m[:fi] *= np.linspace(0, 1, fi)[:, None]          # no fade-out at the end (client): the mix gets a 20 ms declick only
    return m

def voice_track():
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', AUDIO, '-af', 'highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', AUDIO, '-af',
        f"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
        '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32).copy()

# ------------------------------------------------------------------ picture
def frames():
    """Yield output frames: source frames minus the cuts, with an eased dissolve centred on every join
    (editor splices: 6 frames, our cuts: 8). Frozen handles keep picture and sound locked."""
    sf = B.src_frames(); J = B.joins(); n = len(sf)
    cap = cv2.VideoCapture(B.SRC); cache = {}; read_src = -1; keep = set(sf); pos = {s: k for k, s in enumerate(sf)}
    def get(k):
        nonlocal read_src
        while k not in cache:
            ok, fr = cap.read(); read_src += 1
            if not ok: raise RuntimeError('source ended early')
            if read_src in keep: cache[pos[read_src]] = fr
        return cache[k]
    for k in range(n):
        f = get(k).astype(np.float32)
        for jo, h in ([] if PLAIN_CUTS else J):
            if jo - h <= k < jo + h:
                w = ease_io((k - (jo - h) + 0.5) / (2 * h))
                f = f * (1 - w) + get(jo).astype(np.float32) * w if k < jo else get(jo - 1).astype(np.float32) * (1 - w) + f * w
                break
        for old in [x for x in cache if x < k - 6]: del cache[old]
        yield k, f.clip(0, 255).astype(np.uint8)

# ------------------------------------------------------------------ camera: slow push-in + emphasis zooms (+7%, 0.55 s ease, median face per window)
ZOOM_AMT, ZOOM_RAMP = 0.07, 0.55
def zoom_windows(cs, total):
    """Five punchy lines of this script (~10% of the runtime)."""
    return [(find(cs, 'lazy', 8) - 0.3, find_end(cs, 'overweight') + 0.3),
            (find(cs, "i'm", 32.5) - 0.3, find_end(cs, 'true', 33) + 0.35),
            (find(cs, 'you', 50.6) - 0.3, find_end(cs, 'it', 51.3) + 0.35),
            (find(cs, 'work', 64.3) - 0.3, find_end(cs, 'you', 65.5) + 0.3),
            (find(cs, 'same', 90) - 0.35, find_end(cs, 'career', 91.5) + 0.35)]

def face_track():
    F = {int(k): v for k, v in json.load(open('faces_src.json')).items()}
    ks = np.array(sorted(k for k, v in F.items() if v[2] >= 230 and v[0] + v[2] / 2 < 620))
    cxy = np.array([(F[k][0] + F[k][2] / 2, F[k][1] + F[k][3] / 2) for k in ks])
    sf = B.src_frames()
    def at(k):
        j = np.searchsorted(ks, sf[k]); j = min(max(j, 1), len(ks) - 1)
        return cxy[j - 1] if abs(ks[j - 1] - sf[k]) < abs(ks[j] - sf[k]) else cxy[j]
    return at

def camera(cs, total):
    wins = zoom_windows(cs, total); at = face_track(); nf = len(B.src_frames())
    centres = [np.median([at(k) for k in range(int(a * FPS), min(int(b * FPS), nf - 1))], axis=0) for a, b in wins]
    def M(i):
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + 0.06 * u
        M1 = np.array([[s, 0, CX - s * CX], [0, s, CY - s * CY], [0, 0, 1]], np.float64)
        t = i / FPS; z = 0.0; c = None
        for (a, b), cc in zip(wins, centres):
            e = ease_io(clamp((t - a) / ZOOM_RAMP)) * ease_io(clamp((b - t) / ZOOM_RAMP))
            if e > z: z, c = e, cc
        if z > 0:
            p = M1 @ np.array([c[0], c[1], 1.0]); k = 1 + ZOOM_AMT * z
            M1 = np.array([[k, 0, p[0] - k * p[0]], [0, k, p[1] - k * p[1]], [0, 0, 1]]) @ M1
        return np.float32(M1[:2])
    return M, wins

PLAIN_CUTS = True   # client (v2): joins are plain cuts in pauses, no dissolves; B-roll cuts in and out

class Broll:
    """One short cutaway (clean clip C, rack deadlift): eased dissolve in and out, its own gentle push-in; voice and captions continue."""
    def __init__(self, cs):
        self.t0, self.t1, self.c0, self.d = broll_window(cs)
        self.k0, self.k1 = int(round(self.t0 * FPS)), int(round(self.t1 * FPS)); self.cap = None; self.last = None
    def weight(self, k):
        if self.d == 0: return 1.0 if self.k0 <= k < self.k1 else 0.0          # plain cut in and out (client v2)
        if k < self.k0 - self.d // 2 or k >= self.k1 + self.d // 2: return 0.0
        a = clamp((k - (self.k0 - self.d // 2) + 0.5) / self.d); b = clamp(((self.k1 + self.d // 2) - k - 0.5) / self.d)
        return ease_io(min(a, b))
    def blend(self, f, k):
        w = self.weight(k)
        if w <= 0: return f
        if self.cap is None:
            self.cap = cv2.VideoCapture(BROLL); self.base = k
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(self.c0 * FPS + (k - (self.k0 - self.d // 2)))))
        ok, g = self.cap.read()
        if not ok: g = self.last
        self.last = g
        kk = k - (self.k0 - self.d // 2); s = 1.0 + 0.03 * kk / max(self.k1 - self.k0 + self.d, 1)
        g = cv2.warpAffine(g, np.float32([[s, 0, 540 - s * 540], [0, s, 900 - s * 900]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        return (f.astype(np.float32) * (1 - w) + g.astype(np.float32) * w).clip(0, 255).astype(np.uint8)
    def active(self, t):
        return self.weight(int(round(t * FPS))) > 0

def plan():
    total = total_len(); cs = B.timeline(); els = elements(total, cs)
    busy = [(0, B.HOOK_END - 0.06)]   # captions stay at chest height during the top-banner brand (client); rise from "and still"
    line_times, t_hl, timing = ass(total, cs, busy)
    return total, cs, els, line_times, t_hl, timing

def render(out=OUT, frames_only=None):
    total, cs, els, line_times, t_hl, timing = plan()
    cam, wins = camera(cs, total); print('zoom windows', [(round(a, 2), round(b, 2)) for a, b in wins])
    voice = voice_track()
    bed = sfx_bed(total, line_times, t_hl, els)[:len(voice)]
    music = music_bed(total, voice)
    n = len(voice); mix = np.zeros((n, 2), np.float32)
    mix += (voice + bed)[:, None]; mix[:min(n, len(music))] += music[:n]
    mix *= db(-1.7)                                   # mono voice in both channels; lands the master at -14 LUFS
    fo = int(0.02 * SR); mix[n - fo:] *= np.linspace(1, 0, fo)[:, None]   # 20 ms declick, no fade (client)
    mix.astype(np.float32).tofile('mix4.f32'); np.save('sfx4.npy', bed); np.save('music4.npy', music); np.save('voice4.npy', voice)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', 'mix4.f32',
                            '-vf', f"eq=contrast=1.03:saturation=1.05,ass=v4.ass:fontsdir={FONTS},format=yuv420p",
                            '-af', 'alimiter=limit=0.82:attack=1:release=50:level=disabled',
                            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    nf = len(B.src_frames()); br = Broll(cs)
    for i, f in frames():
        f = cv2.warpAffine(f, cam(i), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        f = br.blend(f, i)
        for e in els: e.render(f, t)
        enc.stdin.write(f.tobytes())
        if i % 300 == 0: print('frame', i, flush=True)
    enc.stdin.close(); enc.wait()

def stills(times, out='still'):
    """Preview frames with overlays + ASS burned in (quick look)."""
    total, cs, els, *_ = plan()
    sf = B.src_frames(); cap = cv2.VideoCapture(B.SRC)
    for t in times:
        k = int(round(t * FPS)); cap.set(cv2.CAP_PROP_POS_FRAMES, sf[k]); ok, f = cap.read()
        f = cv2.warpAffine(f, camera(cs, total)[0](k), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        f = Broll(cs).blend(f, k)
        for e in els: e.render(f, t)
        cv2.imwrite('_s.png', f)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '_s.png', '-vf', f"setpts=PTS+{t}/TB,ass=v4.ass:fontsdir={FONTS}", '-frames:v', '1', f'{out}_{t:05.2f}.jpg'])

if __name__ == '__main__':
    import sys
    if 'plan' in sys.argv:
        total, cs, els, line_times, t_hl, timing = plan()
        for e in els: print(type(e).__name__, [(round(t, 2), k) for t, k in e.sounds()][:5])
        print('total', round(total, 2), 'title lines at', line_times, 'joins', B.joins()[:4], '...')
    elif 'stills' in sys.argv:
        stills([float(x) for x in sys.argv[2:]])
    else:
        render()
