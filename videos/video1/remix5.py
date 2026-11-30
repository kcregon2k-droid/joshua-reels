"""Swap in the chosen music (B) at the balanced level; picture is copied untouched."""
import numpy as np, subprocess
import build5 as V, build as B
SR = V.SR
total, cs = V.timeline(); els = V.elements(total, cs)
busy = [(0, B.HOOK_END)] + [(e.t0 - 0.2, e.t1) for e in els if isinstance(e, V.Brand)]
type_times, _ = V.ass(total, cs, busy)
voice = np.load('voice5.npy')
bed = V.sfx_bed(total, type_times, els)[:len(voice)]
music = V.music_bed(total, voice)
n = len(voice); mix = np.zeros((n, 2), np.float32)
mix += (voice + bed)[:, None]; k = min(n, len(music)); mix[:k] += music[:k]
mix *= V.db(-2.6); fo = int(0.35 * SR); mix[n - fo:] *= np.linspace(1, 0, fo)[:, None]
mix.tofile('mix5.f32'); np.save('sfx5.npy', bed); np.save('music5.npy', music)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '../Joshua_Video1_v5_HD.mp4', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', 'mix5.f32',
                '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', 'volume=1dB,alimiter=limit=0.82:attack=1:release=50:level=disabled',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', '../v5_tmp.mp4'], check=True)
subprocess.run(['mv', '../v5_tmp.mp4', '../Joshua_Video1_v5_HD.mp4'], check=True)
# balance report, measured on the actual stems
win = int(0.12 * SR); env = np.convolve(np.abs(voice), np.ones(win) / win, 'same')
sp = np.convolve(np.clip((20 * np.log10(env + 1e-9) + 50) / 15, 0, 1), np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same')
rms = lambda a: 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-12)
m0 = music[:n, 0]; talk, gap = sp[:len(m0)] > 0.8, sp[:len(m0)] < 0.1
print(f'BALANCE  music under speech: {rms(voice[:len(m0)][talk]) - rms(m0[talk]):.1f} dB below the voice; '
      f'in pauses: {rms(voice[:len(m0)][talk]) - rms(m0[gap]):.1f} dB below his speaking level')
