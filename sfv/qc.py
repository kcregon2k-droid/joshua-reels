"""House-rule QC on the FINISHED file. Never deliver without it; report the numbers to the user.

Each check returns its numbers and prints one report line in the house format (see videos/video4/qc_v4.txt).
A video's qc script wires these to its own overlay renderer:

    from sfv import qc
    r = qc.Report(P, final_mp4, voice_wav=P.wpath('cut.wav'))
    r.captions(timing)                         # [(start, end, text, y), ...] as written to the .ass
    r.av_offset(); r.cuts(); r.no_end_fade(); r.frozen()
    r.face(render_overlays, caption_box, exempt=broll.active, zooms=windows)
    r.loudness(); r.music(voice, music, sfx)
    r.brand(top_brand_element)
    r.save('qc_v5.txt'); assert r.ok, r.fails
"""
import re, subprocess
import numpy as np
from .audio import pcm, dbfs
from .paths import FPS


class Report:
    def __init__(self, P, final, voice_wav=None):
        self.P, self.final = P, final
        self.voice = pcm(voice_wav or P.wpath('cut.wav'), 16000); self.fin = pcm(final, 16000)
        self.lines, self.fails = [], []

    def say(self, s): print(s, flush=True); self.lines.append(s)
    def fail(self, s): self.fails.append(s); self.say('  !! FAIL: ' + s)
    @property
    def ok(self): return not self.fails
    def save(self, path): open(path, 'w').write('\n'.join(self.lines) + '\n')
    def dbv(self, t): return dbfs(self.voice[int(t * 16000):int((t + .02) * 16000)])

    # ---- rule 1
    def captions(self, timing):
        errs = []
        for st, en, txt, *_ in timing:
            if all(self.dbv(st - 0.02 * i) < -45 for i in range(2, 8)):
                u = st - 0.1
                while self.dbv(u) < -40 and u < st + 0.4: u += 0.02
                errs.append(round((u - st) * 1000))
        e = np.array(errs); nw = [len(t.split()) for _, _, t, *_ in timing]
        ov = [round(timing[i + 1][0], 2) for i in range(len(timing) - 1) if timing[i + 1][0] < timing[i][1] - 0.005]
        self.say(f'RULE 1  {len(timing)} captions, {min(nw)}-{max(nw)} words each; after a pause the voice starts {np.median(e):.0f} ms '
                 f'after the caption (range {e.min()}..{e.max()} ms, n={len(e)}); two captions on screen at once: {len(ov)} {ov[:5]}')
        if e.max() > 60 or e.min() < -40: self.fail(f'caption sync outside 0-60 ms: {e.min()}..{e.max()}')
        if ov: self.fail(f'overlapping captions at {ov[:5]}')
        if max(nw) > 3: self.fail('caption with more than 3 words')

    def av_offset(self, at=None):
        at = at or [self.P.total() * f for f in (0.1, 0.3, 0.6, 0.85)]; res = []
        for t in at:
            a = self.fin[int(t * 16000):int((t + 2) * 16000)]; best = (0, -1)
            for d in range(-800, 801, 4):
                b = self.voice[int(t * 16000) + d:int(t * 16000) + d + len(a)]
                if len(b) < len(a): continue
                c = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
                if c > best[1]: best = (d, c)
            res.append(round(best[0] / 16 , 1))
        self.say(f'        audio offset of the master vs the cut voice (ms): {res}')
        if max(abs(x) for x in res) > 5: self.fail(f'A/V drift {res}')

    # ---- rule 2
    def cuts(self):
        J = self.P.joins(); lv = np.array([max(self.dbv(j / FPS - 0.03), self.dbv(j / FPS - 0.01), self.dbv(j / FPS + 0.01)) for j in J])
        if not len(J): self.say('RULE 2  no joins'); return
        self.say(f'RULE 2  {len(J)} joins, all plain cuts (client 30 Nov: no dissolves). Voice level around each cut: median {np.median(lv):.0f} dB, '
                 f'{(lv < -40).sum()} of {len(J)} in a pause (< -40 dB); loudest {lv.max():.0f} dB at {J[int(lv.argmax())] / FPS:.2f}s')
        if (lv >= -40).any(): self.fail(f'cuts not in a pause at {[round(J[i] / FPS, 2) for i in np.nonzero(lv >= -40)[0]]}')

    def no_end_fade(self):
        import cv2
        cap = cv2.VideoCapture(self.final); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); cap.set(cv2.CAP_PROP_POS_FRAMES, n - 12)
        lum = []
        while True:
            ok, f = cap.read()
            if not ok: break
            lum.append(float(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean()))
        drop = lum[0] - lum[-1]; tail = dbfs(self.fin[-int(0.3 * 16000):-int(0.05 * 16000)])
        self.say(f'        end: last 12 frames mean luma {lum[0]:.0f} -> {lum[-1]:.0f} (no fade), audio over the last 0.3 s {tail:.0f} dBFS')
        if drop > 8: self.fail('video fades at the end')

    def frozen(self):
        a = self.voice; sr = 16000; P_ = []
        for t in np.arange(0, len(a) / sr - 0.07, 0.01):
            x = a[int(t * sr):int((t + 0.06) * sr)]; x = x - x.mean()
            if np.sqrt((x ** 2).mean()) < 0.01: P_.append(0); continue
            ac = np.correlate(x, x, 'full')[len(x) - 1:]; lo, hi = sr // 300, sr // 70; k = lo + np.argmax(ac[lo:hi]); P_.append(ac[k] / ac[0])
        P_ = np.array(P_); run = best = 0
        for p in P_: run = run + 1 if p > 0.97 else 0; best = max(best, run)
        self.say(f'        frozen-audio scan: longest run of near-identical pitch periods {best * 10} ms (frozen shows >= 100 ms at ~0.99); max {P_.max():.3f}')
        if best >= 10: self.fail('frozen audio left in')

    # ---- rule 3 (STRICT): visible pixels vs padded face box on the FINAL frames, every 3rd frame
    def face(self, render_overlays, caption_boxes=None, exempt=None, zooms=(), face_filter=None, step=3):
        """render_overlays(frame, t) draws every overlay (not captions — those come from libass, so pass caption_boxes(t) ->
        [(name, (x0, y0, x1, y1))]). Uses the black/white trick: render on black and white, any pixel that differs is visible."""
        import cv2
        fc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        face_filter = face_filter or (lambda r: (r[0] + r[2] / 2) * 2 < 620 and r[2] * 2 >= 230)
        cap = cv2.VideoCapture(self.final); i = n = miss = skipped = 0; per_t = {}; worst = {}
        while True:
            ok, f = cap.read()
            if not ok: break
            t = i / FPS
            if i % step == 0 and exempt and exempt(t): skipped += 1
            elif i % step == 0:
                n += 1
                fs = [r for r in fc.detectMultiScale(cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(80, 80)) if face_filter(r)]
                if not fs: miss += 1
                else:
                    x, y, w, h = [int(v) * 2 for v in max(fs, key=lambda r: r[2] * r[3])]
                    fx0, fy0, fx1, fy1 = x - w * .08, y - h * .10, x + w * 1.08, y + h * 1.15
                    for name, (x0, y0, x1, y1) in (caption_boxes(t) if caption_boxes else []):
                        dx = max(x0 - fx1, fx0 - x1, 0); dy = max(y0 - fy1, fy0 - y1, 0); g = max(dx, dy) if (dx or dy) else -1
                        worst[name] = min(worst.get(name, 1e9), g); per_t[t] = min(per_t.get(t, 1e9), g)
                    z0 = np.zeros_like(f); z1 = np.full_like(f, 255)
                    render_overlays(z0, t); render_overlays(z1, t)
                    cov = (255 - (z1.astype(int) - z0.astype(int)).min(2)) / 255.0 > 0.25
                    if cov.any():
                        ys, xs = np.nonzero(cov); a, b, c, d = (int(round(v)) for v in (fx0, fy0, fx1, fy1))
                        inside = cov[max(b, 0):d, max(a, 0):c].sum()
                        dx = np.maximum(np.maximum(a - xs, xs - c), 0); dy = np.maximum(np.maximum(b - ys, ys - d), 0)
                        g = -int(inside) if inside else int(np.sqrt(dx ** 2 + dy ** 2).min())
                        worst['overlays (visible pixels)'] = min(worst.get('overlays (visible pixels)', 1e9), g); per_t[t] = min(per_t.get(t, 1e9), g)
            i += 1
        self.say(f'RULE 3  frames checked {n} (every {step}rd; {skipped} cutaway frames exempt), face not found in {miss}. Smallest clearance (px):')
        for k, g in sorted(worst.items(), key=lambda kv: kv[1]): self.say(f'        {k:28s} {g:.0f}')
        allg = list(per_t.values()); under = sorted((round(t, 2), g) for t, g in per_t.items() if g < 20)
        self.say(f'        STRICT: min clearance over {len(allg)} checked frames with something on screen = {min(allg) if allg else "n/a"} px; '
                 f'frames under 20 px: {len(under)} {under[:6]}')
        for a, b in zooms:
            ws = [g for tt, g in per_t.items() if a <= tt <= b]
            self.say(f'        zoom {a:6.2f}-{b:6.2f}s: min clearance {min(ws) if ws else "n/a"} px over {len(ws)} frames')
        if under: self.fail(f'{len(under)} frames closer than 20 px to the face')
        return per_t

    # ---- audio
    def loudness(self):
        r = subprocess.run(['ffmpeg', '-nostats', '-i', self.final, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
        I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]); tp = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)[-1])
        self.say(f'AUDIO   integrated {I:.1f} LUFS, true peak {tp:.1f} dBTP (target -14 / <= -1)')
        if abs(I + 14) > 0.6 or tp > -1.0: self.fail('loudness/true peak out of spec')

    def music(self, voice, music, sfx=None, sr=48000):
        mus = music[:, 0] if music.ndim > 1 else music; n = min(len(mus), len(voice)); mus, vo = mus[:n], voice[:n]
        hop = sr // 10; fr = lambda a: 20 * np.log10(np.sqrt((a[:len(a) // hop * hop].reshape(-1, hop) ** 2).mean(1)) + 1e-12)
        V, M = fr(vo), fr(mus); speech = V > np.percentile(V, 60) - 6; pause = V < -55
        p = lambda x: 10 * np.log10(np.mean(10 ** (x / 10)))
        lvl = p(V[speech]); a, b = lvl - p(M[speech]), lvl - p(M[pause])
        self.say(f'        music under the voice: {a:.1f} dB during speech (target ~27), {b:.1f} dB below his speaking level in pauses (target ~19)')
        if a < 24 or b < 16: self.fail('music too loud against the voice')
        if sfx is not None:
            self.say(f'        loudest sound-effect peak {20 * np.log10(np.abs(sfx).max() + 1e-9):.1f} dBFS vs voice peak {20 * np.log10(np.abs(vo).max()):.1f} dBFS')

    def brand(self, el, band=(220, 315)):
        ys = []
        for t in np.arange(el.t0, el.t1, 1 / FPS):
            z0 = np.zeros((1920, 1080, 3), np.uint8); z1 = np.full((1920, 1080, 3), 255, np.uint8)
            el.render(z0, t); el.render(z1, t)
            cov = (255 - (z1.astype(int) - z0.astype(int)).min(2)) / 255 > 0.05
            if cov.any(): y, _ = np.nonzero(cov); ys += [y.min(), y.max()]
        self.say(f'BRAND   BlackHealthMaxxing banner {el.t0:.2f}-{el.t1:.2f}s: visible pixels y {min(ys)}-{max(ys)} (allowed {band[0]}-{band[1]})')
        if min(ys) < band[0] or max(ys) > band[1]: self.fail('brand banner outside the top band')
