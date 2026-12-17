"""Render 360p preview of each candidate cutout: plain cuts, 10 ms audio de-click at each join, letter label."""
import json, subprocess, sys
src, spec, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
for c in json.load(open(spec)):
    fc, n = [], len(c['segs'])
    for i, (a, b) in enumerate(c['segs']):
        fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,scale=640:360[v{i}]")
        fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={b-a-0.01:.3f}:d=0.01[a{i}]")
    fc.append(''.join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[cv][ca]")
    label = f"{c['id']}  {c['title']}".replace("'", "\u2019").replace(":", "\\:")
    fc.append(f"[cv]drawtext=font='Inter Display':fontsize=18:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=6:x=10:y=10:expansion=none:text='{label}'[ov]")
    out = f"{outdir}/Cutout_{c['id']}.mp4"
    subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-filter_complex',';'.join(fc),'-map','[ov]','-map','[ca]',
                    '-c:v','libx264','-crf','26','-preset','veryfast','-c:a','aac','-b:a','128k','-movflags','+faststart',out], check=True)
    dur = sum(b - a for a, b in c['segs'])
    print(f"{c['id']} {dur:5.1f}s {c['title']}")
