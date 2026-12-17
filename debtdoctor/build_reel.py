"""Debt Doctor reel renderer.

Turns a two-up podcast recording (host left / guest right, with occasional solo views) into a 9:16 reel
matching the client reference: full-frame punch-ins alternating with a stacked split (talker top, listener
bottom, 15 px white seam), speaker-coloured 2-3 word captions (host white, guest gold) that swap instantly,
listener reactions in a regular weight over the bottom panel, top-left logo, white hook pill that blurs out,
stock cutaways cut straight in/out, an RGB-split glitch into the client's own end card. No music, no SFX.

Usage: build_reel.py CONFIG.json OUT.mp4 [--height 640|1920] [--qc QC.json]
All geometry is authored at 1080x1920 and scaled.
"""
import json, sys, subprocess, math, os, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lib'))
from text import text_layer

ap = argparse.ArgumentParser()
ap.add_argument('config'); ap.add_argument('out')
ap.add_argument('--height', type=int, default=640)
ap.add_argument('--qc', default=None)
ap.add_argument('--frames', default=None, help='debug: comma list of output times to dump as PNG instead of encoding')
args = ap.parse_args()
C = json.load(open(args.config))
ROOT = C.get('root', '/home/user/joshua-reels')
P = lambda p: p if p.startswith('/') else os.path.join(ROOT, p)

FPS = C.get('fps', 24)
OH = args.height; OW = OH * 9 // 16
S = OW / 1080.0                                  # scale from 1080 design units
SRC = P(C['src'])
SW, SH = 1920, 1080

# ---------------- design constants (1080x1920 units, measured from the reference) ----------------
SEAM_Y0, SEAM_Y1 = 900, 915
CAP_SIZE = 99; CAP_TRACK = -0.04
CAP_TOP = dict({'split': 799, 'full': 1318, 'cut': 1318}, **C.get('cap_top', {}))   # per-clip override (camera geometry)
REACT_TOP = 1552
LOGO_BOX = tuple(C.get('logo_box', (105, 161, 159)))   # x, y, height (per-clip nudge allowed)
GOLD = tuple(int(C.get('guest_color', '#FBBC47')[i:i+2], 16) for i in (1, 3, 5))
WHITE = (255, 255, 255)
COLOR = {'guest': GOLD, 'host': WHITE}
PILL = dict(size=57, h=105, pad=26, radius=16, gap=97)   # pill centre sits 97 px above the caption cap-top

# ---------------- edit list ----------------
def fr(t):  # source time -> nearest frame index
    return int(round(t * FPS))
segs = [(fr(a), fr(b)) for a, b in C['segments']]
out_src = []                                     # output frame -> source frame index
for a, b in segs:
    out_src += list(range(a, b))
N_MAIN = len(out_src)
src_to_out = {s: i for i, s in enumerate(out_src)}
def src_t_to_out_t(t):
    """map a source time to output time (seconds), None if trimmed."""
    acc = 0.0
    for a, b in segs:
        if a / FPS - 1e-6 <= t <= b / FPS + 1e-6:
            return acc + (t - a / FPS)
        acc += (b - a) / FPS
    return None

# layout sections in source time -> per output frame
layout = C['layout']
def section_for(sf):
    # compare on the frame grid: a 'from' typed as 1028.667 must still own frame 24688 (= 1028.6667 s)
    for i, L in enumerate(layout):
        if fr(L['from']) <= sf < fr(L['to']):
            return i
    raise ValueError(f'source frame {sf} ({sf / FPS:.3f} s) is in no layout section')
out_sec = [section_for(s) for s in out_src]
# output start time of each section
sec_out_start = {}
for i, s in enumerate(out_sec):
    sec_out_start.setdefault(s, i / FPS)

# ---------------- face scan (precomputed) ----------------
scan = json.load(open(P(C['scan'])))
def classify(f):
    g = cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32)
    c = g.shape[1] // 2
    seam = np.abs(g[:, c] - g[:, c - 1]).mean()
    near = np.abs(np.diff(g[:, c - 20:c - 2], axis=1)).mean()
    return 'G' if seam > 3 * max(near, 1) else 's'
def scan_view(x):
    return 'G' if x['seam'] > 3 * max(x['near'], 1) else 's'
