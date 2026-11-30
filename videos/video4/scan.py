import numpy as np, cv2, sys
cap=cv2.VideoCapture('../raw/video4.mp4'); prev=None; d=[]
while True:
    ok,f=cap.read()
    if not ok: break
    g=cv2.cvtColor(cv2.resize(f,(270,480)),cv2.COLOR_BGR2GRAY).astype(np.float32)
    d.append(np.abs(g-prev).mean() if prev is not None else 0); prev=g
d=np.array(d); np.save('fdiff.npy',d)
med=np.median(d[1:]); print('frames',len(d),'median diff',round(med,2))
for j in np.argsort(d)[::-1][:15]: print(f'frame {j} t={j/30:.2f}s diff {d[j]:.2f} (local median {np.median(d[max(j-15,1):j+15]):.2f})')
