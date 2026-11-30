"""Video 1, v3.
Changes from v2: frozen-audio cut + splice repair at 0:18, white title box with black typewriter text (3 lines),
captions on the chest, Black Health Maxing brand reveal, dark-skin-tone emojis, Black Body Coach card,
better job/house/life pills, priorities list animation, HOT TAKE at the start, eat/train/lose weight pills,
sound effects on every element and a ducked music bed."""
import json, math, random, subprocess, collections, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import build as B
import build2 as V2

W, H, FPS, SR = 1080, 1920, 30, 48000
FONTS, SFX = V2.FONTS, V2.SFX
SRC, CUTFILE, OUT = '../raw/video1.mp4', 'cut3.mov', '../Joshua_Video1_v5_HD.mp4'
# (remove_from, remove_to, dissolve_frames): frozen audio at the end of "professionals", and the repeated line
CUTS = [(17.88, 18.07, 4), (66.66, 69.78, 8)]
random.seed(11)

# ------------------------------------------------------------------ timeline mapping
def mapt(t):
    out = t
    for a, b, _ in CUTS:
        if t >= b: out -= (b - a)
        elif t > a: out -= (t - a)
    return out
B.mapt = mapt
_onset = B.onset
def onset(t, floor=0.0):
    for a, b, _ in CUTS:
        if t >= b: floor = max(floor, b + 0.05) if t - b < 0.4 else floor
    return _onset(t, floor)
B.onset = onset

def make_cut():
    segs, t0 = [], 0.0
    for a, b, n in CUTS:
        x = n / FPS
        segs.append((t0, a, x)); t0 = b
    segs.append((t0, None, 0))
    fc, prev_v, prev_a, length = [], None, None, 0.0
    for i, (s, e, x) in enumerate(segs):
        xin = CUTS[i - 1][2] / FPS if i else 0          # dissolve into this segment
        vs, ve = s - xin / 2 if i else 0, (e + x / 2) if e is not None else None
        as_, ae = s - 0.01 if i else 0, (e + 0.01) if e is not None else None
        vt = f"trim=start={vs}" + (f":end={ve}" if ve else '')
        at = f"atrim=start={as_}" + (f":end={ae}" if ae else '')
        fc.append(f"[0:v]{vt},setpts=PTS-STARTPTS[v{i}]")
        fc.append(f"[0:a]{at},asetpts=PTS-STARTPTS[a{i}]")
        if i == 0:
            prev_v, prev_a, length = f"v{i}", f"a{i}", ve
        else:
            off = length - xin
            fc.append(f"[{prev_v}][v{i}]xfade=transition=fade:duration={xin}:offset={off}[vx{i}]")
            fc.append(f"[{prev_a}][a{i}]acrossfade=d=0.02:c1=tri:c2=tri[ax{i}]")
            prev_v, prev_a = f"vx{i}", f"ax{i}"
            length = off + ((ve - vs) if ve else 0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', ';'.join(fc), '-map', f'[{prev_v}]', '-map', f'[{prev_a}]',
                    '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-r', str(FPS), '-c:a', 'pcm_s16le', CUTFILE], check=True)

def duration(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout)

# ------------------------------------------------------------------ words / captions
def timeline():
    total = duration(CUTFILE)
    cs = V2.chunk23(B.words())
    for k, c in enumerate(cs):
        prev_end = cs[k - 1][-1]['e'] if k else 0.0
        c[0]['s'] = max(B.onset(c[0]['s'], prev_end), prev_end)
    return total, cs

def find(cs, word, after=0.0):
    for c in cs:
        for w in c:
            if B.clean(w['raw']).lower().strip('?') == word and mapt(w['s']) >= after:
                return mapt(w['s'])
    raise ValueError(word)

# ------------------------------------------------------------------ fonts & sprite helpers
EMO = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109, layout_engine=ImageFont.Layout.RAQM)
NUN = lambda s: ImageFont.truetype(f'{FONTS}/Nunito.ttf', s, layout_engine=ImageFont.Layout.RAQM)
TIN = lambda s: ImageFont.truetype(f'{FONTS}/Tinos.ttf', s, layout_engine=ImageFont.Layout.RAQM)
CREAM, OLIVE, INK, WHITE = (248, 248, 207, 255), (72, 67, 46, 255), (17, 17, 17, 255), (255, 255, 255, 255)

def emoji(s, size):
    c = Image.new('RGBA', (300, 160)); ImageDraw.Draw(c).text((10, 10), s, font=EMO, embedded_color=True)
    c = c.crop(c.getbbox()); k = size / c.height
    return c.resize((max(1, round(c.width * k)), size), Image.LANCZOS)

def shadow(img, blur=10, off=(0, 8), alpha=110, pad=36):
    base = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad))
    sh = Image.new('RGBA', base.size); a = img.split()[3].point(lambda v: v * alpha // 255)
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), a); sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base = Image.alpha_composite(base, sh); base.alpha_composite(img, (pad, pad)); return base

