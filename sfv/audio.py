"""Audio: PCM loading, cut voice with 20 ms crossfades, voice loudnorm, music bed (house balance), SFX bed, master.

House rules encoded here (client-approved, measured on every video):
  * joins: 20 ms crossfade, audio handles +/-10 ms so length (and A/V lock) is preserved exactly
  * editor splices that jump straight out of near-silence get a 6 ms fade-in (de-click)
  * head trim: 10 ms fade-in only; end: 20 ms declick only (NO fade-out, client 30 Nov)
  * voice: highpass 70 Hz, two-pass loudnorm -14 LUFS / -1.5 dBTP
  * music: loudnorm -14, EQ dips -6 dB @1.8 kHz and -5 dB @3.5 kHz, base -16 dB, a further -8 dB while he speaks
      -> measured ~27 dB under the voice in speech, ~19-22 dB under his speaking level in pauses
  * SFX ~20 dB under the voice
  * master: alimiter limit 0.82, level=disabled (never auto-gain), -14 LUFS integrated, true peak <= -1 dB
"""
import json, subprocess, wave
import numpy as np
from .paths import SR, SFX, FPS


def pcm(path, sr=SR, ch=1, start=0.0, dur=None, af=None):
    cmd = ['ffmpeg', '-v', 'error']
    if start: cmd += ['-ss', str(start)]
    cmd += ['-i', path]
    if dur: cmd += ['-t', str(dur)]
    if af: cmd += ['-af', af]
    cmd += ['-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-']
    a = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()
    return a.reshape(-1, ch) if ch > 1 else a


def dbfs(x):
    return 20 * np.log10(np.sqrt((np.asarray(x, np.float64) ** 2).mean()) + 1e-9) if len(x) else -99.0


def gain(d): return 10 ** (d / 20)


