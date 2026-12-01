"""End-to-end smoke test of sfv on video 4: cut picture + camera (push-in, 5 emphasis zooms) + word-pop captions +
voice/music/SFX mix -> HD render -> full house QC. Overlay = one right-lane test pill (exercises the strict face check)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFont
from sfv import Project, qc
from sfv.paths import FONTS, SFX
from sfv.audio import cut_voice, voice_track, music_bed, sfx_bed, master
from sfv.captions import Captioner, CaptionStyle, find
from sfv.camera import camera, zoom_share
from sfv.render import caption_timing, captions_ass, calibrate_ass_size, render, proxy

P = Project.load('videos/video4/project.json')
wav = cut_voice(P)
style = CaptionStyle('InterTight.ttf', 84, -3, gap=24)
cs = Captioner(P, style, wav).timeline(); total = P.total()
size = calibrate_ass_size(style, 'Inter Tight Black'); print('ASS size for Inter Tight Black 84 px:', size, '(video 4 used 113)')
timing = caption_timing(P, cs, total, busy=[(0, P.hook_end - 0.06)])
ass = P.wpath('smoke.ass'); captions_ass(P, cs, timing, style, 'Inter Tight Black', size, ass)
F = lambda w, a=0, e=False: find(cs, P, w, a, e)
wins = [(F('lazy', 8) - 0.3, F('overweight', 0, True) + 0.3), (F("i'm", 32.5) - 0.3, F('true', 33, True) + 0.35),
        (F('you', 50.6) - 0.3, F('it', 51.3, True) + 0.35), (F('work', 64.3) - 0.3, F('you', 65.5, True) + 0.3),
        (F('same', 90) - 0.35, F('career', 91.5, True) + 0.35)]
print('zoom windows', [(round(a, 2), round(b, 2)) for a, b in wins], 'share %.1f s / %.0f%%' % (zoom_share(wins, total)[0], 100 * zoom_share(wins, total)[1]))
cam = camera(P, wins)
# one test pill in the right lane during the 4th zoom
f = ImageFont.truetype(f'{FONTS}/Nunito.ttf', 40); pill = Image.new('RGBA', (300, 84)); d = ImageDraw.Draw(pill)
d.rounded_rectangle((0, 0, 299, 83), 42, fill=(255, 255, 255, 255)); d.text((150, 42), 'Work calms?', font=f, fill=(17, 17, 17, 255), anchor='mm')
pa = np.array(pill).astype(np.float32); prgb, pal = pa[..., 2::-1], pa[..., 3:] / 255
T0, T1, X, Y = 63.5, 67.5, 700, 760
def overlays(fr, t):
    if T0 <= t < T1:
        roi = fr[Y:Y + 84, X:X + 300].astype(np.float32); fr[Y:Y + 84, X:X + 300] = (roi * (1 - pal) + prgb * pal).astype(np.uint8)
voice = voice_track(wav); music = music_bed(f'{SFX}/music_329.mp3', total, voice, trim=0.9)
sfx = sfx_bed(total, [(T0, 'pop'), (T1 - 0.16, 'out')])[:len(voice)]
mix = P.wpath('smoke_mix.f32'); master(voice, sfx, music, mix)
out = P.wpath('smoke_HD.mp4'); render(P, out, cam, mix, ass, overlays=overlays)
proxy(out, P.wpath('smoke_proxy360.mp4'))
r = qc.Report(P, out, wav)
r.captions(timing); r.av_offset(); r.cuts(); r.no_end_fade(); r.frozen()
capbox = lambda t: [(f'caption y={y}', (540 - style.width(tx.split()) / 2 * 1.1 - 10, y - 60, 540 + style.width(tx.split()) / 2 * 1.1 + 10, y + 50))
                    for st, en, tx, y in timing if st <= t < en]
r.face(overlays, capbox, zooms=wins)
r.loudness(); r.music(voice, music, sfx)
r.save(P.wpath('qc_smoke.txt')); print('QC', 'PASS' if r.ok else 'FAIL', r.fails)
