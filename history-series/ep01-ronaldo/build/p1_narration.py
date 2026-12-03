"""Part 1 narration: one WAV per scene with Kokoro bm_fable. Run from history-series/work/."""
import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

SCENES = [
 ("s1", ["Before the goals. Before the trophies. Before the whole world knew his name…",
         "there was a small house, on a hill, on an island in the middle of the Atlantic."]),
 ("s2", ["Funchal, Madeira. February the fifth, nineteen eighty-five.",
         "Maria Dolores and José Dinis welcome their fourth child into a family that has very little.",
         "She works as a cook and a cleaner. He works as a gardener, and as the kit man at a small local football club.",
         "The house is tiny. On stormy nights, the rain finds its way in.",
         "José names the baby after his favourite actor, an American called Ronald Reagan.",
         "So the little boy becomes… Cristiano Ronaldo."]),
 ("s3", ["From the moment he can walk, there is a ball at his feet.",
         "On the steep streets. In the narrow hallway. At the dinner table, when his mother isn't looking.",
         "When she calls him in for dinner, he's still outside, in the dark, still playing.",
         "He is small and skinny… but he is so fast that the neighbourhood gives him a nickname:",
         "Abelhinha. Little bee."]),
 ("s4", ["His father takes him along to the little club where he works, Andorinha.",
         "While José washes the shirts and carries the bags, Cristiano watches the players… and at eight years old, he gets a shirt of his own."]),
 ("s5", ["But he has a second nickname, one he likes far less: the cry-baby.",
         "When his team loses, he cries. When a teammate won't pass to him, he cries.",
         "To the other kids it looks like weakness.",
         "It isn't. It's the first sign of something that will drive him for the rest of his life: he cannot stand to lose.",
         "At ten, he moves to one of the island's biggest clubs, Nacional. And in the stands… people start taking notes."]),
 ("s6", ["Nineteen ninety-seven. Cristiano is twelve when the phone rings.",
         "Sporting, one of the biggest clubs in Portugal, wants to see him. A three-day trial, in Lisbon.",
         "He goes. He plays. And Sporting say yes.",
         "Which means… he has to leave home."]),
 ("s7", ["His mother cries. His father goes quiet.",
         "And a twelve-year-old boy who has never lived anywhere but his island flies almost a thousand kilometres across the sea… on his own."]),
 ("s8", ["That first night, in a dormitory full of strangers in a city he doesn't know, the little bee from Madeira lies awake… and cries.",
         "He doesn't know it yet, but the hardest years of his young life are just beginning."]),
]
GAP = 0.45  # pause between lines
k = Kokoro("models/kokoro-v1.0.onnx", "models/voices-v1.0.bin")
meta = {}
for sid, lines in SCENES:
    parts, cues, t = [], [], 0.0
    for ln in lines:
        a, sr = k.create(ln, voice="bm_fable", speed=0.92, lang="en-gb")
        # trim silence at both ends
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0]-int(0.03*sr)): idx[-1]+int(0.08*sr)]
        cues.append({"text": ln, "start": round(t, 3), "end": round(t+len(a)/sr, 3)})
        parts += [a, np.zeros(int(GAP*sr), dtype=a.dtype)]
        t += len(a)/sr + GAP
    audio = np.concatenate(parts[:-1])
    sf.write(f"p1/vo_{sid}.wav", audio, sr)
    meta[sid] = {"dur": round(len(audio)/sr, 3), "cues": cues}
    print(sid, meta[sid]["dur"])
json.dump(meta, open("p1/vo_meta.json", "w"), indent=1, ensure_ascii=False)
print("total", sum(m["dur"] for m in meta.values()))
