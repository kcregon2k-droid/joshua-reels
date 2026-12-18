#!/usr/bin/env bash
# Client "4K look" finish for a 1920x1080 thumbnail (still version of debtdoctor/finish_4k.sh):
# light nlmeans, CAS 0.7, wide low unsharp (clarity), +3 % contrast, +4 % saturation, fine static luma grain.
# Usage: finish_still.sh IN.png OUT_PREFIX   -> OUT_PREFIX.png + OUT_PREFIX.jpg (q95, 4:4:4)
set -euo pipefail
ffmpeg -v error -y -i "$1" -vf "format=yuv444p,nlmeans=s=1.6:p=5:r=9,cas=strength=0.7,unsharp=lx=13:ly=13:la=0.25:cx=5:cy=5:ca=0,eq=contrast=1.03:saturation=1.04,noise=c0s=3:c0f=u,format=rgb24" "$2.tmp.png"
python3 -c "
from PIL import Image; import sys; im = Image.open(sys.argv[1]).convert('RGB')
im.save(sys.argv[2] + '.png', optimize=True); im.save(sys.argv[2] + '.jpg', quality=95, subsampling=0, optimize=True)" "$2.tmp.png" "$2"
rm -f "$2.tmp.png"
