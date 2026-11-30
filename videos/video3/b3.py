"""Video 3 timing helpers: cut map, words (medium + verified fixes), onsets, 2-3 word captions."""
import json, re, subprocess, numpy as np
from PIL import ImageFont

FPS, W, H = 30, 1080, 1920
FONTS = '/home/user/joshua-reels/fonts'
SFX = '/home/user/joshua-reels/sfx'
SRC = '../raw/video3.mp4'
NSRC = 2922
# removed source frame ranges [a, b): repeated take of "These are things ... restaurant", false start "the next year,"
CUT_FRAMES = [(1336, 1357, 4), (2175, 2377, 4), (2659, 2709, 4)]   # v5: + 'from here' stumble (drive [from here] from A to B)          # (first removed, first kept, dissolve half-width)
AUDIO_SHIFT = {1336: -0.01, 2659: -0.5 / FPS}                          # audio cut half a frame earlier: lands in silence
CUTS = [(a / FPS + AUDIO_SHIFT.get(a, 0), b / FPS + AUDIO_SHIFT.get(a, 0)) for a, b, _ in CUT_FRAMES]
# editor's hard splices in the source (frame-diff spikes, all verified by eye): first frame after each join
SPLICES = [174, 334, 388, 475, 558, 606, 715, 806, 961, 992, 1054, 1116, 1227, 1549, 1619, 1712, 1810, 1863,
           1925, 2036, 2605, 2817]                 # 2175/2377 and 2659/2709 disappear into the cuts
HOOK_END = 5.72

def mapt(t):
    out = t
    for a, b in CUTS:
        if t >= b: out -= (b - a)
        elif t > a: out -= (t - a)
    return out

def src_frames():
    """Output frame k -> source frame number."""
    rm = set()
    for a, b, _ in CUT_FRAMES: rm.update(range(a, b))
    return [i for i in range(NSRC) if i not in rm]

def joins():
    """Output-frame indices where a dissolve is centred, with half-width (frames)."""
    sf = src_frames(); pos = {s: k for k, s in enumerate(sf)}
    j = [(pos[s], 3) for s in SPLICES] + [(pos[b], h) for a, b, h in CUT_FRAMES]
    return sorted(j)

FIX = {'black': 'Black'}

def words():
    d = json.load(open('v3_words_med.json'))
    out = []
    for s in d:
        for w in s['words']:
            raw = w['w'].strip(); st, en = w['s'], w['e']
            mid = (st + en) / 2
            if any(a < mid < b for a, b in CUTS): continue
            if raw == 'finish' and abs(st - 28.50) < 0.05:          # medium dropped "you" (large-v3 hears it)
                out.append({'raw': 'you', 's': 28.36, 'e': 28.50}); st = 28.52
            if raw == "they're" and abs(st - 56.24) < 0.05:         # medium dropped "when" (large-v3 hears it)
                out[-1]['e'] = 56.10; out.append({'raw': 'when', 's': 56.10, 'e': 56.26}); st = 56.28
            out.append({'raw': raw, 's': st, 'e': en})
    # client: the brand is one word, "BlackHealthMaxxing" (spoken "Black Health Maxing" becomes one caption token)
    i = 0
    while i + 2 < len(out):
        if [clean(x['raw']).lower() for x in out[i:i + 3]] == ['black', 'health', 'maxing']:
            punct = re.sub(r'^.*?([.,?!]*)$', r'\1', out[i + 2]['raw'])
            out[i:i + 3] = [{'raw': 'BlackHealthMaxxing' + punct, 's': out[i]['s'], 'e': out[i + 2]['e']}]
        i += 1
    # into output time
    for w in out: w['s'], w['e'] = mapt(w['s']), mapt(w['e'])
    return out

def clean(t):
    t = re.sub(r'[.,!]+$', '', t)
    return FIX.get(t.lower(), t)

def ts(t):
    t = max(t, 0); cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

_aud = None
def audio16():
    global _aud
    if _aud is None:
        _aud = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'cut3.wav', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
                                            capture_output=True).stdout, np.float32)
    return _aud

def db(t, hop=0.02):
    a = audio16(); x = a[int(t * 16000):int((t + hop) * 16000)]
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9) if len(x) else -99

def onset(t, floor=0.0):
    """Earliest voiced 20 ms frame within 0.25 s before / 0.2 s after the model's time, never inside the previous word."""
    u = max(floor + 0.04, t - 0.25)
    while u <= t + 0.2:
        if db(u) > -40: return u
        u += 0.02
    return t

MAX_PX = 860
_CAPF = ImageFont.truetype(f'{FONTS}/Lora-Medium.ttf', 90)        # v2: captions in Lora Medium
def width(g):
    t = ' '.join(clean(w['raw']) for w in g)
    return _CAPF.getlength(t) - 1.6 * (len(t) - 1)

def best_split(ph):
    n = len(ph); INF = 1e9
    cost = [0.0] + [INF] * n; back = [0] * (n + 1)
    for j in range(1, n + 1):
        for k in (1, 2, 3):
            i = j - k
            if i < 0 or cost[i] >= INF: continue
            if width(ph[i:j]) > MAX_PX and k > 1: continue
            c = cost[i] + {1: 100, 2: 1.2, 3: 1.0}[k]
            if c < cost[j]: cost[j], back[j] = c, k
    out, j = [], n
    while j > 0: out.append(ph[j - back[j]:j]); j -= back[j]
    return out[::-1]

V5_SHIFT = (44.52, 0.70)            # v5 cut: output times after 44.52 s moved 0.70 s earlier
def T(x):
    """Map an output time written for v1-v4 to the v5 timeline."""
    return x - V5_SHIFT[1] if x > V5_SHIFT[0] + 0.1 else x
# forced phrase breaks after these words (output-time windows): keep "Black Health Maxing" together, "from here | from A to B", "off plan"
BREAK_AFTER = [('of', 6.5, 7.4), ('BlackHealthMaxxing', 7.0, 8.3), ('help', 8.2, 8.9), ('here', 44.6, 45.6), ('eating', 68.5, 69.8), ('women', 8.8, 9.6), ('B', 45.6, 46.4), ('plan', 69.2, 69.9), ('feeling', 69.9, 70.9)]
def chunk23(ws):
    phrases, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w); nxt = ws[i + 1] if i + 1 < len(ws) else None
        forced = any(clean(w['raw']) == b and T(lo) <= w['s'] <= T(hi) for b, lo, hi in BREAK_AFTER)
        if nxt is None or forced or re.search(r'[.,?!]$', w['raw']) or nxt['s'] - w['e'] > 0.3:
            phrases.append(cur); cur = []
    out = []
    for ph in phrases:
        for g in best_split(ph):
            if len(g) == 1 and out and len(out[-1]) < 3 and g[0]['s'] - out[-1][-1]['e'] < 0.35 and width(out[-1] + g) <= MAX_PX:
                out[-1] = out[-1] + g
            else: out.append(g)
    res, i = [], 0
    while i < len(out):
        g = out[i]
        if len(g) == 1 and i + 1 < len(out) and len(out[i + 1]) < 3 and out[i + 1][0]['s'] - g[-1]['e'] < 0.35 and width(g + out[i + 1]) <= MAX_PX:
            res.append(g + out[i + 1]); i += 2
        else: res.append(g); i += 1
    return res

def timeline():
    cs = chunk23(words())
    for k, c in enumerate(cs):
        prev_end = cs[k - 1][-1]['e'] if k else 0.0
        c[0]['s'] = max(onset(c[0]['s'], prev_end), prev_end)
    return cs
