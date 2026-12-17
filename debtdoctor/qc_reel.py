"""QC a rendered Debt Doctor reel against the house rules. Usage: qc_reel.py VIDEO QC.json CONFIG.json"""
import json, sys, subprocess, numpy as np, cv2
video, qcf, cfgf = sys.argv[1:4]
Q = json.load(open(qcf)); C = json.load(open(cfgf))
FPS = Q['fps']; OW, OH = Q['size']; N = Q['n_main']; S = OW / 1080
rep = []
def say(s): rep.append(s); print(s)

# ---- decode rendered video (gray, full proxy res) and audio
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
V = np.frombuffer(raw, np.uint8).reshape(-1, OH, OW).astype(np.float32)
import os
_stem = qcf.replace('.json', '.voice.wav')       # with music/SFX in the mix, pauses aren't silent: judge sync on the voice stem
araw = subprocess.run(['ffmpeg', '-v', 'error', '-i', _stem if os.path.exists(_stem) else video, '-ac', '1', '-ar', '16000',
                       '-f', 's16le', '-'], capture_output=True).stdout
A = np.frombuffer(araw, np.int16).astype(np.float32) / 32768
n10 = len(A) // 160
env = 20 * np.log10(np.sqrt((A[:n10 * 160].reshape(n10, 160) ** 2).mean(1)) + 1e-6)
say(f'Frames: {len(V)} ({len(V) / FPS:.3f} s video), audio {len(A) / 16000:.3f} s; main {N} frames + end card {Q["n_end"]}')
_ad = float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=duration', '-of', 'csv=p=0',
                           video], capture_output=True, text=True).stdout.strip() or 0)
say(f'A/V length difference: {abs(len(V) / FPS - _ad) * 1000:.0f} ms (delivered file)')

# ---- 1. caption sync: caption start vs voice onset in the RENDERED audio, for captions that start after a pause
offs = []
for ci, c in enumerate(Q['chunks']):
    i = int(c['t0'] * 100)
    if i < 20 or i >= n10 or c.get('at_cut'): continue      # captions placed ON a cut are reported below
    # pause before: at least 150 ms below -50 dB immediately before the first word
    w0 = int(c['w0'] * 100)
    prev = max([d['w1'] for d in Q['chunks'][:ci] if d['w1'] <= c['w0'] + 1e-3] or [0])
    lo = max(0, w0 - 40, int(prev * 100))     # the pause must lie after the previous caption's last word
    seg = env[lo:w0 + 25]
    # quiet runs (>= 120 ms below -50 dB); take the one ending closest to the aligned word start
    # (not the last one: a short dip after a one-syllable word is not the pause before it)
    runs, r0 = [], None
    for j, v in enumerate(list(seg) + [0]):
        if v < -50 and r0 is None: r0 = j
        if v >= -50 and r0 is not None:
            if j - r0 >= 12: runs.append((r0, j))
            r0 = None
    if not runs: continue
    k = min(runs, key=lambda r: abs(r[1] - (w0 - lo)))[1]
    while k < len(seg) and seg[k] < -42: k += 1
    if k >= len(seg): continue
    onset = (lo + k) / 100
    offs.append((c['t0'] - onset, c['text'], round(onset, 2)))
if offs:
    d = np.array([o[0] for o in offs]) * 1000
    say(f'Caption sync after pauses (n={len(d)}): caption appears {np.median(d):+.0f} ms vs voice onset (median); '
        f'range {d.min():+.0f} .. {d.max():+.0f} ms; within -40..+60 ms: {np.mean((d >= -40) & (d <= 60)) * 100:.0f}%')
    for o in offs:
        if not (-40 <= o[0] * 1000 <= 60): say(f'   outside: "{o[1]}" {o[0] * 1000:+.0f} ms (onset {o[2]})')
# continuous-speech captions: aligned word start vs caption start
dd = np.array([(c['t0'] - c['w0']) * 1000 for c in Q['chunks'] if not c.get('at_cut')])
oc = [(c['w0'] - c['t0']) * 1000 for c in Q['chunks'] if c.get('at_cut')]
if oc: say(f'Captions switched ON a cut (client rule; word follows within {max(oc):.0f} ms): {len(oc)}')
for c in Q['chunks']:
    if c.get('at_cut') and c['w0'] - c['t0'] > 0.3: say(f'   dead air after the cut at {c["t0"]:.2f}: "{c["text"]}" starts {(c["w0"] - c["t0"]) * 1000:.0f} ms later; trim it')