def write_wav(path, y, sr=SR):
    w = wave.open(path, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


def cut_voice(P, out=None, verbose=True):
    """The source audio with every removal joined by a 20 ms crossfade (length-exact, like acrossfade with +/-10 ms handles)."""
    a = pcm(P.src)[:int(P.nsrc / FPS * SR)].copy()
    fixed = []
    for sp in P.splices:                                   # de-click editor joins that start straight out of silence
        c = int(sp / FPS * SR); w0 = c - int(0.03 * SR)
        d = np.abs(np.diff(a[w0:c + int(0.03 * SR)])); k = w0 + int(np.argmax(d))
        if dbfs(a[k - int(0.01 * SR):k - 24]) < -55 and d.max() > 0.006:
            r = int(0.006 * SR); s0 = k - 48
            a[s0:s0 + r] *= np.sin(np.linspace(0, np.pi / 2, r)) ** 2; fixed.append(round(sp / FPS, 2))
    cuts = list(P.cuts)
    if cuts and cuts[0][0] <= 0:                           # head trim: start at the first kept sample, 10 ms fade-in
        off = cuts[0][1]; a = a[int(round(off * SR)):].copy(); fi = int(0.01 * SR); a[:fi] *= np.linspace(0, 1, fi)
        cuts = [(x - off, y - off) for x, y in cuts[1:]]
    if cuts:
        x = int(0.02 * SR); h = x // 2; ramp = np.linspace(0, 1, x, dtype=np.float32)
        y = a[:int(round(cuts[0][0] * SR)) + h].copy()
        for k, (ta, tb) in enumerate(cuts):
            ib = int(round(tb * SR))
            nxt = int(round(cuts[k + 1][0] * SR)) + h if k + 1 < len(cuts) else len(a)
            B = a[ib - h:nxt]
            y[-x:] = y[-x:] * (1 - ramp) + B[:x] * ramp
            y = np.concatenate([y, B[x:]])
    else:
        y = a
    out = out or P.wpath('cut.wav')
    write_wav(out, y)
    if verbose:
        print('de-clicked joins at', fixed)
        print('cut audio', round(len(y) / SR, 4), 's; expected', round(P.total(), 4))
    return out


def cut_edge_levels(P, wav=None):
    """dB just before/after every audio cut in the SOURCE: both edges should be < -55 dB (silence)."""
    a = pcm(P.src, 16000); res = []
    for ta, tb in P.cuts:
        res.append((round(ta, 3), round(dbfs(a[int((ta - 0.02) * 16000):int(ta * 16000)]), 1),
                    round(tb, 3), round(dbfs(a[int(tb * 16000):int((tb + 0.02) * 16000)]), 1)))
    return res


def voice_track(wav):
    """Two-pass loudnorm of the cut voice to -14 LUFS / -1.5 dBTP (mono, 48 kHz)."""
    base = 'highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9'
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', base + ':print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    af = (f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample={SR}")
    return pcm(wav, af=af)


MUSIC_AF = 'highpass=f=70,equalizer=f=1800:t=q:w=1.0:g=-6,equalizer=f=3500:t=q:w=1.0:g=-5,loudnorm=I=-14:TP=-2'


def music_bed(path, total, voice, base_db=-16.0, duck_db=-8.0, trim=1.0, start=0.0):
    """House music balance. `trim` is the client's fine control (video 1: 0.9 = "music -10%")."""
    m = pcm(path, ch=2, start=start, dur=total + 0.5, af=MUSIC_AF)
    env = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same')
    speaking = np.clip((20 * np.log10(env + 1e-9) + 50) / 15, 0, 1)
    speaking = np.convolve(speaking, np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same')
    g = gain(base_db) * trim * gain(duck_db * speaking)
    n = min(len(m), len(g)); m = m[:n] * g[:n, None]
    fi = int(0.8 * SR); m[:fi] *= np.linspace(0, 1, fi)[:, None]      # soft start; never a fade-out
    return m


# Mixkit SFX library (ids -> https://assets.mixkit.co/active_storage/sfx/<id>/<id>-preview.mp3), gains ~20 dB under the voice
SFX_IDS = [2533, 1386, 2537, 2364, 2357, 2356, 3005, 1113, 1117, 1133, 1489, 1490, 2354, 2870, 946, 3194, 2996, 1484, 2350]


def sfx_library():
    S = lambda n, s=0.0, d=None: _norm(pcm(f'{SFX}/{n}.mp3', start=s, dur=d))
    fade = lambda a: a * np.linspace(1, 0, len(a)) ** 1.5
    return dict(pop=(S('3005'), -22), out=(S('3005') * 0.6, -31), click=(S('1117', 0.09), -22), stamp=(S('2364'), -21),
                shine=(S('2357'), -27), slide=(fade(S('1489', 0.25, 0.9)), -28), swipe=(fade(S('1490', 0.25, 0.6)), -28),
                notif=(S('2354'), -23), tick=(fade(S('2870', 0.0, 0.6)), -29), wrong=(fade(S('946', 0.0, 0.7)), -31),
                pencil=(fade(S('3194', 0.15, 0.5)), -24), crumple=(S('2996'), -24), whoosh=(fade(S('1484', 0.3, 1.2)), -29),
                sparkle=(fade(S('2350', 0.0, 1.4)), -27), snap=(S('1133'), -26), dart=(S('2356'), -25),
                slide_s=(fade(S('1489', 0.25, 0.5)), -32), stamp_s=(S('2364'), -25))


def _norm(a): return a / (np.abs(a).max() + 1e-9)


def sfx_bed(total, events, lib=None):
    """events: [(t, kind)] or [(t, kind, extra_db)]."""
    lib = lib or sfx_library(); bed = np.zeros(int((total + 1) * SR), np.float32)
    for ev in events:
        t, kind = ev[0], ev[1]; sig, g = lib[kind]; g += ev[2] if len(ev) > 2 else 0
        i = int(max(t, 0) * SR); j = min(i + len(sig), len(bed))
        if i < len(bed): bed[i:j] += sig[:j - i] * gain(g)
    return bed


def master(voice, sfx, music, out_f32, trim_db=-1.7):
    """Stereo mix; 20 ms declick at the end (no fade). Returns n samples. Encode with ALIMITER on the -af."""
    n = len(voice); mix = np.zeros((n, 2), np.float32)
    mix += (voice + sfx[:n])[:, None]; k = min(n, len(music)); mix[:k] += music[:k]
    mix *= gain(trim_db)
    fo = int(0.02 * SR); mix[n - fo:] *= np.linspace(1, 0, fo)[:, None]
    mix.astype(np.float32).tofile(out_f32)
    return n


ALIMITER = 'alimiter=limit=0.82:attack=1:release=50:level=disabled'
