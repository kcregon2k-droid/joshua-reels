"""Key the gold/red DEBT DOCTOR logo off the navy end-card background (sample frame), output RGBA PNG."""
import sys, numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
x0, y0, x1, y1 = [int(v) for v in sys.argv[3].split(",")]
crop = np.array(im.crop((x0, y0, x1, y1))).astype(float)
# background estimate: heavy median of the frame with logo pixels replaced by local navy
d = crop[..., 0] - crop[..., 2]
fgmask = d > 0
bgimg = Image.fromarray(crop.astype(np.uint8))
bg = crop.copy()
# fill logo area by iterative blur of non-logo pixels
w = (~fgmask).astype(float)
acc = crop * w[..., None]
for r in (8, 16, 32, 64):
    A = np.array(Image.fromarray((acc).clip(0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r))).astype(float)
    W = np.array(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(r))).astype(float) / 255
    est = A / np.maximum(W[..., None], 1e-3)
    bg = np.where(fgmask[..., None] & (W[..., None] > 0.05), est, bg)
# alpha from colour distance to background along the (R-B) axis; gold R-B ~ +120, red ~ +150
dbg = bg[..., 0] - bg[..., 2]
alpha = np.clip((d - dbg) / 110.0, 0, 1)
alpha[alpha < 0.06] = 0
# unpremultiply foreground colour
fg = (crop - (1 - alpha[..., None]) * bg) / np.maximum(alpha[..., None], 1e-3)
fg = np.where(alpha[..., None] > 0.02, fg, 0).clip(0, 255)
rgba = np.dstack([fg, alpha * 255]).astype(np.uint8)
img = Image.fromarray(rgba, 'RGBA')
img = img.crop(img.getbbox())
img.save(out)
print(img.size)
