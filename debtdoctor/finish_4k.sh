#!/usr/bin/env bash
# "4K look" finish for a 1080x1920 master (client: 1080p that looks 4K-ish). Run on the engine's HD render:
#   debtdoctor/finish_4k.sh IN_HD.mp4 OUT.mp4
# 1. nlmeans: removes webcam noise and compression blocks (so sharpening does not crunch skin)
# 2. cas 0.7: contrast-adaptive sharpening (crisp eyes, lashes, hair, text edges without halos)
# 3. wide unsharp, low amount: local contrast / "clarity"
# 4. eq: +3 % contrast, +4 % saturation
# 5. fine temporal luma grain (strength 3): reads as real high-res texture instead of webcam mush
# Audio is copied untouched (QC loudness/sync unchanged); x264 slow, crf 14, aq-mode 3.
set -euo pipefail
ffmpeg -v error -y -i "$1" \
  -vf "nlmeans=s=2.2:p=5:pc=3:r=9:rc=5,cas=strength=0.7,unsharp=lx=13:ly=13:la=0.25:cx=5:cy=5:ca=0,eq=contrast=1.03:saturation=1.04,noise=c0s=3:c0f=t+u" \
  -c:v libx264 -preset slow -crf 14 -profile:v high -pix_fmt yuv420p -x264-params aq-mode=3 -c:a copy -movflags +faststart "$2"