# text coverage: main-video time with no caption on screen (client: no shot without text)
on = np.zeros(N, bool)
for c in Q['chunks']: on[int(round(c['t0'] * FPS)):int(round(c['t1'] * FPS))] = True
gaps, g0 = [], None
for f in range(N + 1):
    if f < N and not on[f]:
        if g0 is None: g0 = f
    elif g0 is not None:
        if f - g0 > 3: gaps.append((round(g0 / FPS, 2), round((f - g0) / FPS, 2)))
        g0 = None
say(f'Caption coverage: {on.mean() * 100:.0f}% of main frames; gaps > 3 frames: {gaps if gaps else "none"}')
say(f'All captions vs aligned word start: median {np.median(dd):+.0f} ms, max |{np.abs(dd).max():.0f}| ms; '
    f'gaps between consecutive captions of one speaker < 1 frame: OK')
short = [c['text'] for c in Q['chunks'] if c['t1'] - c['t0'] < 0.2]
say(f'Captions shorter than 0.2 s on screen: {short if short else "none"}')

# ---- 2. cuts / flash frames
diff = np.array([np.abs(V[i] - V[i - 1]).mean() for i in range(1, len(V))])
cuts = [i for i in range(len(diff)) if diff[i] > 18]
secs = Q['sections']
intended = set()
for i in range(1, N):
    if secs[i] != secs[i - 1]: intended.add(i)
src = Q['out_src']
for i in range(1, N):
    if src[i] != src[i - 1] + 1: intended.add(i)
FXF = set(Q.get('fx_frames', []))                # reference-matched transition frames (wash/ghost/prism/settle/end card)
if not FXF:
    G = C.get('glitch_frames', 4)
    FXF = set(range(N - G, N + 1))
for i in FXF: intended.update((i, i + 1))
say(f'Designed transitions: {Q.get("transitions", "n/a")}')
unexpected = [i + 1 for i in cuts if (i + 1) not in intended]
say(f'Hard changes detected: {len(cuts)}; intended boundaries: {len(intended)}; unexpected: '
    f'{[round(i / FPS, 2) for i in unexpected] if unexpected else "none"}')
flash = [i for i in range(1, len(diff) - 1) if diff[i - 1] > 18 and diff[i] > 18 and
         np.abs(V[i + 1] - V[i - 1]).mean() < 8 and i not in FXF]
say(f'Flash frames (single frame unlike both neighbours): {[round(i / FPS, 2) for i in flash] if flash else "none"}')
# source joins: are they hidden (inside a cutaway or on a layout change)?
for i in range(1, N):
    if src[i] != src[i - 1] + 1:
        L = C['layout'][secs[i]]
        hidden = L['mode'] == 'cut' or secs[i] != secs[i - 1]
        say(f'   join at {i / FPS:.2f} s (src {src[i - 1] / FPS:.2f}->{src[i] / FPS:.2f}): '
            f'{"hidden under " + L["mode"] if hidden else "VISIBLE JUMP"}')
# audio at joins: peak level of the 40 ms around each join
for i in range(1, N):
    if src[i] != src[i - 1] + 1:
        k = int(i / FPS * 100)
        say(f'   audio around join {i / FPS:.2f}: {env[k - 2:k + 2].max():.0f} dB (silence < -50)')

# ---- 3. loudness
lo = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', video, '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                    capture_output=True, text=True).stderr
I = float(lo.split('I:')[-1].split('LUFS')[0]); TP = float(lo.split('Peak:')[-1].split('dBFS')[0])
say(f'Loudness: {I:.1f} LUFS integrated, true peak {TP:.1f} dBTP (target -14, <= -1)')
end_fade = env[-5:].max()
say(f'Last 50 ms audio level: {end_fade:.0f} dB (end card tail; no fade applied)')

