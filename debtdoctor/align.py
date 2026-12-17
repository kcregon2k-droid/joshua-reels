"""CTC forced alignment of a known word list to audio (wav2vec2-base-960h ONNX, no torch).

Usage: align.py WORDS.json SRC_VIDEO T0 T1 OUT.json
WORDS.json: [{'w': surface word, 's':..., 'e':...}] (order = spoken order; times are only used as a fallback)
            optional 'say': how it is actually pronounced (e.g. '220' said 'two twenty'); used for alignment only
Output: same words with 's','e' replaced by aligned times (20 ms resolution) and 'score' (mean char log-prob).
"""
import json, sys, re, subprocess, numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download

words_f, src, t0, t1, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
REPO = 'Xenova/wav2vec2-base-960h'
vocab = json.load(open(hf_hub_download(REPO, 'vocab.json')))
model = hf_hub_download(REPO, 'onnx/model.onnx')
sess = ort.InferenceSession(model, providers=['CPUExecutionProvider'])

raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0), '-i', src, '-vn', '-ac', '1', '-ar', '16000',
                      '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
# logits in overlapping windows (30 s, 2 s overlap) to bound memory
SR, HOP = 16000, 320
win, ov = 30 * SR, 2 * SR
logp_parts = []
pos = 0
while pos < len(x):
    seg = x[pos:pos + win]
    segn = (seg - seg.mean()) / (seg.std() + 1e-7)
    lg = sess.run(None, {sess.get_inputs()[0].name: segn[None, :]})[0][0]
    lg = lg - lg.max(1, keepdims=True); lp = lg - np.log(np.exp(lg).sum(1, keepdims=True))
    keep_from = 0 if pos == 0 else (ov // 2) // HOP
    keep_to = len(lp) if pos + win >= len(x) else len(lp) - (ov // 2) // HOP
    logp_parts.append(lp[keep_from:keep_to])
    if pos + win >= len(x): break
    pos += win - ov
logp = np.concatenate(logp_parts)
T = len(logp)
frame_dt = (len(x) / SR) / T

ONES = 'ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE THIRTEEN FOURTEEN FIFTEEN SIXTEEN SEVENTEEN EIGHTEEN NINETEEN'.split()
TENS = 'ZERO TEN TWENTY THIRTY FORTY FIFTY SIXTY SEVENTY EIGHTY NINETY'.split()
def num2words(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + ' HUNDRED' + ('' if n % 100 == 0 else ' ' + num2words(n % 100))
    if n < 1_000_000: return num2words(n // 1000) + ' THOUSAND' + ('' if n % 1000 == 0 else ' ' + num2words(n % 1000))
    return str(n)
def spoken(w):
    s = w.upper().replace('%', ' PERCENT').replace('$', '').replace('-', ' ')
    s = re.sub(r'\d+', lambda m: ' ' + num2words(m.group()) + ' ', s)
    s = re.sub(r"[^A-Z' ]", '', s)
    return [p for p in s.split() if p]

W = json.load(open(words_f))
tokens, owner = [], []          # token ids and which word they belong to; '|' between words
for wi, w in enumerate(W):
    parts = spoken(w.get('say', w['w']))
    for pi, p in enumerate(parts):
        if tokens:
            tokens.append(vocab['|']); owner.append(-1)
        for ch in p:
            tokens.append(vocab.get(ch, vocab['<unk>'])); owner.append(wi)
blank = vocab['<pad>']
L = len(tokens)
# Viterbi over the blank-interleaved state sequence
S = 2 * L + 1
lab = np.full(S, blank); lab[1::2] = tokens
NEG = -1e9
dp = np.full(S, NEG); dp[0] = logp[0, blank]; dp[1] = logp[0, lab[1]]
bp = np.zeros((T, S), np.int8)  # 0 stay, 1 from s-1, 2 from s-2
skip_ok = np.zeros(S, bool)
skip_ok[3::2] = lab[3::2] != lab[1:-2:2]
for t in range(1, T):
    stay = dp
    m1 = np.concatenate([[NEG], dp[:-1]])
    m2 = np.concatenate([[NEG, NEG], dp[:-2]]); m2 = np.where(skip_ok, m2, NEG)
    stack = np.stack([stay, m1, m2])
    arg = stack.argmax(0); best = stack.max(0)
    dp = best + logp[t, lab]
    bp[t] = arg
# backtrack from the better of the two final states
s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
path = np.zeros(T, int)
for t in range(T - 1, -1, -1):
    path[t] = s
    s = int(s) - int(bp[t, s])
# word spans
first = {}; last = {}; scr = {}
for t in range(T):
    st = path[t]
    if st % 2 == 1:
        k = (st - 1) // 2
        wi = owner[k]
        if wi >= 0:
            first.setdefault(wi, t); last[wi] = t
            scr.setdefault(wi, []).append(logp[t, lab[st]])
res = []
for wi, w in enumerate(W):
    if wi in first:
        res.append(dict(w, s=round(t0 + first[wi] * frame_dt, 3), e=round(t0 + (last[wi] + 1) * frame_dt, 3),
                        score=round(float(np.mean(scr[wi])), 2)))
    else:
        res.append(dict(w, score=None))
json.dump(res, open(out, 'w'), indent=0)
low = [(r['w'], r['s'], r['score']) for r in res if r['score'] is not None and r['score'] < -3]
print(f'{len(res)} words aligned, frame {frame_dt * 1000:.1f} ms; low-confidence: {low}')
