"""E_text.txt -> aligner input. [..] marks Bill (host); numbers carry their spoken form in 'say'."""
import json, re, sys
SAY = {'220': 'two twenty', '330-ish': 'three thirty ish', '340-ish': 'three forty ish', 'ARV.': 'A R V', 'ARVs.': 'A R VS',
       '280.': 'two eighty', '280': 'two eighty', '200.': 'two hundred', '290.': 'two ninety', '10,': 'ten', '10': 'ten',
       '18': 'eighteen', '220.': 'two twenty', '220,': 'two twenty', 'coming-to-Jesus': 'coming to jesus', 'Wow.': 'well wow', '400s.': 'fours', '400s,': 'fours', 'short-term': 'short term'}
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