SOLO_WHO = C.get('solo_who', 'guest')
def faces_of(x, who):
    v = scan_view(x)
    fs = x['faces']
    if v == 'G':
        fs = [f for f in fs if (f[0] + f[2] / 2 > 960) == (who == 'guest') and f[2] > 150]
    else:
        if who != SOLO_WHO: return []
        fs = [f for f in fs if f[2] > 150]
    if not fs: return []
    return [max(fs, key=lambda f: f[2])]
face_cache = {}
TILE_OFF = C.get('tile_offset', 480)          # gallery tile = centre 960 px of the speaker's own camera (measured)
def cam_shift(who, view):
    """frame_x = cam_x + shift"""
    if view == 'G':
        return 960 - TILE_OFF if who == 'guest' else -TILE_OFF
    return 0
def views_in(sec):
    L = layout[sec]
    return {scan_view(x) for x in scan if L['from'] <= x['t'] <= L['to']}
def borrowed(sec, who):
    """split sections whose source is a solo view can take the LISTENER panel from another gallery span
    ('bottom_from': source time). Returns that span (t0, t1) when it applies to `who`, else None."""
    L = layout[sec]
    if L['mode'] != 'split' or L.get('bottom_from') is None or who == L['top']: return None
    n = sum(1 for s in out_sec if s == sec)
    return (L['bottom_from'], L['bottom_from'] + n / FPS)
def face_for(sec, who):
    """median face (cx, cy, size) in the speaker's CAMERA coordinates over the whole section (both views)."""
    k = (sec, who)
    if k in face_cache: return face_cache[k]
    L = layout[sec]
    if borrowed(sec, who): L = {'from': borrowed(sec, who)[0], 'to': borrowed(sec, who)[1]}
    def collect(a, b):
        pts = []
        for x in scan:
            if a <= x['t'] <= b:
                v = scan_view(x)
                for f in faces_of(x, who):
                    pts.append((f[0] + f[2] / 2 - cam_shift(who, v), f[1] + f[3] / 2, f[2]))
        return pts
    pts = collect(L['from'] - 0.3, L['to'] + 0.3) or collect(L['from'] - 5, L['to'] + 5) or collect(-1e9, 1e9)
    a = np.array(pts)
    face_cache[k] = tuple(np.median(a, axis=0))
    return face_cache[k]
def cam_region(sec, who):
    if borrowed(sec, who): return (TILE_OFF, 0, TILE_OFF + 960, 1080)
    vs = views_in(sec)
    if 'G' in vs:   # must stay inside the part of the camera that the gallery tile shows
        return (TILE_OFF, 0, TILE_OFF + 960, 1080)
    return (0, 0, 1920, 1080)

def crop_rect(face, reg, aspect, face_frac, face_y, dx=0.0):
    """aspect = w/h of the panel; dx shifts the face right (+) by that fraction of the panel width.
    Returns (x0,y0,w,h) in camera pixels."""
    cx, cy, fs = face
    rx0, ry0, rx1, ry1 = reg
    h = fs / face_frac
    h = min(h, ry1 - ry0, (rx1 - rx0) / aspect)
    w = h * aspect
    x0 = min(max(cx - w / 2 - dx * w, rx0), rx1 - w)
    y0 = min(max(cy - face_y * h, ry0), ry1 - h)
    return (x0, y0, w, h)
def to_frame(rect, who, view):
    x0, y0, w, h = rect
    return (x0 + cam_shift(who, view), y0, w, h)

def crop_resize(frame, rect, W, H):
    x0, y0, w, h = rect
    # sub-pixel accurate crop + resize via affine warp
    M = np.array([[W / w, 0, -x0 * W / w], [0, H / h, -y0 * H / h]], np.float32)
    return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_AREA if W < w else cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)

# ---------------- stock cutaways ----------------
class Stock:
    def __init__(self, path, ss, dur, cx):
        self.cx = cx
        info = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries',
                               'stream=width,height', '-of', 'csv=p=0', P(path)], capture_output=True, text=True).stdout.split(',')
        w, h = int(info[0]), int(info[1])
        cw = h * 9 / 16
        x0 = min(max(cx * w - cw / 2, 0), w - cw)
        vf = f'fps={FPS},crop={int(cw)}:{h}:{int(x0)}:0,scale={OW}:{OH}:flags=lanczos'
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(ss), '-t', str(dur + 0.5), '-i', P(path), '-vf', vf,
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        self.frames = np.frombuffer(raw, np.uint8).reshape(-1, OH, OW, 3)
    def get(self, k):
        return self.frames[min(k, len(self.frames) - 1)]
