"""Video 3: "You shouldn't need a meal plan for the rest of your life".
Template v5 (approved on video 1) with this video's own signature pieces:
unfolding title box + rising lines + highlighter on "meal plan"; letter-cascade brand reveal; meal-plan notepad that is
written in, ticked, then stamped and crumpled; "life happens" phone notifications; A-to-B driving map; FOOD 101 sticker;
THE BASICS checklist; 2x2 location tiles; 0->20 years counter; music: Mixkit 282 "Sweet September"."""
import json, math, random, subprocess, collections, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import b3 as B

W, H, FPS, SR = 1080, 1920, 30, 48000
FONTS, SFX = B.FONTS, B.SFX
AUDIO = 'cut3.wav'
OUT = '../Joshua_Video3_v5_HD.mp4'
DISSOLVE = False   # client (v3): joins are plain cuts in pauses; the 20 ms audio crossfades stay
MUSIC = 'music_282.mp3'            # option A "Sweet September", chosen by the user
CX, CY = 540, 620                  # push-in centre
random.seed(33)

# ------------------------------------------------------------------ words
def total_len(): return len(B.src_frames()) / FPS

def find(cs, word, after=0.0):
    after = B.T(after)                       # 'after' anchors were written on the v1-v4 timeline
    for c in cs:
        for w in c:
            if B.clean(w['raw']).lower().strip('?') == word.lower() and w['s'] >= after:
                return w['s']
    raise ValueError(word)

def find_end(cs, word, after=0.0):
    after = B.T(after)
    for c in cs:
        for w in c:
            if B.clean(w['raw']).lower().strip('?') == word.lower() and w['s'] >= after:
                return w['e']
    raise ValueError(word)

# ------------------------------------------------------------------ sprites
EMO = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109, layout_engine=ImageFont.Layout.RAQM)
NUN = lambda s: ImageFont.truetype(f'{FONTS}/Nunito.ttf', s, layout_engine=ImageFont.Layout.RAQM)
LOR = lambda s: ImageFont.truetype(f'{FONTS}/Lora-SemiBold.ttf', s, layout_engine=ImageFont.Layout.RAQM)
INT = lambda s: ImageFont.truetype(f'{FONTS}/Inter-SemiBold.ttf', s, layout_engine=ImageFont.Layout.RAQM)
TIN = lambda s: ImageFont.truetype(f'{FONTS}/Tinos.ttf', s, layout_engine=ImageFont.Layout.RAQM)
CREAM, OLIVE, INK, WHITE = (248, 248, 207, 255), (72, 67, 46, 255), (17, 17, 17, 255), (255, 255, 255, 255)
GREY, RED, GREEN = (120, 120, 120, 255), (214, 48, 49, 255), (46, 160, 90, 255)

A3D = '/home/user/joshua-reels/assets3d'
ICON3D = {'\U0001F4CB': 'clipboard', '\U0001F9E0': 'brain', '\U0001F4DD': 'memo', '\U0001F373': 'egg', '\U0001F95A': 'egg',
          '\U0001F357': 'poultry', '\U0001F41F': 'salmon_fish', '\U0001F525': 'fire', '\U0001F37D\ufe0f': 'plate', '\U0001F969': 'meat',
          '\U0001F963': 'bowl', '\U0001F355': 'pizza', '\U0001F4BC': 'briefcase', '\U0001F3E0': 'house', '\U0001F469\U0001F3FF': 'woman_dark',
          '\U0001F465': 'busts', '\U0001F6F5': 'scooter', '\U0001F384': 'xmas', '\U0001F35D': 'spaghetti', '\U0001F354': 'burger',
          '\U0001F697': 'car', '\U0001F62C': 'grimace', '\u23F3': 'hourglass', '\U0001FAF6\U0001F3FF': 'hearthands_dark', '\U0001F34E': 'apple'}
def emoji(s, size):
    if s in ICON3D:                                            # this video's own look: soft 3D renders instead of flat emoji
        c = Image.open(f'{A3D}/{ICON3D[s]}.png').convert('RGBA'); c = c.crop(c.getbbox()); k = size / c.height
        return c.resize((max(1, round(c.width * k)), size), Image.LANCZOS)
    c = Image.new('RGBA', (300, 160)); ImageDraw.Draw(c).text((10, 10), s, font=EMO, embedded_color=True)
    c = c.crop(c.getbbox()); k = size / c.height
    return c.resize((max(1, round(c.width * k)), size), Image.LANCZOS)

