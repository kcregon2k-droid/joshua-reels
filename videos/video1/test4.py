import build4 as V, build as B, cv2, numpy as np, subprocess, sys
total, cs = V.timeline(); els = V.elements(total, cs)
cap = cv2.VideoCapture(V.CUTFILE); nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); outs = []
for t in map(float, sys.argv[2:]):
    i = round(t * 30); cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read()
    u = V.ease_io(i / (nf - 1)); s = 1 + 0.06 * u
    f = cv2.warpAffine(f, np.float32([[s,0,B.CX-s*B.CX],[0,s,B.CY-s*B.CY]]), (1080,1920), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    for e in els: e.render(f, t)
    cv2.imwrite(f'p3_{t}.png', f)
    subprocess.run(['ffmpeg','-v','error','-y','-i',f'p3_{t}.png','-vf',f'setpts=PTS+{t}/TB,ass=v4.ass:fontsdir={V.FONTS},scale=300:-1','-frames:v','1','-update','1',f'q3_{t}.jpg'],check=True)
    outs.append(f'q3_{t}.jpg')
args = sum([['-i', o] for o in outs], [])
subprocess.run(['ffmpeg','-v','error','-y',*args,'-filter_complex',f'hstack={len(outs)}',sys.argv[1]],check=True)