stocks = {}
for i, L in enumerate(layout):
    if L['mode'] == 'cut':
        n = sum(1 for s in out_sec if s == i)
        stocks[i] = Stock(L['clip'], L.get('ss', 0), n / FPS, L.get('cx', 0.5))

# ---------------- words, speakers, captions ----------------
words = [w for w in json.load(open(P(C['words']))) if C['segments'][0][0] - 0.5 <= w['s'] <= C['segments'][-1][1] + 0.5]
for fix in C.get('word_fixes', []):           # [src_time, old, new]
    for w in words:
        if abs(w['s'] - fix[0]) < 0.08 and w['w'] == fix[1]:
            w['w'] = fix[2]
def speaker_at(t):
    for a, b, who in C.get('speaker_overrides', []):
        if a <= t < b: return who
    return C.get('default_speaker', 'guest')
DROP = {'um', 'uh', 'um,', 'uh,', 'erm'}

# voice onset envelope (10 ms) for snapping caption starts
def envelope():
    a0 = C['segments'][0][0] - 1; a1 = C['segments'][-1][1] + 1
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a0), '-t', str(a1 - a0), '-i', SRC, '-vn', '-ac', '1',
                          '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(x) // 160
    e = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-6)
    return a0, e
ENV0, ENV = envelope()
def onset(t, prev_end=None):
    """Caption start for a word aligned at t. If a real pause (a run of >= 120 ms below -50 dB) ends within the
    0.4 s before t (and after the previous word), the caption starts at the voice onset after that pause (first
    10 ms frame above -42 dB), even when a short in-word dip sits between the onset and t."""
    i = int((t - ENV0) * 100)
    lo = max(0, i - 40, int((prev_end - ENV0) * 100) if prev_end is not None else 0)
    q = ENV[lo:i + 15] < -50
    runs, j = [], 0
    while j < len(q):
        if q[j]:
            k0 = j
            while j < len(q) and q[j]: j += 1
            runs.append((k0, j))
        else: j += 1
    runs = [r for r in runs if r[1] - r[0] >= 12]
    if runs:
        k = lo + runs[-1][1]
        while k < len(ENV) and ENV[k] < -42: k += 1
        if k <= i + 15: return ENV0 + k / 100
    return onset_old(t)
def onset_old(t):
    i = int((t - ENV0) * 100)
    lo = max(0, i - 40)
    seg = ENV[lo:i + 15]
    quiet = np.where(seg < -50)[0]
    if ENV[i:i + 3].max() < -50:      # aligned start still lies in silence: snap forward to the real onset (<= 0.4 s)
        k = i
        while k < min(len(ENV), i + 40) and ENV[k] < -42: k += 1
        if k < i + 40: return ENV0 + k / 100
    if len(quiet) < 12: return t
    k = quiet[-1] + 1
    # require the quiet stretch to be continuous for >= 12 frames ending at k
    run = 0
    for j in range(k - 1, -1, -1):
        if seg[j] < -50: run += 1
        else: break
    if run < 12: return t
    while k < len(seg) and seg[k] < -42: k += 1
    return ENV0 + (lo + k) / 100

def clean(w):
    s = w.strip()
    s = s.strip('.,?!;:"')
    return s
chunks = []
cur = None
cut_points = [b / FPS for a, b in segs[:-1]]
for w in words:
    txt = clean(w['w'])
    if not txt or txt.lower().strip(',') in DROP or w['w'].lower() in DROP: continue
    who = speaker_at(w['s'])
    if src_t_to_out_t(w['s']) is None: continue
    brk = (cur is None or cur['who'] != who or len(cur['words']) >= 3
           or len(cur['text']) + 1 + len(txt) > 15
           or w['s'] - cur['end'] > C.get('cap_gap', 0.30)
           or txt.lower() == clean(cur['words'][-1]['w']).lower()      # a repeat/stutter starts its own caption
           or cur['punct']
           or any(cur['end'] <= c <= w['s'] for c in cut_points))
    if brk:
        # avoid orphan single word: if previous chunk is one short word and same speaker & close, merge
        cur = {'who': who, 'words': [], 'text': '', 'start': w['s'], 'end': w['e'], 'punct': False}
        chunks.append(cur)
    cur['words'].append(w)
    cur['text'] = (cur['text'] + ' ' + txt).strip()
    cur['end'] = w['e']
    cur['punct'] = w['w'].rstrip()[-1:] in '.?!' or (w['w'].rstrip()[-1:] == ',' and len(cur['words']) >= 2)
