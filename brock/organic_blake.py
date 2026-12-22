"""Blake, organic look: original event photo instead of the AI-sharpened one, shine removed from skin and hair,
real pore texture borrowed from Brock's photo. Writes ep2/blake_organic.png (RGBA, 3x the cutout grid)."""
import cv2, numpy as np
from PIL import Image
Z = 3
rng = np.random.default_rng(5)
blur = lambda x, s: cv2.GaussianBlur(x, (0, 0), s)
lum = lambda x: x @ np.array([0.299, 0.587, 0.114], np.float32)
cut = Image.open('ep2/blake_user_cut_m.png').convert('RGBA')
w, h = cut.size
user = cv2.resize(np.asarray(cut.convert('RGB')).astype(np.float32) / 255, (w * Z, h * Z), interpolation=cv2.INTER_CUBIC)
user_full = cv2.resize(np.asarray(Image.open('ep2/blake_user.png').convert('RGB')).astype(np.float32) / 255, (w * Z, h * Z), interpolation=cv2.INTER_CUBIC)
al = np.clip(cv2.resize(np.asarray(cut.getchannel('A')).astype(np.float32) / 255, (w * Z, h * Z), interpolation=cv2.INTER_CUBIC), 0, 1)
M = np.load('ep2/r3d/M.npy').copy()
M[:, :2] /= Z
org = np.asarray(Image.open('ep2/web/gal/_07A9215.jpg').convert('RGB')).astype(np.float32) / 255
org = cv2.warpAffine(org, M, (w * Z, h * Z), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
# approved colour (matched to Brock) on the original photo's own detail
x = org + 0.75 * (blur(user_full, 14 * Z) - blur(org, 14 * Z))
Y = lum(x)
mx, mn = x.max(-1), x.min(-1)
sat = (mx - mn) / (mx + 1e-3)
skin = ((x[..., 0] > x[..., 1] * 1.08) & (x[..., 1] > x[..., 2] * 0.98) & (Y > 0.27) & (sat > 0.22)).astype(np.float32)
yy = np.arange(h * Z)[:, None] / Z
xx = np.arange(w * Z)[None] / Z
skin *= (yy > 235) & (yy < 560)
skin = cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((9, 9)))
skin = np.clip(blur(cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((15, 15))), 2.0 * Z), 0, 1) * al
hair = np.clip(blur(((yy < 345) & (Y < 0.95)).astype(np.float32), 3 * Z), 0, 1) * (1 - skin) * al
# 1. shine: flatten what is brighter than its surroundings (broad sheen on skin, wet streaks in hair)
base_s = blur(Y * skin, 16 * Z) / (blur(skin, 16 * Z) + 1e-3)
sheen = np.clip(blur(Y, 2.2 * Z) - base_s - 0.01, 0, 1) * skin
base_h = blur(Y, 9 * Z)
d = Y - base_h
streak = np.clip(d - 0.02, 0, 1) * hair
Yn = Y - 0.60 * sheen - 0.50 * streak
x = x * (np.clip(Yn, 0.01, 1) / (Y + 1e-3))[..., None]
hy = lum(x)[..., None]
x = x * (1 - hair[..., None] * (1 - np.clip(hy / 0.42, 0.45, 1.0)) * 0.8) * (1 - 0.10 * hair[..., None])
hy = lum(x)[..., None]
x = x + ((hy * np.array([1.08, 0.93, 0.79], np.float32)) - x) * (0.75 * hair)[..., None]       # brown, not metallic
# 2. pores: high-pass of Brock's real skin, quilted at random over Blake's skin
b = np.asarray(Image.open('cutouts/7603_full.png').convert('RGB')).astype(np.float32) / 255
np.save('/tmp/claude-0/s/047131260527/scratchpad/dbg.npy', skin)
PATCH = [(1200, 510, 1330, 640), (1340, 510, 1470, 640)]                                        # bare forehead (cutout px)
import sys
tex, acc = np.zeros((h * Z, w * Z), np.float32), np.zeros((h * Z, w * Z), np.float32)
bl = lum(b)
f = 0.884 / (3.04 / Z)                                                                          # same pore size on screen as Brock's
bl = cv2.resize(bl, None, fx=f * 1.0, fy=f * 1.0, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
hp = np.clip((bl - blur(bl, 2.6)) / (blur(bl, 8) + 0.05), -0.10, 0.07)
n = 54
win = np.outer(np.hanning(n), np.hanning(n)).astype(np.float32) + 1e-4
ys, xs = np.nonzero(skin > 0.05)
Y0, Y1, X0, X1 = ys.min(), ys.max(), xs.min(), xs.max()
for yy_ in range(Y0 - n, Y1 + n, n // 3):
    for xx_ in range(X0 - n, X1 + n, n // 3):
        if yy_ < 0 or xx_ < 0 or yy_ + n > h * Z or xx_ + n > w * Z:
            continue
        a, b0, c, d0 = [int(v * f) for v in PATCH[rng.integers(0, 2)]]
        px, py = rng.integers(a, max(a + 1, c - n)), rng.integers(b0, max(b0 + 1, d0 - n))
        p = hp[py:py + n, px:px + n]
        if rng.random() < .5:
            p = p[:, ::-1]
        tex[yy_:yy_ + n, xx_:xx_ + n] += p * win
        acc[yy_:yy_ + n, xx_:xx_ + n] += win ** 2
tex = np.clip(tex / np.sqrt(acc + 1e-3), -0.35, 0.35)
print('pore rms', tex[skin > .5].std(), 'brock rms', hp[int(510 * f):int(640 * f), int(1200 * f):int(1470 * f)].std())
# keep eyes, brows and lips clean: only where the skin itself is smooth
edge = blur(np.abs(lum(x) - blur(lum(x), 2.5 * Z)), 2 * Z)
smooth = np.clip(1 - (edge - 0.012) / 0.03, 0.15, 1)
x = x * (1 + 1.2 * tex * skin * smooth)[..., None]
# uneven skin tone (real skin is never one flat colour)
m = blur(rng.normal(0, 1, (h * Z, w * Z)).astype(np.float32), 3.2 * Z)
m /= m.std()
x[..., 0] *= 1 + 0.006 * m * skin
x[..., 1] *= 1 - 0.007 * m * skin
# skin colour -> Brock's (mean chroma), and no purple stage light on the neck
lab = cv2.cvtColor(np.clip(x, 0, 1), cv2.COLOR_RGB2LAB)
br = cv2.cvtColor(b[480:1300, 1000:1500], cv2.COLOR_RGB2LAB).reshape(-1, 3)
br = np.median(br[(br[:, 0] > 45) & (br[:, 0] < 80)], 0)
s_ = skin > 0.6
me = np.median(lab[s_], 0)
print('blake', me, 'brock', br)
face = np.clip(blur(((yy > 235) & (yy < 640) & (lab[..., 0] > 18) & (al > .5)).astype(np.float32), 2 * Z), 0, 1) * (1 - hair * (1 - skin))
suit = ((lab[..., 2] < -14) & (lab[..., 1] < 16) & (yy > 430)).astype(np.uint8)
suit = cv2.morphologyEx(suit, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
N, lb, st, _ = cv2.connectedComponentsWithStats(suit)
big = np.isin(lb, [i for i in range(1, N) if st[i, 4] > 20000 and st[i, 1] + st[i, 3] > 700 * Z]).astype(np.uint8)
big = cv2.morphologyEx(big, cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
face *= 1 - np.clip(blur(cv2.dilate(big, np.ones((13, 13), np.uint8)).astype(np.float32), 1.2 * Z), 0, 1)
face *= yy < 560
warmth = np.clip(blur((lab[..., 1] > 4).astype(np.float32), 1.5 * Z), 0, 1) * face * np.clip((lab[..., 1] - 3) / 6, 0, 1)
for ch, keep in ((1, 0.62), (2, 0.55)):
    tgt = br[ch] + (lab[..., ch] - me[ch]) * keep
    if ch == 2:
        tgt = np.maximum(tgt, 0.45 * br[2])                                      # purple -> skin
    lab[..., ch] += (tgt - lab[..., ch]) * 0.85 * warmth
x = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
out = np.dstack([np.clip(x, 0, 1), al])
Image.fromarray((out * 255 + .5).astype('uint8'), 'RGBA').save('ep2/blake_organic.png')