def shadow(img, blur=10, off=(0, 8), alpha=110, pad=36):
    base = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad))
    sh = Image.new('RGBA', base.size); a = img.split()[3].point(lambda v: v * alpha // 255)
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base = Image.alpha_composite(base, sh); base.alpha_composite(img, (pad, pad)); return base

def pill(emo, text, h=84, fs=38, bg=CREAM, fg=OLIVE, outline=OLIVE, sh=True):
    """Video 3 tag: soft cream (or olive) card with a fine inner rule, Lora SemiBold text, 3D icon."""
    f = LOR(fs); e = emoji(emo, int(h * 0.66)) if emo else None
    tw = int(f.getlength(text)); pad = int(h * 0.26); gap = 12 if e else 0
    w = pad + (e.width if e else 0) + gap + tw + pad + 6
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=bg)
    d.rounded_rectangle((5, 5, w - 6, h - 6), radius=14, outline=(outline[:3] + (150,)) if outline else None, width=2)
    x = pad
    if e: c.alpha_composite(e, (x, (h - e.height) // 2)); x += e.width + gap
    d.text((x, h / 2 + 1), text, font=f, fill=fg, anchor='lm')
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

class Clipboard:
    """Hook sticker: a clipboard pops in, then a red X stamps over it."""
    def __init__(self, t0, t_x, t1, cx, cy):
        self.t0, self.tx, self.t1, self.cx, self.cy = t0, t_x, t1, cx, cy
        self.board = np_sprite(shadow(emoji('\U0001F4CB', 200))); self.x = np_sprite(shadow(red_x(170), blur=6, off=(0, 5), alpha=90, pad=20))
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1, True)
        if not s: return
        sc, al, bob, rot = s
        draw(f, *self.board, self.cx, self.cy + bob, sc, al, rot)
        u = (t - self.tx) / 0.22
        if u > 0:
            k = 1.8 - 0.8 * ease_out(clamp(u))                    # slams down from bigger
            shake = 6 * math.sin(clamp((t - self.tx) / 0.3) * math.pi * 4) * (1 - clamp((t - self.tx) / 0.3))
            draw(f, *self.x, self.cx + shake, self.cy + bob, k * sc, clamp(u * 3) * al, -6)
    def sounds(self): return [(self.t0, 'pop'), (self.tx, 'stamp'), (self.tx + 0.02, 'wrong'), (self.t1 - 0.16, 'out')]

class Brand:
    """Client rule: the brand is ONE word, BlackHealthMaxxing, across the top of the frame (visible pixels kept in y 224-313,
    under Instagram's top UI and above his face). Video 3's signature: the letters drop in one by one, a light sweep crosses
    the settled word, then heart hands pop at its end."""
    WORD, FS, TOP, BOTTOM = 'BlackHealthMaxxing', 86, 227, 312
    def __init__(self, t0, t1, cx, cy=None):
        self.t0, self.t1 = t0, t1
        f = NUN(self.FS); tw = f.getlength(self.WORD); ox, oy = 14, 6
        c = Image.new('RGBA', (int(tw) + 2 * ox, int(self.FS * 1.45))); d = ImageDraw.Draw(c)
        d.text((ox, oy), self.WORD, font=f, fill=CREAM, stroke_width=6, stroke_fill=OLIVE)
        pad = 16; spr = shadow(c, blur=5, off=(2, 4), alpha=115, pad=pad)
        a = np.array(spr)[..., 3]; ys = np.nonzero((a > 64).any(1))[0]          # visible rows (QC counts alpha > 0.25)
        vis_top, vis_bot = ys.min(), ys.max()
        scale = min(1.0, (self.BOTTOM - self.TOP) / (vis_bot - vis_top + 1))
        if scale < 1: spr = spr.resize((round(spr.width * scale), round(spr.height * scale)), Image.LANCZOS); vis_top *= scale; vis_bot *= scale
        self.k = scale
        heart = emoji('\U0001FAF6\U0001F3FF', 66); self.heart = np_sprite(shadow(heart, blur=5, off=(2, 4), alpha=100, pad=14))
        total_w = spr.width - 2 * pad * scale + 14 + heart.width
        self.left = 540 - total_w / 2 - pad * scale                               # sprite's left edge so word + heart are centred
        self.cy = self.TOP - vis_top + spr.height / 2                             # sprite centre so its visible top sits at TOP
        self.word = np_sprite(spr); self.w = spr.width
        bnds = [ox + f.getlength(self.WORD[:i]) for i in range(len(self.WORD) + 1)]; bnds[0], bnds[-1] = 0, c.width
        self.slices = []
        for i in range(len(self.WORD)):                                           # one slice per letter (cut at the advances)
            x0 = int(round((bnds[i] + pad) * scale)) if i else 0; x1 = int(round((bnds[i + 1] + pad) * scale)) if i + 1 < len(self.WORD) else spr.width
            bgr, al = self.word; self.slices.append((bgr[:, x0:x1].copy(), al[:, x0:x1].copy(), (x0 + x1) / 2))
        self.hx = self.left + spr.width - pad * scale + 14 + heart.width / 2 - 4
        self.step = 0.03; self.n = len(self.WORD); self.settle = self.n * self.step + 0.3
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        out = clamp((self.t1 - t) / 0.25); lift = 0.0                         # fade-only exit: stays inside y 220-315
        if t - self.t0 < self.settle:
            for k, (bgr, al, xc) in enumerate(self.slices):
                u = (t - self.t0 - k * self.step) / 0.28
                if u <= 0: continue
                draw(f, bgr, al, self.left + xc, self.cy - 8 * (1 - ease_out(clamp(u))), 1.0, clamp(u * 3))
        else:
            bgr, al = self.word; sw = (t - self.t0 - self.settle) / 0.6
            if 0 < sw < 1: bgr = shine(bgr, al, sw)
            draw(f, bgr, al, self.left + self.w / 2, self.cy + lift, 1.0, out)
        uh = (t - self.t0 - self.settle - 0.1) / 0.28
        if uh > 0:
            draw(f, *self.heart, self.hx, self.cy + lift + 2 * math.sin((t - self.t0) * 3), max(ease_out(clamp(uh)), 0.02),
                 clamp(uh * 3) * out, 6 * math.sin((t - self.t0) * 2.5))
    def sounds(self):
        s = [(self.t0 - 0.2, 'sparkle')] + [(self.t0 + i * 6 * self.step, 'click') for i in range(3)]
        return s + [(self.t0 + self.settle, 'shine'), (self.t0 + self.settle + 0.1, 'pop'), (self.t1 - 0.2, 'out')]

def card_base(w, h, title, emo, band=OLIVE, fg=CREAM, ruled=0, row_h=66, top=74):
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=22, fill=WHITE)
    d.rounded_rectangle((0, 0, w - 1, top), radius=22, fill=band); d.rectangle((0, top - 22, w - 1, top), fill=band)
    e = emoji(emo, 42); f = LOR(30); tw = f.getlength(title); x = (w - tw - e.width - 12) / 2
    c.alpha_composite(e, (int(x), int(top / 2 - e.height / 2))); d.text((x + e.width + 12, top / 2), title, font=f, fill=fg, anchor='lm')
    for i in range(ruled):
        y = top + (i + 1) * row_h; d.line((22, y, w - 22, y), fill=(222, 226, 232, 255), width=2)
    return c

