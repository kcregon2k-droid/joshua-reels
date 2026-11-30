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
                       find(cs, 'honest', 62) - 0.05, [(848, 440), (904, 640), (850, 840)]))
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
