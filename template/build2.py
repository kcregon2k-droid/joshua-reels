"""Video 1, v2: serif captions revealed word-by-word, typewriter title, emoji + HOT TAKE stickers, subtle SFX.
Reuses the verified cut / word timing pipeline from build.py."""
import json, subprocess, random, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import build as B

FONTS = '/home/user/joshua-reels/fonts'
SFX = '/home/user/joshua-reels/sfx'
W, H, FPS = B.W, B.H, B.FPS
OUT = '../Joshua_Video1_v2.mp4'
TITLE = ["What's the point", "of building a life", "you're not healthy", "enough to enjoy?"]
TITLE_X, TITLE_Y, TITLE_SIZE, LINE_H = 90, 848, 104, 108
TYPE_START, TYPE_STEP, TITLE_END = 0.20, 0.036, B.HOOK_END
CAP_Y = 1340
random.seed(7)


MAX_PX = 860          # usable caption width at y=1340 (clear of the frame edge and Instagram's right-hand buttons)
_CAPF = ImageFont.truetype(f'{FONTS}/Tinos.ttf', 96)

def width(g):
    t = ' '.join(B.clean(w['raw']) for w in g)
    return _CAPF.getlength(t) - 1.6 * (len(t) - 1)          # same tracking as the ASS style

def best_split(ph):
    """Split one phrase into lines of 2-3 words that fit; lone words only when unavoidable."""
    n = len(ph); INF = 1e9
    cost = [0.0] + [INF] * n; back = [0] * (n + 1)
    for j in range(1, n + 1):
        for k in (1, 2, 3):
            i = j - k
            if i < 0 or cost[i] >= INF: continue
            g = ph[i:j]
            if width(g) > MAX_PX and k > 1: continue
            c = cost[i] + {1: 100, 2: 1.2, 3: 1.0}[k]
            if c < cost[j]: cost[j], back[j] = c, k
    out, j = [], n
    while j > 0: out.append(ph[j - back[j]:j]); j -= back[j]
    return out[::-1]

def chunk23(ws):
    """2-3 words per caption. Break at punctuation and pauses, then split each phrase optimally."""
    import re as _re
    phrases, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w); nxt = ws[i + 1] if i + 1 < len(ws) else None
        if nxt is None or _re.search(r'[.,?!]$', w['raw']) or nxt['s'] - w['e'] > 0.3:
            phrases.append(cur); cur = []
    out = []
    for ph in phrases:
        for g in best_split(ph):
            # a lone word joins the previous line when spoken together and it still fits in 3 words
            if len(g) == 1 and out and len(out[-1]) < 3 and g[0]['s'] - out[-1][-1]['e'] < 0.35 and width(out[-1] + g) <= MAX_PX:
                out[-1] = out[-1] + g
            else:
                out.append(g)
    # a lone word left at a phrase start joins the following line if that one has room
    res = []
    i = 0
    while i < len(out):
        g = out[i]
        if len(g) == 1 and i + 1 < len(out) and len(out[i + 1]) < 3 and out[i + 1][0]['s'] - g[-1]['e'] < 0.35 and width(g + out[i + 1]) <= MAX_PX:
            res.append(g + out[i + 1]); i += 2
        else:
            res.append(g); i += 1
    return res

# ---------------------------------------------------------------- word timeline (final-video seconds)
def timeline():
    total = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'cut.mov'],
                                 capture_output=True, text=True).stdout)
    cs = chunk23(B.words())
    for k, c in enumerate(cs):
        prev_end = cs[k - 1][-1]['e'] if k else 0.0
        c[0]['s'] = max(B.onset(c[0]['s'], prev_end), prev_end)
    return total, cs

def find(cs, word, after=0.0):
    for c in cs:
        for w in c:
            if B.clean(w['raw']).lower().strip('?') == word and B.mapt(w['s']) >= after:
                return B.mapt(w['s'])
    raise ValueError(word)

