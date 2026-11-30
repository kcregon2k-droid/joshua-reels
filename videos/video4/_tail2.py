def rrect(w, h, r):
    return (f"m {r} 0 l {w - r} 0 b {w} 0 {w} 0 {w} {r} l {w} {h - r} b {w} {h} {w} {h} {w - r} {h} "
            f"l {r} {h} b 0 {h} 0 {h} 0 {h - r} l 0 {r} b 0 0 0 0 {r} 0")

def ass(total, cs, busy):
    ts = B.ts; ev = []
    g = title_geometry(); end = B.HOOK_END
    x0, y0, bw, bh = g['x0'], g['y0'], g['bw'], g['bh']; cx = x0 + bw / 2
    ms = lambda a: int(a * 1000)
    # word times of the spoken hook (title words revealed as he says them)
    hook = [w for c in cs for w in c][:sum(len(l.split()) for l in TITLE)]
    wt = [max(0.12, w['s'] - 0.04) for w in hook]
    nl = [len(l.split()) for l in TITLE]; first = [sum(nl[:i]) for i in range(len(TITLE))]
    # 1. box grows downward one line at a time (clip bottom follows the newest line), with its soft shadow
    bot = [g['bands'][i][1] + T_PADY + 2 for i in range(len(TITLE))]; bot[-1] = y0 + bh + 2
    for li in range(len(TITLE)):
        a = wt[first[li]] - 0.06; b_ = wt[first[li + 1]] - 0.06 if li + 1 < len(TITLE) else end
        prev = (bot[li - 1] if li else y0 + 6)
        clip0 = f"\\clip({x0 - 60},{y0 - 60},{x0 + bw + 60},{prev + (30 if li else 0)})"
        clip1 = f"\\t(0,220,0.6,\\clip({x0 - 60},{y0 - 60},{x0 + bw + 60},{bot[li] + (30 if li < len(TITLE) - 1 else 60)}))"
        fad = '\\fad(0,300)' if li == len(TITLE) - 1 else ''
        fin = '\\fad(140,0)' if li == 0 else ''
        ev.append(f"Dialogue: 0,{ts(a)},{ts(b_)},Box,,0,0,0,,{{\\an7\\pos({x0 + 8},{y0 + 16})\\p1\\bord0\\shad0\\1c&H000000&\\1a&H50&\\blur18{clip0}{clip1}{fad}{fin}}}{rrect(bw, bh, 22)}{{\\p0}}")
        ev.append(f"Dialogue: 1,{ts(a)},{ts(b_)},Box,,0,0,0,,{{\\an7\\pos({x0},{y0})\\p1\\bord0\\shad0\\1c&HFFFFFF&{clip0}{clip1}{fad}{fin}}}{rrect(bw, bh, 22)}{{\\p0}}")
    # 2. words appear as spoken: each new word fades + unblurs in place; the rest of the block stays laid out but invisible
    words = [w for l in TITLE for w in l.split()]
    line_of = [i for i, l in enumerate(TITLE) for _ in l.split()]
    line_times = [wt[k] for k in first]
    for k in range(len(words)):
        a = wt[k]; b_ = wt[k + 1] if k + 1 < len(words) else end
        lines = []
        for li in range(len(TITLE)):
            toks = []
            for j, wd in enumerate(words):
                if line_of[j] != li: continue
                if j < k: toks.append(wd)
                elif j == k: toks.append('{\\alpha&HFF&\\blur4\\t(0,180,\\alpha&H00&\\blur0)}' + wd + '{\\alpha&HFF&\\blur0}')
                else: toks.append(wd)
            # words after k hidden: alpha FF from the first hidden one
            out = ''; hidden = False
            for j, tok in zip([j for j in range(len(words)) if line_of[j] == li], toks):
                sep = ' ' if out else ''
                if j > k and not hidden: out += sep + '{\\alpha&HFF&}' + tok; hidden = True
                else: out += sep + tok
            lines.append(('{\\alpha&HFF&}' if li > line_of[k] else '') + out + '{\\alpha&H00&}')
        fad = '\\fad(0,300)' if k == len(words) - 1 else ''
        ev.append(f"Dialogue: 2,{ts(a)},{ts(b_)},Title,,0,0,0,,{{\\an8\\pos({g['tx']},{g['ty']}){fad}}}" + '\\N'.join(lines))
    # 3. red marker underline under "not" once the line is complete
    hx0, hy0, hx1, hy1 = g['hl']; t_hl = wt[first[1]] - 0.1
    uy = hy1 - 13; ww = hx1 - hx0 - 2
    ev.append(f"Dialogue: 3,{ts(t_hl)},{ts(end)},Box,,0,0,0,,{{\\an7\\pos({hx0 - 8},{uy})\\p1\\bord0\\shad0\\1c&H3130D6&\\frz-2"
              f"\\clip({hx0 - 10},{uy - 20},{hx0 - 9},{uy + 30})\\t(0,{ms(0.28)},0.7,\\clip({hx0 - 10},{uy - 20},{hx1 + 12},{uy + 30}))\\fad(0,300)}}"
              f"m 0 4 b {ww * 0.3} 0 {ww * 0.7} 0 {ww} 3 l {ww} 11 b {ww * 0.7} 8 {ww * 0.3} 9 0 12{{\\p0}}")
    timing = []
    for k, c in enumerate(cs):
        start = c[0]['s'] - 0.03; end_c = c[-1]['e'] + 0.25
        if k + 1 < len(cs):
            ns = cs[k + 1][0]['s'] - 0.03
            end_c = ns if ns - c[-1]['e'] < 0.6 else min(end_c, ns)
        end_c = min(end_c, total)
        texts = [B.clean(w['raw']) for w in c]
        y = CAP_LOW if any(a < end_c and start < b for a, b in busy) else CAP_CHEST
        moved = bool(timing) and timing[-1][3] != y
        timing.append((start, end_c, ' '.join(texts), y))
        # word-pop captions (video 4): each word is placed at its own x (so nothing shifts) and pops in as he says it
        xs = []; tot = B.width(c); x = 540 - tot / 2; sp = B.CAP_GAP
        for tx in texts:
            wl = B.wlen(tx); xs.append(x + wl / 2); x += wl + sp
        dy = (34 if (moved and y < timing[-2][3]) else -34) if moved else 0
        for i in range(len(c)):
            a = start if i == 0 else c[i]['s'] - 0.03
            if end_c <= a: continue
            for layer, style, al, off in ((3, 'CapSh', '&H78&', 4), (4, 'Cap', '&H00&', 0)):
                px, py = xs[i] + off, y + off
                el_ = a - start                                   # words joining a group that is still rising follow the same path
                if moved and el_ < 0.26:
                    rem = 1 - el_ / 0.26; pos = f"\\move({px},{py + dy * rem:.1f},{px},{py},0,{int(260 * rem)})"
                else: pos = f"\\pos({px},{py})"
                pop = "\\fscx96\\fscy96\\t(0,90,\\fscx101.5\\fscy101.5)\\t(90,170,\\fscx100\\fscy100)"
                fade = "\\fad(90,0)"
                ev.append(f"Dialogue: {layer},{ts(a)},{ts(end_c)},{style},,0,0,0,,{{\\an5{pos}{pop}{fade}\\alpha{al}{'\\blur6' if layer == 3 else ''}}}{texts[i]}")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Box,Tinos,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Title,Tinos,{T_FS},&H00111111,&H00111111,&H00000000,&H00000000,0,0,0,0,100,100,{T_TRACK},0,1,0,0,8,0,0,0,1