# merge a chunk that would flash (< 0.3 s before the next word) into its neighbour when it still fits
merged = []
for c in chunks:
    if merged:
        p = merged[-1]
        tight = c['start'] - p['words'][0]['s'] < 0.42 and len(p['words']) == 1
        fits = len(p['words']) + len(c['words']) <= 3 and len(p['text']) + 1 + len(c['text']) <= 16
        sentence_end = p['words'][-1]['w'].rstrip()[-1:] in '.?!'
        if p['who'] == c['who'] and tight and fits and not sentence_end and not any(p['end'] <= x <= c['start'] for x in cut_points):
            p['words'] += c['words']; p['text'] = p['text'] + ' ' + c['text']; p['end'] = c['end']; p['punct'] = c['punct']
            continue
    merged.append(c)
chunks = merged
# timing in output seconds
# rebalance 3+1 -> 2+2 when the trailing single word would flash (< 0.3 s before the next caption)
allw = [w for w in words if clean(w['w'])]
for a, b in zip(chunks, chunks[1:]):
    if a['who'] == b['who'] and len(a['words']) == 3 and len(b['words']) == 1 and not any(a['end'] <= x <= b['start'] for x in cut_points):
        nxt = [w['s'] for w in allw if w['s'] > b['words'][-1]['s'] + 1e-3]
        if nxt and nxt[0] - b['start'] < 0.3:
            mv = a['words'].pop()
            b['words'].insert(0, mv)
            for c in (a, b):
                c['text'] = ' '.join(clean(w['w']) for w in c['words'])
                c['start'], c['end'] = c['words'][0]['s'], c['words'][-1]['e']
                c['punct'] = c['words'][-1]['w'].rstrip()[-1:] in '.?!'
def prev_word_end(t):
    pe = [w['e'] for w in words if w['e'] <= t + 1e-6 and w['s'] < t - 1e-6]
    return max(pe) if pe else None
for c in chunks:
    c['t0'] = src_t_to_out_t(onset(c['start'], prev_word_end(c['start']))) or src_t_to_out_t(c['start'])
    c['t1w'] = src_t_to_out_t(c['end'])
    if c['t1w'] is None:   # word ends inside a trim: clamp to the end of the segment holding its start
        st = c['words'][-1]['s']
        acc = 0.0
        for a, b in segs:
            if a / FPS - 1e-6 <= st <= b / FPS + 1e-6:
                c['t1w'] = acc + (b - a) / FPS; break
            acc += (b - a) / FPS
MAIN_WHO = C.get('default_speaker', 'guest')
for i, c in enumerate(chunks):
    # a chunk is replaced by the next chunk of the same track (main speaker track vs other-speaker track);
    # it holds through short pauses (< 0.6 s), otherwise clears 0.2 s after its last word.
    same = [d for d in chunks[i + 1:] if (d['who'] == MAIN_WHO) == (c['who'] == MAIN_WHO)]
    nxt = same[0] if same else None
    end = c['t1w'] + 0.20
    if nxt is not None and nxt['t0'] - c['t1w'] < 0.6:
        end = nxt['t0']
    if nxt is not None:
        end = min(end, nxt['t0'])
    # a caption held through a pause never rides across a join (it would jump with the layout): clear it there
    joins_out = [src_t_to_out_t(b / FPS - 1e-6) for a, b in segs[:-1]]
    for j in joins_out:
        if c['t1w'] - 1e-6 <= j < end: end = max(j, c['t1w'])
    c['t1'] = end
def chunk_kind(c, sec):
    """'main' or 'react'"""
    mode = layout[sec]['mode']
    if mode == 'split' and c['who'] != layout[sec]['top']:
        return 'react'
    return 'main'

