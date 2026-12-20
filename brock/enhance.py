"""Enhance a video-still crop: Real-ESRGAN x4 (tiled, ONNX) + GFPGAN face restoration, blended back.
usage: python3 enhance.py <frame.jpg> <x0,y0,x1,y1 crop> <face cx,cy,size in crop px> <out.png> [face_strength]
"""
import sys
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFilter

so = ort.SessionOptions()
so.intra_op_num_threads = 4


def esrgan_x4(img, tile=192, pad=16):
    s = ort.InferenceSession('models/real_esrgan_x4.onnx', so, providers=['CPUExecutionProvider'])
    a = np.asarray(img).astype(np.float32) / 255.0
    h, w, _ = a.shape
    out = np.zeros((h * 4, w * 4, 3), np.float32)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            y0, x0 = max(0, y - pad), max(0, x - pad)
            y1, x1 = min(h, y + tile + pad), min(w, x + tile + pad)
            t = a[y0:y1, x0:x1].transpose(2, 0, 1)[None]
            r = s.run(None, {'input': t})[0][0].transpose(1, 2, 0)
            ty, tx = (y - y0) * 4, (x - x0) * 4
            th, tw = (min(h, y + tile) - y) * 4, (min(w, x + tile) - x) * 4
            out[y * 4:y * 4 + th, x * 4:x * 4 + tw] = r[ty:ty + th, tx:tx + tw]
    return Image.fromarray((out.clip(0, 1) * 255).astype('uint8'))


def gfpgan(face512):
    s = ort.InferenceSession('models/gfpgan_1.4.onnx', so, providers=['CPUExecutionProvider'])
    a = (np.asarray(face512).astype(np.float32) / 255.0 - 0.5) / 0.5
    r = s.run(None, {'input': a.transpose(2, 0, 1)[None]})[0][0].transpose(1, 2, 0)
    return Image.fromarray(((r.clip(-1, 1) + 1) / 2 * 255).astype('uint8'))


if __name__ == '__main__':
    frame, crop, face, outp = sys.argv[1:5]
    strength = float(sys.argv[5]) if len(sys.argv) > 5 else 0.8
    box = tuple(int(v) for v in crop.split(','))
    cx, cy, size = (int(v) for v in face.split(','))
    src = Image.open(frame).convert('RGB').crop(box)
    up = esrgan_x4(src)
    up.save(outp.replace('.png', '_esr.png'))
    if strength <= 0:
        print('saved', outp.replace('.png', '_esr.png'), up.size)
        sys.exit(0)
    fb = ((cx - size // 2) * 4, (cy - size // 2) * 4, (cx + size // 2) * 4, (cy + size // 2) * 4)
    f = up.crop(fb).resize((512, 512), Image.LANCZOS)
    r = gfpgan(f).resize((size * 4, size * 4), Image.LANCZOS)
    m = Image.new('L', (size * 4, size * 4), 0)
    e = size * 4
    ImageDraw.Draw(m).ellipse((e * 0.14, e * 0.10, e * 0.86, e * 0.92), fill=int(255 * strength))
    m = m.filter(ImageFilter.GaussianBlur(e * 0.06))
    up.paste(r, fb[:2], m)
    up.save(outp)
    print('saved', outp, up.size)
