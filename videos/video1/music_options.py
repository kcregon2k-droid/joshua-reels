"""Five full-length 360p proxies of video 1 v5, identical except for the music bed."""
import subprocess, numpy as np
import build5 as V, build as B

OPTIONS = [('A', 738, 'Hip Hop 02 (current)'), ('B', 281, 'Complicated'), ('C', 876, 'Like a Loop Machine'),
           ('D', 400, 'CBPD'), ('E', 33, 'Motivating Mornings')]

total, cs = V.timeline(); els = V.elements(total, cs)
busy = [(0, B.HOOK_END)] + [(e.t0 - 0.2, e.t1) for e in els if isinstance(e, V.Brand)]
type_times, _ = V.ass(total, cs, busy)
voice = V.voice_track(total)
bed = V.sfx_bed(total, type_times, els)[:len(voice)]

# silent 360p picture from the approved HD master
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '../Joshua_Video1_v5_HD.mp4', '-an', '-vf', 'scale=360:640:flags=lanczos',
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '26', 'proxy_video_only.mp4'], check=True)
for tag, mid, name in OPTIONS:
    V.MUSIC = f'music_{mid}.mp3'
    music = V.music_bed(total, voice)
    n = len(voice); mix = np.zeros((n, 2), np.float32)
    mix += (voice + bed)[:, None]; k = min(n, len(music)); mix[:k] += music[:k]
    mix *= V.db(-2.6); fo = int(0.35 * V.SR); mix[n - fo:] *= np.linspace(1, 0, fo)[:, None]
    mix.astype(np.float32).tofile('opt.f32')
    out = f"../Joshua_Video1_v5_music{tag}_{name.split(' (')[0].replace(' ', '')}_360p.mp4"
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'proxy_video_only.mp4', '-f', 'f32le', '-ar', str(V.SR), '-ac', '2', '-i', 'opt.f32',
                    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'volume=1dB,alimiter=limit=0.82:attack=1:release=50:level=disabled',
                    '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-shortest', out], check=True)
    r = subprocess.run(['ffmpeg', '-nostats', '-i', out, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    il = [l.strip() for l in r.splitlines() if l.strip().startswith(('I:', 'Peak:'))]
    print(tag, name, out.split('/')[-1], il[-2:] if len(il) >= 2 else il)
