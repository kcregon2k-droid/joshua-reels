# Debt Doctor YouTube thumbnails (1280x720)

`yt_thumb.py OPTION.json OUT_PREFIX` composites cut-out speakers onto a studio background and adds the client's
Anton headline (line 1 white, line 2 gold, red rule). It also writes a 168x94 phone preview and reports the text-to-face clearance.

Episode 2 (Neil Timmons, Little Guy Loans), source `raw/debtdoctor/v2_raw.mp4`:
- Frames: Neil 466.30 s (split view, right tile; closed-lip half-smile, eyes to lens), Bill 528.00 s (full view, arms crossed).
- Cut-outs (heavy, not in git): `rembg` `birefnet-portrait`, one frame per process (the model needs about 4 GB of RAM):
  `ffmpeg -ss T -i raw/debtdoctor/v2_raw.mp4 -frames:v 1 work/debtdoctor/thumbs/f_T.png`, then
  `remove(Image.open(f), session=new_session('birefnet-portrait')).save('work/debtdoctor/thumbs/cut_T.png')`.
- Anton TTF: convert `debtdoctor/assets/fonts/Anton.woff2` with fontTools to `work/debtdoctor/cta/fonts/Anton.ttf`.
- `ep2_A.json`: DOAC style, guest solo on near-black, "HOME PRICES / WILL FALL" (Neil's 6-12 month prediction, 29:58).
- `ep2_B.json`: host + guest on navy, headline below the chins, "FLIP COSTS / UP TO 40%" (Neil, 28:54: costs up 20-40 %).
