# Debt Doctor YouTube thumbnails (1920x1080)

Pipeline (heavy media and models stay out of git):
1. `enhance.py T X0 X1 work/debtdoctor/thumbs/NAME`: grabs a raw frame, crops the speaker from head to chest within the
   tile x-range X0-X1, and upscales x2 (Real-ESRGAN ONNX, applied at full strength on face and hair only and blended with
   Lanczos elsewhere). It then runs CodeFormer face restore (fidelity 0.9, blended at 50 %) so the face stays real.
   Models: `work/models/real_esrgan_x2.onnx`, `codeformer.onnx` from github.com/facefusion/facefusion-assets releases
   (models-3.0.0). download.pytorch.org is blocked here, so use ONNX, not torch.
2. `cutout.py work/debtdoctor/thumbs/NAME`: rembg `birefnet-portrait`. Run it separately: both models together exceed the RAM.
3. `yt_thumb.py OPTION.json OUT`: builds the background (`curtain` or `grid`) and adds the graded people (clarity on the face,
   eased off the clothes, neck smoothing, rim and glow). It then adds the Anton headline (white / client gold, hard offset
   shadow, optional red glow box) and the logo. It checks face clearance (>= 20 px) and writes the 168x94 preview.
   Anton TTF: convert `debtdoctor/assets/fonts/Anton.woff2` with fontTools to `work/debtdoctor/cta/fonts/Anton.ttf`.

Episode 2 (Neil Timmons, Little Guy Loans), source `raw/debtdoctor/v2_raw.mp4`:
- `enhance.py 466.30 960 1920 .../neil466` (split view, right tile, half-smile)
- `enhance.py 282.05 0 1920 .../bill282` (full view, closed lips, eyes to the lens)
- `ep2_A.json`: Neil solo on the glowing navy grid; "HOME PRICES" in a red box, then "WILL FALL" (his 6-12 month prediction, 29:58).
- `ep2_B.json`: Bill and Neil on a navy spotlit curtain; "FLIP COSTS / UP TO / 40%" (Neil, 28:54: costs up 20-40 %), logo bottom centre.

Delivery: `finish_still.sh work/debtdoctor/thumbs/ep2_X.png deliver/debtdoctor/DebtDoctor_ep2_YT_thumbnail_X`
(the client's 4K-look finish), then upload PNG + JPG to Drive `Bill Bymel · Debt Doctor Podcast/Edited/3. Episode 2 YouTube Thumbnails`.
Episode 2: both options were approved and delivered on 18 Dec.