def row_sprite(emo, text, w=None, h=60, fs=26):
    e = emoji(emo, 44); w = e.width + 12 + int(LOR(fs).getlength(text)) + 6
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c); c.alpha_composite(e, (0, (h - e.height) // 2))
    d.text((e.width + 12, h / 2 + 1), text, font=LOR(fs), fill=INK, anchor='lm')
    return c

class ListCard:
    """Card with a header band; rows write themselves in left to right (pencil), each gets a green tick.
    Optional: red X stamp and a crumple exit, and a second appearance (callback)."""
    def __init__(self, title, emo, rows, t_card, t_end, cx, cy, w=350, band=OLIVE, fg=CREAM, ticks=True, write='pencil',
                 stamp=None, crumple=False, reappear=None, tick_sfx='tick', shift=0):
        spr = [row_sprite(e, txt) for _, e, txt in rows]
        w = int(max(max(r.width for r in spr) + 22 + 54 + 12, LOR(30).getlength(title) + 42 + 12 + 60))
        cx = LANE_L + shift + w / 2                             # left edge pinned at the lane edge, clear of the face
        self.rows_def = rows; self.w = w; self.row_h = 60; self.top = 70
        hh = self.top + self.row_h * len(rows) + 18
        self.base = np_sprite(shadow(card_base(w, hh, title, emo, band, fg, ruled=len(rows) - 1), blur=14, off=(0, 10), alpha=110, pad=30))
        self.rows = [(t, np_sprite(r)) for (t, _, _), r in zip(rows, spr)]
        self.tick = np_sprite(check_badge(38)); self.x = np_sprite(shadow(red_x(220, 0.13), blur=6, off=(0, 5), alpha=90, pad=20))
        self.t0, self.t1, self.cx, self.cy, self.hh = t_card, t_end, cx, cy, hh
        self.ticks, self.write, self.stamp, self.crumple, self.reappear, self.tick_sfx = ticks, write, stamp, crumple, reappear, tick_sfx
    def _state(self, t):
        if self.t0 <= t < self.t1: return self.t0, self.t1, False
        if self.reappear and self.reappear[0] <= t < self.reappear[1]: return self.reappear[0], self.reappear[1], True
        return None
    def render(self, f, t):
        st = self._state(t)
        if not st: return
        t0, t1, again = st
        u = clamp((t - t0) / 0.3); sc = max(ease_back(u), 0.02); al = clamp(u * 3)
        rot = 0.0; dy = 0.0
        if self.crumple and again:
            uc = clamp((t - (t1 - 0.45)) / 0.45)
            sc *= 1 - 0.85 * ease_io(uc); rot = 160 * ease_io(uc); al *= 1 - uc ** 2; dy = 60 * uc
        else:
            al *= clamp((t1 - t) / 0.18); sc *= 0.7 + 0.3 * clamp((t1 - t) / 0.18)
        cy = self.cy + dy
        draw(f, *self.base, self.cx, cy, sc, al, rot)
        if sc < 0.98 or rot:                                     # rows ride with the card while it scales / crumples
            for i, (tr, (bgr, a)) in enumerate(self.rows):
                if again or t >= tr: self._row(f, t, i, bgr, a, cy, sc, al, rot, full=True)
        else:
            for i, (tr, (bgr, a)) in enumerate(self.rows):
                if again or t >= tr: self._row(f, t, i, bgr, a, cy, 1.0, al, 0, full=again, tr=tr)
        if self.stamp and again and t >= self.stamp:
            us = clamp((t - self.stamp) / 0.2)
            draw(f, *self.x, self.cx, cy, (1.7 - 0.7 * ease_out(us)) * sc, clamp(us * 3) * al, -8 + rot)
    def _row(self, f, t, i, bgr, a, cy, sc, al, rot, full=False, tr=0.0):
        ry = cy - self.hh / 2 * sc + (self.top + self.row_h * (i + 0.5)) * sc
        rx = self.cx - self.w / 2 * sc + 22 * sc + bgr.shape[1] / 2 * sc
        r = math.radians(rot)
        if rot:                                                  # rotate the row centre around the card centre
            dx, dy_ = rx - self.cx, ry - cy; rx = self.cx + dx * math.cos(r) + dy_ * math.sin(r); ry = cy - dx * math.sin(r) + dy_ * math.cos(r)
        if full: draw(f, bgr, a, rx, ry, sc, al, rot)
        else:
            u = ease_out(clamp((t - tr) / 0.45))                 # write-on: reveal left to right
            cut = int(bgr.shape[1] * u)
            if cut > 2:
                draw(f, bgr[:, :cut].copy(), a[:, :cut].copy(), rx - bgr.shape[1] / 2 + cut / 2, ry, 1.0, al)
        if self.ticks:
            ut = 1.0 if full else (t - tr - 0.45) / 0.25
            if ut > 0:
                tx = self.cx + (self.w / 2 - 34) * sc
                ty = cy - self.hh / 2 * sc + (self.top + self.row_h * (i + 0.5)) * sc
                if rot:
                    dx, dy_ = tx - self.cx, ty - cy; tx = self.cx + dx * math.cos(r) + dy_ * math.sin(r); ty = cy - dx * math.sin(r) + dy_ * math.cos(r)
                draw(f, *self.tick, tx, ty, max(ease_back(clamp(ut)), 0.02) * sc, clamp(ut * 3) * al, rot)
    def sounds(self):
        s = [(self.t0, 'pop')]
        for tr, *_ in self.rows: s += [(tr, self.write)] + ([(tr + 0.45, self.tick_sfx)] if self.ticks else [])
        s.append((self.t1 - 0.18, 'out'))
        if self.reappear:
            s.append((self.reappear[0], 'pop'))
            if self.stamp: s += [(self.stamp, 'stamp'), (self.stamp + 0.02, 'wrong')]
            if self.crumple: s.append((self.reappear[1] - 0.45, 'crumple'))
        return s

def notification(icon, head, msg, h=112):
    f = INT(26); wd = msg.split(' '); tl = wd[-1] if any(ord(ch) > 0x2000 for ch in wd[-1]) else None
    w = int(max(98 + f.getlength(' '.join(wd[:-1]) + ' ' if tl else msg) + (38 if tl else 0) + 22, 98 + INT(22).getlength(head) + 80))
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=28, fill=(250, 250, 250, 250))
    ic = Image.new('RGBA', (64, 64)); ImageDraw.Draw(ic).rounded_rectangle((0, 0, 63, 63), radius=16, fill=(236, 233, 220, 255))
    e = emoji(icon, 42); ic.alpha_composite(e, ((64 - e.width) // 2, (64 - e.height) // 2)); c.alpha_composite(ic, (18, (h - 64) // 2))
    d.text((98, 36), head, font=INT(22), fill=GREY, anchor='lm'); d.text((w - 20, 36), 'now', font=INT(20), fill=GREY, anchor='rm')
    words = msg.split(' '); f = INT(26); x = 98
    tail = words[-1] if any(ord(ch) > 0x2000 for ch in words[-1]) else None
    text = ' '.join(words[:-1]) if tail else msg
    d.text((x, 76), text, font=f, fill=INK, anchor='lm')
    if tail:
        te = emoji(tail, 34); c.alpha_composite(te, (int(x + f.getlength(text + ' ')), 76 - te.height // 2))
    return shadow(c, blur=14, off=(0, 8), alpha=95, pad=30)

class Notifications:
    """Phone banners slide in from the right edge, stack downwards, and swipe away together."""
    def __init__(self, items, t_end, x, y0, gap=128):
        self.items = [(t, np_sprite(img)) for t, img in items]; self.t1, self.x, self.y0, self.gap = t_end, x, y0, gap
    def render(self, f, t):
        if t >= self.t1: return
        for i, (t0, (bgr, al)) in enumerate(self.items):
            if t < t0: continue
            u = clamp((t - t0) / 0.38); uo = clamp((t - (self.t1 - 0.3 + i * 0.0)) / 0.3)
            x = LANE_L - 30 + bgr.shape[1] / 2 + 420 * (1 - ease_out(u)) ** 1.4 + 460 * ease_io(uo)   # left edge pinned in the lane
            draw(f, bgr, al, x, self.y0 + i * self.gap, 1.0, clamp(u * 2.5) * (1 - uo))
    def sounds(self): return [(t0, 'notif') for t0, _ in self.items] + [(self.t1 - 0.3, 'swipe')]

class Strike:
    """Pill pair: the first gets a red strike-through, the second pops in as the right answer with a tick."""
    def __init__(self, bad, t_bad, t_strike, good, t_good, t_end, left, y0, gap=104):
        self.bad = (t_bad, *np_sprite(bad), bad.size); self.good = (t_good, *np_sprite(good), good.size)
        self.ts, self.t1, self.left, self.y0, self.gap = t_strike, t_end, left, y0, gap
        self.tick = np_sprite(check_badge(44)); self.pad = 36
    def render(self, f, t):
        tb, bgr, al, sz = self.bad
        s = pop_state(t, tb, self.t1)
        if s:
            cx = self.left - self.pad + sz[0] / 2; y = self.y0 + s[2] * 0.5
            dim = 1 - 0.35 * clamp((t - self.ts - 0.3) / 0.3)
            draw(f, bgr, al, cx, y, s[0], s[1] * dim, -2)
            u = ease_out(clamp((t - self.ts) / 0.35))
            if u > 0:
                x0 = self.left + 6; x1 = self.left + 6 + (sz[0] - 2 * self.pad - 12) * u
                line(f, (x0, y + 2), (x1, y - 3), (49, 48, 214), 7, 0.95 * s[1])
        tg, bgr, al, sz = self.good
        s = pop_state(t, tg, self.t1)
        if s:
            cx = self.left - self.pad + sz[0] / 2; y = self.y0 + self.gap + s[2] * 0.5
            draw(f, bgr, al, cx, y, s[0], s[1], 2)
            ut = (t - tg - 0.3) / 0.25
            if ut > 0: draw(f, *self.tick, cx + sz[0] / 2 - self.pad - 2, y - 30, max(ease_back(clamp(ut)), 0.02), clamp(ut * 3) * s[1])
    def sounds(self):
        return [(self.bad[0], 'pop'), (self.ts, 'slide'), (self.ts + 0.05, 'wrong'), (self.good[0], 'pop'), (self.good[0] + 0.3, 'tick'), (self.t1 - 0.16, 'out')]

class DriveMap:
    """Map card: dashed road draws from A to B, the car drives it, loops 'every single time',
    then a C? pin appears off the road and a grimace pops on 'screwed'."""
    def __init__(self, t0, t_drive0, t_drive1, t_loop0, t_loop1, t_c, t_scr, t1, cx, cy):
        self.t0, self.d0, self.d1, self.l0, self.l1, self.tc, self.tscr, self.t1, self.cx, self.cy = t0, t_drive0, t_drive1, t_loop0, t_loop1, t_c, t_scr, t1, cx, cy
        self.w, self.h = 340, 330
        c = Image.new('RGBA', (self.w, self.h)); d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, self.w - 1, self.h - 1), radius=26, fill=(236, 241, 230, 255))
        for gx in range(40, self.w, 70): d.line((gx, 14, gx - 30, self.h - 14), fill=(224, 230, 218, 255), width=10)   # faint streets
        d.rounded_rectangle((0, 0, self.w - 1, self.h - 1), radius=26, outline=WHITE, width=8)
        self.card = np_sprite(shadow(c, blur=14, off=(0, 10), alpha=110, pad=30))
        # road: cubic bezier from A (bottom-left) to B (top-right), in card coordinates
        P = np.array([(62, 262), (110, 120), (240, 270), (280, 78)], float)
        u = np.linspace(0, 1, 240)[:, None]
        self.path = ((1 - u) ** 3 * P[0] + 3 * (1 - u) ** 2 * u * P[1] + 3 * (1 - u) * u ** 2 * P[2] + u ** 3 * P[3])
        seg = np.linalg.norm(np.diff(self.path, axis=0), axis=1); self.arc = np.concatenate([[0], np.cumsum(seg)]) / seg.sum()
        self.pins = {k: np_sprite(self.pin(k, col)) for k, col in (('A', OLIVE), ('B', OLIVE), ('C?', RED))}
        car = emoji('\U0001F697', 70)                             # Noto car faces left: flip to face the direction of travel
        self.car = np_sprite(car.transpose(Image.FLIP_LEFT_RIGHT))
        self.grim = np_sprite(shadow(emoji('\U0001F62C', 110)))
    @staticmethod
    def pin(text, col):
        f = NUN(30); w = max(56, int(f.getlength(text)) + 28)
        c = Image.new('RGBA', (w, 78)); d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, w - 1, 54), radius=27, fill=col); d.polygon([(w / 2 - 10, 50), (w / 2 + 10, 50), (w / 2, 74)], fill=col)
        d.text((w / 2, 27), text, font=f, fill=CREAM if col == OLIVE else WHITE, anchor='mm')
        return shadow(c, blur=6, off=(0, 4), alpha=90, pad=14)
    def at(self, s):
        k = np.searchsorted(self.arc, clamp(s)); k = min(max(k, 1), len(self.path) - 1)
        p, q = self.path[k - 1], self.path[k]; ang = math.degrees(math.atan2(-(q[1] - p[1]), q[0] - p[0]))
        return p, ang
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        u = clamp((t - self.t0) / 0.3); out = clamp((self.t1 - t) / 0.2); sc = max(ease_back(u), 0.02); al = clamp(u * 3) * out
        draw(f, *self.card, self.cx, self.cy, sc, al)           # exit is a fade (no shrink), so the map contents fade with the card
        if u < 1 or al < 0.02: return
        ox, oy = self.cx - self.w / 2, self.cy - self.h / 2
        road = ease_out(clamp((t - self.t0 - 0.25) / 0.6)); n = int(len(self.path) * road)
        pts = self.path[:n] + (ox, oy)
        roi = f; ov = None
        for k in range(0, n - 6, 12):                         # dashed road
            line(f, pts[k], pts[min(k + 7, n - 1)], (110, 110, 110), 9, 0.9 * al)
        for key, s0, (px, py) in (('A', self.t0 + 0.3, self.path[0]), ('B', self.t0 + 0.75, self.path[-1])):
            up = (t - s0) / 0.25
            if up > 0: draw(f, *self.pins[key], ox + px, oy + py - 34, max(ease_back(clamp(up)), 0.02), clamp(up * 3) * al)
        # car progress along the road
        s = None
        if self.d0 <= t < self.l0: s = ease_io(clamp((t - self.d0) / max(self.d1 - self.d0, 0.3)))
        elif self.l0 <= t < self.l1:
            ph = (t - self.l0) / 0.75; s = ease_io(ph % 1.0)
        elif t >= self.l1: s = 1.0 if t < self.tc else None
        if t >= self.tc: s = 1.0
        if s is not None:
            p, ang = self.at(s)
            fade = 1.0
            if self.l0 <= t < self.l1:
                ph = ((t - self.l0) / 0.75) % 1.0; fade = clamp(ph / 0.12) * clamp((1 - ph) / 0.12) if ph > 0.5 else clamp(ph / 0.12)
            shake = 5 * math.sin((t - self.tscr) * 40) * clamp(1 - (t - self.tscr) / 0.6) if t > self.tscr else 0
            draw(f, *self.car, ox + p[0] + shake, oy + p[1] - 8, 1.0, al * fade, max(-22, min(22, ang)))   # 3/4-view car: gentle tilt only
        uc = (t - self.tc) / 0.28
        if uc > 0:
            draw(f, *self.pins['C?'], ox + 92, oy + 92 - 34, max(ease_back(clamp(uc)), 0.02) * (1 + 0.06 * math.sin((t - self.tc) * 9)), clamp(uc * 3) * al)
        ug = (t - self.tscr) / 0.28
        if ug > 0: draw(f, *self.grim, self.cx + 150, self.cy - self.h / 2 - 20, max(ease_back(clamp(ug)), 0.02), clamp(ug * 3) * al, 8 * math.sin((t - self.tscr) * 5))
    def sounds(self):
        return [(self.t0, 'pop'), (self.t0 + 0.3, 'click'), (self.t0 + 0.75, 'click'), (self.d0, 'car'), (self.l0, 'car'),
                (self.tc, 'pop'), (self.tscr, 'wrong'), (self.t1 - 0.2, 'out')]

class Tiles:
    """2x2 location tiles pop in as each place is named; on 'make it work' they all get ticks in a quick ripple."""
    def __init__(self, items, t_ok, t1, pos):
        self.items = []
        for t, emo, lab in items:
            c = Image.new('RGBA', (156, 168)); d = ImageDraw.Draw(c)
            d.rounded_rectangle((0, 0, 155, 167), radius=30, fill=WHITE)
            e = emoji(emo, 82); c.alpha_composite(e, ((156 - e.width) // 2, 18))
            d.text((78, 138), lab, font=LOR(27 if len(lab) < 9 else 23), fill=INK, anchor='mm')
            self.items.append((t, np_sprite(shadow(c, blur=12, off=(0, 8), alpha=100, pad=28))))
        self.tok, self.t1, self.pos = t_ok, t1, pos; self.tick = np_sprite(check_badge(48))
    def render(self, f, t):
        for i, ((t0, (bgr, al)), (x, y)) in enumerate(zip(self.items, self.pos)):
            s = pop_state(t, t0, self.t1)
            if not s: continue
            yy = y + 5 * math.sin((t - t0) * 2.6 + i * 1.7)
            tok = self.tok + i * 0.09
            pulse = 1 + 0.08 * math.sin(clamp((t - tok) / 0.3) * math.pi) if t > tok else 1
            draw(f, bgr, al, x, yy, s[0] * pulse, s[1], 3 * math.sin((t - t0) * 2 + i))
            ut = (t - tok) / 0.25
            if ut > 0: draw(f, *self.tick, x + 62, yy - 66, max(ease_back(clamp(ut)), 0.02) * s[0], clamp(ut * 3) * s[1])
    def sounds(self):
        return [(t0, 'pop') for t0, _ in self.items] + [(self.tok + 0.05, 'tick'), (self.tok + 0.2, 'shine'), (self.t1 - 0.16, 'out')]

class Counter:
    """'20 YEARS' with an hourglass: the number rolls up from 0 on the first 'next 20 years', pulses on the second."""
    def __init__(self, t0, t_again, t1, cx, cy):
        self.t0, self.ta, self.t1, self.cx, self.cy = t0, t_again, t1, cx, cy
        self.digits = {}
        for n in range(21):
            c = Image.new('RGBA', (330, 150)); d = ImageDraw.Draw(c)
            d.text((0, 0), str(n), font=TIN(132), fill=CREAM, stroke_width=7, stroke_fill=OLIVE)
            c = c.crop(c.getbbox()); self.digits[n] = np_sprite(shadow(c, blur=7, off=(3, 6), alpha=120, pad=24))
        self.label = np_sprite(sticker('YEARS', 54)); self.glass = np_sprite(shadow(emoji('⏳', 96)))
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1)
        if not s: return
        sc, al, bob, _ = s
        n = int(round(20 * ease_out(clamp((t - self.t0 - 0.1) / 0.75))))
        pulse = 1 + 0.1 * math.sin(clamp((t - self.ta) / 0.35) * math.pi) if t > self.ta else 1
        draw(f, *self.digits[n], self.cx - 40, self.cy + bob, sc * pulse, al)
        draw(f, *self.glass, self.cx + 120, self.cy - 10 + bob, sc, al, 12 * math.sin((t - self.t0) * 2.2))
        draw(f, *self.label, self.cx, self.cy + 96 + bob, sc, al, -3)
    def sounds(self):
        ts = [(self.t0, 'pop')] + [(self.t0 + 0.1 + 0.75 * (1 - (1 - k / 8) ** (1 / 3)), 'click') for k in range(1, 9)]
        return ts + [(self.ta, 'shine'), (self.t1 - 0.16, 'out')]

LANE_L = 656      # left edge of right-lane cards
RX = 800          # right-lane centre (face never comes right of x~600)
LEFT = 664        # left edge of right-lane pills

def elements(total, cs):
    el = []
    E = lambda s, n=180: shadow(emoji(s, n))
    # hook: clipboard + red X
    el.append(Clipboard(0.35, 2.35, B.HOOK_END - 0.1, 830, 560))
    # brand
    tb = find(cs, 'blackhealthmaxxing', 6.5)
    el.append(Brand(tb - 0.08, find(cs, 'lose', 9) - 0.15, 540))               # one-word top banner (client rule)
    t_mass = find(cs, 'massive')       # no pills on 'lose fat, build muscle, live longer' (client: ~15% fewer pop-ups)
    # what to eat vs how to eat
    el.append(Stack([(t_mass - 0.02, pill('\U0001F4CB', 'What to eat')),
                     (find(cs, 'two', 12) - 0.2, pill('\U0001F9E0', 'How to eat', bg=OLIVE, fg=CREAM, outline=CREAM))],
                    find(cs, 'you', 12.9) + 0.6, LEFT, 470, gap=110, sfx='pop'))
    # meal plan notepad
    t_mp = find(cs, 'meal', 14)
    mp = ListCard('MEAL PLAN', '\U0001F4DD', [(find(cs, 'eggs') - 0.1, '\U0001F373', 'Eggs'),
                                             (find(cs, 'chicken') - 0.1, '\U0001F357', 'Chicken & rice'),
                                             (find(cs, 'salmon') - 0.1, '\U0001F41F', 'Salmon & potatoes'),
                                             (find(cs, 'fewer') - 0.1, '\U0001F525', 'Eat < you burn')],
                  t_mp - 0.1, find(cs, 'but', 23.5) - 0.12, RX, 590, w=356,
                  stamp=find(cs, 'that', 36.5) - 0.05, crumple=True,
                  reappear=(find(cs, 'meal', 35) - 0.1, find(cs, "it's", 37) + 0.25), shift=24)   # extra room: a zoom-in runs under its return
    el.append(mp)
    # life happens: notifications
    el.append(Notifications([(find(cs, 'friends') - 0.15, notification('\U0001F465', 'Group chat', 'Dinner Saturday? \U0001F35D')),
                             (find(cs, 'takeaway') - 0.2, notification('\U0001F6F5', 'Your other half', "Takeaway's here! \U0001F354")),
                             (find(cs, 'christmas') - 0.15, notification('\U0001F384', 'Mum \u00b7 Christmas', "Dinner's ready! \U0001F357"))],
                            find(cs, 'meal', 35) - 0.2, 816, 420))
    # instructions vs decisions
    el.append(Strike(pill('\U0001F4CB', 'Instructions'), find(cs, 'instructions') - 0.1, find(cs, "hasn't") - 0.05,
                     pill('\U0001F9E0', 'Decisions', bg=OLIVE, fg=CREAM, outline=CREAM), find(cs, 'decisions') - 0.1,
                     find(cs, "it's", 40.5) + 0.3, LEFT, 470))
    # driving map
    el.append(DriveMap(find(cs, 'learning') - 0.1, find(cs, 'a', 45) - 0.05, find_end(cs, 'b', 45), find(cs, 'same', 46),
                       find_end(cs, 'single', 47) + 0.4, find(cs, 'somewhere') - 0.05, find(cs, 'screwed') - 0.05,
                       find(cs, "that's", 53.8) - 0.1, LANE_L + 172, 560))
    # FOOD 101
    el.append(Pop(sticker('FOOD 101', 56, tilt=6, emo='\U0001F34E'), find(cs, 'learn', 57) - 0.1, find(cs, 'how', 60) - 0.12, RX + 66, 560, sfx='stamp', wobble=True))
    # the basics checklist
    el.append(ListCard('THE BASICS', '\U0001F9E0', [(find(cs, 'how', 60) - 0.05, '\U0001F37D️', 'How much food?'),
                                                   (find(cs, 'protein') - 0.3, '\U0001F969', 'How much protein?'),
                                                   (find(cs, 'foods', 64) - 0.3, '\U0001F963', 'Staying full'),
                                                   (find(cs, 'enjoy') - 0.2, '\U0001F355', 'Eating off plan')],
                       find(cs, 'how', 60) - 0.25, B.T(72.35), RX, 590, w=372, band=(21, 24, 23, 255), fg=CREAM, write='click'))
    # locations
    t_ok = find(cs, 'make', 81)
    el.append(Tiles([(find(cs, 'work', 76) - 0.1, '\U0001F4BC', 'Work'), (find(cs, 'home', 77) - 0.1, '\U0001F3E0', 'Home'),
                     (find(cs, "mum's") - 0.1, '\U0001F469\U0001F3FF', "Mum's"), (find(cs, 'restaurant') - 0.1, '\U0001F37D️', 'Restaurant')],
                    t_ok, find(cs, 'i', 81.8) - 0.1, [(740, 440), (906, 440), (740, 632), (906, 632)]))
    # 20 years
    t20 = find(cs, '20', 82.5); t20b = find(cs, '20', 86)
    el.append(Counter(t20 - 0.1, t20b - 0.05, total + 1.0, RX + 10, 430))       # stays to the last frame (client)
    el.append(Strike(pill('\U0001F4CB', 'Following a diet', fs=34, h=80), find(cs, 'following', 84) - 0.1, find(cs, 'diet', 84.5) + 0.25,
                     pill('\U0001FAF6\U0001F3FF', 'Feeding yourself', fs=34, h=80, bg=OLIVE, fg=CREAM, outline=CREAM), find(cs, 'feeding') - 0.1,
                     total + 1.0, LEFT - 4, 640))                                   # stays to the last frame (client)
    return el

# ------------------------------------------------------------------ ASS: title + captions
TITLE = ["You shouldn't need", "a meal plan for", "the rest of your life"]
T_FS, T_TRACK, T_PADX, T_PADY = 66, -1.4, 34, 24
T_TOP = 872
CAP_LOW, CAP_CHEST = 1340, 1150
HL = ('a meal plan for', 'meal plan')         # highlighter: line 2, words "meal plan"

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
    x0, y0, bw, bh = g['x0'], g['y0'], g['bw'], g['bh']; cx, cy = x0 + bw / 2, y0 + bh / 2
    # 1. box unfolds from a thin vertical sliver at the centre (horizontal scale), shadow follows
    unfold = r'\fscx2\fscy100\t(0,340,0.6,\fscx100)'
    ev.append(f"Dialogue: 0,{ts(0.05)},{ts(end)},Box,,0,0,0,,{{\\an5\\pos({cx + 8},{cy + 16})\\p1\\bord0\\shad0\\1c&H000000&\\1a&H50&\\blur18{unfold}\\fad(120,300)}}{rrect(bw, bh, 22)}{{\\p0}}")
    ev.append(f"Dialogue: 1,{ts(0.05)},{ts(end)},Box,,0,0,0,,{{\\an5\\pos({cx},{cy})\\p1\\bord0\\shad0\\1c&HFFFFFF&{unfold}\\fad(120,300)}}{rrect(bw, bh, 22)}{{\\p0}}")
    # 2. highlighter swipes behind "meal plan" (between box and text)
    hx0, hy0, hx1, hy1 = g['hl']; pad = 10; hh = (hy1 - hy0) * 0.55
    hy_top = hy1 - hh + 6; ww = hx1 - hx0 + 2 * pad
    t_hl = 1.55; ms = lambda a: int(a * 1000)
    ev.append(f"Dialogue: 1,{ts(t_hl)},{ts(end)},Box,,0,0,0,,{{\\an7\\pos({hx0 - pad},{hy_top})\\p1\\bord0\\shad0\\1c&H7DE6FF&\\1a&H30&\\blur1"
              f"\\clip({hx0 - pad - 2},{hy_top - 4},{hx0 - pad - 1},{hy_top + hh + 4})\\t(0,{ms(0.42)},0.7,\\clip({hx0 - pad - 2},{hy_top - 4},{hx1 + pad + 2},{hy_top + hh + 4}))\\fad(0,300)}}"
              f"{rrect(ww, hh, 8)}{{\\p0}}")
    # 3. lines rise out of a mask, one after another
    full = '\\N'.join(TITLE); line_times = []
    for i, (by0, by1) in enumerate(g['bands']):
        a = 0.38 + i * 0.27; line_times.append(a)
        parts = [(l if j == i else '{\\alpha&HFF&}' + l + '{\\alpha&H00&}') for j, l in enumerate(TITLE)]
        clip = f"\\clip(0,{by0 - 14},{W},{by1 + 16})"
        ev.append(f"Dialogue: 2,{ts(a)},{ts(end)},Title,,0,0,0,,{{\\an8\\move({g['tx']},{g['ty'] + 64},{g['tx']},{g['ty']},0,380){clip}\\blur3\\t(0,300,\\blur0)\\fad(160,300)}}"
                  + '\\N'.join(parts))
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
        for i in range(len(c)):
            a = start if i == 0 else max(c[i]['s'] - 0.03, start)
            b = end_c if i == len(c) - 1 else max(c[i + 1]['s'] - 0.03, start)
            if b <= a: continue
            vis_t, hid = ' '.join(texts[:i + 1]), ' '.join(texts[i + 1:])
            for layer, style, al, off in ((3, 'CapSh', '&H78&', 3), (4, 'Cap', '&H00&', 0)):
                dy = 34 if (moved and y < timing[-2][3]) else -34
                pos = (f"\\move({540 + off},{y + off + dy},{540 + off},{y + off},0,260)\\fad(260,0)" if moved and i == 0 else f"\\pos({540 + off},{y + off})")
                ev.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{{\\an5{pos}\\alpha{al}{'\\blur6' if layer == 3 else ''}}}{vis_t}{{\\alpha&HFF&}}{' ' + hid if hid else ''}")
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
Style: Cap,Lora Medium,90,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,-1.6,0,1,0,0,5,0,0,0,1
Style: CapSh,Lora Medium,90,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,-1.6,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open('v3.ass', 'w').write(head + '\n'.join(ev) + '\n')
    json.dump(timing, open('timing_v3.json', 'w'))
    json.dump(dict(title=[x0, y0, x0 + bw, y0 + bh, end]), open('title_v3.json', 'w'))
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
               sparkle=(fade(S('2350', 0.0, 1.4)), -27))
    for t in line_times: place(lib['swipe'][0], t - 0.05, -31)
    place(lib['slide'][0], 0.02, -30); place(lib['pencil'][0], t_hl, -27)
    for e in els:
        for t, kind in e.sounds():
            sig, g = lib[kind]; place(sig, t, g)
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
    gain = db(-16) * db(-8 * speaking)
    n = min(len(m), len(gain)); m = m[:n] * gain[:n, None]
    fi, fo = int(0.8 * SR), int(1.5 * SR)
    m[:fi] *= np.linspace(0, 1, fi)[:, None]; m[-fo:] *= np.linspace(1, 0, fo)[:, None]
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
    sf = B.src_frames(); J = B.joins() if DISSOLVE else []; n = len(sf)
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
        for jo, h in J:
            if jo - h <= k < jo + h:
                w = ease_io((k - (jo - h) + 0.5) / (2 * h))
                f = f * (1 - w) + get(jo).astype(np.float32) * w if k < jo else get(jo - 1).astype(np.float32) * (1 - w) + f * w
                break
        for old in [x for x in cache if x < k - 6]: del cache[old]
        yield k, f.clip(0, 255).astype(np.uint8)

# ------------------------------------------------------------------ camera: slow push-in + subtle emphasis zooms (~10% of runtime)
ZOOM_AMT, ZOOM_RAMP = 0.07, 0.55
def zoom_windows(cs, total):
    return [(find(cs, 'massive') - 0.35, find_end(cs, 'two', 12) + 0.3),
            (find(cs, 'meal', 35) - 0.3, find_end(cs, 'that', 36.5) + 0.3),
            (find(cs, 'somewhere') - 0.3, find_end(cs, 'screwed') + 0.4),
            (find(cs, 'learn', 57) - 0.3, find_end(cs, 'works', 58) + 0.3),
            (find(cs, 'feeding') - 0.35, total + 1.0)]                    # last one holds into the end fade

def face_track():
    F = {int(k): v for k, v in json.load(open('faces_src.json')).items()}
    ks = np.array(sorted(k for k, v in F.items() if v[2] >= 230 and v[0] + v[2] / 2 < 620))
    cxy = np.array([(F[k][0] + F[k][2] / 2, F[k][1] + F[k][3] / 2) for k in ks])
    sf = B.src_frames()
    def at(k):                                                    # face centre (source pixels) at output frame k
        j = np.searchsorted(ks, sf[k]); j = min(max(j, 1), len(ks) - 1)
        return cxy[j - 1] if abs(ks[j - 1] - sf[k]) < abs(ks[j] - sf[k]) else cxy[j]
    return at

def camera(cs, total):
    wins = zoom_windows(cs, total); at = face_track(); nf = len(B.src_frames())
    centres = []
    for a, b in wins:                                             # one steady zoom centre per window (median face)
        ks = range(int(a * FPS), min(int(b * FPS), nf - 1))
        centres.append(np.median([at(k) for k in ks], axis=0))
    def M(i):
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + 0.06 * u
        M1 = np.array([[s, 0, CX - s * CX], [0, s, CY - s * CY], [0, 0, 1]], np.float64)
        t = i / FPS; z = 0.0; c = None
        for (a, b), cc in zip(wins, centres):
            e = ease_io(clamp((t - a) / ZOOM_RAMP)) * ease_io(clamp((b - t) / ZOOM_RAMP))
            if e > z: z, c = e, cc
        if z > 0:
            p = M1 @ np.array([c[0], c[1], 1.0]); k = 1 + ZOOM_AMT * z
            M2 = np.array([[k, 0, p[0] - k * p[0]], [0, k, p[1] - k * p[1]], [0, 0, 1]])
            M1 = M2 @ M1
        return np.float32(M1[:2])
    return M, wins

def plan():
    total = total_len(); cs = B.timeline(); els = elements(total, cs)
    busy = [(0, B.HOOK_END)]                      # client: captions stay on the chest during the (top-banner) brand moment
    line_times, t_hl, timing = ass(total, cs, busy)
    return total, cs, els, line_times, t_hl, timing

def render(out=OUT, frames_only=None):
    total, cs, els, line_times, t_hl, timing = plan()
    voice = voice_track()
    bed = sfx_bed(total, line_times, t_hl, els)[:len(voice)]
    music = music_bed(total, voice)
    n = len(voice); mix = np.zeros((n, 2), np.float32)
    mix += (voice + bed)[:, None]; mix[:min(n, len(music))] += music[:n]
    mix *= db(-1.7)                                   # mono voice in both channels; lands the master at -14 LUFS
    dc = int(0.02 * SR); mix[n - dc:] *= np.linspace(1, 0, dc)[:, None]   # client (v3): no fade-out, only a 20 ms declick on the last samples
    mix.astype(np.float32).tofile('mix3.f32'); np.save('sfx3.npy', bed); np.save('music3.npy', music); np.save('voice3.npy', voice)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', 'mix3.f32',
                            '-vf', f"eq=contrast=1.03:saturation=1.05,ass=v3.ass:fontsdir={FONTS},format=yuv420p",
                            '-af', 'alimiter=limit=0.82:attack=1:release=50:level=disabled',
                            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    cam, wins = camera(cs, total)
    print('zoom windows', [(round(a, 2), round(min(b, total), 2)) for a, b in wins], 'total', round(sum(min(b, total) - a for a, b in wins), 1), 's')
    for i, f in frames():
        f = cv2.warpAffine(f, cam(i), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        for e in els: e.render(f, t)
        enc.stdin.write(f.tobytes())
        if i % 300 == 0: print('frame', i, flush=True)
    enc.stdin.close(); enc.wait()

def stills(times, out='still'):
    """Preview frames with overlays + ASS burned in (quick look)."""
    total, cs, els, *_ = plan()
    sf = B.src_frames(); cap = cv2.VideoCapture(B.SRC); cam, _ = camera(cs, total)
    for t in times:
        k = int(round(t * FPS)); cap.set(cv2.CAP_PROP_POS_FRAMES, sf[k]); ok, f = cap.read()
        f = cv2.warpAffine(f, cam(k), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        for e in els: e.render(f, t)
        cv2.imwrite('_s.png', f)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '_s.png', '-vf', f"setpts=PTS+{t}/TB,ass=v3.ass:fontsdir={FONTS}", '-frames:v', '1', f'{out}_{t:05.2f}.jpg'])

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
