"""A video's edit decisions (one small JSON per video) and the source<->output time map.

project.json fields (frames are SOURCE frame numbers at 30 fps):
  name         "video5"
  src          raw file, relative to the repo root, e.g. "raw/video5.mp4"
  work         working folder, relative to the repo root, e.g. "work5"
  words        faster-whisper medium word JSON (in the video's repo folder), e.g. "videos/video5/v5_words_med.json"
  head_trim    frames dropped before the first word (breath), 0 if none
  cuts         [[first_removed, first_kept], ...]  stumbles / repeated takes / false starts
  audio_shift  {"<first_removed>": seconds}         move that audio cut (usually -0.5/30) so both crossfade edges sit in silence
  splices      [first frame after each hidden editor splice]   (from `python3 -m sfv.scan splices`, every one checked by eye)
  fixes        {"lowercase word": "Shown"}          transcript corrections (also used for large-v3 second-pass fixes)
  break_after  [[word, lo, hi], ...]                force a caption break after `word` spoken between lo..hi s OUTPUT time
  hook_end     output time (s) the hook title has gone; captions sit at y 1340 until then
"""
import json, os, re, subprocess
import numpy as np
from .paths import ROOT, FPS


class Project:
    def __init__(self, d, path=None):
        self.d = d; self.path = path
        self.name = d['name']
        self.src = os.path.join(ROOT, d['src'])
        self.work = os.path.join(ROOT, d.get('work', 'work_' + d['name']))
        self.words_json = os.path.join(ROOT, d['words']) if d.get('words') else None
        self.head_trim = int(d.get('head_trim', 0))
        self.cut_frames = ([(0, self.head_trim)] if self.head_trim else []) + [tuple(c[:2]) for c in d.get('cuts', [])]
        self.audio_shift = {int(k): float(v) for k, v in d.get('audio_shift', {}).items()}
        self.splices = list(d.get('splices', []))
        self.fixes = {'black': 'Black', "i'm": "I'm", 'i': 'I', **d.get('fixes', {})}
        self.break_after = [tuple(b) for b in d.get('break_after', [])]
        self.hook_end = float(d.get('hook_end', 0))
        self._nsrc = d.get('nsrc')

    @classmethod
    def load(cls, path):
        return cls(json.load(open(path)), path)

    # ------------------------------------------------------------ source facts
    @property
    def nsrc(self):
        if self._nsrc is None:
            r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries',
                                'stream=nb_read_packets', '-of', 'csv=p=0', self.src], capture_output=True, text=True)
            self._nsrc = int(r.stdout.strip())
        return self._nsrc

    def wpath(self, name):
        os.makedirs(self.work, exist_ok=True); return os.path.join(self.work, name)

    # ------------------------------------------------------------ cut map
    @property
    def cuts(self):
        """Removed source time ranges (s), audio-shifted."""
        return [(a / FPS + self.audio_shift.get(a, 0), b / FPS + self.audio_shift.get(a, 0)) for a, b in self.cut_frames]

    def mapt(self, t):
        """Source time -> output time."""
        out = t
        for a, b in self.cuts:
            if t >= b: out -= (b - a)
            elif t > a: out -= (t - a)
        return out

    def src_frames(self):
        """Output frame k -> source frame number."""
        rm = set()
        for a, b in self.cut_frames: rm.update(range(a, b))
        return [i for i in range(self.nsrc) if i not in rm]

    def total(self):
        return len(self.src_frames()) / FPS

    def joins(self):
        """Output frame index of the first frame after every join (our cuts + the editor's splices). All are plain cuts."""
        sf = self.src_frames(); pos = {s: k for k, s in enumerate(sf)}
        j = [pos[s] for s in self.splices if s in pos] + [pos[b] for a, b in self.cut_frames if b in pos]
        return sorted(x for x in set(j) if x > 0)

    # ------------------------------------------------------------ words
    def clean(self, t):
        t = re.sub(r'[.,!]+$', '', t)
        return self.fixes.get(t.lower(), t)

    def words(self):
        """Transcript words in OUTPUT time, words inside removed ranges dropped, brand merged into one token."""
        d = json.load(open(self.words_json))
        out = []
        for s in d:
            for w in s['words']:
                raw = w['w'].strip(); st, en = w['s'], w['e']
                if any(a < (st + en) / 2 < b for a, b in self.cuts): continue
                out.append({'raw': raw, 's': st, 'e': en})
        out = merge_brand(out)
        for w in out: w['s'], w['e'] = self.mapt(w['s']), self.mapt(w['e'])
        return out


def merge_brand(ws):
    """Client rule: spoken "Black Health Maxing" is ONE caption token "BlackHealthMaxxing" (start of Black, end of Maxing)."""
    out = list(ws); i = 0
    while i + 2 < len(out):
        a, b, c = (re.sub(r'[^a-z]', '', out[i + k]['raw'].lower()) for k in range(3))
        if (a, b) == ('black', 'health') and c in ('maxing', 'maxxing', 'maxin'):
            punct = re.sub(r'^.*?([.,!?]*)$', r'\1', out[i + 2]['raw'])
            out[i:i + 3] = [{'raw': 'BlackHealthMaxxing' + punct, 's': out[i]['s'], 'e': out[i + 2]['e']}]
        i += 1
    return out
