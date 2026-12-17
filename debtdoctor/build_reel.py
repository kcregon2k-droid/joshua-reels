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
import fx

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
CAP_SIZE = 98; CAP_TRACK = -0.04             # Inter Display ExtraBold: glyph-fit best match to the reference (IoU 0.825)
CAP_WEIGHT = C.get('cap_weight', 'ExtraBold')
CAP_TOP = dict({'split': 799, 'full': C.get('full_cap_top', 1318), 'cut': C.get('cut_cap_top', 1318)},   # 1318 = reference
               **C.get('cap_top', {}))                       # per-clip override: last resort only (see skill)
REACT_TOP = 1552
LOGO_BOX = tuple(C.get('logo_box', (105, 161, 159)))   # x, y, height (reference); per-clip nudge allowed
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
sec_len = {s: out_sec.count(s) for s in set(out_sec)}

def zoom_at(sec, i):
    # [A] optional slow eased push per section: layout 'zoom': [scale_at_start, scale_at_end] (both >= 1); 1.0 = none
    z = layout[sec].get('zoom')
    if not z: return 1.0
    u = (i - round(sec_out_start[sec] * FPS)) / max(sec_len[sec] - 1, 1)
    u = u * u * (3 - 2 * u)                       # smoothstep: no jolt where the move starts or ends
    return max(1.0, z[0] + (z[1] - z[0]) * u)    # never wider than the section framing (would show the next tile / black)

# ---------------- transitions (reference: wash 2.6 s, ghost 15.8 s, prism 31.0 s, B-roll settle 7.3 s) ----------------
FX = {}                                         # output frame -> (params, logo_under_effect)
FX_LOG = []
def add_fx(b, kind, n_total):
    o, n = fx.sequence(kind, FPS)
    idx = [b - 1 - j for j in range(len(o))][::-1] + [b + j for j in range(len(n))]
    if any(i in FX for i in idx if 0 <= i < n_total): return False          # never stack two effects
    for i, p in zip(idx, o + n):
        if 0 <= i < n_total: FX[i] = (p, kind == 'wash')
    FX_LOG.append((round(b / FPS, 3), kind)); return True