Style: Cap,Inter Tight Black,{B.CAP_ASS},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,{B.CAP_SP},0,1,0,0,5,0,0,0,1
Style: CapSh,Inter Tight Black,{B.CAP_ASS},&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,{B.CAP_SP},0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    open('v4.ass', 'w').write(head + '\n'.join(ev) + '\n')
    json.dump(timing, open('timing_v4.json', 'w'))
    json.dump(dict(title=[x0, y0, x0 + bw, y0 + bh, end]), open('title_v4.json', 'w'))
    return line_times, t_hl, timing

# ------------------------------------------------------------------ sound
def load(name, start=0.0, dur=None):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(start), '-i', name, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                                     capture_output=True).stdout, dtype=np.float32).copy()
    return a[:int(dur * SR)] if dur else a

def norm(a): return a / (np.abs(a).max() + 1e-9)
def db(x): return 10 ** (x / 20)

def sfx_bed(total, line_times, t_hl, els):
    bed = np.zeros(int((total + 1) * SR), np.float32)
    def place(sig, t, g):
        i = int(max(t, 0) * SR); j = min(i + len(sig), len(bed))
        if i < len(bed): bed[i:j] += sig[:j - i] * db(g)
    S = lambda n, s=0.0, d=None: norm(load(f'{SFX}/{n}.mp3', s, d))
    fade = lambda a: a * np.linspace(1, 0, len(a)) ** 1.5
    lib = dict(pop=(S('3005'), -22), out=(S('3005') * 0.6, -31), click=(S('1117', 0.09), -22), stamp=(S('2364'), -21),
               shine=(S('2357'), -27), slide=(fade(S('1489', 0.25, 0.9)), -28), swipe=(fade(S('1490', 0.25, 0.6)), -28),
               notif=(S('2354'), -23), tick=(fade(S('2870', 0.0, 0.6)), -29), wrong=(fade(S('946', 0.0, 0.7)), -31),
               pencil=(fade(S('3194', 0.15, 0.5)), -24), crumple=(S('2996'), -24), car=(fade(S('1484', 0.3, 1.2)), -29),
               sparkle=(fade(S('2350', 0.0, 1.4)), -27),
               flap=(S('1117', 0.09), -24), slide_s=(fade(S('1489', 0.25, 0.5)), -32), stamp_s=(S('2364'), -25),
               swing=(fade(S('1490', 0.25, 0.5)), -33), snap=(S('1133'), -26), fall=(fade(S('1489', 0.2, 0.7)), -30),
               burst=(S('3005'), -24), slap=(S('2364'), -27), gust=(fade(S('1484', 0.3, 0.9)), -30), flip=(fade(S('2996', 0.0, 0.18)), -30),
               thud=(S('2364'), -29), dart=(S('2356'), -25), send=(fade(S('1490', 0.25, 0.6)), -27),
               key=(None, -24))
    keys = np.load(f'{SFX}/keys.npy'); kk = [0]
    def keysig():
        kk[0] += 1; return keys[(kk[0] * 7) % len(keys)]
    for t in line_times: place(lib['slide_s'][0], t - 0.05, -33)
    place(lib['pencil'][0], t_hl, -27)
    for e in els:
        for t, kind in e.sounds():
            sig, g = lib[kind]
            place(keysig() if kind == 'key' else sig, t, g)
    return bed

