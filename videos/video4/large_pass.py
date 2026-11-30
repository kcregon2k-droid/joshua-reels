import numpy as np
from faster_whisper import WhisperModel
m=WhisperModel('large-v3',device='cpu',compute_type='int8',cpu_threads=4)
a=np.fromfile('v4.f32',np.float32)
for lo,hi in [(29.4,33.0),(38.4,41.6),(53.5,57.2),(75.8,78.6),(98.6,102.7),(80.2,82.0)]:
    segs,_=m.transcribe(a[int(lo*16000):int(hi*16000)],word_timestamps=True,language='en',beam_size=5,condition_on_previous_text=False)
    print(lo,hi,' '.join(f"{w.word.strip()}[{w.start+lo:.2f},{w.probability:.2f}]" for s in segs for w in s.words),flush=True)