# ---------------- static layers ----------------
logo = Image.open(P(C.get('logo', 'debtdoctor/assets/logo.png'))).convert('RGBA')
lh = round(LOGO_BOX[2] * S); logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
cap_cache = {}
def cap_img(text, color, weight):
    k = (text, color, weight)
    if k not in cap_cache:
        cap_cache[k] = text_layer(text, CAP_SIZE, weight, color, CAP_TRACK, True, S)
    return cap_cache[k]
def pill_img():
    L, ct, w = text_layer(C['hook']['text'], PILL['size'], 'Bold', (20, 20, 20), -0.03, False, S)
    pw = w + 2 * PILL['pad'] * S; ph = PILL['h'] * S
    W, H = int(pw + 40 * S), int(ph + 40 * S)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ox, oy = (W - pw) / 2, (H - ph) / 2
    ImageDraw.Draw(img).rounded_rectangle([ox, oy, ox + pw, oy + ph], radius=PILL['radius'] * S, fill=(255, 255, 255, 255))
    # vertically centre the capitals in the pill
    cap_h = text_layer('H', PILL['size'], 'Bold', (0, 0, 0), 0, False, S)[0].getbbox()
    capH = cap_h[3] - cap_h[1]
    img.alpha_composite(L, (int(ox + PILL['pad'] * S - (L.width - w) / 2), int(oy + (ph - capH) / 2 - ct)))
    return img
PILL_IMG = pill_img() if C.get('hook') else None

# ---------------- source decoding ----------------
class SrcReader:
    def __init__(self, f0):
        self.f0 = f0
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{f0 / FPS:.6f}', '-i', SRC, '-f', 'rawvideo',
                                   '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, bufsize=SW * SH * 3 * 2)
        self.idx = f0 - 1; self.buf = None
    def get(self, k):
        assert k >= self.idx, 'non-monotonic read'
        while self.idx < k:
            raw = self.p.stdout.read(SW * SH * 3)
            if len(raw) < SW * SH * 3: raise EOFError(k)
            self.buf = np.frombuffer(raw, np.uint8).reshape(SH, SW, 3); self.idx += 1
        return self.buf
    def close(self):
        self.p.kill()
reader = SrcReader(out_src[0])
breaders = {}