SOFT = C.get('trans_style', 'soft') == 'soft'   # 'reference' = wash/ghost/prism/settle set
MIXED = C.get('trans_style') == 'mixed'         # [A] reference set on split<->full switches + soft everywhere else
def plan_transitions(n_total):
    auto = list(C.get('auto_trans', ['wash', 'ghost', 'prism']))
    for b in range(1, n_total):
        if out_sec[b] == out_sec[b - 1]: continue
        prev, new = layout[out_sec[b - 1]], layout[out_sec[b]]
        kind = new.get('trans')
        if kind is None and SOFT: kind = 'soft'          # client: one minimal soft transition at every layout cut
        if kind is None:
            if new['mode'] == 'cut' and prev['mode'] != 'cut': kind = 'soft' if MIXED else 'settle'
            elif new['mode'] != 'cut' and prev['mode'] != 'cut' and new['mode'] != prev['mode'] and auto: kind = auto[0]
            elif MIXED: kind = 'soft'
        if kind in (None, 'cut', 'hard'): continue
        if b / FPS < (0.15 if SOFT else 0.5) or b > n_total - round((0.2 if SOFT else 0.6) * FPS): continue      # keep clear of the intro and the end-card glitch
        if add_fx(b, kind, n_total) and new.get('trans') is None and kind == (auto[0] if auto else None):
            auto.pop(0)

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
    m = np.median(a, axis=0)
    # drop stray detections (a $100-bill portrait, a poster, a hand) before they steer framing: size within
    # 0.7-1.4x the section median and centre within 0.6 face-widths of the median centre
    ok = (a[:, 2] > 0.7 * m[2]) & (a[:, 2] < 1.4 * m[2]) & (np.hypot(a[:, 0] - m[0], a[:, 1] - m[1]) < 0.6 * m[2])
    if ok.sum() >= max(1, len(a) // 2): a = a[ok]
    face_cache[k] = tuple(np.median(a, axis=0))
    face_pts[k] = a
    return face_cache[k]
face_pts = {}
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
def centred_rect(face, reg, aspect, frac, fy, dx=0.0, pts=None, panel_h=SEAM_Y0):
    """client: speaker centred in the split panel. When the camera edge stops the crop from centring the face,
    zoom in a little (up to +0.10 face fraction) until the face sits within 2 % of the panel centre, but never
    so far that any tracked face position comes within logo_clear of the logo (reference standard)."""
    P_ = pts if pts is not None and len(pts) else np.array([face])
    lx1 = LOGO_BOX[0] + 217; ly1 = LOGO_BOX[1] + LOGO_BOX[2]; m = C.get('logo_clear', 10) + 70   # margin for leans between scan samples
    best = None
    for k in range(11):
        r = crop_rect(face, reg, aspect, frac + 0.01 * k, fy, dx)
        x0, y0, w, h = r
        left = (P_[:, 0] - P_[:, 2] / 2 - x0) / w * 1080; top = (P_[:, 1] - P_[:, 2] / 2 - y0) / h * panel_h
        if ((left - lx1 < m) & (top - ly1 < m)).any(): break      # zooming further would bring the face onto the logo
        off = abs((face[0] - x0) / w - 0.5 - dx)
        if best is None or off < best[0] - 1e-4: best = (off, r)
        if off < 0.02: break
    return best[1] if best else crop_rect(face, reg, aspect, frac, fy, dx)
full_cache = {}
def full_rect(sec, who, f):
    """Full-frame punch-in, framed like the reference (face centre ~38 % down, face 0.26-0.42 of frame height).
    Checked against EVERY tracked face position in the section (leans included): the chin must stay `cap_clear`
    px above the caption cap-top and the face (brow line) `logo_clear` px below the logo.
    Picks the framing closest to the configured one that satisfies both; otherwise the one with most slack + warning."""
    k = (sec, who)
    if k in full_cache: return full_cache[k]
    Ls = layout[sec]; reg = cam_region(sec, who)
    fy = Ls.get('face_y', Ls.get('full_face_y', C.get('full_face_y', 0.38)))
    frac0 = Ls.get('face_frac', Ls.get('full_face_frac', C.get('full_face_frac', 0.33)))
    # reference-measured clearances (sample full shots): caption cap-top >= 40 px below the raw face box (chin),
    # logo bottom >= 10 px above the raw face box (the reference sits the logo on the hair, ~14 px above the brow line)
    cap_line = (CAP_TOP['full'] - C.get('cap_clear', 65)) / 1920   # fit margin 65 (QC needs >= 40; scan misses some leans)
    logo_x1 = (LOGO_BOX[0] + 217) / 1080; logo_y1 = (LOGO_BOX[1] + LOGO_BOX[2] + C.get('logo_clear', 10)) / 1920
    P_ = face_pts.get(k, np.array([f]))
    def slack(r):
        x0, y0, w, h = r
        cx = (P_[:, 0] - x0) / w; cy = (P_[:, 1] - y0) / h; s = P_[:, 2] / h
        chin = (cy + 0.5 * s).max() + 0.01                # worst lean in the section, plus a little headroom
        left = cx - 0.5 * P_[:, 2] / w
        top = cy - 0.5 * s
        near_logo = left < logo_x1
        top_v = top[near_logo].min() - 0.005 if near_logo.any() else 1.0
        return cap_line - chin, top_v - logo_y1
    best = None
    dx0 = Ls.get('dx', 0)
    for fr in np.arange(0.26, 0.455, 0.005):
        for yy in (fy, fy - 0.02, fy - 0.04, fy + 0.02, fy - 0.06):
            for dx in (dx0, dx0 + 0.04, dx0 + 0.08):      # nudge the face right, off the logo, only if needed
                r = crop_rect(f, reg, 9 / 16, fr, yy, dx)
                cs, ls = slack(r)
                # judge the framing by where the face actually lands (crops clamp at the camera edge): a guest who
                # sits low needs a tighter crop to reach the reference's ~38 % face line (and push wall signs out)
                ach = (f[1] - r[1]) / r[3]
                pen = abs(fr - frac0) * 1.0 + abs(ach - fy) * 3 + abs(dx - dx0) * 1.5
                # 1) both clear  2) logo clears, caption drops the least  3) most slack overall
                score = (0, pen) if min(cs, ls) >= 0 else (1, -cs, pen) if ls >= 0 else (2, -min(cs, ls))
                if best is None or score < best[0]: best = (score, r, cs, ls)
    _, r, cs, ls = best
    drop = 0 if cs >= 0 else int(np.ceil(-cs * 1920 / 2) * 2)
    # the camera itself can make 1318 unreachable (guest sits low in a full-height crop): lower THIS section's
    # captions by the shortfall only, never more than max_cap_drop, and never at the cost of the logo
    if ls < 0 or drop > C.get('max_cap_drop', 120):
        warn.add(f'full section {sec} ({who}): overlay clearance short (caption {min(cs, 0) * 1920:.0f} px, logo {min(ls, 0) * 1920:.0f} px) at best framing')
    elif drop:
        SEC_CAP[sec] = CAP_TOP['full'] + drop
        INFO.append(f'full section {sec} ({who}): captions lowered {drop} px to {SEC_CAP[sec]} (camera geometry)')
    full_cache[k] = r
    return r
SEC_CAP = {}; INFO = []
def cap_top(sec, mode):
    return SEC_CAP.get(sec, CAP_TOP[mode]) if mode == 'full' else CAP_TOP[mode]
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
for fix in C.get('word_times', []):           # [src_time, word, new_start]: aligner put the word on a breath/noise
    for w in words:
        if abs(w['s'] - fix[0]) < 0.08 and w['w'].strip('.,?!').lower() == fix[1].lower():
            w['s'] = fix[2]; w['e'] = max(w['e'], fix[2] + 0.06)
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
for _a, _b, _db in C.get('gain_spans', []):    # judge onsets at the level the viewer hears (quiet mic is lifted)
    ENV[max(0, int((_a - ENV0) * 100)):int((_b - ENV0) * 100)] += _db
# thresholds on the SOURCE envelope: the episode is noise-gated (true silence -90..-120 dB) and the guest mic can sit
# as low as -45..-50 dB, so 'quiet' must be well under that
QDB = C.get('onset_quiet_db', -65); VDB = C.get('onset_voice_db', -55)
def onset(t, prev_end=None):
    r = _onset(t, prev_end)
    if prev_end is not None and r < prev_end - 0.02 and r < t: return t   # never reach back across the previous word
    return r
def _onset(t, prev_end=None):
    """If the word follows a real pause (>= 120 ms below QDB dB within the 0.4 s before it), return the actual
    voice onset (first 10 ms frame above VDB dB after that pause, searched up to +0.15 s). Otherwise return t."""
    i = int((t - ENV0) * 100)
    lo = max(0, i - 40)
    seg = ENV[lo:i + 15]
    quiet = np.where(seg < QDB)[0]
    if ENV[i] > QDB:                  # aligned start is already voiced: if the voice began after a real pause up to
        k = i                         # 0.25 s earlier (aligner placed the word late), snap BACK to that onset
        while k > max(0, i - 25) and ENV[k - 1] > QDB: k -= 1
        q = k
        while q > max(0, k - 15) and ENV[q - 1] < QDB: q -= 1
        if k < i and k - q >= 9 and (prev_end is None or ENV0 + q / 100 >= prev_end - 0.02):   # >= 90 ms gap
            while k < i and ENV[k] < VDB: k += 1
            return ENV0 + k / 100
    if ENV[i:i + 3].max() < QDB:      # aligned start still lies in silence: snap forward to the real onset (<= 0.4 s)
        k = i
        while k < min(len(ENV), i + 40) and ENV[k] < VDB: k += 1
        if k < i + 40: return ENV0 + k / 100
    # quiet runs (>= 120 ms below QDB); use the one ending closest to the aligned start: a short dip right
    # after a one-syllable word ("And", "Yes") must not be mistaken for the pause before it
    runs, r0 = [], None
    for j, v in enumerate(list(seg) + [0]):
        if v < QDB and r0 is None: r0 = j
        if v >= QDB and r0 is not None:
            if j - r0 >= 12: runs.append(j)
            r0 = None
    if prev_end is not None:               # the pause must come after the previous word, not before it
        pe = int((prev_end - ENV0) * 100) - lo
        runs = [e for e in runs if e >= pe]
    if not runs: return t
    k = min(runs, key=lambda e: abs(e - (i - lo)))
    while k < len(seg) and seg[k] < VDB: k += 1
    # a further silence (>= 40 ms) between that onset and the aligned word means the onset may be a breath: keep t,
    # unless that earlier sound is as loud as speech (within 15 dB of the word): then it is the word itself
    # (the aligner squeezed a short word like "He" late) and the caption must start with it
    q = 0
    for j, v in enumerate(seg[k:i - lo]):
        q = q + 1 if v < QDB else 0
        if q >= 4:
            blob = seg[k:k + j - 3]
            if len(blob) == 0 or blob.max() < ENV[i:i + 25].max() - 15: return t
            break
    return ENV0 + (lo + k) / 100

def refine_mid(t, lo_t):
    """[A] Mid-speech word boundary. The forced aligner often places a word 80-270 ms late inside running speech
    (clip A, hand-measured: "absolute", "is that", "nobody", "happens", "You got", "frequent", "steal"). If a clear dip
    (a local minimum >= 12 dB under the 0.3 s before it, or near-silence) that then rises into real speech (> -45 dB,
    >= 8 dB within 80 ms) sits within 0.3 s before t and after lo_t, the word begins where it reaches voice level.
    Only ever moves a caption earlier; the deepest qualifying dip is the boundary. Off: "refine_mid": false."""
    if not C.get('refine_mid', True): return t
    i = int(round((t - ENV0) * 100)); lo = max(int((lo_t - ENV0) * 100) + 1, i - 30, 2)
    best = None
    for k in range(lo, min(i + 1, len(ENV) - 9)):
        if ENV[k] <= ENV[k - 1] and ENV[k] <= ENV[k + 1]:
            deep = ENV[max(0, k - 30):k].max() - ENV[k] >= 12 or ENV[k] < QDB + 5
            if deep and ENV[k + 1:k + 9].max() - ENV[k] >= 8 and ENV[k + 1:k + 9].max() > -45:
                if best is None or ENV[k] < ENV[best]: best = k
    if best is None: return t
    k = best
    while k < i and ENV[k] < max(ENV[best] + 8, VDB): k += 1
    r = ENV0 + k / 100
    return r if r < t - 0.03 else t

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
    if src_t_to_out_t(w['s']) is None:
        # a word whose aligned start falls a few ms before a segment start is still spoken in the cut: snap it in
        nxt = [a / FPS for a, b in segs if 0 < a / FPS - w['s'] <= 0.04]
        if not nxt: continue
        w['s'] = nxt[0]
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
merged = []
for k, c in enumerate(chunks):
    nxt = chunks[k + 1] if k + 1 < len(chunks) else None
    if merged and nxt is not None and len(c['words']) == 1 and nxt['start'] - c['start'] < 0.3:
        p = merged[-1]
        fits = len(p['words']) + 1 <= 3 and len(p['text']) + 1 + len(c['text']) <= 15
        if p['who'] == c['who'] and fits and c['start'] - p['end'] < 1.0 and p['words'][-1]['w'].rstrip()[-1:] not in '.?!' and not any(p['end'] <= x <= c['start'] for x in cut_points):
            p['words'] += c['words']; p['text'] += ' ' + c['text']; p['end'] = c['end']; p['punct'] = c['punct']
            continue
    merged.append(c)
chunks = merged
# rebalance 3+1 -> 2+2 when the trailing single word would flash (< 0.3 s before the next caption)
_aw = [w for w in words if clean(w['w'])]
for a, b in zip(chunks, chunks[1:]):
    if a['who'] == b['who'] and len(a['words']) == 3 and len(b['words']) == 1 and not any(a['end'] <= x <= b['start'] for x in cut_points):
        nxt = [w['s'] for w in _aw if w['s'] > b['words'][-1]['s'] + 1e-3]
        if nxt and nxt[0] - b['start'] < 0.3:
            b['words'].insert(0, a['words'].pop())
            for c in (a, b):
                c['text'] = ' '.join(clean(w['w']) for w in c['words'])
                c['start'], c['end'] = c['words'][0]['s'], c['words'][-1]['e']
                c['punct'] = c['words'][-1]['w'].rstrip()[-1:] in '.?!'
# timing in output seconds
prev_end = {}
allw = sorted(words, key=lambda w: w['s'])
for k in range(1, len(allw)): prev_end[id(allw[k])] = allw[k - 1]['e']
for c in chunks:
    pe = prev_end.get(id(c['words'][0]))
    st = onset(c['start'], pe)
    if pe is not None: st = max(st, min(c['start'], pe))
    if abs(st - c['start']) < 0.012:           # [A] no pause snap moved it: refine a late mid-speech start
        k0 = allw.index(c['words'][0])
        lo_t = allw[k0 - 1]['s'] + 0.08 if k0 > 0 else c['start'] - 0.2
        r = refine_mid(st, lo_t)
        if src_t_to_out_t(r) is not None and src_t_to_out_t(r) >= src_t_to_out_t(st) - 0.32: st = r
    c['t0'] = src_t_to_out_t(st) or src_t_to_out_t(c['start'])
    c['t1w'] = src_t_to_out_t(c['end'])
    if c['t1w'] is None:   # word ends inside a trim: clamp to the end of the segment holding its start
        st = c['words'][-1]['s']
        acc = 0.0
        for a, b in segs:
            if a / FPS - 1e-6 <= st <= b / FPS + 1e-6:
                c['t1w'] = acc + (b - a) / FPS; break
            acc += (b - a) / FPS
MAIN_WHO = C.get('default_speaker', 'guest')
joins_out = [src_t_to_out_t(b / FPS - 1e-6) for a, b in segs[:-1]]
# every picture change (source joins and layout switches): captions change exactly ON these, never ride across one
cuts_out = sorted(set([round(j * FPS) / FPS for j in joins_out] + [b / FPS for b in range(1, N_MAIN) if out_sec[b] != out_sec[b - 1]]))
HOLD = C.get('cap_hold', 2.5)        # client: hold captions through pauses, so no shot sits without text
PULL = C.get('cap_pull', 0.6)        # a caption whose word starts <= this after a cut appears ON the cut
for c in chunks: c['at_cut'] = False
order = sorted(range(len(chunks)), key=lambda k: chunks[k]['t0'])
for n, i in enumerate(order):
    c = chunks[i]
    same = [chunks[k] for k in order[n + 1:] if (chunks[k]['who'] == MAIN_WHO) == (c['who'] == MAIN_WHO)]
    nxt = same[0] if same else None
    end = c['t1w'] + 0.20
    if nxt is not None and nxt['t0'] - c['t1w'] < HOLD:
        end = nxt['t0']
    if nxt is not None:
        end = min(end, nxt['t0'])
    for j in cuts_out:                                  # first cut after the words end: stop there
        if c['t1w'] - 1e-6 <= j < end - 1e-6:
            end = max(j, c['t1w'])
            # whoever speaks next (any track) within PULL after the cut appears on the cut itself
            for k in order[n + 1:]:
                d = chunks[k]
                if j < d['t0'] <= j + PULL and not d['at_cut']:
                    d['t0'] = j; d['at_cut'] = True
                break
            break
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
# soft dark shade behind the logo so it never fights busy backgrounds (wall signs, shelves, bright stock)
def _logo_shade():
    k = C.get('logo_shade', 0.32)
    if not k: return None
    W, H = OW, round(560 * S)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = (LOGO_BOX[0] + 108) * S, (LOGO_BOX[1] + LOGO_BOX[2] / 2) * S
    d = np.sqrt(((xx - cx) / (330 * S)) ** 2 + ((yy - cy) / (230 * S)) ** 2)
    a = np.clip(1 - d, 0, 1) ** 1.6 * k * 255
    return Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), a.astype(np.uint8)]), 'RGBA')
