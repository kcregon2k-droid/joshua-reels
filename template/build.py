"""Edit pipeline for Joshua video 1.
Cut the repeated line, blend the join, slow smooth push-in, word-synced captions, hook, loudness."""
import json, subprocess, numpy as np, cv2, re, sys

SRC = '../raw/video1.mp4'
CUT_OUT, CUT_IN = 66.66, 69.78          # both inside measured silences
REMOVED = CUT_IN - CUT_OUT
XF = 0.267                               # 8-frame video dissolve centred on the cut
FPS = 30
W, H = 1080, 1920
GOLD = '&H008AC4E2'                      # #E2C48A in ASS BGR
HOOK_END = 5.86

def mapt(t):
    return t if t <= CUT_OUT else t - REMOVED

# ---------- 1. cut + dissolve (A/V stay locked: video overlap is symmetric around the audio cut)
def cut():
    a_end, b_start = CUT_OUT + XF / 2, CUT_IN - XF / 2
    fc = (f"[0:v]trim=0:{a_end},setpts=PTS-STARTPTS[va];"
          f"[0:v]trim=start={b_start},setpts=PTS-STARTPTS[vb];"
          f"[va][vb]xfade=transition=fade:duration={XF}:offset={a_end - XF}[v];"
          f"[0:a]atrim=0:{CUT_OUT + 0.01},asetpts=PTS-STARTPTS[aa];"
          f"[0:a]atrim=start={CUT_IN - 0.01},asetpts=PTS-STARTPTS[ab];"
          f"[aa][ab]acrossfade=d=0.02:c1=tri:c2=tri[a]")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', fc, '-map', '[v]', '-map', '[a]',
                    '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', '-r', str(FPS), '-c:a', 'pcm_s16le', 'cut.mov'], check=True)

# ---------- 2. captions
audio = np.fromfile('v1.f32', dtype=np.float32); SR = 16000
def db(t, hop=0.02):
    x = audio[int(t * SR):int((t + hop) * SR)]
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9) if len(x) else -99

def onset(t, floor=0.0):
    """Snap a chunk's first word to where the voice actually begins: the earliest voiced
    20ms frame within 0.25s before / 0.2s after the model's timestamp, never inside the previous word."""
    if t >= CUT_IN: floor = max(floor, CUT_IN + 0.05)   # never reach into the deleted take
    u = max(floor + 0.04, t - 0.25)
    while u <= t + 0.2:
        if db(u) > -40: return u
        u += 0.02
    return t

FIX = {'hell': 'health'}

def words():
    d = json.load(open('v1_words_med.json'))
    out = []
    for s in d:
        for w in s['words']:
            mid = (w['s'] + w['e']) / 2
            if CUT_OUT < mid < CUT_IN: continue   # the repeated line
            st = max(w['s'], 69.87) if CUT_IN <= mid < 70.0 else w['s']
            raw = w['w'].strip()
            if raw == 'things' and abs(w['s'] - 81.94) < 0.05:   # model dropped "these" (confirmed by second pass)
                out.append({'raw': 'these', 's': 81.94, 'e': 82.08}); st = 82.08
            out.append({'raw': raw, 's': st, 'e': w['e']})
    return out

def clean(t):
    t = re.sub(r'[.,!]+$', '', t)
    return FIX.get(t.lower(), t)

def chunks(ws):
    res, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        txt = ' '.join(clean(x['raw']) for x in cur)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        brk = (nxt is None or re.search(r'[.,?!]$', w['raw']) or len(cur) >= 4 or len(txt) >= 20
               or (nxt and nxt['s'] - w['e'] > 0.3)
               or (nxt and len(txt) + 1 + len(clean(nxt['raw'])) > 24))
        if brk: res.append(cur); cur = []
    return res

def ts(t):
    t = max(t, 0); cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"

