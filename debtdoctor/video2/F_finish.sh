#!/bin/bash
# Clip F "4K look" finishing pass (user, 17 Dec): 1080p master, crisper / more detailed perceived resolution.
# Light temporal denoise (clean webcam noise before sharpening), luma unsharp + contrast-adaptive sharpening,
# a touch of contrast/saturation, fine temporal grain (reads as texture on enlarged webcam footage), high-quality encode.
# Audio is stream-copied (QC'd mix untouched). Usage: F_finish.sh IN.mp4 OUT.mp4
set -e
ffmpeg -v error -y -i "$1" -vf "hqdn3d=1.0:1.0:2.5:2.5,unsharp=7:7:1.3:5:5:0,cas=0.5,eq=contrast=1.05:saturation=1.06,noise=alls=2:allf=t" \
  -c:v libx264 -preset slow -crf 17 -maxrate 30M -bufsize 60M -profile:v high -pix_fmt yuv420p -movflags +faststart -c:a copy "$2"