LOGO_SHADE = _logo_shade()
cap_cache = {}
def cap_img(text, color, weight):
    k = (text, color, weight)
    if k not in cap_cache:
        cap_cache[k] = text_layer(text, CAP_SIZE, weight, color, CAP_TRACK, True, S)
    return cap_cache[k]
def pill_img():
    L, ct, w = text_layer(C['hook']['text'], PILL['size'], 'Bold', (20, 20, 20), -0.02, False, S)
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
        rect = full_rect(sec, who, f)
        z = zoom_at(sec, i)
        if z != 1.0:                              # scale about the top-centre of the face: it holds its place and grows
            x0, y0, w, h = rect                   # downwards, away from the logo and pill (captions sit well below)
            ax, ay = f[0], f[1] - (0.5 * f[2] if L.get('zoom_anchor', 'face_top') == 'face_top' else 0)   # 'face': about the face centre
            rect = (ax - (ax - x0) / z, ay - (ay - y0) / z, w / z, h / z)
        canvas[:] = crop_resize(frame, to_frame(rect, who, view), OW, OH)
        qc_faces.append((i, 'full', who, rect, f))
    elif mode == 'split':
        top, bot = L['top'], ('host' if L['top'] == 'guest' else 'guest')
        y0, y1 = round(SEAM_Y0 * S), round(SEAM_Y1 * S)
        ft = face_for(sec, top); fb = face_for(sec, bot)
        g = lambda k, d: L.get(k, C.get(k, d))         # per-section override, then clip default
        rt = centred_rect(ft, cam_region(sec, top), OW / y0, g('split_top_face_frac', 0.36), g('split_top_face_y', 0.36), L.get('top_dx', 0), face_pts.get((sec, top)))
        rb = crop_rect(fb, cam_region(sec, bot), OW / (OH - y1), g('split_bot_face_frac', 0.30), g('split_bot_face_y', 0.40))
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
        z = zoom_at(sec, i)
        if z != 1.0:
            cx, cy = OW * L.get('zoom_cx', 0.5), OH * L.get('zoom_cy', 0.45)
            M = np.array([[z, 0, cx * (1 - z)], [0, z, cy * (1 - z)]], np.float32)
            canvas[:] = cv2.warpAffine(canvas, M, (OW, OH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    t = i / FPS
    if i == 0 and not SOFT: canvas[:] = 0         # reference opens on one black frame with the logo strips
    img = Image.fromarray(canvas).convert('RGBA')
    fxp, logo_under = FX.get(i, (None, False))
    logo_now = logo if (t >= 0.17 or SOFT) else Image.fromarray(fx.logo_reveal(np.array(logo), t, FPS))
    boxes = []
    for c in chunks:
        if c['t0'] - 1e-6 <= t < c['t1'] - 1e-6:
            kind = chunk_kind(c, sec) if mode != 'cut' else 'main'
            if kind == 'react':
                layer, ct, w = cap_img(c['text'], WHITE, 'Regular'); top_y = REACT_TOP
            else:
                layer, ct, w = cap_img(c['text'], COLOR[c['who']], CAP_WEIGHT); top_y = cap_top(sec, mode)
            x = round(OW / 2 - layer.width / 2); y = round(top_y * S - ct)
            if i == 0 and not SOFT: continue
            if not SOFT and c['t0'] < 0.2 and i == max(1, math.ceil(c['t0'] * FPS - 1e-6)):     # first caption fades up over 1 frame
                layer = layer.copy(); layer.putalpha(layer.split()[3].point(lambda v: int(v * 0.6)))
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
            rv = fx.pill_reveal_params(t)
            if rv is not None:                    # opens from a thin line with horizontal motion blur
                sx, sy, mb, al = rv
                pa = np.array(pl).astype(np.float32)
                nw, nh = max(2, round(pl.width * sx)), max(2, round(pl.height * sy))
                sc = cv2.resize(pa, (nw, nh), interpolation=cv2.INTER_AREA)
                ks = max(1, int(OW * mb)) | 1
                if ks > 1: sc = cv2.blur(sc, (ks, 1))
                sc[..., 3] *= al
                full = np.zeros_like(pa)
                ox, oy = (pl.width - nw) // 2, (pl.height - nh) // 2
                full[oy:oy + nh, ox:ox + nw] = sc
                pl = Image.fromarray(np.clip(full, 0, 255).astype(np.uint8))
            x = round(OW / 2 - pl.width / 2); y = round((cap_top(sec, mode) - PILL['gap']) * S - pl.height / 2)
            if i > 0 or SOFT: img.alpha_composite(pl, (x, y))
            bb = PILL_IMG.getbbox(); boxes.append(('pill', x + bb[0], y + bb[1], x + bb[2], y + bb[3]))
    lb = (round(LOGO_BOX[0] * S), round(LOGO_BOX[1] * S), round(LOGO_BOX[0] * S) + logo.width, round(LOGO_BOX[1] * S) + logo.height)
    boxes.append(('logo',) + lb)
    qc_boxes.append((i, mode, boxes))
    lpos = (round(LOGO_BOX[0] * S), round(LOGO_BOX[1] * S))
    if LOGO_SHADE is not None: img.alpha_composite(LOGO_SHADE, (0, 0))
    if fxp is not None and logo_under: img.alpha_composite(logo_now, lpos)
    out = np.array(img.convert('RGB'))
    if fxp is not None: out = fx.apply(out, fxp, seed=i)      # effect hits picture + captions + pill (as in the reference)
    if fxp is None or not logo_under:                          # the reference keeps the logo crisp over prism/ghost
        o2 = Image.fromarray(out).convert('RGBA'); o2.alpha_composite(logo_now, lpos); out = np.array(o2.convert('RGB'))
    return out

# ---------------- end card ----------------
def endcard_frames():
    E = C['endcard']
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(E['from']), '-t', str(E['to'] - E['from']), '-i', P(E['src']),
                          '-vf', f'fps={FPS},scale={OW}:{OH}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, OH, OW, 3)

# ---------------- run ----------------
warn = set(); qc_faces = []; qc_boxes = []
plan_transitions(N_MAIN)
EC_O, EC_N = fx.sequence(C.get('end_trans') or ('soft_end' if SOFT else 'endcard'), FPS)   # [A] end_trans overrides
for j, p in enumerate(EC_O):                    # prism into the end card on the last main frames
    FX[N_MAIN - len(EC_O) + j] = (p, False)
FX_LOG.append((round((N_MAIN) / FPS, 3), 'endcard'))
if args.frames:
    ts = sorted(float(x) for x in args.frames.split(','))
    for t in ts:
        i = min(int(round(t * FPS)), N_MAIN - 1)
        Image.fromarray(compose(i)).save(f'{args.out}_{t:06.2f}.png')
    print('\n'.join(sorted(warn))); sys.exit()

ec = endcard_frames()
ec = np.stack([fx.apply(f, EC_N[j]) if j < len(EC_N) else f for j, f in enumerate(ec)])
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
pre = f'{chain}apad=pad_dur=0.25,{gains}highpass=f=70,acompressor=threshold=-24dB:ratio=2.5:attack=8:release=180:makeup=1'
# [A] the voice is padded 0.25 s before loudnorm (it drops its final partial 100 ms block, which clipped the last word)
# and trimmed back to the exact picture length after the limiters (by sample count: a pts-based atrim after
# alimiter lost ~100 ms, which pulled the end-card audio early)
# pass 1: measure
m = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', SRC, '-filter_complex',
                    ';'.join(fc + [pre + ',loudnorm=I=-14:TP=-2:LRA=11:print_format=json[m]']), '-map', '[m]', '-f', 'null', '-'],
                   capture_output=True, text=True).stderr
