"""F_text.txt -> aligner input. [..] marks Bill (host); numbers carry their spoken form in 'say'."""
import json, re, sys
SAY = {"$100K": "a hundred thousand", "20-some-odd": "twenty some odd", "catch-up": "catch up"}
txt = open(sys.argv[1]).read().split()
out, host = [], False
for t in txt:
    h = host or t.startswith('[')
    if t.startswith('['): t = t[1:]
    if t.endswith(']'): t, host_end = t[:-1], True
    else: host_end = False
    w = {'w': t, 's': 0, 'e': 0}
    if t in SAY: w['say'] = SAY[t]
    if h: w['who'] = 'host'
    out.append(w)
    host = h and not host_end
json.dump(out, open(sys.argv[2], 'w'), indent=0)
print(len(out), 'words;', [w['w'] for w in out if w.get('who')])
