"""Post-fix E alignment: Bill's quiet 'So he lost money on it' (CTC scores -3..-8) gets the timings from an independent
large-v3 pass on the 1074.6-1079.6 window, checked against the envelope (voice 1077.04-1077.72, 'on it' 1077.88-1078.30).
Then attach speaker tags. Usage: E_postfix.py ALIGNED.json WORDS_IN.json OUT.json"""
import json, sys
al, win, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
FIX = {('So', 1077.0): (1077.04, 1077.14), ('he', 1077.2): (1077.14, 1077.30), ('lost', 1077.5): (1077.30, 1077.52),
       ('money', 1077.9): (1077.52, 1077.74), ('on', 1078.2): (1077.88, 1078.06), ('it.', 1078.3): (1078.06, 1078.28)}
for w, wi in zip(al, win):
    for (txt, t), (s, e) in FIX.items():
        if w['w'] == txt and abs(w['s'] - t) < 0.12:
            w['s'], w['e'], w['fixed'] = s, e, 'large-v3 window'
    if wi.get('who'): w['who'] = wi['who']
json.dump(al, open(out, 'w'), indent=0)
print(sum(1 for w in al if w.get('fixed')), 'words fixed;', sum(1 for w in al if w.get('who')), 'host words')