def srt_ts(t):
    ms = int(round(max(t, 0) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

def captions(total):
    cs = chunks(words())
    for k, c in enumerate(cs):
        prev_end = cs[k - 1][-1]['e'] if k else 0.0
        c[0]['s'] = max(onset(c[0]['s'], prev_end), prev_end)
    ev, srt, timing = [], [], []
    LEAD = 0.03
    for k, c in enumerate(cs):
        start = mapt(c[0]['s']) - LEAD
        end = mapt(c[-1]['e']) + 0.25
        if k + 1 < len(cs):
            ns = mapt(cs[k + 1][0]['s']) - LEAD
            end = ns if ns - mapt(c[-1]['e']) < 0.6 else min(end, ns)
        end = min(end, total)
        texts = [clean(w['raw']) for w in c]
        srt.append(f"{k + 1}\n{srt_ts(start)} --> {srt_ts(end)}\n{' '.join(texts)}\n")
        timing.append((start, end, ' '.join(texts), c[0]['s']))
        y = 1300
        for i, w in enumerate(c):
            a = start if i == 0 else mapt(w['s']) - LEAD
            b = end if i == len(c) - 1 else mapt(c[i + 1]['s']) - LEAD
            if b <= a: continue
            body = ' '.join((f"{{\\c{GOLD}}}{t}{{\\c&H00FFFFFF}}" if j == i else t) for j, t in enumerate(texts))
            pop = r'\fscx94\fscy94\t(0,90,\fscx100\fscy100)' if i == 0 else ''
            ev.append(f"Dialogue: 1,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\an5\\pos(520,{y}){pop}}}{body}")
    hook = (r"{\an8\pos(520,866)\fad(0,250)}What's the point of\Nbuilding a life you're\Nnot "
            + f"{{\\c{GOLD}}}healthy{{\\c&H00FFFFFF}}" + r" enough\Nto enjoy?")
    box = (r"{\an7\pos(130,832)\p1\bord0\shad0\1c&H141410&\1a&H30&\fad(0,250)}"
           "m 28 0 l 752 0 b 767 0 780 13 780 28 l 780 312 b 780 327 767 340 752 340 l 28 340 b 13 340 0 327 0 312 l 0 28 b 0 13 13 0 28 0{\\p0}")
    ev.insert(0, f"Dialogue: 2,{ts(0)},{ts(HOOK_END)},Hook,,0,0,0,,{hook}")
    ev.insert(0, f"Dialogue: 0,{ts(0)},{ts(HOOK_END)},Hook,,0,0,0,,{box}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,74,&H00FFFFFF,&H00FFFFFF,&H66000000,&H80000000,0,0,0,0,100,100,0,0,1,2.5,3,5,60,60,0,1
Style: Hook,Inter ExtraBold,66,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,8,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open('v1.ass', 'w').write(head + '\n'.join(ev) + '\n')
    open('../Joshua_Video1_captions.srt', 'w').write('\n'.join(srt))
    json.dump(timing, open('timing.json', 'w'))
    return cs

# ---------- 3. smooth push-in (sub-pixel, eased) + burn captions + loudness
CX, CY = 540, 620

def render(total):
    # two-pass loudness
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', 'cut.mov', '-af', 'highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    ln = (f"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
          f"afade=t=out:st={total - 0.35}:d=0.35,aresample=48000")
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', 'cut.mov', '-map', '0:v', '-map', '1:a',
                            '-vf', f"eq=contrast=1.03:saturation=1.05,ass=v1.ass,fade=t=out:st={total - 0.35}:d=0.35,format=yuv420p",
                            '-af', ln, '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', '../Joshua_Video1_edit.mp4'], stdin=subprocess.PIPE)
    cap = cv2.VideoCapture('cut.mov'); n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        u = i / max(n - 1, 1); u = u * u * (3 - 2 * u)          # smoothstep ease
        s = 1.0 + 0.06 * u
        M = np.float32([[s, 0, CX - s * CX], [0, s, CY - s * CY]])
        enc.stdin.write(cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).tobytes())
        i += 1
    enc.stdin.close(); enc.wait()
    json.dump({'frames': n, 'zoom_end': 1.06, 'cx': CX, 'cy': CY}, open('zoom.json', 'w'))

if __name__ == '__main__':
    cut()
    total = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'cut.mov'],
                                 capture_output=True, text=True).stdout)
    print('cut length', round(total, 3))
    cs = captions(total)
    print('caption chunks', len(cs))
    if 'nocap' not in sys.argv: render(total)
