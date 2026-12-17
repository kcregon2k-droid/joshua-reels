"""Per-0.25 s lower-face motion for left (host) and right (guest) halves of a 1920x1080 two-up recording."""
import subprocess, sys, numpy as np, json
src, out = sys.argv[1], sys.argv[2]
W, H, FPS = 192, 108, 8
p = subprocess.run(['ffmpeg','-v','error','-i',src,'-vf',f'fps={FPS},scale={W}:{H},format=gray','-f','rawvideo','-'],capture_output=True).stdout
a = np.frombuffer(p, np.uint8).reshape(-1, H, W).astype(np.float32)
d = np.abs(np.diff(a, axis=0))
L = d[:, 35:75, 25:75].mean((1, 2))      # host lower face/torso region
R = d[:, 35:75, 125:175].mean((1, 2))    # guest
k = FPS // 4
n = len(L) // k
json.dump({'step': 0.25, 'L': L[:n*k].reshape(n, k).mean(1).round(3).tolist(),
           'R': R[:n*k].reshape(n, k).mean(1).round(3).tolist()}, open(out, 'w'))
print(n, 'bins')