LN = json.loads(m[m.rindex('{'):m.rindex('}') + 1])
ln2 = (f"loudnorm=I=-14:TP=-2:LRA=11:linear=true:measured_I={LN['input_i']}:measured_TP={LN['input_tp']}:"
       f"measured_LRA={LN['input_lra']}:measured_thresh={LN['input_thresh']}:offset={LN['target_offset']}")
fc2 = fc + [f'{pre},{ln2},aresample=192000,alimiter=limit=0.75:attack=2:release=60:level=disabled,aresample=48000,alimiter=limit=0.75:attack=1:release=40:level=disabled,asetpts=N/SR/TB,atrim=end_sample={round(N_MAIN / FPS * 48000)},afade=t=out:st={N_MAIN / FPS - C.get("end_fade", 0.01):.4f}:d={C.get("end_fade", 0.01)}[main]']
E = C['endcard']
fc2.append(f'[1:a]atrim={E["from"]}:{E["to"]},asetpts=PTS-STARTPTS,aresample=48000,volume={A.get("endcard_gain_db", 0)}dB,apad,atrim=end_sample={round(len(ec) / FPS * 48000)}[ec]')
ins = ['-i', SRC, '-i', P(E['src'])]
MU = C.get('music')                             # [A] {src, start, gain_db, duck_threshold, duck_ratio}: bed ducked by the voice
SFXM = C.get('sfx', {})                         # [A] {transition kind: [file, gain_db, offset_s]}, plus 'events': [[t, file, gain_db]]
events = [(t_b + SFXM[kind][2], SFXM[kind][0], SFXM[kind][1]) for t_b, kind in FX_LOG if kind in SFXM]
events += [(t_e, f, g) for t_e, f, g in SFXM.get('events', [])]
if not MU and not events:
    fc2.append('[main][ec]concat=n=2:v=0:a=1[aout]')
