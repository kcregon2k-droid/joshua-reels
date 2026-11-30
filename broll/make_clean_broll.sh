#!/usr/bin/env bash
# Rebuild the text-free B-roll clips from the client's Drive "B-rolls" folder (Joshua training footage).
# The originals are old reels with burned-in captions; the text is cropped out (measured; see broll/README.md).
set -euo pipefail
mkdir -p broll/src broll/clean
dl() { curl -sSL -o "$2" "https://drive.usercontent.google.com/download?id=$1&export=download&confirm=t"; }
dl 1acH9Zcqdn-Er_IqFi1wc5gR_izu0jLFK broll/src/A_deadlift.mp4
dl 15iTfO8M3X-iyIuduDAmP-uTsae63TSYN broll/src/B_dumbbell_press.mp4
# A: caption boxes occupy y≈100–290 of 1280 for the whole clip -> crop from y=310, 9:16 window centred on Joshua
ffmpeg -v error -y -i broll/src/A_deadlift.mp4 -an -vf "crop=546:970:94:310,scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,fps=30,format=yuv420p" \
  -c:v libx264 -crf 16 -preset slow -movflags +faststart broll/clean/A_deadlift_clean.mp4
# B: caption y≈240–415 all clip, plus "AND HOW TO FIX IT" mid-frame from 4.63 s -> keep 0–4.5 s, crop from y=440
ffmpeg -v error -y -t 4.5 -i broll/src/B_dumbbell_press.mp4 -an -vf "crop=472:840:234:440,scale=1080:1920:flags=lanczos,unsharp=5:5:0.6,fps=30,format=yuv420p" \
  -c:v libx264 -crf 16 -preset slow -movflags +faststart broll/clean/B_dumbbell_press_clean.mp4
# C: 4K landscape iPhone footage (IMG_5010, no burned-in text). Two identical copies exist in Drive; use this one.
dl 1stEX4z0sCoSlTlk3Tpy6Mn3ITMZGD_fH broll/src/C_IMG_5010.mov
ffmpeg -v error -y -i broll/src/C_IMG_5010.mov -an -vf "crop=1215:2160:1230:0,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p" \
  -c:v libx264 -crf 18 -preset slow -movflags +faststart broll/clean/C_rack_deadlift_clean.mp4
echo "clean B-roll in broll/clean/"
