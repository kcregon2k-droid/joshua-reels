"""Captions: 2-3 words per caption, phrase-aware grouping, starts snapped to MEASURED voice onsets.

Rule 1 (house): words revealed as spoken; after a pause the caption leads the voice by 0-60 ms (we land 20-40 ms).
Two lessons baked in:
  * a caption never starts before the previous caption's last word ends (video 3 v5: two captions on screen at once)
  * each word appears no earlier than its caption's start (same bug)
"""
import re
import numpy as np
from PIL import ImageFont
from .audio import pcm, dbfs
from .paths import FONTS


class CaptionStyle:
    """Measures caption widths with the real font so grouping never overflows MAX_PX.
    Video-1/2/3 style: Tinos 96 (or Lora 90), tracking -1.6.  Video-4 style: Inter Tight Black 84, tracking -3, word gap 24."""
    def __init__(self, font='Tinos.ttf', size=96, tracking=-1.6, gap=None, max_px=860):
        self.f = ImageFont.truetype(f'{FONTS}/{font}', size); self.tracking, self.max_px = tracking, max_px
        self.gap = gap if gap is not None else self.f.getlength(' ') + tracking

    def wlen(self, t): return self.f.getlength(t) + self.tracking * len(t)

    def width(self, texts): return sum(self.wlen(x) for x in texts) + self.gap * (len(texts) - 1)


class Captioner:
    def __init__(self, P, style=None, wav=None):
        self.P = P; self.style = style or CaptionStyle()
        self.a = pcm(wav or P.wpath('cut.wav'), 16000)

    def db(self, t, hop=0.02):
        x = self.a[int(t * 16000):int((t + hop) * 16000)]
        return dbfs(x)

    def onset(self, t, floor=0.0, thr=-40):
        """Earliest voiced 20 ms frame within 0.25 s before / 0.2 s after the model's time, never inside the previous word."""
        u = max(floor + 0.04, t - 0.25)
        while u <= t + 0.2:
            if self.db(u) > thr: return u
            u += 0.02
        return t

    def width(self, g): return self.style.width([self.P.clean(w['raw']) for w in g])

    def best_split(self, ph):
        n = len(ph); INF = 1e9; cost = [0.0] + [INF] * n; back = [0] * (n + 1)
        for j in range(1, n + 1):
            for k in (1, 2, 3):
                i = j - k
                if i < 0 or cost[i] >= INF: continue
                if self.width(ph[i:j]) > self.style.max_px and k > 1: continue
                c = cost[i] + {1: 100, 2: 1.2, 3: 1.0}[k]
                if c < cost[j]: cost[j], back[j] = c, k
        out, j = [], n
        while j > 0: out.append(ph[j - back[j]:j]); j -= back[j]
        return out[::-1]

    def chunk(self, ws):
        P, M = self.P, self.style.max_px
        phrases, cur = [], []
        for i, w in enumerate(ws):
            cur.append(w); nxt = ws[i + 1] if i + 1 < len(ws) else None
            forced = any(P.clean(w['raw']) == b and lo <= w['s'] <= hi for b, lo, hi in P.break_after)
            if nxt is None or forced or re.search(r'[.,?!]$', w['raw']) or nxt['s'] - w['e'] > 0.3:
                phrases.append(cur); cur = []
        out = []
        for ph in phrases:
            for g in self.best_split(ph):
                if len(g) == 1 and out and len(out[-1]) < 3 and g[0]['s'] - out[-1][-1]['e'] < 0.35 and self.width(out[-1] + g) <= M:
                    out[-1] = out[-1] + g
                else: out.append(g)
        res, i = [], 0
        while i < len(out):
            g = out[i]
            if len(g) == 1 and i + 1 < len(out) and len(out[i + 1]) < 3 and out[i + 1][0]['s'] - g[-1]['e'] < 0.35 and self.width(g + out[i + 1]) <= M:
                res.append(g + out[i + 1]); i += 2
            else: res.append(g); i += 1
        return res

    def timeline(self):
        """[[{'raw','s','e'}, ...], ...] in output time; group start snapped to the measured onset."""
        cs = self.chunk(self.P.words())
        for k, c in enumerate(cs):
            prev_end = cs[k - 1][-1]['e'] if k else 0.0
            c[0]['s'] = max(self.onset(c[0]['s'], prev_end), prev_end)
            for w in c[1:]: w['s'] = max(w['s'], c[0]['s'])          # no word before its caption (video 3 v5 fix)
        return cs


def find(cs, P, word, after=0.0, end=False):
    """Output time a word starts (or ends) at/after `after` — anchor every overlay and zoom to words, never to raw seconds."""
    for c in cs:
        for w in c:
            if P.clean(w['raw']).lower().strip('?') == word.lower() and w['s'] >= after:
                return w['e'] if end else w['s']
    raise ValueError(f'{word!r} after {after}')


def ass_time(t):
    t = max(t, 0); cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"