# ---------------------------------------------------------------- ASS: title + captions
def ts(t): return B.ts(t)

def ass(total, cs):
    ev = []
    # typewriter title: reveal char by char, layout fixed (hidden chars are transparent)
    full = '\\N'.join(TITLE)
    chars = [ch for ch in '\n'.join(TITLE)]
    n_vis = [i for i, ch in enumerate(chars) if ch != '\n']
    type_times = []
    for k, idx in enumerate(n_vis):
        a = TYPE_START + k * TYPE_STEP
        b = TYPE_START + (k + 1) * TYPE_STEP if k + 1 < len(n_vis) else TITLE_END
        shown = ''.join(chars[:idx + 1]).replace('\n', '\\N')
        hidden = ''.join(chars[idx + 1:]).replace('\n', '\\N')
        fade = r'\fad(0,300)' if k + 1 == len(n_vis) else ''
        for layer, style in ((0, 'TitleSh'), (1, 'Title')):
            base = '&H70&' if layer == 0 else '&H00&'
            off = 4 if layer == 0 else 0
            ev.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{{\\an7\\pos({TITLE_X + off},{TITLE_Y + off}){fade}\\alpha{base}}}{shown}{{\\alpha&HFF&}}{hidden}")
        if chars[idx] != ' ': type_times.append(a)
    # captions: words appear exactly as they are spoken, whole line laid out from the first word
    timing = []
    for k, c in enumerate(cs):
        start = B.mapt(c[0]['s']) - 0.03
        end = B.mapt(c[-1]['e']) + 0.25
        if k + 1 < len(cs):
            ns = B.mapt(cs[k + 1][0]['s']) - 0.03
            end = ns if ns - B.mapt(c[-1]['e']) < 0.6 else min(end, ns)
        end = min(end, total)
        texts = [B.clean(w['raw']) for w in c]
        timing.append((start, end, ' '.join(texts), c[0]['s']))
        for i in range(len(c)):
            a = start if i == 0 else B.mapt(c[i]['s']) - 0.03
            b = end if i == len(c) - 1 else B.mapt(c[i + 1]['s']) - 0.03
            if b <= a: continue
            vis, hid = ' '.join(texts[:i + 1]), ' '.join(texts[i + 1:])
            for layer, style, al, off in ((0, 'CapSh', '&H78&', 3), (1, 'Cap', '&H00&', 0)):
                ev.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{{\\an5\\pos({520 + off},{CAP_Y + off})\\alpha{al}}}{vis}{{\\alpha&HFF&}}{' ' + hid if hid else ''}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Tinos,{TITLE_SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,-2.2,0,1,0,0,7,0,0,0,1
Style: TitleSh,Tinos,{TITLE_SIZE},&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,-2.2,0,1,0,0,7,0,0,0,1
Style: Cap,Tinos,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,-1.6,0,1,0,0,5,0,0,0,1
Style: CapSh,Tinos,96,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,-1.6,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # soft shadow: blur the shadow layers
    ev = [e.replace(',TitleSh,,0,0,0,,{', ',TitleSh,,0,0,0,,{\\blur7').replace(',CapSh,,0,0,0,,{', ',CapSh,,0,0,0,,{\\blur6') for e in ev]
    open('v2.ass', 'w').write(head + '\n'.join(ev) + '\n')
    json.dump(timing, open('timing_v2.json', 'w'))
    return type_times, timing

# ---------------------------------------------------------------- stickers
EMOJI = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)

def emoji_img(ch, size):
    c = Image.new('RGBA', (160, 160)); ImageDraw.Draw(c).text((10, 10), ch, font=EMOJI, embedded_color=True)
    c = c.crop(c.getbbox()); s = size / max(c.size)
    return c.resize((round(c.width * s), round(c.height * s)), Image.LANCZOS)

