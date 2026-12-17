"""Snap layout cuts onto caption starts, so a new shot always opens with its new caption (never a caption that
appears a frame or two before or after the cut). Caption timing does not depend on the layout, so one pass after a
render is enough.

Usage: snap_layout.py CONFIG.json QC.json   (QC.json from build_reel.py --qc; rewrites CONFIG in place)
Boundaries that coincide with a source join (segment edge) are left alone: the join itself is the cut.
"""
import json, math, sys

cfg_path, qc_path = sys.argv[1:3]
C = json.load(open(cfg_path)); Q = json.load(open(qc_path))
FPS = Q['fps']; segs = C['segments']
edges = {round(x, 4) for a, b in segs for x in (a, b)}

def o2s(t):
    acc = 0.0
    for a, b in segs:
        n = (round(b * FPS) - round(a * FPS)) / FPS
        if t < acc + n - 1e-9: return round(a * FPS) / FPS + (t - acc)
        acc += n
    return segs[-1][1]

starts = [c['t0'] for c in Q['chunks']]
L = C['layout']; moved = []
for k in range(1, len(L)):
    b = L[k]['from']
    if L[k - 1]['to'] != b or round(b, 4) in edges: continue         # a join (gap in the layout) or a segment edge
    # output time of this boundary, then the caption start nearest to it (within 0.3 s)
    bo = None; acc = 0.0
    for a, e in segs:
        if a - 1e-6 <= b <= e + 1e-6: bo = acc + (b - round(a * FPS) / FPS); break
        acc += (round(e * FPS) - round(a * FPS)) / FPS
    if bo is None: continue
    near = [s for s in starts if abs(s - bo) <= 0.3]
    if not near: continue
    s = min(near, key=lambda x: abs(x - bo))
    f = math.ceil(s * FPS - 1e-6) / FPS                                # first frame showing the caption
    nb = round(round(o2s(f) * FPS) / FPS, 4)
    if abs(nb - b) > 1e-4:
        L[k - 1]['to'] = L[k]['from'] = nb; moved.append((b, nb))
json.dump(C, open(cfg_path, 'w'), indent=1); open(cfg_path, 'a').write('\n')
print('snapped', len(moved), 'cuts:', moved)
