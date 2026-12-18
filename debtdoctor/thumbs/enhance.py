"""Grab a raw frame, crop the speaker (head to chest), upscale x2 (Real-ESRGAN ONNX), restore the face
(CodeFormer ONNX, blended back so he still looks like himself) and save the crop + metadata.
Cut-out is a separate step (cutout.py), because the two models together exceed the memory limit.

Usage: enhance.py T X0 X1 OUT_PREFIX [FIDELITY=0.9] [BLEND=0.5] [MIX=0.45]
  T       source time (s) in raw/debtdoctor/v2_raw.mp4
  X0 X1   source x range of the speaker's own tile (0 1920 for full view, 960 1920 for the right split tile)
Writes OUT_PREFIX_hd.png (enhanced crop) and OUT_PREFIX.json {face:[x,y,w,h] in crop px, scale, src_crop}.
Models (not in git): work/models/real_esrgan_x2.onnx, work/models/codeformer.onnx (facefusion-assets releases).
"""
import sys, json, subprocess, numpy as np, cv2, onnxruntime as ort

R = '/home/user/joshua-reels'
M = R + '/work/models/'
t, X0, X1, out = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
FID = float(sys.argv[5]) if len(sys.argv) > 5 else 0.9
BLEND = float(sys.argv[6]) if len(sys.argv) > 6 else 0.5
MIX = float(sys.argv[7]) if len(sys.argv) > 7 else 0.45   # share of the AI upscale vs. plain Lanczos (keeps real skin texture)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', R + '/raw/debtdoctor/v2_raw.mp4', '-frames:v', '1',
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
frame = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
tile = frame[:, X0:X1]
fs = det.detectMultiScale(cv2.cvtColor(tile, cv2.COLOR_RGB2GRAY), 1.1, 6, minSize=(150, 150))
fx, fy, fw, fh = max(fs, key=lambda b: b[2]); fx += X0
cx = fx + fw / 2
cw = min(3.3 * fw, X1 - X0)
x0 = int(round(min(max(cx - cw / 2, X0), X1 - cw))); x1 = int(round(x0 + cw))
y0 = int(max(0, fy - 0.9 * fh)); y1 = 1080
crop = frame[y0:y1, x0:x1].copy()

# --- Real-ESRGAN x2, tiled ---
sr = ort.InferenceSession(M + 'real_esrgan_x2.onnx', providers=['CPUExecutionProvider'])
h, w = crop.shape[:2]; T, P = 256, 16
up = np.zeros((h * 2, w * 2, 3), np.float32)
for ty in range(0, h, T):
    for tx in range(0, w, T):
        a0, b0 = max(ty - P, 0), max(tx - P, 0); a1, b1 = min(ty + T + P, h), min(tx + T + P, w)
        tl = crop[a0:a1, b0:b1]
        tl = np.pad(tl, ((0, tl.shape[0] % 2), (0, tl.shape[1] % 2), (0, 0)), mode='reflect')   # model needs even sizes
        inp = tl.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
        o = sr.run(None, {'input': inp})[0][0].transpose(1, 2, 0)
        oy, ox = (ty - a0) * 2, (tx - b0) * 2
        th, tw = min(T, h - ty) * 2, min(T, w - tx) * 2
        up[ty * 2:ty * 2 + th, tx * 2:tx * 2 + tw] = o[oy:oy + th, ox:ox + tw]
lz = cv2.resize(crop, (w * 2, h * 2), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255.0
# AI detail on face + hair only; mostly plain Lanczos on neck/clothes (ESRGAN paints compressed skin and plaid)
fm = np.zeros((h * 2, w * 2), np.float32)
cxu, cyu = (fx - x0 + fw / 2) * 2, (fy - y0 + fh * 0.42) * 2
cv2.ellipse(fm, (int(cxu), int(cyu)), (int(fw * 1.25), int(fh * 1.3)), 0, 0, 360, 1, -1)
fm = cv2.GaussianBlur(fm, (0, 0), fw * 0.25)[..., None]
wmap = 0.12 + (MIX - 0.12) * fm
up = wmap * up + (1 - wmap) * lz
up = (np.clip(up, 0, 1) * 255).round().astype(np.uint8)
del sr

# --- face restore (CodeFormer), eye-aligned to the FFHQ 512 template ---
s = 2.0
F = np.array([(fx - x0) * s, (fy - y0) * s, fw * s, fh * s])
gray = cv2.cvtColor(up, cv2.COLOR_RGB2GRAY)
ex = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
X, Y, Wf, Hf = F.astype(int)
eyes = ex.detectMultiScale(gray[Y:Y + Hf // 2 + Hf // 8, X:X + Wf], 1.1, 8, minSize=(Wf // 10, Wf // 10))
cand = sorted([(X + e[0] + e[2] / 2, Y + e[1] + e[3] / 2, e[2]) for e in eyes], key=lambda e: -e[2])[:2]
if len(cand) == 2 and abs(cand[0][0] - cand[1][0]) > 0.25 * Wf:
    le, re = sorted([c[:2] for c in cand])
    how = 'detected'
else:
    le, re = (X + 0.32 * Wf, Y + 0.40 * Hf), (X + 0.68 * Wf, Y + 0.40 * Hf); how = 'estimated'
src = np.float32([le, re]); dst = np.float32([(192.98, 239.95), (318.90, 240.19)])
A = cv2.estimateAffinePartial2D(src, dst)[0]   # 2 eye points fix a similarity (scale, rotation, shift)
face = cv2.warpAffine(up, A, (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
cf = ort.InferenceSession(M + 'codeformer.onnx', providers=['CPUExecutionProvider'])
inp = ((face.astype(np.float32) / 255.0 - 0.5) / 0.5).transpose(2, 0, 1)[None]
o = cf.run(None, {'input': inp, 'weight': np.array(FID, dtype=np.float64)})[0][0]
rest = ((np.clip(o, -1, 1) + 1) / 2 * 255).transpose(1, 2, 0).round().astype(np.uint8)
mask = np.zeros((512, 512), np.float32)
cv2.ellipse(mask, (256, 280), (170, 205), 0, 0, 360, 1, -1)
mask = cv2.GaussianBlur(mask, (0, 0), 30)
Ai = cv2.invertAffineTransform(A)
back = cv2.warpAffine(rest, Ai, (up.shape[1], up.shape[0]), flags=cv2.INTER_CUBIC)
mb = cv2.warpAffine(mask, Ai, (up.shape[1], up.shape[0]))[..., None] * BLEND
hd = (up * (1 - mb) + back * mb).round().astype(np.uint8)
cv2.imwrite(out + '_hd.png', cv2.cvtColor(hd, cv2.COLOR_RGB2BGR))
json.dump({'t': t, 'face': [float(v) for v in F], 'scale': s, 'src_crop': [x0, y0, x1, y1], 'eyes': how,
           'fidelity': FID, 'blend': BLEND, 'mix': MIX}, open(out + '.json', 'w'))
print(out, hd.shape, 'eyes', how)