else:
    fc2.append('[main]aformat=channel_layouts=stereo[mainS];[ec]aformat=channel_layouts=stereo[ecS];'
               '[mainS][ecS]concat=n=2:v=0:a=1[vo]')
    total = N_MAIN / FPS + (E['to'] - E['from'])
    mix = ['[vo1]']; k = 2
    if MU:
        ins += ['-i', P(MU['src'])]
        fc2.append(f'[vo]asplit=2[vo1][key];[{k}:a]atrim=start={MU.get("start", 0)}:duration={total:.3f},asetpts=PTS-STARTPTS,'
                   f'aresample=48000,aformat=channel_layouts=stereo,volume={MU.get("gain_db", -16)}dB,'
                   f'equalizer=f=1800:t=q:w=1:g=-6,equalizer=f=3500:t=q:w=1:g=-5[mu];'
                   f'[mu][key]sidechaincompress=threshold={MU.get("duck_threshold", 0.02)}:ratio={MU.get("duck_ratio", 6)}:'
                   f'attack=20:release=400:makeup=1[mud]')
        mix.append('[mud]'); k += 1
    else:
        fc2.append('[vo]anull[vo1]')
    for j, (t_e, f, g) in enumerate(events):
        ins += ['-i', P(f)]; ms = max(0, int(round(t_e * 1000)))
        fc2.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,adelay={ms}|{ms}[sx{j}]')
        mix.append(f'[sx{j}]'); k += 1
    fc2.append(f'{"".join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,'
               'aresample=192000,alimiter=limit=0.75:attack=1:release=40:level=disabled,aresample=48000[aout]')
    INFO.append(f'audio: music {"on" if MU else "off"}, sfx {[(round(t, 2), f.split("/")[-1], g) for t, f, g in events]}')
