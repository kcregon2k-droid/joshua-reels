# B-roll library (Joshua training footage)

Source: client Drive folder "B-rolls" (id 1Kmb0jwHHqFXQqi5-ap-1OJUUjs-bQor2). Originals are 720x1280 old reels with
burned-in captions. **Never use the originals as-is: the text must be cut out.** Run `broll/make_clean_broll.sh`
from the repo root to rebuild the clean versions (identical every time).

| Clip | Shows | Clean length | Text removal |
|---|---|---|---|
| A_deadlift_clean | Joshua deadlifting a barbell (red plates), plate rack behind, dark gym | 0–6.9 s | top caption boxes cropped out (crop from y=310) |
| B_dumbbell_press_clean | Joshua on an incline bench pressing heavy dumbbells, big commercial gym | 0–4.5 s | top caption cropped (from y=440); everything after 4.63 s dropped (mid-frame caption appears) |

| C_rack_deadlift_clean | Joshua deadlifting in a squat rack (red ELEIKO plates), green-lit gym, 4K source | 33 s, use the ranges below | no text in the source; vertical 9:16 crop of the 4K frame (sharp) |

**C, best ranges** (his face is visible at the bottom of each rep): 2.0–7.0 s, 8.0–11.5 s, 25.5–27.5 s, 29.5–32.5 s.
Avoid 0–2 s (walking in), 12–21 s (head out of frame at lockout; someone walks past at about 21 s).
Drive has two identical copies ("Copy of IMG_5010.MOV"); the script uses id 1stEX4z0sCoSlTlk3Tpy6Mn3ITMZGD_fH.

A and B are upscaled from 720p crops, so keep those cutaways short (about 1.0–2.5 s). C is sharp and is the first choice
for a gym/deadlift cutaway.

## When to use B-roll (client rule, said twice: "only where it is a must")
- Only where the line is about **training / the gym / lifting / building muscle** and a cutaway makes the point land,
  e.g. "hit the gym", "train three days a week", "lift", "build muscle", "I'm a personal trainer". Not decoration.
- At most 1–2 cutaways per video. Never reuse the same moment of a clip in consecutive videos if avoidable.
- House rule 2: no hard cut in or out. Use a 6–8 frame dissolve, or a soft push/zoom blend; keep audio continuous
  (Joshua's voice keeps playing over the cutaway, plus a soft whoosh at most).
- Captions stay on during the cutaway (same position). Overlays/pop-ups are not shown over B-roll.
- Re-run the face/overlay QC after adding B-roll; frames in a cutaway are exempt from the face rule but not from rule 2.
