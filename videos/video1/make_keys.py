"""Rebuild sfx/keys.npy (single keystrokes) from Mixkit typing recordings 1386 and 2537."""
import numpy as np, subprocess
sr = 48000
def load(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','48000','-f','f32le','-'],capture_output=True).stdout,dtype=np.float32).copy()
pool = []
for f in ['1386', '2537']:
    a = load(f + '.mp3'); hop = 240; e = np.array([np.sqrt((a[i:i+hop]**2).mean()) for i in range(0, len(a)-hop, hop)])
    thr = np.percentile(e, 90) * 0.6; last = -999
    for i in range(1, len(e)):
        if e[i] > thr and e[i-1] <= thr and i - last > 25:
            s = i*hop - 240; seg = a[max(s,0):s+int(0.09*sr)].copy()
            if len(seg) == int(0.09*sr):
                fade = np.linspace(1, 0, int(0.03*sr)); seg[-len(fade):] *= fade; pool.append(seg/np.abs(seg).max())
            last = i
np.save('keys.npy', np.array(pool[:60])); print('keystrokes', len(pool))