def load_filtered(path, dur):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-t', str(dur), '-af',
                                      'highpass=f=70,equalizer=f=1800:t=q:w=1.0:g=-6,equalizer=f=3500:t=q:w=1.0:g=-5,loudnorm=I=-14:TP=-2',
                                      '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32)
    return a.reshape(-1, 2).copy()

def music_bed(total, voice):
    """House rule: loudnorm -14, EQ dips, -16 dB base, a further -8 dB while he speaks."""
    m = load_filtered(f'{SFX}/{MUSIC}', total + 0.5)
    env = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same')
    speaking = np.clip((20 * np.log10(env + 1e-9) + 50) / 15, 0, 1)
    speaking = np.convolve(speaking, np.ones(int(0.3 * SR)) / int(0.3 * SR), 'same')
    gain = db(-16) * 0.9 * db(-8 * speaking)          # user (v6 notes): music 10% lower
    n = min(len(m), len(gain)); m = m[:n] * gain[:n, None]
    fi, fo = int(0.8 * SR), int(1.5 * SR)
    m[:fi] *= np.linspace(0, 1, fi)[:, None]          # no fade-out at the end (client): the mix gets a 20 ms declick only
    return m

def voice_track():
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', AUDIO, '-af', 'highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', AUDIO, '-af',
        f"highpass=f=70,loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000",
        '-ac', '1', '-f', 'f32le', '-'], capture_output=True).stdout, dtype=np.float32).copy()