# ---------------- compose ----------------
def compose(i):
    sf = out_src[i]; sec = out_sec[i]; L = layout[sec]
    frame = reader.get(sf)
    view = classify(cv2.resize(frame, (480, 270), interpolation=cv2.INTER_AREA))
    mode = L['mode']
    canvas = np.zeros((OH, OW, 3), np.uint8)
    if mode == 'split' and view != 'G' and not (L.get('bottom_from') is not None and L['top'] == SOLO_WHO):
        mode = 'full'; L = dict(L, who=L['top'])
        warn.add(f'split->full fallback at src {sf / FPS:.2f} (solo view)')
    if mode == 'full':
        who = L['who']
        if view == 's' and who != SOLO_WHO:
            warn.add(f'{who} not visible at src {sf / FPS:.2f}')
        f = face_for(sec, who)
        rect = crop_rect(f, cam_region(sec, who), 9 / 16, L.get('full_face_frac', C.get('full_face_frac', 0.36)), L.get('full_face_y', C.get('full_face_y', 0.38)), L.get('dx', 0))
        canvas[:] = crop_resize(frame, to_frame(rect, who, view), OW, OH)
        qc_faces.append((i, 'full', who, rect, f))
    elif mode == 'split':
        top, bot = L['top'], ('host' if L['top'] == 'guest' else 'guest')
        y0, y1 = round(SEAM_Y0 * S), round(SEAM_Y1 * S)
        ft = face_for(sec, top); fb = face_for(sec, bot)
        rt = crop_rect(ft, cam_region(sec, top), OW / y0, L.get('split_top_face_frac', C.get('split_top_face_frac', 0.36)), L.get('split_top_face_y', C.get('split_top_face_y', 0.36)), L.get('top_dx', 0))
        rb = crop_rect(fb, cam_region(sec, bot), OW / (OH - y1), L.get('split_bot_face_frac', C.get('split_bot_face_frac', 0.30)), L.get('split_bot_face_y', C.get('split_bot_face_y', 0.40)))
        canvas[:y0] = crop_resize(frame, to_frame(rt, top, view), OW, y0)
        canvas[y0:y1] = 255
        bframe = frame
        if L.get('bottom_from') is not None:      # listener panel from another gallery span, advancing with output time
            if sec not in breaders: breaders[sec] = SrcReader(fr(L['bottom_from']))
            bframe = breaders[sec].get(fr(L['bottom_from']) + i - round(sec_out_start[sec] * FPS))
            if classify(cv2.resize(bframe, (480, 270), interpolation=cv2.INTER_AREA)) != 'G':
                warn.add(f'borrowed listener frame not gallery at src {L["bottom_from"]:.2f}')
        canvas[y1:] = crop_resize(bframe, to_frame(rb, bot, 'G'), OW, OH - y1)
        qc_faces.append((i, 'split', top, rt, ft)); qc_faces.append((i, 'splitb', bot, rb, fb))
    elif mode == 'cut':
        canvas[:] = stocks[sec].get(i - round(sec_out_start[sec] * FPS))
    img = Image.fromarray(canvas).convert('RGBA')
    img.alpha_composite(logo, (round(LOGO_BOX[0] * S), round(LOGO_BOX[1] * S)))
    t = i / FPS
    boxes = []
    for c in chunks:
        if c['t0'] - 1e-6 <= t < c['t1'] - 1e-6:
            kind = chunk_kind(c, sec) if mode != 'cut' else 'main'
            if kind == 'react':
                layer, ct, w = cap_img(c['text'], WHITE, 'Regular'); top_y = REACT_TOP
            else:
                layer, ct, w = cap_img(c['text'], COLOR[c['who']], 'Bold'); top_y = CAP_TOP[mode]
            x = round(OW / 2 - layer.width / 2); y = round(top_y * S - ct)
            img.alpha_composite(layer, (x, y))
            bb = layer.getbbox(); boxes.append(('cap', x + bb[0], y + bb[1], x + bb[2], y + bb[3]))
    if PILL_IMG is not None:
        h0, h1 = C['hook']['until'], C['hook']['until'] + C['hook'].get('blur', 0.4)
        if t < h1:
            pl = PILL_IMG
            if t >= h0:
                k = (t - h0) / (h1 - h0)
                pl = pl.filter(ImageFilter.GaussianBlur(k * 22 * S))
                a = pl.split()[3].point(lambda v: int(v * (1 - k)))
                pl.putalpha(a)
            x = round(OW / 2 - pl.width / 2); y = round((CAP_TOP[mode] - PILL['gap']) * S - pl.height / 2)
            img.alpha_composite(pl, (x, y))
            bb = PILL_IMG.getbbox(); boxes.append(('pill', x + bb[0], y + bb[1], x + bb[2], y + bb[3]))
    lb = (round(LOGO_BOX[0] * S), round(LOGO_BOX[1] * S), round(LOGO_BOX[0] * S) + logo.width, round(LOGO_BOX[1] * S) + logo.height)
    boxes.append(('logo',) + lb)
    qc_boxes.append((i, mode, boxes))
    out = np.array(img.convert('RGB'))
    # glitch into end card over the last frames
    g = C.get('glitch_frames', 4)
    if i >= N_MAIN - g:
        k = (i - (N_MAIN - g) + 1) / g
        out = glitch(out, k)
    return out

def glitch(img, k):
    """RGB split + horizontal smear + blur, strength k in (0,1]."""
    h, w = img.shape[:2]
    sh = int(w * 0.05 * k)
    r = np.roll(img[..., 0], sh, axis=1); b = np.roll(img[..., 2], -sh, axis=1)
    o = np.dstack([r, img[..., 1], b])
    ks = max(1, int(w * 0.12 * k)) | 1
    o = cv2.blur(o, (ks, max(1, int(ks * 0.15)) | 1))
    # banding: offset a few horizontal strips
    rng = np.random.default_rng(int(k * 100))
    for _ in range(int(6 * k)):
        y = rng.integers(0, h - h // 12); hh = rng.integers(h // 40, h // 12)
        o[y:y + hh] = np.roll(o[y:y + hh], rng.integers(-sh * 2 - 1, sh * 2 + 1), axis=1)
    return o

# ---------------- end card ----------------
def endcard_frames():
    E = C['endcard']
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(E['from']), '-t', str(E['to'] - E['from']), '-i', P(E['src']),
                          '-vf', f'fps={FPS},scale={OW}:{OH}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, OH, OW, 3)

# ---------------- run ----------------
warn = set(); qc_faces = []; qc_boxes = []
if args.frames:
    ts = sorted(float(x) for x in args.frames.split(','))
    for t in ts:
        i = min(int(round(t * FPS)), N_MAIN - 1)
        Image.fromarray(compose(i)).save(f'{args.out}_{t:06.2f}.png')
    print('\n'.join(sorted(warn))); sys.exit()

ec = endcard_frames()
tmpv = args.out + '.v.mp4'
crf = '20' if OH <= 720 else '16'
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS),
                        '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', crf, '-pix_fmt', 'yuv420p', tmpv],
                       stdin=subprocess.PIPE)