tmpa = args.out + '.a.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + ins + ['-filter_complex', ';'.join(fc2), '-map', '[aout]',
                '-ac', '2', tmpa], check=True)
if args.qc:                                     # [A] voice-only stem: with music in the mix, QC measures sync on the voice
    stem = fc2[:len(fc) + 2] + ['[main][ec]concat=n=2:v=0:a=1[vstem]']
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-i', P(E['src']), '-filter_complex', ';'.join(stem),
                    '-map', '[vstem]', '-ac', '1', '-ar', '16000', args.qc.replace('.json', '.voice.wav')], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmpv, '-i', tmpa, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-c:a', 'aac', '-b:a', '192k', '-t', f'{(N_MAIN + len(ec)) / FPS:.4f}', '-movflags', '+faststart', args.out], check=True)   # [A] exact length; -shortest dropped trailing video frames
os.remove(tmpv); os.remove(tmpa)

if args.qc:
    json.dump({'fps': FPS, 'size': [OW, OH], 'n_main': N_MAIN, 'n_end': len(ec), 'warn': sorted(warn),
               'chunks': [{'text': c['text'], 'who': c['who'], 't0': round(c['t0'], 3), 't1': round(c['t1'], 3),
                           'w0': round(src_t_to_out_t(c['start']), 3), 'w1': round(c['t1w'], 3), 'at_cut': c['at_cut']} for c in chunks],
               'boxes': qc_boxes, 'faces': [(i, m, w, list(map(float, r)), list(map(float, f))) for i, m, w, r, f in qc_faces],
               'out_src': out_src, 'sections': out_sec,
               'fx_frames': sorted(set(FX) | {0}) + [N_MAIN + j for j in range(len(EC_N))], 'transitions': FX_LOG}, open(args.qc, 'w'))
print('done', args.out, 'transitions:', FX_LOG, 'warnings:', sorted(warn))
for m in INFO: print('info:', m)
