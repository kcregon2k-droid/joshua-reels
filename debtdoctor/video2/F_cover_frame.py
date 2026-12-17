"""Cover source frame for clip F: grab a source frame, crop 9:16 from the speaker's own tile with the face centred
horizontally, upscale to 1080x1920 and lift it so the face centre sits at y=FACE_Y (bottom fades to near-black under
the headline). Usage: F_cover_frame.py SRC_T bill|guest OUT.png [FACE_Y] [ZOOM]"""
import sys, subprocess, numpy as np, cv2
from PIL import Image
t, who, out = float(sys.argv[1]), sys.argv[2], sys.argv[3]; FY = float(sys.argv[4]) if len(sys.argv) > 4 else 600
Z = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0      # punch-in about the face
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', '/home/user/joshua-reels/raw/debtdoctor/v2_raw.mp4', '-frames:v', '1',
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
f = np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3)
x0t = 0 if who == 'bill' else 960; tile = f[:, x0t:x0t + 960]
det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
fs = det.detectMultiScale(cv2.cvtColor(tile, cv2.COLOR_RGB2GRAY), 1.1, 6, minSize=(120, 120))
x, y, w, h = max(fs, key=lambda b: b[2])
cx, cy = x + w / 2, y + h / 2
cw = 1080 * 9 / 16                                  # 607.5 px wide, full height
xa = min(max(cx - cw / 2, 0), 960 - cw)             # stay inside the speaker's tile
crop = Image.fromarray(tile).crop((round(xa), 0, round(xa + cw), 1080)).resize((1080, 1920), Image.LANCZOS)
s = 1920 / 1080; fcy = cy * s; shift = round(FY - fcy)
c = Image.new('RGB', (1080, 1920), (6, 6, 8)); c.paste(crop, (0, shift))
if Z != 1.0:
    w2, h2 = 1080 / Z, 1920 / Z; ax, ay = 540, FY
    c = c.crop((round(ax - ax / Z), round(ay - ay / Z), round(ax - ax / Z + w2), round(ay - ay / Z + h2))).resize((1080, 1920), Image.LANCZOS)
a = np.array(c).astype(float); y0 = int(min(1920, 1920 + shift - 200))
for yy in range(max(1180, y0 - 300), 1920):           # fade into near-black under the headline / any uncovered strip
    k = min(1, (yy - max(1180, y0 - 300)) / 320); a[yy] = a[yy] * (1 - k) + np.array([6, 6, 8]) * k
Image.fromarray(a.astype(np.uint8)).save(out)
print(out, 'face centre x %.0f/1080 (centred = 540), y %.0f' % ((cx - xa) * s, FY), 'shift', shift)
