# Clip A status (handed to its child session)
- Words aligned (`A_words.json`), config `A.json`, stock m1459 / m28886 / m31375 / m31380.
- The first proxy render failed QC on: true peak (+2.5 dBTP from one 3 ms transient at output 34.944 s; the limiter is now
  4x oversampled at 0.75 plus a second pass), face clearance (chin into the caption in full: now `full_face_frac` 0.33; the pill in
  full: the first split now runs to 296.50), 4 caption starts ~-190 ms early (now snapped forward when the aligned start is in silence),
  and a framing jump at 35.75 s (a hidden source splice at frame 7972 = 332.167 s; the cutaway now ends exactly there).
- These fixes are in the config and build_reel.py but NOT yet rendered/verified. Next: render the 360p proxy, run QC, iterate to pass.