def with_shadow(img, blur=10, off=(0, 8), alpha=110):
    pad = 40
    base = Image.new('RGBA', (img.width + 2 * pad, img.height + 2 * pad))
    sh = Image.new('RGBA', base.size)
    a = img.split()[3].point(lambda v: v * alpha // 255)
    sh.paste((0, 0, 0, 255), (pad + off[0], pad + off[1]), a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    sh.putalpha(sh.split()[3])
    base = Image.alpha_composite(base, sh); base.alpha_composite(img, (pad, pad))
    return base

def hot_take():
    f = ImageFont.truetype(f'{FONTS}/Nunito.ttf', 96)
    c = Image.new('RGBA', (520, 460)); d = ImageDraw.Draw(c)
    fill, ink = (248, 248, 207, 255), (72, 67, 46, 255)
    for i, (word, y) in enumerate((('HOT', 150), ('TAKE', 250))):
        d.text((60 + i * 14, y), word, font=f, fill=fill, stroke_width=7, stroke_fill=ink)
    chili = emoji_img('\U0001F336', 130).rotate(-20, resample=Image.BICUBIC, expand=True)
    c.alpha_composite(chili, (40, 0))
    c = c.crop(c.getbbox()).rotate(14, resample=Image.BICUBIC, expand=True)
    return with_shadow(c, blur=8, off=(3, 7), alpha=120)

def pil2np(im):
    a = np.array(im).astype(np.float32)
    return a[..., :3][..., ::-1].copy(), a[..., 3:4] / 255.0   # BGR, alpha

def stickers(cs):
    s = []
    def add(img, t0, t1, cx, cy, kind='pop'):
        bgr, al = pil2np(img); s.append(dict(bgr=bgr, al=al, t0=t0, t1=t1, cx=cx, cy=cy, kind=kind))
    E = lambda ch: with_shadow(emoji_img(ch, 200))
    add(E('\U0001F4AA'), find(cs, 'muscle') - 0.05, find(cs, 'longer') + 0.6, 800, 560)          # 💪
    add(E('\U0001F3E1'), find(cs, 'house', 25) - 0.05, find(cs, 'house', 25) + 1.5, 800, 560)      # 🏡
    t = find(cs, 'because', 50)
    add(hot_take(), t - 0.10, find(cs, '65') + 0.9, 830, 545, 'hot')                               # 🌶 HOT TAKE
    add(E('\U0001F9F8'), find(cs, 'play', 60) - 0.05, find(cs, 'grandchildren', 60) + 0.45, 800, 560)  # 🧸
    add(E('\U0001F916'), find(cs, 'ai') - 0.05, find(cs, 'ai') + 1.6, 800, 560)                     # 🤖
    add(E('\U0001F4C8'), find(cs, 'investment') - 0.05, min(find(cs, 'investment') + 1.6, 90.2), 800, 560)  # 📈
    return s

def ease_back(u):
    c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (u - 1) ** 3 + c1 * (u - 1) ** 2

def sticker_state(st, t):
    if not (st['t0'] <= t < st['t1']): return None
    u_in = (t - st['t0']) / 0.28; u_out = (st['t1'] - t) / 0.16
    if u_in < 1: sc, al = max(ease_back(u_in), 0.02), min(1, u_in * 3)
    elif u_out < 1: sc, al = 0.6 + 0.4 * u_out, u_out
    else: sc, al = 1.0, 1.0
    bob = 5 * math.sin((t - st['t0']) * 2 * math.pi / 1.8)
    rot = (2.5 * math.sin((t - st['t0']) * 2 * math.pi / 2.4)) if st['kind'] == 'hot' else 0
    return sc, al, bob, rot

def composite(frame, st, state):
    sc, al, bob, rot = state
    h, w = st['bgr'].shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, sc)
    M[0, 2] += st['cx'] - w / 2; M[1, 2] += st['cy'] + bob - h / 2
    rgb = cv2.warpAffine(st['bgr'], M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    a = cv2.warpAffine(st['al'][..., 0], M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)[..., None] * al
    ys, xs = np.nonzero(a[..., 0] > 0.003)
    if len(ys) == 0: return frame
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    f = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (f * (1 - a[y0:y1, x0:x1]) + rgb[y0:y1, x0:x1] * a[y0:y1, x0:x1]).clip(0, 255).astype(np.uint8)
    return frame

# ---------------------------------------------------------------- sound design
SR = 48000
def load(name, start=0.0, dur=None):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', f'{SFX}/{name}.mp3', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                     capture_output=True).stdout, dtype=np.float32).copy()
    if dur: a = a[:int(dur * SR)]
    return a / (np.abs(a).max() + 1e-9)

def db(x): return 10 ** (x / 20)

def sound(total, type_times, sts):
    bed = np.zeros(int((total + 1) * SR), np.float32)
    def place(sig, t, gain_db):
        i = int(t * SR); j = min(i + len(sig), len(bed))
        if i < len(bed): bed[i:j] += sig[:j - i] * db(gain_db)
    keys = np.load(f'{SFX}/keys.npy'); last = -1
    for t in type_times:                                   # keystrokes, thinned to a natural typing rhythm
        if t - last < 0.07: continue
        place(keys[random.randrange(len(keys))], t, -27 + random.uniform(-2.5, 2.5)); last = t
    pop, dry, whoosh = load('3005'), load('2356', 0.03), load('1490', 0.25, 0.7)
    for st in sts:
        if st['kind'] == 'hot':
            place(whoosh * np.linspace(1, 0.2, len(whoosh)), st['t0'] - 0.22, -27)
            place(dry, st['t0'] + 0.05, -21)
        else:
            place(pop, st['t0'], -22)
        place(pop * 0.6, st['t1'] - 0.16, -30)             # softer pop on the way out
    return bed

def render():
    total, cs = timeline()
    type_times, timing = ass(total, cs)
    sts = stickers(cs)
    bed = sound(total, type_times, sts)
    # voice: same two-pass loudness as v1, then add the effects bed and a safety limiter
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'cut.mov', '-af', 'highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    voice = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'cut.mov', '-af',
        f"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
        '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32)
    mix = voice + bed[:len(voice)]
    n = len(mix); fo = int(0.35 * SR); mix[n - fo:] *= np.linspace(1, 0, fo)
    mix.astype(np.float32).tofile('mix.f32')
    np.save('sfx_bed.npy', bed[:len(voice)])
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', 'mix.f32',
                            '-vf', f"eq=contrast=1.03:saturation=1.05,ass=v2.ass:fontsdir={FONTS},fade=t=out:st={total - 0.35}:d=0.35,format=yuv420p",
                            '-af', 'alimiter=limit=0.89:attack=1:release=50,aformat=channel_layouts=stereo',
                            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture('cut.mov'); nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        u = i / max(nf - 1, 1); u = u * u * (3 - 2 * u); s = 1.0 + 0.06 * u
        M = np.float32([[s, 0, B.CX - s * B.CX], [0, s, B.CY - s * B.CY]])
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        for st in sts:
            stt = sticker_state(st, t)
            if stt: f = composite(f, st, stt)
        enc.stdin.write(f.tobytes()); i += 1
    enc.stdin.close(); enc.wait()
    json.dump([dict(t0=s['t0'], t1=s['t1'], cx=s['cx'], cy=s['cy'], w=s['bgr'].shape[1], h=s['bgr'].shape[0], kind=s['kind']) for s in sts],
              open('stickers.json', 'w'), indent=1)

if __name__ == '__main__':
    import sys
    if 'preview' in sys.argv:
        total, cs = timeline(); ass(total, cs); sts = stickers(cs)
        for s in sts: print(s['kind'], round(s['t0'], 2), round(s['t1'], 2), s['bgr'].shape[:2])
        json.dump([dict(t0=s['t0'], t1=s['t1']) for s in sts], open('stickers_preview.json', 'w'))
    else:
        render()
