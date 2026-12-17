"""Merge word lists: timing from a better-timed pass (large-v3, shifted), surface text/punctuation from medium.
Word starts that fall in silence are snapped to the next voice onset; word ends are capped at the next start.
Usage: merge_words.py MEDIUM.json LARGE_ABS.json SRC_VIDEO T0 T1 OUT.json [shift]"""
import json, sys, difflib, subprocess, numpy as np
med, lg, src, t0, t1, out = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
shift = float(sys.argv[7]) if len(sys.argv) > 7 else -0.04
M = [w for w in json.load(open(med)) if t0 - 1 <= w['s'] <= t1 + 1]
L = [dict(w, s=w['s'] + shift, e=w['e'] + shift) for w in json.load(open(lg)) if t0 - 1 <= w['s'] <= t1 + 1]
norm = lambda s: s.lower().strip('.,?!-').replace('-', '')
a = [norm(w['w']) for w in M]; b = [norm(w['w']) for w in L]
res = []
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if tag == 'equal':
        for k in range(i2 - i1):
            res.append({'w': M[i1 + k]['w'], 's': L[j1 + k]['s'], 'e': L[j1 + k]['e']})
    else:  # trust large-v3 words, keep its timing
        for k in range(j1, j2):
            w = L[k]['w']
            res.append({'w': w, 's': L[k]['s'], 'e': L[k]['e'], 'from': 'large'})
# audio envelope
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0 - 1), '-t', str(t1 - t0 + 2), '-i', src, '-vn', '-ac', '1', '-ar', '16000',
                      '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; n = len(x) // 160
env = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-6)
E0 = t0 - 1
def e_at(t): return env[min(max(int((t - E0) * 100), 0), n - 1)]
for w in res:
    if max(e_at(w['s']), e_at(w['s'] + 0.02)) < -55:          # start lies in silence -> next onset
        i = int((w['s'] - E0) * 100)
        while i < n - 1 and env[i] < -45: i += 1
        w['s'] = round(E0 + i / 100, 3); w['snapped'] = True
for k, w in enumerate(res):
    nxt = res[k + 1]['s'] if k + 1 < len(res) else w['e']
    w['e'] = round(min(max(w['e'], w['s'] + 0.06), nxt), 3)
    w['s'] = round(w['s'], 3)
res = [w for w in res if t0 <= w['s'] <= t1]
json.dump(res, open(out, 'w'), indent=0)
print(len(res), 'words;', sum(1 for w in res if w.get('snapped')), 'snapped;', 'large-only:', [w['w'] for w in res if w.get('from')])
