v3=open('build_v3.py').read()
mid_ass=v3[v3.index('# ------------------------------------------------------------------ ASS: title + captions'):v3.index('def rrect(')]
mid_ass=mid_ass.replace('TITLE = ["You shouldn\'t need", "a meal plan for", "the rest of your life"]','TITLE = ["You\'re not as lazy", "as you think", "you are."]')
mid_ass=mid_ass.replace("HL = ('a meal plan for', 'meal plan')         # highlighter: line 2, words \"meal plan\"","HL = (\"You're not as lazy\", 'not')            # red marker under \"not\" (line 1)")

assert 'not' in mid_ass
mid_ass=mid_ass.replace('T_TOP = 872','T_TOP = 905')
t=open('_tail2.py').read()
t=t.replace("busy = [(0, B.HOOK_END)] + [(e.t0 - 0.2, e.t1) for e in els if isinstance(e, Brand)]","busy = [(0, B.HOOK_END - 0.06)]   # captions stay at chest height during the top-banner brand (client); rise from \"and still\"")
# B-roll in render + stills
t=t.replace("""    nf = len(B.src_frames())
    for i, f in frames():
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + 0.06 * u
        M = np.float32([[s, 0, CX - s * CX], [0, s, CY - s * CY]])
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        for e in els: e.render(f, t)""","""    nf = len(B.src_frames()); br = Broll(cs)
    for i, f in frames():
        u = ease_io(i / max(nf - 1, 1)); s = 1.0 + 0.06 * u
        M = np.float32([[s, 0, CX - s * CX], [0, s, CY - s * CY]])
        f = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        t = i / FPS
        f = br.blend(f, i)
        for e in els: e.render(f, t)""")
t=t.replace("""        f = cv2.warpAffine(f, np.float32([[s, 0, CX - s * CX], [0, s, CY - s * CY]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        for e in els: e.render(f, t)""","""        f = cv2.warpAffine(f, np.float32([[s, 0, CX - s * CX], [0, s, CY - s * CY]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        f = Broll(cs).blend(f, k)
        for e in els: e.render(f, t)""")
t=t.replace("""def plan():""","""PLAIN_CUTS = True   # client (v2): joins are plain cuts in pauses, no dissolves; B-roll cuts in and out

class Broll:
    \"\"\"One short cutaway (clean clip C, rack deadlift): eased dissolve in and out, its own gentle push-in; voice and captions continue.\"\"\"
    def __init__(self, cs):
        self.t0, self.t1, self.c0, self.d = broll_window(cs)
        self.k0, self.k1 = int(round(self.t0 * FPS)), int(round(self.t1 * FPS)); self.cap = None; self.last = None
    def weight(self, k):
        if self.d == 0: return 1.0 if self.k0 <= k < self.k1 else 0.0          # plain cut in and out (client v2)
        if k < self.k0 - self.d // 2 or k >= self.k1 + self.d // 2: return 0.0
        a = clamp((k - (self.k0 - self.d // 2) + 0.5) / self.d); b = clamp(((self.k1 + self.d // 2) - k - 0.5) / self.d)
        return ease_io(min(a, b))
    def blend(self, f, k):
        w = self.weight(k)
        if w <= 0: return f
        if self.cap is None:
            self.cap = cv2.VideoCapture(BROLL); self.base = k
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(self.c0 * FPS + (k - (self.k0 - self.d // 2)))))
        ok, g = self.cap.read()
        if not ok: g = self.last
        self.last = g
        kk = k - (self.k0 - self.d // 2); s = 1.0 + 0.03 * kk / max(self.k1 - self.k0 + self.d, 1)
        g = cv2.warpAffine(g, np.float32([[s, 0, 540 - s * 540], [0, s, 900 - s * 900]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        return (f.astype(np.float32) * (1 - w) + g.astype(np.float32) * w).clip(0, 255).astype(np.uint8)
    def active(self, t):
        return self.weight(int(round(t * FPS))) > 0

def plan():""")
src=open('_head.py').read()+open('_mid.py').read()+'\n'+mid_ass+t
open('build_v4.py','w').write(src)
