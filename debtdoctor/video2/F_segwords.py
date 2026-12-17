"""F words: each kept segment is force-aligned on its own (align.py), so no word can drift across a cut.
Text per segment was confirmed by large-v3 on that exact audio. Bill (host) = 1138.7-1162.3.
Usage: F_segwords.py OUT.json   (writes work/debtdoctor/F_seg*.json on the way)"""
import json, subprocess, sys
SRC = 'raw/debtdoctor/v2_raw.mp4'
SAY = {'$100K': 'a hundred thousand', 'catch-up': 'catch up'}
SEGS = [
 (1131.500, 1138.625, "When you're playing catch-up at price reductions, people start to think something's wrong, something's wrong. Yeah, you're just not going to get there."),
 (1139.333, 1142.125, "We've been guilty of that ourselves in our own portfolio."),
 (1143.875, 1149.333, "I've actually had real estate brokers argue with me when I wanted to list the property lower."),
 (1150.042, 1151.333, "And I was right."),
 (1152.125, 1155.958, "I ended up selling the property lower than what we would have originally."),
 (1156.292, 1162.083, "Because we listed at $100K too high to begin with. And what was this broker out to prove?"),
 (1167.625, 1172.542, "I'm not saying they all do this, because they certainly don't. But, yeah, there are some. And we still have that experience today."),
 (1173.750, 1175.167, "I do a lot of commercial stuff that"),
 (1175.500, 1180.292, "we'll buy for our own portfolio. take the market, like, no, I think it's here. I think this is the cap rate. Like,"),
 (1180.750, 1184.083, "dude, they don't count if they don't sell, my friend. What is the point?"),
]
out = []
for k, (a, b, txt) in enumerate(SEGS):
    win = [dict(w=t, s=0, e=0, **({'say': SAY[t.strip('.,?')]} if t.strip('.,?') in SAY else {})) for t in txt.split()]
    fi, fo = f'work/debtdoctor/F_seg{k}_in.json', f'work/debtdoctor/F_seg{k}.json'
    json.dump(win, open(fi, 'w'))
    subprocess.run(['python3', 'debtdoctor/align.py', fi, SRC, str(a - 0.02), str(b + 0.02), fo], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for w in json.load(open(fo)):
        w['seg'] = k
        if 1138.7 <= w['s'] < 1162.3: w['who'] = 'host'
        if k == 2 and w['w'] == "I've" and w['s'] > 1144.1:   # CTC put it on the next word; envelope + large-v3: 1143.92
            w['s'], w['fixed'] = 1143.92, 'envelope'
        out.append(w)
# 'cap rate' is one caption token (otherwise the 3-word grouping leaves a 0.18 s 'is the' flash)
# and "no, I think" likewise (the 15-character caption limit would otherwise leave 'I think' on screen < 0.2 s)
for i in range(len(out) - 1):
    for seq in (('cap', 'rate.'), ('no,', 'I', 'think'), ('take', 'the', 'market,'), ("it's", 'here.')):
        if i + len(seq) <= len(out) and tuple(w['w'] for w in out[i:i + len(seq)]) == seq:
            out[i]['w'], out[i]['e'] = ' '.join(x.strip(',') for x in seq[:-1]) + ' ' + seq[-1], out[i + len(seq) - 1]['e']
            for w in out[i + 1:i + len(seq)]: w['w'] = None
out = [w for w in out if w['w'] is not None]
json.dump(out, open(sys.argv[1], 'w'), indent=0)
print(len(out), 'words')
for w in out:
    if w.get('score', 0) < -2.5: print('low', w['w'], w['s'], w.get('score'))