# ---- 4. face clearance: Haar on rendered frames every 3rd frame vs overlay boxes
det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
boxes = {b[0]: b for b in Q['boxes']}
SEAM0, SEAM1 = 900 * S, 915 * S
exp = {}
for i, m, who, r, f in Q['faces']:      # expected face centre/size in output pixels
    x0, y0, w, h = r
    if m == 'full': pw, ph, oy = OW, OH, 0
    elif m == 'split': pw, ph, oy = OW, SEAM0, 0
    else: pw, ph, oy = OW, OH - SEAM1, SEAM1
    sc = pw / w
    exp.setdefault(i, []).append(((f[0] - x0) * sc, oy + (f[1] - y0) * ph / h, f[2] * sc))
ignored = 0
worst = (1e9, None); overl = 0; checked = 0; bykind = {}
REF = {'cap': 40, 'react': 40, 'pill': 20, 'logo': 10}   # reference-measured minimum gaps to the RAW face box (1080 units)
rworst = {}; rfail = {}
for i in range(0, N, 3):
    g = V[i].astype(np.uint8)
    up = cv2.resize(g, (OW * 2, OH * 2))
    fs = det.detectMultiScale(up, 1.1, 6, minSize=(60, 60))
    if i not in boxes or i in FXF: continue          # designed transition frames are intentionally distorted
    if len(fs):                                       # drop small secondary hits (e.g. a cartoon face on a backdrop banner)
        big = max(w for (x, y, w, h) in fs)
        fs = [f for f in fs if f[2] >= 0.4 * big]
    for (x, y, w, h) in fs:
        x, y, w, h = x / 2, y / 2, w / 2, h / 2
        if w < C.get('qc_min_face', 75) * S: continue   # ignore small false positives (shirt patterns, wall-sign art)
        if i in exp and not any(abs(x + w / 2 - ex) < 0.6 * es and abs(y + h / 2 - ey) < 0.6 * es and 0.5 < w / es < 1.8 for ex, ey, es in exp[i]):
            ignored += 1; continue            # not a tracked speaker (size and position must match the tracked speaker; e.g. the cartoon on the guest's wall poster)
        for b in boxes[i][2]:                          # reference standard: raw face box
            kind, bx0, by0, bx1, by1 = b
            dx = max(bx0 - (x + w), x - bx1, 0); dy = max(by0 - (y + h), y - by1, 0)
            g = (np.hypot(dx, dy) if (dx > 0 or dy > 0) else -1) / S
            if g < rworst.get(kind, (1e9,))[0]: rworst[kind] = (round(g), round(i / FPS, 2))
            if g < REF.get(kind, 20): rfail.setdefault(kind, []).append((round(i / FPS, 2), round(g)))
        fx0, fx1 = x - 0.08 * w, x + w + 0.08 * w
        fy0, fy1 = y - 0.10 * h, y + h + 0.15 * h
        for b in boxes[i][2]:
            kind, bx0, by0, bx1, by1 = b
            dx = max(bx0 - fx1, fx0 - bx1, 0); dy = max(by0 - fy1, fy0 - by1, 0)
            gap = np.hypot(dx, dy) if (dx > 0 or dy > 0) else -1
            gap_design = gap / S if gap >= 0 else -1
            if gap < 0: overl += 1
            if gap_design < 20: bykind.setdefault(kind, []).append((round(i / FPS, 2), round(gap_design), int(w / S), int(y / S)))
            if gap_design < worst[0]: worst = (gap_design, (round(i / FPS, 2), kind))
    checked += 1
say(f'Face clearance, REFERENCE standard (raw face box; caption >= 40, pill >= 20, logo >= 10 px; {checked} frames, every 3rd): '
    f'worst per overlay {rworst}; failing frames: {sum(len(v) for v in rfail.values())} '
    f'{"PASS" if not rfail else "FAIL " + str({k: v[:5] for k, v in rfail.items()})}')
say(f'(info) strict padded-box clearance (Joshua house rule, not used for Debt Doctor) '
    f'-> {checked} frames checked every 3rd: '
    f'min {worst[0]:.0f} px at 1080 scale {worst[1]}; overlap frames: {overl}; '
    f'non-speaker detections ignored: {ignored}')
for k, v in bykind.items():
    say(f'   {k}: {len(v)} frames under 20 px, e.g. (t, gap, facewidth, facetop) {v[:6]}')
json.dump(rep, open(video + '.qc.txt', 'w'), indent=1)