for i in range(N_MAIN):
    enc.stdin.write(compose(i).tobytes())
for f in ec:
    enc.stdin.write(f.tobytes())
enc.stdin.close(); enc.wait(); reader.close()
for r in breaders.values(): r.close()

# ---------------- audio ----------------
# segments: video exact, audio extended 10 ms either side, 20 ms crossfade at joins (inaudible declick)
fc = []; ins = []
for k, (a, b) in enumerate(segs):
    a_t, b_t = a / FPS, b / FPS
    ea = 0.01 if k > 0 else 0; eb = 0.01 if k < len(segs) - 1 else 0
    fc.append(f'[0:a]atrim={a_t - ea:.4f}:{b_t + eb:.4f},asetpts=PTS-STARTPTS[s{k}]')
chain = '[s0]'
for k in range(1, len(segs)):
    fc.append(f'{chain}[s{k}]acrossfade=d=0.02:c1=tri:c2=tri[x{k}]'); chain = f'[x{k}]'
A = C.get('audio', {})
gains = ''
for a, b, db in C.get('gain_spans', []):          # lift the quieter mic (source times -> output times)
    oa, ob = src_t_to_out_t(a), src_t_to_out_t(b)
    gains += f"volume={db}dB:enable='between(t,{oa:.3f},{ob:.3f})',"
pre = f'{chain}{gains}highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=180:makeup=1'
# pass 1: measure
m = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', SRC, '-filter_complex',
                    ';'.join(fc + [pre + ',loudnorm=I=-14:TP=-2:LRA=11:print_format=json[m]']), '-map', '[m]', '-f', 'null', '-'],
                   capture_output=True, text=True).stderr
LN = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
ln2 = (f"loudnorm=I=-14:TP=-2:LRA=11:linear=true:measured_I={LN['input_i']}:measured_TP={LN['input_tp']}:"
       f"measured_LRA={LN['input_lra']}:measured_thresh={LN['input_thresh']}:offset={LN['target_offset']}")
fc2 = fc + [f'{pre},{ln2},aresample=192000,alimiter=limit=0.75:attack=2:release=60:level=disabled,aresample=48000,alimiter=limit=0.75:attack=1:release=40:level=disabled[main]']
E = C['endcard']
fc2.append(f'[1:a]atrim={E["from"]}:{E["to"]},asetpts=PTS-STARTPTS,aresample=48000,volume={A.get("endcard_gain_db", 0)}dB[ec]')
fc2.append('[main][ec]concat=n=2:v=0:a=1[aout]')
tmpa = args.out + '.a.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', P(E['src']), '-filter_complex', ';'.join(fc2), '-map', '[aout]',
                '-ac', '2', tmpa], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmpv, '-i', tmpa, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', args.out], check=True)
os.remove(tmpv); os.remove(tmpa)

if args.qc:
    json.dump({'fps': FPS, 'size': [OW, OH], 'n_main': N_MAIN, 'n_end': len(ec), 'warn': sorted(warn),
               'chunks': [{'text': c['text'], 'who': c['who'], 't0': round(c['t0'], 3), 't1': round(c['t1'], 3),
                           'w0': round(src_t_to_out_t(c['start']), 3), 'w1': round(c['t1w'], 3)} for c in chunks],
               'boxes': qc_boxes, 'faces': [(i, m, w, list(map(float, r)), list(map(float, f))) for i, m, w, r, f in qc_faces],
               'out_src': out_src, 'sections': out_sec}, open(args.qc, 'w'))
print('done', args.out, 'warnings:', sorted(warn))
