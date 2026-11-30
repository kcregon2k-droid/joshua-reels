import numpy as np, cv2, json
# face track every 3rd frame
fc=cv2.CascadeClassifier('haarcascade_frontalface_default.xml'); cap=cv2.VideoCapture('../raw/video4.mp4'); i=0; F={}
while True:
    ok,f=cap.read()
    if not ok: break
    if i%3==0:
        fs=fc.detectMultiScale(cv2.cvtColor(cv2.resize(f,(540,960)),cv2.COLOR_BGR2GRAY),1.1,6,minSize=(80,80))
        if len(fs): F[i]=[int(v)*2 for v in max(fs,key=lambda r:r[2]*r[3])]
    i+=1
json.dump(F,open('faces_src.json','w'))
arr=np.array(list(F.values())); print('faces',len(F),'of',i//3+1)
x0=arr[:,0];y0=arr[:,1];x1=arr[:,0]+arr[:,2];y1=arr[:,1]+arr[:,3]
print('face x0 min/p5',x0.min(),np.percentile(x0,5),'x1 p95/max',np.percentile(x1,95),x1.max(),'y0 min',y0.min(),'y1 p95/max',np.percentile(y1,95),y1.max())

for lo,hi in [(0,72.4),(72.4,103)]:
    sel=[v for k,v in F.items() if lo*30<=int(k)<hi*30]; s=np.array(sel)
    print(lo,hi,'x0 min',s[:,0].min(),'x1 max',(s[:,0]+s[:,2]).max(),'y0 min',s[:,1].min(),'y1 max',(s[:,1]+s[:,3]).max(), 'x1 p95',np.percentile(s[:,0]+s[:,2],95))