# ------------------------------------------------------------------ picture
def frames():
    """Yield output frames: source frames minus the cuts, with an eased dissolve centred on every join
    (editor splices: 6 frames, our cuts: 8). Frozen handles keep picture and sound locked."""
    sf = B.src_frames(); J = B.joins(); n = len(sf)
    cap = cv2.VideoCapture(B.SRC); cache = {}; read_src = -1; keep = set(sf); pos = {s: k for k, s in enumerate(sf)}
    def get(k):
        nonlocal read_src
        while k not in cache:
            ok, fr = cap.read(); read_src += 1
            if not ok: raise RuntimeError('source ended early')
            if read_src in keep: cache[pos[read_src]] = fr
        return cache[k]
    for k in range(n):
        f = get(k).astype(np.float32)
        for jo, h in ([] if PLAIN_CUTS else J):
            if jo - h <= k < jo + h:
                w = ease_io((k - (jo - h) + 0.5) / (2 * h))
                f = f * (1 - w) + get(jo).astype(np.float32) * w if k < jo else get(jo - 1).astype(np.float32) * (1 - w) + f * w
                break
        for old in [x for x in cache if x < k - 6]: del cache[old]
        yield k, f.clip(0, 255).astype(np.uint8)

# ------------------------------------------------------------------ camera: slow push-in + emphasis zooms (+7%, 0.55 s ease, median face per window)
ZOOM_AMT, ZOOM_RAMP = 0.07, 0.55
def zoom_windows(cs, total):
    """Five punchy lines of this script (~10% of the runtime)."""
    return [(find(cs, 'lazy', 8) - 0.3, find_end(cs, 'overweight') + 0.3),
            (find(cs, "i'm", 32.5) - 0.3, find_end(cs, 'true', 33) + 0.35),
            (find(cs, 'you', 50.6) - 0.3, find_end(cs, 'it', 51.3) + 0.35),
            (find(cs, 'work', 64.3) - 0.3, find_end(cs, 'you', 65.5) + 0.3),
            (find(cs, 'same', 90) - 0.35, find_end(cs, 'career', 91.5) + 0.35)]

def face_track():
    F = {int(k): v for k, v in json.load(open('faces_src.json')).items()}
    ks = np.array(sorted(k for k, v in F.items() if v[2] >= 230 and v[0] + v[2] / 2 < 620))
    cxy = np.array([(F[k][0] + F[k][2] / 2, F[k][1] + F[k][3] / 2) for k in ks])
    sf = B.src_frames()
    def at(k):
        j = np.searchsorted(ks, sf[k]); j = min(max(j, 1), len(ks) - 1)
        return cxy[j - 1] if abs(ks[j - 1] - sf[k]) < abs(ks[j] - sf[k]) else cxy[j]
    return at

