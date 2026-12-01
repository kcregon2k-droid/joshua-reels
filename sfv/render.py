"""Captions (.ass via libass) and the final encode.

Captions: word-pop style (video 4, approved): each word sits at its own x (nothing shifts as words arrive) and pops in as
he says it (96% -> 101.5% -> 100%, 90 ms fade; the client halved the pop twice — keep it subtle). Soft shadow layer.
Position: chest y 1150; y 1340 while something holds the chest (hook title); when y changes the caption rises/falls into place.
"""
import subprocess
import numpy as np
from PIL import Image
from .paths import W, H, FPS, SR, FONTS
from .captions import ass_time as ts
from .audio import ALIMITER

CAP_CHEST, CAP_LOW = 1150, 1340


def caption_timing(P, cs, total, busy, chest=CAP_CHEST, low=CAP_LOW):
    """[(start, end, text, y)] — what the .ass shows and what QC checks."""
    out = []
    for k, c in enumerate(cs):
        start = c[0]['s'] - 0.03; end = c[-1]['e'] + 0.25
        if k + 1 < len(cs):
            ns = cs[k + 1][0]['s'] - 0.03
            end = ns if ns - c[-1]['e'] < 0.6 else min(end, ns)
        end = min(end, total)
        y = low if any(a < end and start < b for a, b in busy) else chest
        out.append((start, end, ' '.join(P.clean(w['raw']) for w in c), y))
    return out


def calibrate_ass_size(style, font_family, probe='BlackHealthMaxxing'):
    """libass and PIL size fonts differently: find the ASS Fontsize whose ink width matches PIL at style.f.size (video 4: 84 px -> 113)."""
    target = style.wlen(probe); s0 = 100
    ass = (f"[Script Info]\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
           f"OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
           f"Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: C,{font_family},{s0},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,"
           f"100,100,{style.tracking},0,1,0,0,5,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
           f"Dialogue: 0,0:00:00.00,0:00:01.00,C,,0,0,0,,{{\\pos(540,960)}}{probe}\n")
    open('/tmp/_cal.ass', 'w').write(ass)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=black:s={W}x{H}', '-vf', f'ass=/tmp/_cal.ass:fontsdir={FONTS}',
                    '-frames:v', '1', '/tmp/_cal.png'], check=True)
    a = np.array(Image.open('/tmp/_cal.png').convert('L')) > 128; xs = np.nonzero(a.any(0))[0]
    measured = xs.max() - xs.min() + 1
    return round(s0 * target / measured)


def captions_ass(P, cs, timing, style, font_family, ass_size, out, extra_events=(), extra_styles=(), pop=(96, 101.5)):
    ev = list(extra_events)
    for k, (c, (start, end_c, text, y)) in enumerate(zip(cs, timing)):
        texts = text.split(' ') if len(text.split(' ')) == len(c) else [P.clean(w['raw']) for w in c]
        moved = k > 0 and timing[k - 1][3] != y
        xs = []; x = 540 - style.width(texts) / 2
        for tx in texts:
            wl = style.wlen(tx); xs.append(x + wl / 2); x += wl + style.gap
        dy = (34 if (moved and y < timing[k - 1][3]) else -34) if moved else 0
        for i in range(len(c)):
            a = start if i == 0 else c[i]['s'] - 0.03
            if end_c <= a: continue
            for layer, sty, al, off in ((3, 'CapSh', '&H78&', 4), (4, 'Cap', '&H00&', 0)):
                px, py = xs[i] + off, y + off; el = a - start
                if moved and el < 0.26:
                    rem = 1 - el / 0.26; pos = f"\\move({px:.1f},{py + dy * rem:.1f},{px:.1f},{py},0,{int(260 * rem)})"
                else: pos = f"\\pos({px:.1f},{py})"
                p0, p1 = pop
                anim = f"\\fscx{p0}\\fscy{p0}\\t(0,90,\\fscx{p1}\\fscy{p1})\\t(90,170,\\fscx100\\fscy100)\\fad(90,0)"
                blur = '\\blur6' if layer == 3 else ''
                ev.append(f"Dialogue: {layer},{ts(a)},{ts(end_c)},{sty},,0,0,0,,{{\\an5{pos}{anim}\\alpha{al}{blur}}}{texts[i]}")
    fmt = ('Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, '
           'ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding')
    styles = [f"Style: Cap,{font_family},{ass_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,{style.tracking},0,1,0,0,5,0,0,0,1",
              f"Style: CapSh,{font_family},{ass_size},&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,{style.tracking},0,1,0,0,5,0,0,0,1",
              *extra_styles]
    head = f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n{fmt}\n"
    open(out, 'w').write(head + '\n'.join(styles) + '\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
                         + '\n'.join(ev) + '\n')


def render(P, out, cam, mix_f32, ass, overlays=None, cutaway=None, limit_s=None, grade='eq=contrast=1.03:saturation=1.05'):
    """Picture: source minus cuts (plain cuts) -> camera -> cutaway (B-roll, plain cut in/out) -> overlays -> libass captions.
    Audio: the stereo f32 mix from audio.master, through the house limiter. H.264 CRF 17, AAC 192k."""
    import cv2
    from .camera import frames
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', mix_f32,
                            '-vf', f"{grade},ass={ass}:fontsdir={FONTS},format=yuv420p", '-af', ALIMITER,
                            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-maxrate', '16M', '-bufsize', '32M',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for i, f in frames(P):
        t = i / FPS
        if limit_s and t >= limit_s: break
        f = cv2.warpAffine(f, cam(i), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        if cutaway: f = cutaway(f, i)
        if overlays: overlays(f, t)
        enc.stdin.write(f.tobytes())
        if i % 300 == 0: print('frame', i, flush=True)
    enc.stdin.close(); enc.wait()
    return out


def proxy(hd, out):
    """360p review proxy (delivery step 1)."""
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', hd, '-vf', 'scale=360:640:flags=lanczos', '-c:v', 'libx264', '-crf', '26',
                    '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart', out], check=True)
    return out
