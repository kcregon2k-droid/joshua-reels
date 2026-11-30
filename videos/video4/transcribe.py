import json, sys
from faster_whisper import WhisperModel
size=sys.argv[1]; out=sys.argv[2]; beam=int(sys.argv[3]) if len(sys.argv)>3 else 5
m=WhisperModel(size, device="cpu", compute_type="int8", cpu_threads=4)
import numpy as np; aud=np.fromfile("v4.f32",dtype=np.float32)
segs,info=m.transcribe(aud, word_timestamps=True, language="en", beam_size=beam, vad_filter=False, condition_on_previous_text=False)
res=[]
for s in segs:
    res.append({"start":s.start,"end":s.end,"text":s.text,"words":[{"w":w.word,"s":w.start,"e":w.end,"p":w.probability} for w in s.words]})
    print(f"{s.start:6.2f}-{s.end:6.2f} {s.text}", flush=True)
json.dump(res, open(out,"w"), indent=1)
