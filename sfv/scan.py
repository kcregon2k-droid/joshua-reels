"""Source analysis for a new video. Run each step and READ the output before deciding anything.

    python3 -m sfv.scan transcribe videos/video5/project.json [medium]     -> words JSON (medium: small drops sentences)
    python3 -m sfv.scan recheck   videos/video5/project.json 29.4-33 38.4-41.6   -> large-v3 second pass on doubtful spans
    python3 -m sfv.scan splices   videos/video5/project.json                -> candidate hidden editor splices (frame-diff spikes)
    python3 -m sfv.scan faces     videos/video5/project.json                -> faces_src.json (every 3rd source frame) + safe lanes
    python3 -m sfv.scan frozen    videos/video5/project.json                -> frozen-audio candidates (unnaturally steady pitch)
    python3 -m sfv.scan repeats   videos/video5/project.json                -> repeated phrases / restarts (cut candidates)
    python3 -m sfv.scan pauses    videos/video5/project.json 30.1 31.0      -> quietest 20 ms points near proposed cut times
"""
import json, os, sys, re
import numpy as np
from .project import Project
from .audio import pcm, dbfs
from .paths import FPS


def _f16(P):
    path = P.wpath('src16k.f32')
    if not os.path.exists(path):
        pcm(P.src, 16000).tofile(path)
    return np.fromfile(path, np.float32)


def transcribe(P, size='medium', out=None):
    from faster_whisper import WhisperModel
    m = WhisperModel(size, device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4)
    # feed the float array: faster-whisper's bundled PyAV can fail to open the mp4 (video 3)
    segs, _ = m.transcribe(_f16(P), word_timestamps=True, language='en', beam_size=5, vad_filter=False,
                           condition_on_previous_text=False)
    res = []
    for s in segs:
        res.append({'start': s.start, 'end': s.end, 'text': s.text,
                    'words': [{'w': w.word, 's': w.start, 'e': w.end, 'p': w.probability} for w in s.words]})
        print(f'{s.start:6.2f}-{s.end:6.2f} {s.text}', flush=True)
    out = out or P.words_json
    json.dump(res, open(out, 'w'), indent=1); print('->', out)
    low = [(round(w['s'], 2), w['w'].strip(), round(w['p'], 2)) for s in res for w in s['words'] if w['p'] < 0.5]
    print('low-confidence words (re-check with `recheck`):', low)


def recheck(P, spans):
    from faster_whisper import WhisperModel
    m = WhisperModel('large-v3', device='cpu', compute_type='int8', cpu_threads=os.cpu_count() or 4); a = _f16(P)
    for lo, hi in spans:
        segs, _ = m.transcribe(a[int(lo * 16000):int(hi * 16000)], word_timestamps=True, language='en', beam_size=5,
                               condition_on_previous_text=False)
        print(lo, hi, ' '.join(f'{w.word.strip()}[{w.start + lo:.2f},{w.probability:.2f}]' for s in segs for w in s.words), flush=True)


def frame_diffs(P):
    import cv2
    path = P.wpath('fdiff.npy')
    if os.path.exists(path): return np.load(path)
    cap = cv2.VideoCapture(P.src); prev = None; d = []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(f, (270, 480)), cv2.COLOR_BGR2GRAY).astype(np.float32)
        d.append(np.abs(g - prev).mean() if prev is not None else 0); prev = g
    d = np.array(d); np.save(path, d); return d


def splices(P, ratio=3.0, floor=4.0):
    """Hidden editor splices: a one-frame spike well above the local median (videos 3-4: spikes 4-22 vs median ~1.2).
    Candidates only: CHECK EACH BY EYE (export the two frames) — fast gestures also spike, but over several frames."""
    d = frame_diffs(P); med = np.median(d[1:]); out = []
    for j in range(1, len(d)):
        loc = np.median(d[max(j - 15, 1):j + 15])
        neigh = max(d[j - 1], d[j + 1] if j + 1 < len(d) else 0)
        if d[j] > floor and d[j] > ratio * loc and d[j] > 1.8 * neigh:
            out.append(j)
    print(f'frames {len(d)}, median diff {med:.2f}; {len(out)} splice candidates (first frame after the join):')
    for j in out: print(f'  {j:5d}  t={j / FPS:6.2f}s  diff {d[j]:5.2f}  (local median {np.median(d[max(j - 15, 1):j + 15]):.2f})')
    print(json.dumps(out))
    return out


