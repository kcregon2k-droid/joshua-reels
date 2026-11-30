"""Video 4 timing helpers: cut map, words (medium + verified fixes), onsets, 2-3 word captions."""
import json, re, subprocess, numpy as np
from PIL import ImageFont

FPS, W, H = 30, 1080, 1920
FONTS = '/home/user/joshua-reels/fonts'
SFX = '/home/user/joshua-reels/sfx'
SRC = '../raw/video4.mp4'
NSRC = 3081
# removed source frame ranges [a, b): first take of "I find it really interesting ... life." (redone in full),
# the restart "yet because you struggle," and the doubled "because of"
HEAD_TRIM = 6                                                   # user (v6 notes): drop the breath before "You're" (voice onset 0.24 s)
CUT_FRAMES = [(0, HEAD_TRIM, 0), (62, 200, 4), (904, 932, 4), (1196, 1214, 4)]   # (first removed, first kept, dissolve half-width)
AUDIO_SHIFT = {62: -0.5 / FPS, 904: -0.5 / FPS}                # audio cut half a frame earlier: both edges in silence
CUTS = [(a / FPS + AUDIO_SHIFT.get(a, 0), b / FPS + AUDIO_SHIFT.get(a, 0)) for a, b, _ in CUT_FRAMES]
# editor's hard splices in the source (frame-diff spikes, all verified by eye): first frame after each join
SPLICES = [463, 687, 758, 978, 1048, 1152, 1386, 1459, 1512, 1579, 1737, 1845, 1902, 1957, 2066, 2172, 2202, 2280,
           2404, 2456, 2569, 2682, 2776, 2847, 2961, 3020]     # 62/200, 904 and 1196 disappear into the cuts
HOOK_END = 7.10          # title fades out 6.80-7.10 s; captions rise to the chest from "and still" (7.10 s), user notes on v6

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
    return sorted(x for x in j if x[0] > 0)

FIX = {'black': 'Black', "i'm": "I'm", 'yep': 'yet', 'max': 'MAX', 'i': 'I'}

def words():
    d = json.load(open('v4_words_med.json'))
    out = []
    for s in d:
        for w in s['words']:
            raw = w['w'].strip(); st, en = w['s'], w['e']
            mid = (st + en) / 2
            if any(a < mid < b for a, b in CUTS): continue
            out.append({'raw': raw, 's': st, 'e': en})
    # brand is one word (client): "Black Health Maxing" -> "BlackHealthMaxxing" (start of Black, end of Maxing, keep punctuation)
    i = 0
    while i + 2 < len(out):
        a, b, c = (re.sub(r'[^a-z]', '', out[i + k]['raw'].lower()) for k in range(3))
        if (a, b, c) == ('black', 'health', 'maxing'):
            punct = re.sub(r'^.*?([.,!?]*)$', r'\1', out[i + 2]['raw'])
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
        _aud = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'cut4.wav', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'],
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
CAP_FS, CAP_SP = 84, -3          # Inter Tight Black (client's reference font for video 4), tight tracking
_CAPF = ImageFont.truetype(f'{FONTS}/InterTight.ttf', CAP_FS)
_asc, _desc = _CAPF.getmetrics()
CAP_ASS = 113    # measured: libass renders Inter Tight Black at ASS size 113 with the same ink width as PIL at 84 px (calibrated)
def wlen(t): return _CAPF.getlength(t) + CAP_SP * len(t)
CAP_GAP = 24                     # word gap (px) between individually placed caption words
def width(g):
    ws = [clean(w['raw']) for w in g]
    return sum(wlen(x) for x in ws) + CAP_GAP * (len(ws) - 1)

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

# forced phrase breaks after these words (output-time windows): keep "Black Health Maxing" together, "from here | from A to B", "off plan"
BREAK_AFTER = [('to', 11.1, 11.5), ('BlackHealthMaxxing', 11.2, 12.2), ('easy', 25.0, 25.6), ('do', 29.0, 29.6), ('true', 33.8, 34.4),
               ('successful', 36.4, 37.6), ('plan', 38.2, 38.9), ('upwards', 39.3, 40.2), ('work', 42.0, 42.6), ('out', 43.8, 44.5),
               ('school', 46.0, 46.6), ('yourself', 48.8, 49.4), ('men', 12.5, 13.1)]
BREAK_AFTER = [(w_, lo - HEAD_TRIM / FPS, hi - HEAD_TRIM / FPS) for w_, lo, hi in BREAK_AFTER]
def chunk23(ws):
    phrases, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w); nxt = ws[i + 1] if i + 1 < len(ws) else None
        forced = any(clean(w['raw']) == b and lo <= w['s'] <= hi for b, lo, hi in BREAK_AFTER)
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
