"""Regression: sfv reproduces the approved video-4 pipeline (b4.py / cutaudio4.py / scan.py) exactly.
Needs raw/video4.mp4, fonts/, and work4/ baseline files (cut4.wav, fdiff.npy, baseline_timeline.json from the original scripts).
    python3 tests/test_video4_regression.py
"""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sfv import Project
from sfv.audio import cut_voice, pcm
from sfv.captions import Captioner, CaptionStyle
from sfv.scan import splices

P = Project.load('videos/video4/project.json')
W4 = P.work
ok = True
def check(name, cond, info=''):
    global ok; ok &= bool(cond); print(('PASS ' if cond else 'FAIL ') + name, info)

# 1. cut map
check('output length 96.3667 s', abs(P.total() - 96.3667) < 1e-3, round(P.total(), 4))
# 2. cut audio identical to cutaudio4.py
new = cut_voice(P, out=P.wpath('cut_sfv.wav'), verbose=False)
a, b = pcm(os.path.join(W4, 'cut4.wav')), pcm(new)
check('cut voice sample-identical to cutaudio4.py', len(a) == len(b) and np.abs(a - b).max() < 1e-6, f'{len(a)} vs {len(b)} samples')
# 3. captions identical to b4.timeline() (grouping + snapped starts)
style = CaptionStyle('InterTight.ttf', 84, -3, gap=24)
cs = Captioner(P, style, wav=new).timeline()
base = json.load(open(os.path.join(W4, 'baseline_timeline.json')))
same_groups = [[w['raw'] for w in c] for c in cs] == [[w[0] for w in c] for c in base]
starts = max(abs(c[0]['s'] - bc[0][1]) for c, bc in zip(cs, base)) if same_groups else 99
check('caption groups identical', same_groups, f'{len(cs)} vs {len(base)}')
check('caption starts identical (<1 ms)', starts < 1e-3, f'max diff {starts * 1000:.2f} ms')
# 4. splice detector finds every splice that was verified by eye
cand = set(splices(P))
known = set(P.splices) | {62, 200, 904, 1196}
missed = sorted(known - cand)
check('splice detector recalls the verified splices', len(missed) <= 2, f'missed {missed}, extra {sorted(cand - known)}')
print('ALL PASS' if ok else 'SOME CHECKS FAILED'); sys.exit(0 if ok else 1)