def pill(emo, text, h=88, fs=46, bg=WHITE, fg=INK, outline=None):
    f = NUN(fs); e = emoji(emo, int(h * 0.62)) if emo else None
    tw = int(f.getlength(text)); pad = int(h * 0.32); gap = 16 if e else 0
    w = pad + (e.width if e else 0) + gap + tw + pad
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=bg, outline=outline, width=5 if outline else 0)
    x = pad
    if e: c.alpha_composite(e, (x, (h - e.height) // 2)); x += e.width + gap
    d.text((x, h / 2), text, font=f, fill=fg, anchor='lm')
    return shadow(c, blur=12, off=(0, 8), alpha=90)

def outlined_word(text, fs, tilt=0):
    f = NUN(fs); w = int(f.getlength(text)) + 40
    c = Image.new('RGBA', (w, int(fs * 1.35))); d = ImageDraw.Draw(c)
    d.text((20, fs * 0.08), text, font=f, fill=CREAM, stroke_width=max(5, fs // 14), stroke_fill=OLIVE)
    c = c.crop(c.getbbox())
    if tilt: c = c.rotate(tilt, resample=Image.BICUBIC, expand=True)
    return shadow(c, blur=8, off=(3, 7), alpha=120)

def hot_take():
    f = NUN(96); c = Image.new('RGBA', (520, 460)); d = ImageDraw.Draw(c)
    for i, (word, y) in enumerate((('HOT', 150), ('TAKE', 250))):
        d.text((60 + i * 14, y), word, font=f, fill=CREAM, stroke_width=7, stroke_fill=OLIVE)
    c.alpha_composite(emoji('\U0001F336', 130).rotate(-20, resample=Image.BICUBIC, expand=True), (40, 0))
    c = c.crop(c.getbbox()).rotate(14, resample=Image.BICUBIC, expand=True)
    return shadow(c, blur=8, off=(3, 7), alpha=120)

def coach_card():
    """Polaroid-style card with the Black Body Coach photo Joshua supplied."""
    ph = Image.open('bbc_photo.png').convert('RGBA').resize((330, 330), Image.LANCZOS)
    w, h = 362, 420
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=14, fill=WHITE)
    m = Image.new('L', ph.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 329, 329), radius=8, fill=255); ph.putalpha(m)
    c.alpha_composite(ph, (16, 16))
    d.text((w / 2, h - 38), '@theblackbodycoach', font=NUN(28), fill=INK, anchor='mm')
    return shadow(c.rotate(-5, resample=Image.BICUBIC, expand=True), blur=14, off=(0, 10), alpha=120)

def coach_card_placeholder():
    """Stand-in for the Black Body Coach programme picture until the real image arrives."""
    w, h = 340, 400
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=18, fill=WHITE)
    d.rounded_rectangle((16, 16, w - 17, h - 92), radius=10, fill=(21, 24, 23, 255))
    e = emoji('\U0001F4AA\U0001F3FF', 120); c.alpha_composite(e, ((w - e.width) // 2, 58))
    d.text((w / 2, 232), 'THE BLACK', font=NUN(34), fill=CREAM, anchor='mm')
    d.text((w / 2, 270), 'BODY COACH', font=NUN(34), fill=CREAM, anchor='mm')
    d.text((w / 2, h - 50), 'the original programme', font=TIN(30), fill=INK, anchor='mm')
    return shadow(c.rotate(-5, resample=Image.BICUBIC, expand=True), blur=14, off=(0, 10), alpha=120)

def row(emo, text, w=360, h=78, hl=False):
    c = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=16, fill=(255, 235, 235, 255) if hl else WHITE,
                        outline=(214, 48, 49, 255) if hl else None, width=5 if hl else 0)
    e = emoji(emo, 46); c.alpha_composite(e, (20, (h - e.height) // 2))
    d.text((20 + e.width + 16, h / 2), text, font=NUN(38), fill=(190, 30, 30, 255) if hl else INK, anchor='lm')
    return shadow(c, blur=10, off=(0, 6), alpha=80, pad=24)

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

def draw(frame, bgr, al, cx, cy, sc=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.003 or sc <= 0.01: return
    h, w = bgr.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, sc); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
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
    """Diagonal light sweep across a sprite, u in 0..1."""
    h, w = bgr.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
    p = -0.3 * w + u * 1.8 * w
    band = np.clip(1 - np.abs(xx + 0.45 * yy - p) / 46, 0, 1)[..., None] * 0.8 * (al > 0.5)
    return bgr + (255 - bgr) * band

# ------------------------------------------------------------------ elements
class Pop:
    def __init__(self, img, t0, t1, cx, cy, sfx='pop', wobble=False):
        self.bgr, self.al = np_sprite(img); self.t0, self.t1, self.cx, self.cy, self.wob, self.sfx = t0, t1, cx, cy, wobble, sfx
        self.w, self.h = img.size
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1, self.wob)
        if s: draw(f, self.bgr, self.al, self.cx, self.cy + s[2], s[0], s[1], s[3])
    def boxes(self, t):
        return [(self.cx, self.cy, self.w * 0.55, self.h * 0.55)] if self.t0 <= t < self.t1 else []
    def sounds(self):
        return [(self.t0, self.sfx), (self.t1 - 0.16, 'out')]

class Stack:
    """Pills that pop in one by one, stacked, and leave together."""
    def __init__(self, items, t_end, left, y0, gap=98, sfx='pop', pad=36):
        # left-aligned: every pill's visible left edge sits at `left`, well clear of the face
        self.items = [(t, *np_sprite(img), img.size) for t, img in items]; self.t1, self.left, self.y0, self.gap, self.sfx, self.pad = t_end, left, y0, gap, sfx, pad
    def cx_of(self, size): return self.left - self.pad + size[0] / 2
    def render(self, f, t):
        for i, (t0, bgr, al, size) in enumerate(self.items):
            s = pop_state(t, t0, self.t1)
            if s: draw(f, bgr, al, self.cx_of(size), self.y0 + i * self.gap + s[2] * 0.5, s[0], s[1], -2 + i * 2)
    def boxes(self, t):
        return [(self.cx_of(sz), self.y0 + i * self.gap, sz[0] * 0.55, sz[1] * 0.55) for i, (t0, _, _, sz) in enumerate(self.items) if t0 <= t < self.t1]
    def sounds(self):
        return [(t0, self.sfx) for t0, *_ in self.items] + [(self.t1 - 0.16, 'out')]

class Brand:
    """BLACK / HEALTH / MAXING stamps in word by word, a light sweep, then a fist pops."""
    def __init__(self, t0, t1, cx, cy):
        self.t0, self.t1, self.cx, self.cy = t0, t1, cx, cy
        self.words = [np_sprite(outlined_word(w, 112, tilt=3 if i % 2 else -3)) for i, w in enumerate(('BLACK', 'HEALTH', 'MAXING'))]
        self.fist = np_sprite(shadow(emoji('✊\U0001F3FF', 120)))
        self.step, self.lh = 0.17, 112
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        out = clamp((self.t1 - t) / 0.22)
        sweep = (t - (self.t0 + 3 * self.step + 0.3)) / 0.55
        for i, (bgr, al) in enumerate(self.words):
            u = (t - self.t0 - i * self.step) / 0.24
            if u <= 0: continue
            sc = 1.9 - 0.9 * ease_out(clamp(u)); a = clamp(u * 2.5) * out
            if 0 < sweep < 1: bgr = shine(bgr, al, clamp(sweep - i * 0.12))
            draw(f, bgr, al, self.cx, self.cy + (i - 1) * self.lh, sc * (0.85 + 0.15 * out), a)
        uf = (t - self.t0 - 3 * self.step - 0.15) / 0.28
        if uf > 0:
            draw(f, *self.fist, self.cx + 205, self.cy - self.lh - 40, max(ease_back(clamp(uf)), 0.02) * (0.6 + 0.4 * out), clamp(uf * 3) * out,
                 6 * math.sin((t - self.t0) * 4))
    def boxes(self, t):
        return [(self.cx, self.cy, 330, 210)] if self.t0 <= t < self.t1 else []
    def sounds(self):
        s = [(self.t0 - 0.18, 'whoosh')] + [(self.t0 + i * self.step + 0.02, 'stamp') for i in range(3)]
        return s + [(self.t0 + 3 * self.step + 0.3, 'shine'), (self.t0 + 3 * self.step + 0.15, 'pop'), (self.t1 - 0.2, 'out')]

class Priorities:
    """List card: Health starts on top, the other priorities arrive, Health is pushed to the bottom, then flagged."""
    def __init__(self, t_card, t_rows, t_push0, t_push1, t_flag, t_end, cx, y0):
        self.head = np_sprite(pill(None, 'PRIORITIES', h=70, fs=36, bg=(21, 24, 23, 255), fg=CREAM))
        self.health, self.health_hl = np_sprite(row('❤️', 'Health')), np_sprite(row('❤️', 'Health', hl=True))
        self.rows = [np_sprite(row(e, txt)) for e, txt in (('\U0001F4BC', 'Promotion'), ('\U0001F3E1', 'New house'), ('\U0001F393', "Kids' future"))]
        self.t_card, self.t_rows, self.p0, self.p1, self.t_flag, self.t1, self.cx, self.y0 = t_card, t_rows, t_push0, t_push1, t_flag, t_end, cx, y0
        self.gap = 90
    def render(self, f, t):
        if not (self.t_card <= t < self.t1): return
        out = clamp((self.t1 - t) / 0.2); u = clamp((t - self.t_card) / 0.25)
        draw(f, *self.head, self.cx, self.y0 - 80, max(ease_back(u), 0.02) * (0.7 + 0.3 * out), clamp(u * 3) * out)
        m = ease_io(clamp((t - self.p0) / max(self.p1 - self.p0, 0.1)))     # 0 = health on top, 1 = at bottom
        n = len(self.rows)
        for i, (bgr, al) in enumerate(self.rows):
            if t < self.t_rows[i]: continue
            ui = clamp((t - self.t_rows[i]) / 0.25)
            y = self.y0 + (i + 1 - m) * self.gap
            draw(f, bgr, al, self.cx + 30 * (1 - ease_out(ui)), y, 1.0, clamp(ui * 2) * out)
        y = self.y0 + m * n * self.gap
        sway = 26 * math.sin(m * math.pi)                                   # Health slides out to the side as it is pushed down
        fl = clamp((t - self.t_flag) / 0.2)
        pulse = 1 + 0.06 * math.sin(clamp((t - self.t_flag) / 0.6) * math.pi * 3) if t > self.t_flag else 1
        draw(f, *self.health, self.cx + sway, y, pulse, (1 - fl) * clamp(u * 3) * out)
        if fl > 0: draw(f, *self.health_hl, self.cx + sway, y, pulse, fl * out)
    def boxes(self, t):
        return [(self.cx + 13, self.y0 + 100, 220, 270)] if self.t_card <= t < self.t1 else []
    def sounds(self):
        s = [(self.t_card, 'pop')] + [(t, 'click') for t in self.t_rows]
        return s + [(self.p0, 'slide'), (self.p1 - 0.05, 'click'), (self.t_flag, 'flag'), (self.t1 - 0.2, 'out')]

class Fire:
    """Flames rise from behind the chili on the HOT TAKE sticker from the moment it appears.
    Drawn before the sticker, so the pod sits in front and hides the flame bases."""
    def __init__(self, host):
        self.host = host; self.t0, self.t1 = host.t0 + 0.08, host.t1
        self.big = np_sprite(emoji('\U0001F525', 132)); self.small = np_sprite(emoji('\U0001F525', 96))
        b, a = host.bgr, host.al[..., 0]
        red = (b[..., 2] > 170) & (b[..., 1] < 90) & (b[..., 0] < 90) & (a > 0.8)
        ys, xs = np.nonzero(red); h, w = a.shape
        cx = xs.mean()
        top_at = lambda x: ys[np.abs(xs - x) < 6].min()                       # top edge of the pod at column x
        # big flame over the pod's middle, small one towards the tip; bases sit just under the top edge
        self.anchors = [(cx - w / 2 - 34, top_at(cx - 34) - h / 2 + 22, 96, 1.7, -6),
                        (cx - w / 2 + 14, top_at(cx + 14) - h / 2 + 26, 132, 0.0, 4)]
    def render(self, f, t):
        s = pop_state(t, self.host.t0, self.host.t1, True)
        if not s or t < self.t0: return
        sc, al, bob, rot = s; r = math.radians(-rot)
        u = clamp((t - self.t0) / 0.35); grow = max(ease_out(u), 0.02)
        for (dx, dy, size, ph, lean), spr in zip(self.anchors, (self.small, self.big)):
            fl = 1 + 0.06 * math.sin(t * 29 + ph) + 0.04 * math.sin(t * 17.3 + ph)
            bx = self.host.cx + (dx * math.cos(r) - dy * math.sin(r)) * sc       # flame base, follows the sticker wobble
            by = self.host.cy + bob + (dx * math.sin(r) + dy * math.cos(r)) * sc
            hgt = size * grow * fl * sc
            draw(f, *spr, bx, by - hgt * 0.42, grow * fl * sc, al * clamp(u * 3), rot + lean + 3 * math.sin(t * 7 + ph))
    def boxes(self, t): return []
    def sounds(self): return []

class Underline:
    """Subtle: a thin gold line draws itself under 'live longer', with a tiny sparkle at the end."""
    def __init__(self, t0, t1, x0, x1, y):
        self.t0, self.t1, self.x0, self.x1, self.y = t0, t1, x0, x1, y
        self.spark = np_sprite(emoji('\u2728', 46))
    def render(self, f, t):
        if not (self.t0 <= t < self.t1): return
        u = ease_out(clamp((t - self.t0) / 0.45)); out = clamp((self.t1 - t) / 0.2)
        x = int(self.x0 + (self.x1 - self.x0) * u)
        if x > self.x0 + 2:
            ov = f.copy(); cv2.line(ov, (self.x0, self.y), (x, self.y), (138, 196, 226), 7, cv2.LINE_AA)
            cv2.addWeighted(ov, 0.9 * out, f, 1 - 0.9 * out, 0, f)
        us = clamp((t - self.t0 - 0.4) / 0.25)
        if us > 0: draw(f, *self.spark, self.x1 + 30, self.y - 58, max(ease_back(us), 0.02) * (1 + 0.08 * math.sin(t * 12)), us * out, 15 * math.sin(t * 3))
    def boxes(self, t): return []
    def sounds(self): return [(self.t0 + 0.4, 'shine')]

class Baby:
    """A baby gently rocks in, with a small heart floating up."""
    def __init__(self, t0, t1, cx, cy):
        self.t0, self.t1, self.cx, self.cy = t0, t1, cx, cy
        self.baby, self.heart = np_sprite(shadow(emoji('\U0001F476\U0001F3FF', 190))), np_sprite(shadow(emoji('\U0001F90E', 64), blur=6, pad=18))
        self.w, self.h = 190 + 72, 190 + 72
    def render(self, f, t):
        s = pop_state(t, self.t0, self.t1)
        if not s: return
        sc, al, bob, _ = s; rock = 9 * math.sin((t - self.t0) * 2 * math.pi / 1.1)
        draw(f, *self.baby, self.cx, self.cy + bob, sc, al, rock)
        uh = (t - self.t0 - 0.25) / 1.0
        if 0 < uh < 1: draw(f, *self.heart, self.cx + 92 + 10 * math.sin(uh * 6), self.cy - 70 - 120 * uh, 0.7 + 0.3 * uh, al * math.sin(uh * math.pi))
    def boxes(self, t): return [(self.cx, self.cy, 130, 130)] if self.t0 <= t < self.t1 else []
    def sounds(self): return [(self.t0, 'pop'), (self.t0 + 0.3, 'shine'), (self.t1 - 0.16, 'out')]

class AILogos:
    """Claude, ChatGPT and Gemini as app-icon tiles popping in one after another, gently floating."""
    def __init__(self, t0, t1):
        self.t0, self.t1 = t0, t1; self.tiles = []
        for name, lab in (('claude', 'Claude'), ('chatgpt', 'ChatGPT'), ('gemini', 'Gemini')):
            tile = Image.new('RGBA', (150, 150)); d = ImageDraw.Draw(tile)
            d.rounded_rectangle((0, 0, 149, 149), radius=34, fill=WHITE)
            lg = Image.open(f'logo_{name}.png').convert('RGBA'); lg = lg.crop(lg.getbbox()); k = 98 / max(lg.size)
            lg = lg.resize((round(lg.width * k), round(lg.height * k)), Image.LANCZOS)
            tile.alpha_composite(lg, ((150 - lg.width) // 2, (150 - lg.height) // 2))
            card = Image.new('RGBA', (190, 204)); card.alpha_composite(tile, (20, 0))
            ImageDraw.Draw(card).text((95, 180), lab, font=NUN(30), fill=WHITE, stroke_width=4, stroke_fill=(20, 20, 20, 200), anchor='mm')
            self.tiles.append(np_sprite(shadow(card, blur=12, off=(0, 8), alpha=100, pad=28)))
        self.pos = [(712, 470), (872, 470), (792, 668)]
    def render(self, f, t):
        for i, ((bgr, al), (x, y)) in enumerate(zip(self.tiles, self.pos)):
            s = pop_state(t, self.t0 + i * 0.16, self.t1)
            if s: draw(f, bgr, al, x, y + 6 * math.sin((t - self.t0) * 3 + i * 2.1), s[0], s[1], 4 * math.sin((t - self.t0) * 2 + i))
    def boxes(self, t):
        return [(x, y, 123, 130) for x, y in self.pos] if self.t0 <= t < self.t1 else []
    def sounds(self):
        return [(self.t0 + i * 0.16, 'pop') for i in range(3)] + [(self.t1 - 0.16, 'out')]

RIGHT_X, RIGHT_Y = 800, 540

def elements(total, cs):
    el = []
    E = lambda s: shadow(emoji(s, 190))
    ht = Pop(hot_take(), 0.25, B.HOOK_END - 0.25, 830, 545, sfx='hot', wobble=True)
    el.append(Fire(ht)); el.append(ht)                         # flames drawn first: they sit behind the chili, from the start
    tb = find(cs, 'black', 6.0)
    t_muscle = find(cs, 'muscle')
    el.append(Brand(tb - 0.05, find(cs, 'build', 8.0) - 0.2, 540, 1060))                                                   # brand reveal on the chest
    t_card = find(cs, 'black', 11.0) - 0.15
    el.append(Pop(E('\U0001F4AA\U0001F3FF'), t_muscle - 0.05, min(find(cs, 'longer') + 0.6, t_card - 0.1), RIGHT_X, RIGHT_Y))   # 💪🏿
    el.append(Pop(coach_card(), t_card, find(cs, 'although') + 0.1, RIGHT_X, RIGHT_Y + 20, sfx='shutter'))   # Black Body Coach card
    el.append(Stack([(find(cs, 'job', 19) - 0.25, pill('\U0001F4BC', 'Better job')),
                     (find(cs, 'house', 19) - 0.25, pill('\U0001F3E1', 'Better house')),
                     (find(cs, 'life', 22) - 0.25, pill('\U0001FAF6\U0001F3FF', 'Better life'))],
                    find(cs, 'family', 20) + 0.7, 650, 410))
    el.append(Priorities(find(cs, 'getting', 28) - 0.1,
                         [find(cs, 'promotion', 28) - 0.05, find(cs, 'house', 30) - 0.05, find(cs, 'children', 31) - 0.05],
                         find(cs, 'pushed', 34), find(cs, 'list', 36) + 0.2, find(cs, 'health', 39), find(cs, 'health', 39) + 1.3,
                         RIGHT_X, 360))
    el.append(Baby(find(cs, 'play', 60) - 0.05, find(cs, 'grandchildren', 60) + 0.6, RIGHT_X, RIGHT_Y))            # 1:06 baby
    # 0:10: no animation on 'live longer' (removed on request)
    t_ai = find(cs, 'ai', 70)
    el.append(Stack([(find(cs, 'eat', 70) - 0.1, pill('\U0001F37D️', 'Eat')),
                     (find(cs, 'train', 70) - 0.1, pill('\U0001F3CB\U0001F3FF', 'Train')),
                     (find(cs, 'weight', 70) - 0.3, pill('⚖️', 'Lose weight'))],
                    t_ai - 0.12, 650, 410))
    el.append(AILogos(t_ai - 0.05, t_ai + 2.0))
    t_inv = find(cs, 'investment')
    el.append(Pop(E('\U0001F4C8'), t_inv - 0.05, min(t_inv + 1.6, total - 0.4), RIGHT_X, RIGHT_Y))
    return el

# ------------------------------------------------------------------ ASS: title box + captions
TITLE = ["What's the point of building", "a life you're not healthy", "enough to enjoy?"]
T_FS, T_TRACK, T_PADX, T_PADY, T_LH = 66, -1.4, 34, 26, 78
T_TOP = 866
CAP_LOW, CAP_CHEST = 1340, 1150

T_FS, T_PADX, T_PADY = 60, 30, 22        # smaller title; the box hugs the rendered text

def measure_title():
    """Render the full title with libass and measure its real ink box, so the white box fits it exactly."""
    hdr = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
           f"Style: T,Tinos,{T_FS},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,{T_TRACK},0,1,0,0,8,0,0,0,1\n\n[Events]\n"
           "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
           f"Dialogue: 0,0:00:00.00,0:00:01.00,T,,0,0,0,,{{\\an8\\pos(520,1000)}}" + '\\N'.join(TITLE) + "\n")
    open('title_measure.ass', 'w').write(hdr)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color=black:s={W}x{H}:d=0.1', '-vf', f'ass=title_measure.ass:fontsdir={FONTS}',
                          '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    g = np.frombuffer(raw, np.uint8).reshape(H, W); ys, xs = np.nonzero(g > 40)
    return xs.min(), ys.min(), xs.max(), ys.max()          # ink box when anchored top-centre at (520, 1000)

def title_geometry():
    ix0, iy0, ix1, iy1 = measure_title()
    bw, bh = int(ix1 - ix0 + 2 * T_PADX), int(iy1 - iy0 + 2 * T_PADY)
    x0 = int((ix0 + ix1) / 2 - bw / 2)
    text_y = 1000 + (T_TOP + T_PADY - iy0)                  # shift so the ink sits T_PADY below the box top
    return x0, T_TOP, bw, bh, int((ix0 + ix1) / 2), int(text_y)

def rrect(w, h, r):
    return (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")

def ass(total, cs, busy):
    ts = B.ts; ev = []
    x0, y0, bw, bh, tx, ty = title_geometry(); end = B.HOOK_END
    cx, cy = x0 + bw / 2, y0 + bh / 2
    pop = r'\fscx88\fscy88\t(0,180,\fscx100\fscy100)'
    ev.append(f"Dialogue: 0,{ts(0)},{ts(end)},Box,,0,0,0,,{{\\an5\\pos({cx + 8},{cy + 16})\\p1\\bord0\\shad0\\1c&H000000&\\1a&H50&\\blur18{pop}\\fad(0,300)}}{rrect(bw, bh, 22)}{{\\p0}}")
    ev.append(f"Dialogue: 1,{ts(0)},{ts(end)},Box,,0,0,0,,{{\\an5\\pos({cx},{cy})\\p1\\bord0\\shad0\\1c&HFFFFFF&{pop}\\fad(0,300)}}{rrect(bw, bh, 22)}{{\\p0}}")
    chars = list('\n'.join(TITLE)); vis = [i for i, ch in enumerate(chars) if ch != '\n']
    type_times = []; t_start, step = 0.30, 0.034
    for k, idx in enumerate(vis):
        a = t_start + k * step; b = t_start + (k + 1) * step if k + 1 < len(vis) else end
        shown = ''.join(chars[:idx + 1]).replace('\n', '\\N'); hidden = ''.join(chars[idx + 1:]).replace('\n', '\\N')
        fade = r'\fad(0,300)' if k + 1 == len(vis) else ''
        ev.append(f"Dialogue: 2,{ts(a)},{ts(b)},Title,,0,0,0,,{{\\an8\\pos({tx},{ty}){fade}}}{shown}{{\\alpha&HFF&}}{hidden}")
        if chars[idx] != ' ': type_times.append(a)
    timing = []
    for k, c in enumerate(cs):
        start = mapt(c[0]['s']) - 0.03; end_c = mapt(c[-1]['e']) + 0.25
        if k + 1 < len(cs):
            ns = mapt(cs[k + 1][0]['s']) - 0.03
            end_c = ns if ns - mapt(c[-1]['e']) < 0.6 else min(end_c, ns)
        end_c = min(end_c, total)
        texts = [B.clean(w['raw']) for w in c]
        y = CAP_LOW if any(a < end_c and start < b for a, b in busy) else CAP_CHEST
        moved = bool(timing) and timing[-1][3] != y
        timing.append((start, end_c, ' '.join(texts), y))
        for i in range(len(c)):
            a = start if i == 0 else mapt(c[i]['s']) - 0.03
            b = end_c if i == len(c) - 1 else mapt(c[i + 1]['s']) - 0.03
            if b <= a: continue
            vis_t, hid = ' '.join(texts[:i + 1]), ' '.join(texts[i + 1:])
            for layer, style, al, off in ((3, 'CapSh', '&H78&', 3), (4, 'Cap', '&H00&', 0)):
                pos = (f"\\move({520 + off},{y + off + 34},{520 + off},{y + off},0,260)\\fad(260,0)" if moved and i == 0 else f"\\pos({520 + off},{y + off})")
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
Style: Cap,Tinos,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,-1.6,0,1,0,0,5,0,0,0,1
Style: CapSh,Tinos,96,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,-1.6,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open('v5.ass', 'w').write(head + '\n'.join(ev) + '\n')
    json.dump(timing, open('timing_v5.json', 'w'))
    json.dump(dict(title=[x0, y0, x0 + bw, y0 + bh, end]), open('title_v5.json', 'w'))
    return type_times, timing

# ------------------------------------------------------------------ sound
def load(name, start=0.0, dur=None, stereo=False):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', name, '-ac', '2' if stereo else '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                     capture_output=True).stdout, dtype=np.float32).copy()
    if stereo: a = a.reshape(-1, 2)
    if dur: a = a[:int(dur * SR)]
    return a

def norm(a): return a / (np.abs(a).max() + 1e-9)
def db(x): return 10 ** (x / 20)

def sfx_bed(total, type_times, els):
    bed = np.zeros(int((total + 1) * SR), np.float32)
    def place(sig, t, g):
        i = int(max(t, 0) * SR); j = min(i + len(sig), len(bed))
        if i < len(bed): bed[i:j] += sig[:j - i] * db(g)
    S = lambda n, s=0.0, d=None: norm(load(f'{SFX}/{n}.mp3', s, d))
    lib = dict(pop=(S('3005'), -22), out=(S('3005') * 0.6, -31), click=(S('1117', 0.09), -22), stamp=(S('2364'), -21),
               shine=(S('2357'), -27), whoosh=(S('1490', 0.25, 0.7) * np.linspace(1, 0.2, int(0.7 * SR)), -27),
               shutter=(S('1133', 0.12), -21), slide=(S('1489', 0.25, 0.9) * np.linspace(1, 0.1, int(0.9 * SR)), -28),
               flag=(S('2356', 0.03), -21))
    keys = np.load(f'{SFX}/keys.npy'); last = -1
    for t in type_times:
        if t - last < 0.07: continue
        place(keys[random.randrange(len(keys))], t, -27 + random.uniform(-2.5, 2.5)); last = t
    for e in els:
        for t, kind in e.sounds():
            if kind == 'hot':
                place(lib['whoosh'][0], t - 0.22, -27); place(lib['flag'][0], t + 0.05, -21)
            else:
                sig, g = lib[kind]; place(sig, t, g)
    return bed

MUSIC = 'music_281.mp3'          # option B, 'Complicated' (chosen by the client)
def music_bed(total, voice):
    # tame the music where speech lives, set it well under the voice
    m = load_filtered(f'{SFX}/{MUSIC}', total + 0.5)
    env = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same')
    speaking = np.clip((20 * np.log10(env + 1e-9) + 50) / 15, 0, 1)            # 0 silent .. 1 talking
    speaking = np.convolve(speaking, np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same')
    gain = db(-16) * db(-8 * speaking)          # ~27 dB under the voice while he talks, ~19 dB under in pauses                                           # duck 5 dB under speech
    n = min(len(m), len(gain)); m = m[:n] * gain[:n, None]
    fi, fo = int(0.8 * SR), int(1.5 * SR)
    m[:fi] *= np.linspace(0, 1, fi)[:, None]; m[-fo:] *= np.linspace(1, 0, fo)[:, None]
    return m

def load_filtered(path, dur):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-t', str(dur), '-af',
                                      'highpass=f=70,equalizer=f=1800:t=q:w=1.0:g=-6,equalizer=f=3500:t=q:w=1.0:g=-5,loudnorm=I=-14:TP=-2',
                                      '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32)
    return a.reshape(-1, 2).copy()

def voice_track(total):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', CUTFILE, '-af', 'highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    v = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', CUTFILE, '-af',
        f"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
        '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32).copy()
    # splice before "whilst": soften the hard edges of the gap with short raised-cosine fades
    g0 = mapt(18.405); g1 = mapt(18.432); r_ = int(0.008 * SR)
    i0, i1 = int(g0 * SR), int(g1 * SR)
    v[i0 - r_:i0] *= np.cos(np.linspace(0, np.pi / 2, r_)) ** 2
    v[i0:i1] *= 0.0
    v[i1:i1 + r_] *= np.sin(np.linspace(0, np.pi / 2, r_)) ** 2
    return v

# ------------------------------------------------------------------ render
def frames_with_splice_blend(path, jj):
    """Yield (index, frame). Frames jj-1..jj+1 are a short weighted blend of their neighbours,
    which spreads the source splice over a few frames instead of one hard jump."""
    cap = cv2.VideoCapture(path); buf = collections.deque(); read = 0; j = 0
    wts = np.array([0.1, 0.22, 0.36, 0.22, 0.1])
    while True:
        ok, f = cap.read()
        if ok: buf.append(f); read += 1
        while buf and (j <= read - 3 or (not ok and j < read)):
            base = read - len(buf); k = j - base
            if abs(j - jj) <= 1 and k >= 2 and k + 2 < len(buf):
                fr = sum(w * buf[k + d].astype(np.float32) for w, d in zip(wts, range(-2, 3))).astype(np.uint8)
            else:
                fr = buf[k]
            yield j, fr; j += 1
            while buf and (read - len(buf)) < j - 2: buf.popleft()
        if not ok: break

def find_jump():
    cap = cv2.VideoCapture(CUTFILE); a = int(mapt(18.1) * FPS); cap.set(cv2.CAP_PROP_POS_FRAMES, a); prev = None; best = (0, 0)
    for j in range(a, a + 20):
        ok, f = cap.read(); g = cv2.cvtColor(cv2.resize(f, (270, 480)), cv2.COLOR_BGR2GRAY).astype(float)
        if prev is not None:
            d = np.abs(g - prev).mean()
            if d > best[0]: best = (d, j)
        prev = g
    return best[1], best[0]

def render():
    make_cut()
    total, cs = timeline()
    els = elements(total, cs)
    busy = [(0, B.HOOK_END)] + [(e.t0 - 0.2, e.t1) for e in els if isinstance(e, Brand)]
    type_times, timing = ass(total, cs, busy)
    voice = voice_track(total)
    bed = sfx_bed(total, type_times, els)[:len(voice)]
    music = music_bed(total, voice)
    n = len(voice); mix = np.zeros((n, 2), np.float32)
    mix += (voice + bed)[:, None]; mix[:min(n, len(music))] += music[:n]
    mix *= db(-2.6)                                   # mono voice in both channels reads 3 dB louder
    fo = int(0.35 * SR); mix[n - fo:] *= np.linspace(1, 0, fo)[:, None]
    mix.astype(np.float32).tofile('mix5.f32'); np.save('sfx5.npy', bed); np.save('music5.npy', music)
    j_jump, d = find_jump(); print('splice frame', j_jump, 'diff', round(d, 2))
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', 'mix5.f32',
                            '-vf', f"eq=contrast=1.03:saturation=1.05,ass=v5.ass:fontsdir={FONTS},fade=t=out:st={total - 0.35}:d=0.35,format=yuv420p",
                            '-af', 'alimiter=limit=0.82:attack=1:release=50:level=disabled',
                            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    nf = int(cv2.VideoCapture(CUTFILE).get(cv2.CAP_PROP_FRAME_COUNT))
    for i, f in frames_with_splice_blend(CUTFILE, j_jump):
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + 0.06 * u
        M = np.float32([[s, 0, B.CX - s * B.CX], [0, s, B.CY - s * B.CY]])
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        for e in els: e.render(f, t)
        enc.stdin.write(f.tobytes())
    enc.stdin.close(); enc.wait()
    boxes = {}
    for k in range(int(total * FPS)):
        t = k / FPS; boxes[k] = [b for e in els for b in e.boxes(t)]
    json.dump(dict(boxes=boxes, splice=j_jump), open('boxes_v5.json', 'w'))

if __name__ == '__main__':
    import sys
    if 'plan' in sys.argv:
        if 'cut' in sys.argv: make_cut()
        total, cs = timeline(); els = elements(total, cs)
        busy = [(0, B.HOOK_END)] + [(e.t0 - 0.2, e.t1) for e in els if isinstance(e, Brand)]
        ass(total, cs, busy)
        for e in els: print(type(e).__name__, [round(t, 2) for t, _ in e.sounds()][:6])
        print('total', round(total, 2))
    else:
        render()