def camera(cs, total):
    wins = zoom_windows(cs, total); at = face_track(); nf = len(B.src_frames())
    centres = [np.median([at(k) for k in range(int(a * FPS), min(int(b * FPS), nf - 1))], axis=0) for a, b in wins]
    def M(i):
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + 0.06 * u
        M1 = np.array([[s, 0, CX - s * CX], [0, s, CY - s * CY], [0, 0, 1]], np.float64)
        t = i / FPS; z = 0.0; c = None
        for (a, b), cc in zip(wins, centres):
            e = ease_io(clamp((t - a) / ZOOM_RAMP)) * ease_io(clamp((b - t) / ZOOM_RAMP))
            if e > z: z, c = e, cc
        if z > 0:
            p = M1 @ np.array([c[0], c[1], 1.0]); k = 1 + ZOOM_AMT * z
            M1 = np.array([[k, 0, p[0] - k * p[0]], [0, k, p[1] - k * p[1]], [0, 0, 1]]) @ M1
        return np.float32(M1[:2])
    return M, wins

def plan():
    total = total_len(); cs = B.timeline(); els = elements(total, cs)
    busy = [(0, B.HOOK_END)] + [(e.t0 - 0.2, e.t1) for e in els if isinstance(e, Brand)]
    line_times, t_hl, timing = ass(total, cs, busy)
    return total, cs, els, line_times, t_hl, timing

def render(out=OUT, frames_only=None):
    total, cs, els, line_times, t_hl, timing = plan()
    cam, wins = camera(cs, total); print('zoom windows', [(round(a, 2), round(b, 2)) for a, b in wins])
    voice = voice_track()
    bed = sfx_bed(total, line_times, t_hl, els)[:len(voice)]
    music = music_bed(total, voice)
    n = len(voice); mix = np.zeros((n, 2), np.float32)
    mix += (voice + bed)[:, None]; mix[:min(n, len(music))] += music[:n]
    mix *= db(-1.7)                                   # mono voice in both channels; lands the master at -14 LUFS
    fo = int(0.02 * SR); mix[n - fo:] *= np.linspace(1, 0, fo)[:, None]   # 20 ms declick, no fade (client)
    mix.astype(np.float32).tofile('mix4.f32'); np.save('sfx4.npy', bed); np.save('music4.npy', music); np.save('voice4.npy', voice)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', 'mix4.f32',
                            '-vf', f"eq=contrast=1.03:saturation=1.05,ass=v4.ass:fontsdir={FONTS},format=yuv420p",
                            '-af', 'alimiter=limit=0.82:attack=1:release=50:level=disabled',
                            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    nf = len(B.src_frames()); br = Broll(cs)
    for i, f in frames():
        f = cv2.warpAffine(f, cam(i), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        f = br.blend(f, i)
        for e in els: e.render(f, t)
        enc.stdin.write(f.tobytes())
        if i % 300 == 0: print('frame', i, flush=True)
    enc.stdin.close(); enc.wait()

def stills(times, out='still'):
    """Preview frames with overlays + ASS burned in (quick look)."""
    total, cs, els, *_ = plan()
    sf = B.src_frames(); cap = cv2.VideoCapture(B.SRC)
    for t in times:
        k = int(round(t * FPS)); cap.set(cv2.CAP_PROP_POS_FRAMES, sf[k]); ok, f = cap.read()
        f = cv2.warpAffine(f, camera(cs, total)[0](k), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        f = Broll(cs).blend(f, k)
        for e in els: e.render(f, t)
        cv2.imwrite('_s.png', f)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', '_s.png', '-vf', f"setpts=PTS+{t}/TB,ass=v4.ass:fontsdir={FONTS}", '-frames:v', '1', f'{out}_{t:05.2f}.jpg'])

if __name__ == '__main__':
    import sys
    if 'plan' in sys.argv:
        total, cs, els, line_times, t_hl, timing = plan()
        for e in els: print(type(e).__name__, [(round(t, 2), k) for t, k in e.sounds()][:5])
        print('total', round(total, 2), 'title lines at', line_times, 'joins', B.joins()[:4], '...')
    elif 'stills' in sys.argv:
        stills([float(x) for x in sys.argv[2:]])
    else:
        render()