def faces(P):
    """Face box every 3rd SOURCE frame (Haar, OpenCV 4.10 — OpenCV 5 has no Haar API) and the safe overlay lane."""
    import cv2
    fc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    cap = cv2.VideoCapture(P.src); i = 0; F = {}
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % 3 == 0:
            fs = fc.detectMultiScale(cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(80, 80))
            if len(fs): F[i] = [int(v) * 2 for v in max(fs, key=lambda r: r[2] * r[3])]
        i += 1
    json.dump(F, open(P.wpath('faces_src.json'), 'w'))
    a = np.array(list(F.values())); x1 = a[:, 0] + a[:, 2]; y1 = a[:, 1] + a[:, 3]
    print(f'faces in {len(F)} of {i // 3 + 1} checked frames')
    print(f'padded face box extents: x {np.percentile(a[:, 0] - a[:, 2] * .08, 1):.0f}..{np.percentile(x1 + a[:, 2] * .08, 99):.0f} '
          f'(max {(x1 + a[:, 2] * .08).max():.0f}), y {np.percentile(a[:, 1] - a[:, 3] * .1, 1):.0f}..{np.percentile(y1 + a[:, 3] * .15, 99):.0f}')
    print('-> right-lane overlays must keep their visible pixels left edge >= (padded x max + 20 px); chest captions below padded y max + 20')
    return F


def frozen(P, thr=0.97):
    """Frozen audio = a run of near-identical pitch periods >= 100 ms at ~0.99 self-similarity. Held vowels peak ~0.87-0.94."""
    a = _f16(P); sr = 16000; P_ = []; ts = np.arange(0, len(a) / sr - 0.07, 0.01)
    for t in ts:
        x = a[int(t * sr):int((t + 0.06) * sr)]; x = x - x.mean()
        if np.sqrt((x ** 2).mean()) < 0.01: P_.append(0); continue
        ac = np.correlate(x, x, 'full')[len(x) - 1:]; lo, hi = sr // 300, sr // 70; k = lo + np.argmax(ac[lo:hi]); P_.append(ac[k] / ac[0])
    P_ = np.array(P_); runs = []; run = 0
    for i, p in enumerate(P_):
        if p > thr: run += 1
        else:
            if run >= 5: runs.append((round(ts[i - run], 2), run * 10))
            run = 0
    print(f'max self-similarity {P_.max():.3f}; runs >= 50 ms above {thr}: {runs or "none"} (frozen audio shows >= 100 ms at ~0.99)')
    top = np.argsort(P_)[::-1][:8]; print('highest moments (check by ear):', [(round(ts[i], 2), round(P_[i], 3)) for i in sorted(top)])
    return runs


def repeats(P, n=3):
    """Repeated n-grams within 12 s: restarts, doubled words, re-takes of a whole line (the usual cut list)."""
    d = json.load(open(P.words_json)); ws = [(re.sub(r'[^a-z\']', '', w['w'].lower()), w['s'], w['e']) for s in d for w in s['words']]
    seen = []
    for k in (1, 2, n, 5):
        for i in range(len(ws) - k):
            g = tuple(x[0] for x in ws[i:i + k])
            if not all(g) or (k == 1 and len(g[0]) < 4): continue
            for j in range(i + k, min(len(ws) - k, i + 40)):
                if tuple(x[0] for x in ws[j:j + k]) == g and ws[j][1] - ws[i + k - 1][2] < (2.0 if k == 1 else 12):
                    seen.append((k, round(ws[i][1], 2), round(ws[j][1], 2), ' '.join(g))); break
    seen.sort(key=lambda x: (x[1], -x[0])); last = -1
    print('repeats (n-words, first at, again at, text) — decide by ear which take to keep (usually the LAST, complete one):')
    for k, a, b, g in seen:
        if a != last: print(f'  {k}  {a:7.2f}  {b:7.2f}  {g}'); last = a


def pauses(P, times, win=0.6):
    """For each proposed cut time: the quietest 20 ms points nearby, so both crossfade edges land in silence (< -55 dB)."""
    a = _f16(P)
    for t in times:
        pts = [(dbfs(a[int(u * 16000):int((u + 0.02) * 16000)]), u) for u in np.arange(t - win, t + win, 0.01)]
        pts.sort(); fr = [(round(u, 2), round(u * FPS, 1), round(db_, 1)) for db_, u in pts[:5]]
        print(f'{t:.2f}s: quietest (t, frame, dB) {fr}')


if __name__ == '__main__':
    cmd, path, *rest = sys.argv[1:]
    P = Project.load(path)
    if cmd == 'transcribe': transcribe(P, *(rest or ['medium']))
    elif cmd == 'recheck': recheck(P, [tuple(map(float, r.split('-'))) for r in rest])
    elif cmd == 'splices': splices(P)
    elif cmd == 'faces': faces(P)
    elif cmd == 'frozen': frozen(P)
    elif cmd == 'repeats': repeats(P)
    elif cmd == 'pauses': pauses(P, [float(x) for x in rest])
    else: print(__doc__)
