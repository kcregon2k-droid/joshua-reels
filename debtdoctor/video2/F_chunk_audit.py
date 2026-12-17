"""Caption-chunk sync audit: for every caption, find the nearest syllable onset in the source (10 ms envelope rising
>= 10 dB within 50 ms, ending above -40 dB) within +-200 ms of the caption's source start and print the offset.
Usage: F_chunk_audit.py CONFIG.json QC.json"""
import json, subprocess, sys, numpy as np
C = json.load(open(sys.argv[1])); Q = json.load(open(sys.argv[2])); FPS = C['fps']
segs = [(round(a * FPS) / FPS, round(b * FPS) / FPS) for a, b in C['segments']]
def out2src(t):
    acc = 0
    for a, b in segs:
        if t < acc + (b - a) - 1e-6: return a + (t - acc)
        acc += b - a
a0 = segs[0][0] - 1
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a0), '-t', str(segs[-1][1] - a0 + 1), '-i', C['src'], '-vn', '-ac', '1',
                      '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; n = len(x) // 160
E = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-6)
for ga, gb, db in C.get('gain_spans', []): E[int((ga - a0) * 100):int((gb - a0) * 100)] += db
on = [i for i in range(5, n) if E[i] > -40 and E[i] - E[i - 5:i].min() >= 10 and E[i - 1] - E[max(0, i - 6):i - 1].min() < 10]
on = np.array(on) / 100 + a0
offs = []
for c in Q['chunks']:
    s = out2src(c['t0'])
    if s is None: continue
    near = on[np.abs(on - s) <= 0.2]
    if len(near) == 0: print(f'{c["t0"]:6.2f} "{c["text"]}": no clear onset within 200 ms (mid-syllable)'); continue
    d = s - near[np.argmin(np.abs(near - s))]; offs.append(d)
    flag = '  <-- check' if abs(d) > 0.1 else ''
    print(f'{c["t0"]:6.2f} "{c["text"]}": caption {d * 1000:+.0f} ms vs nearest onset{flag}')
offs = np.array(offs)
print(f'chunks {len(Q["chunks"])}, with onset {len(offs)}: median {np.median(offs)*1000:+.0f} ms, |d|<=100 ms: {np.mean(np.abs(offs) <= 0.1)*100:.0f}%')
