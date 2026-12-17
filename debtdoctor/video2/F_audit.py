"""Word-by-word sync audit: large-v3 word starts on each kept segment's own audio vs the CTC words in the words file.
Prints words whose starts differ by > 0.12 s with the 20 ms envelope around both candidates, so each can be judged.
Usage: F_audit.py CONFIG.json"""
import json, subprocess, sys, difflib, numpy as np
from faster_whisper import WhisperModel
C = json.load(open(sys.argv[1])); W = json.load(open(C['words']))
m = WhisperModel('large-v3', device='cpu', compute_type='int8')
norm = lambda s: ''.join(ch for ch in s.lower() if ch.isalnum())
allbad = 0
for a, b in C['segments']:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-to', str(b), '-i', C['src'], '-vn', '-ac', '1', '-ar', '16000',
                          '-f', 's16le', '-'], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(x, language='en', beam_size=5, word_timestamps=True)
    wh = [(norm(w.word), a + w.start) for s in segs for w in s.words]
    ct = [(norm(w['w']), w['s']) for w in W if a - 0.05 <= w['s'] <= b]
    sm = difflib.SequenceMatcher(a=[t for t, _ in ct], b=[t for t, _ in wh], autojunk=False)
    diffs = []
    for blk in sm.get_matching_blocks():
        for i in range(blk.size):
            (t, s1), (_, s2) = ct[blk.a + i], wh[blk.b + i]
            diffs.append(s1 - s2)
            if abs(s1 - s2) > 0.12: print(f'  {a:.2f} "{t}" ctc {s1:.2f} whisper {s2:.2f} ({s1 - s2:+.2f})'); allbad += 1
    unmatched = [t for t, _ in ct if t not in {u for u, _ in wh}]
    print(f'seg {a:.3f}-{b:.3f}: {len(ct)} words, matched {len(diffs)}, median ctc-whisper {np.median(diffs) if diffs else 0:+.3f} s'
          + (f', text diff ctc-only {unmatched}' if unmatched else ''), flush=True)
print('words > 120 ms apart:', allbad)
