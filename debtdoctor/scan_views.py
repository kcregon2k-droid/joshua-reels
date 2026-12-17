"""Scan a source range of a two-up podcast recording: per frame, layout (gallery vs solo) and face boxes.
Usage: scan_views.py SRC START END OUT.json [fps]"""
import subprocess, sys, json, numpy as np, cv2
src, a, b, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
fps = float(sys.argv[5]) if len(sys.argv) > 5 else 12
W, H = 960, 540
raw = subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-t',str(b-a),'-i',src,'-vf',f'fps={fps},scale={W}:{H}',
                      '-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
det = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
res = []
for i, f in enumerate(fr):
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
    # gallery has a hard vertical discontinuity at the centre column
    seam = np.abs(g[:, W//2] - g[:, W//2-1]).mean()
    near = np.abs(np.diff(g[:, W//2-20:W//2-2], axis=1)).mean()
    faces = det.detectMultiScale(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(50, 50))
    res.append({'t': round(a + i/fps, 3), 'seam': round(float(seam), 1), 'near': round(float(near), 1),
                'faces': [[int(v*2) for v in fc] for fc in faces]})   # back to 1920x1080 coords
json.dump(res, open(out, 'w'))
print(len(res), 'frames')
