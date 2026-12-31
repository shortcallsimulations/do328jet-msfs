# House livery concept c1 'drawing sheet' (2026-10-21) - original design: white upper fuselage, deep blueprint-blue lower fuselage whose
# edge IS the aircraft's own lower lap line (nose lap -> window-belt lap th 109.6), white station ruler / dimension lines / section cut
# on the blue, blue fin + dorsal with a graph grid and the aircraft's own plan view, blue nacelles with station rings; a title block,
# a 'DETAIL A' callout round the cockpit side window; titles and registration left as dimensioned TBD boxes (the author's own name later).
# Art is drawn in side-elevation space (x = (STA - 1.3)/S, y = (8.3 - WL)/S) for a lateral projection concept render; LH / RH images
# differ only in text and the plan view (mirrored in place so they read correctly from each side).
import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/skin/sv')
from PIL import Image, ImageDraw, ImageFont
import fsurf as F
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/livery/c1'
S2 = 0.0025; Y0, Z1 = 1.3, 8.3; W2, H2 = 8880, 3200
BLUE = (24, 58, 110); BLUE2 = (46, 96, 170); WHITE = (246, 247, 249); LINE = (236, 242, 252); ORANGE = (232, 119, 46)
FC = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'; FCB = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
FM = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
def X(sta): return (sta - Y0) / S2
def Yp(wl): return (Z1 - wl) / S2
def M(m): return m / S2
L = json.load(open('/home/claude/do328/skin/sv/skin_layout_v1.json'))
NOSE = np.array([l['pts'] for l in L['laps'] if l['id'] == 'L_NOSE'][0], float)
def th_split(sta_mm):
    if sta_mm <= NOSE[-1, 0]: return float(np.interp(sta_mm, NOSE[:, 0], NOSE[:, 1]))
    if sta_mm <= 6411: return float(np.interp(sta_mm, [NOSE[-1, 0], 6411], [NOSE[-1, 1], 109.6]))
    return 109.6
def wl_at(sta_m, th):
    r, zc = F.r_skin(sta_m, math.radians(th)); return float(zc + r * math.cos(math.radians(th)))   # bilinear in STA and angle (no bin steps)
STAS = np.arange(2.06, 22.20, 0.01)
SPLIT = np.array([[s, wl_at(s, th_split(s * 1000))] for s in STAS])
_k = np.ones(25) / 25; _p = np.pad(SPLIT[:, 1], 12, mode='edge'); SPLIT[:, 1] = np.convolve(_p, _k, mode='valid')   # 25 cm moving average (section-data ripple)
# radome: from the FR1 point sweep down to the radome tip (WL of the tip = section centre at STA 1.55)
tip_wl = float(np.interp(1.55, F.Y, F.ZC)); w0 = SPLIT[0, 1]
RAD = np.array([[s, tip_wl + (w0 - tip_wl) * ((s - 1.45) / (2.06 - 1.45)) ** 0.6] for s in np.arange(1.45, 2.06, 0.01)])
SPL = np.vstack([RAD, SPLIT])
def split_wl(sta): return float(np.interp(sta, SPL[:, 0], SPL[:, 1]))
FR = {k: v / 1000.0 for k, v in F.FR.items()}
class Sheet:
    def __init__(self, side, base):
        self.side = side; self.im = Image.new('RGB', (W2, H2), base); self.d = ImageDraw.Draw(self.im)
    def text(self, sta, wl, s, size_m, col, font=FC, anchor='mm', rot=0):
        fnt = ImageFont.truetype(font, max(8, int(M(size_m))))
        bb = self.d.textbbox((0, 0), s, font=fnt); w, h = bb[2] - bb[0] + 8, bb[3] - bb[1] + 8
        t = Image.new('L', (w, h), 0); ImageDraw.Draw(t).text((4 - bb[0], 4 - bb[1]), s, font=fnt, fill=255)
        if rot: t = t.rotate(rot, expand=True)
        if self.side == 'RH': t = t.transpose(Image.FLIP_LEFT_RIGHT)
        cx, cy = X(sta), Yp(wl)
        ox = {'l': 0, 'm': -t.width / 2, 'r': -t.width}[anchor[0]]; oy = {'t': 0, 'm': -t.height / 2, 'b': -t.height}[anchor[1]]
        if self.side == 'RH' and anchor[0] != 'm': ox = -t.width - ox     # keep the text on the same side of its anchor when read from the right
        self.im.paste(Image.new('RGB', t.size, col), (int(cx + ox), int(cy + oy)), t)
    def line(self, pts, col, w_m, dash=None):
        P = [(X(a), Yp(b)) for a, b in pts]; w = max(1, int(round(M(w_m))))
        if not dash: self.d.line(P, fill=col, width=w, joint='curve'); return
        on, off = dash; acc = 0.0; draw = True
        for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
            L_ = math.hypot(x1 - x0, y1 - y0); t = 0.0
            while t < L_:
                seg = (M(on) if draw else M(off)) - acc; t1 = min(L_, t + seg)
                if draw: self.d.line([(x0 + (x1 - x0) * t / L_, y0 + (y1 - y0) * t / L_), (x0 + (x1 - x0) * t1 / L_, y0 + (y1 - y0) * t1 / L_)], fill=col, width=w)
                acc += t1 - t
                if acc >= (M(on) if draw else M(off)) - 1e-6: acc = 0.0; draw = not draw
                t = t1
    def arrow(self, sta0, sta1, wl, col, w_m, head_m=0.06):
        self.line([(sta0, wl), (sta1, wl)], col, w_m)
        for a, sgn in ((sta0, 1), (sta1, -1)):
            self.d.polygon([(X(a), Yp(wl)), (X(a + sgn * head_m), Yp(wl + head_m * 0.35)), (X(a + sgn * head_m), Yp(wl - head_m * 0.35))], fill=col)
    def save(self, path):
        self.im.resize((W2 // 2, H2 // 2), Image.LANCZOS).save(path)
# ---------------------------------------------------------------- fuselage --------------------------------------------------------
def fuselage(side):
    sh = Sheet(side, WHITE)
    poly = [(X(s), Yp(w)) for s, w in SPL] + [(X(SPL[-1, 0]), H2 + 10), (X(SPL[0, 0]), H2 + 10)]
    sh.d.polygon(poly, fill=BLUE)
    # faint drawing-sheet grid on the blue (0.25 m / 1 m), clipped to the blue field
    gl = Image.new('L', (W2, H2), 0); gd = ImageDraw.Draw(gl)
    for step, a_ in ((0.25, 26), (1.0, 46)):
        s_ = 1.0
        while s_ < 23.4: gd.line([(X(s_), 0), (X(s_), H2)], fill=a_, width=int(M(0.006 if step < 1 else 0.009))); s_ += step
        w_ = 0.25
        while w_ < 8.3: gd.line([(0, Yp(w_)), (W2, Yp(w_))], fill=a_, width=int(M(0.006 if step < 1 else 0.009))); w_ += step
    mk = Image.new('L', (W2, H2), 0); ImageDraw.Draw(mk).polygon(poly, fill=255)
    gl = Image.fromarray((np.asarray(gl).astype(np.float32) * (np.asarray(mk) / 255.0)).astype(np.uint8))
    sh.im.paste(Image.new('RGB', (W2, H2), LINE), (0, 0), gl)
    sh.line([(s, w + 0.012) for s, w in SPL[::3]], LINE, 0.022)                         # white pinline right on the lap
    sh.line([(s, w + 0.050) for s, w in SPL[::3] if s > 2.2], BLUE2, 0.010)             # thin blue construction line above it
    # station ruler: a tick at every frame under the lap, long ticks + labels at the section joints
    JOINTS = ['FR1', 'FR7', 'FR15', 'FR22', 'FR35', 'FR45']
    for k, s in FR.items():
        if s > 17.98: continue
        w = split_wl(s); long_ = k in JOINTS
        sh.line([(s, w - 0.02), (s, w - (0.24 if long_ else 0.10))], LINE, 0.012 if not long_ else 0.016)
        if long_: sh.text(s, w - 0.30, k, 0.055, LINE, FCB, 'mt')
    s10 = 4.48; sh.line([(s10, split_wl(s10) - 0.02), (s10, split_wl(s10) - 0.16)], LINE, 0.012)
    # dimension chain between the section joints (true station differences, mm)
    chain = [('FR1', 'FR15'), ('FR15', 'FR22'), ('FR22', 'FR35'), ('FR35', 'FR45')]
    for a, b in chain:
        sa, sb = FR[a], FR[b]; wl = min(split_wl(sa), split_wl(sb)) - 0.48
        if a == 'FR1': wl = split_wl(sb) - 0.48
        sh.arrow(sa + 0.02, sb - 0.02, wl, LINE, 0.010)
        for s_ in (sa, sb): sh.line([(s_, wl + 0.06), (s_, wl - 0.06)], LINE, 0.010)
        sh.text(0.5 * (sa + sb), wl + 0.055, '{:,}'.format(int(round((sb - sa) * 1000))).replace(',', ' '), 0.06, LINE, FM, 'mb')
    # section cut A-A at FR22 (dash-dot) with the cut arrows, and the section drawn on the nose
    s22 = FR['FR22']; w22 = split_wl(s22)
    sh.line([(s22, w22 - 0.05), (s22, 1.20)], LINE, 0.010, dash=(0.12, 0.04))
    sh.text(s22 + 0.10, w22 - 0.62, 'A', 0.09, LINE, FCB, 'lm')
    cx, cy, r = 2.52, 1.90, 0.17
    sh.d.ellipse([X(cx - r), Yp(cy + r), X(cx + r), Yp(cy - r)], outline=LINE, width=int(M(0.012)))
    sh.d.ellipse([X(cx - r * 0.93), Yp(cy + r * 0.93), X(cx + r * 0.93), Yp(cy - r * 0.93)], outline=LINE, width=int(M(0.005)))
    for k in range(24):                                                                  # stringer ticks
        a = 2 * math.pi * k / 24
        sh.line([(cx + r * 0.93 * math.cos(a), cy + r * 0.93 * math.sin(a)), (cx + r * 0.84 * math.cos(a), cy + r * 0.84 * math.sin(a))], LINE, 0.005)
    sh.line([(cx - r * 0.8, cy - r * 0.42), (cx + r * 0.8, cy - r * 0.42)], LINE, 0.008)  # cabin floor
    sh.line([(cx - r - 0.04, cy), (cx + r + 0.04, cy)], LINE, 0.005, dash=(0.05, 0.02))
    sh.line([(cx, cy - r - 0.04), (cx, cy + r + 0.04)], LINE, 0.005, dash=(0.05, 0.02))
    sh.text(cx, cy - r - 0.08, 'SECTION A-A', 0.045, LINE, FCB, 'mt')
    # title block on the aft blue field
    tb0, tb1, tw = 15.55, 17.75, None
    top = min(split_wl(tb0), split_wl(tb1)) - 0.10; bot = top - 0.30
    sh.d.rectangle([X(tb0), Yp(top), X(tb1), Yp(bot)], outline=LINE, width=int(M(0.012)))
    xs = [tb0, tb0 + 0.85, tb0 + 1.45, tb1]; ym = 0.5 * (top + bot)
    for xx in xs[1:-1]: sh.line([(xx, top), (xx, bot)], LINE, 0.008)
    sh.line([(xs[1], ym), (tb1, ym)], LINE, 0.008)
    sh.text(xs[0] + 0.04, ym + 0.065, 'HOUSE LIVERY', 0.055, LINE, FCB, 'lm'); sh.text(xs[0] + 0.04, ym - 0.075, 'DWG HL-001', 0.045, LINE, FM, 'lm')
    sh.text(xs[1] + 0.04, ym + 0.075, 'SCALE 1:1', 0.040, LINE, FM, 'lm'); sh.text(xs[1] + 0.04, ym - 0.075, 'SHEET 1/1', 0.040, LINE, FM, 'lm')
    sh.text(xs[2] + 0.04, ym + 0.075, 'DRN  DJ', 0.040, LINE, FM, 'lm'); sh.text(xs[2] + 0.04, ym - 0.075, 'REV  A', 0.040, LINE, FM, 'lm')
    tri = [(tb1 + 0.10, ym - 0.07), (tb1 + 0.24, ym - 0.07), (tb1 + 0.17, ym + 0.07)]       # revision triangle
    sh.d.polygon([(X(a), Yp(b)) for a, b in tri], outline=ORANGE, width=int(M(0.012))); sh.text(tb1 + 0.17, ym - 0.03, 'A', 0.05, ORANGE, FCB, 'mm')
    # upper white field (blue lines): DETAIL A round the cockpit side window, TBD boxes for titles and registration
    dcx, dcy, dr = 3.95, 3.02, 0.62
    n = 72
    for k in range(0, n, 2):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        sh.line([(dcx + dr * math.cos(a0), dcy + dr * 0.82 * math.sin(a0)), (dcx + dr * math.cos(a1), dcy + dr * 0.82 * math.sin(a1))], BLUE2, 0.014)
    la = math.radians(-20); px, py = dcx + dr * math.cos(la), dcy + dr * 0.82 * math.sin(la)
    sh.line([(px, py), (4.62, 2.66), (5.0, 2.66)], BLUE2, 0.010); sh.text(4.62, 2.70, 'DETAIL A', 0.055, BLUE2, FCB, 'lb')
    def tbd(s0, s1, w0, w1, label):
        sh.line([(s0, w0), (s1, w0), (s1, w1), (s0, w1), (s0, w0)], BLUE2, 0.010, dash=(0.06, 0.035))
        sh.arrow(s0, s1, w1 + 0.07, BLUE2, 0.007, 0.05)
        for s_ in (s0, s1): sh.line([(s_, w1 + 0.02), (s_, w1 + 0.12)], BLUE2, 0.007)
        sh.text(0.5 * (s0 + s1), w1 + 0.085, '{:,}'.format(int(round((s1 - s0) * 1000))).replace(',', ' '), 0.045, BLUE2, FM, 'mb')
        sh.text(0.5 * (s0 + s1), 0.5 * (w0 + w1), label, 0.07, BLUE2, FC, 'mm')
    tbd(11.45, 14.85, 3.20, 3.46, 'TITLES  -  TBD')
    tbd(17.85, 19.55, 2.62, 2.84, 'REG  -  TBD')
    return sh
# ---------------------------------------------------------------- fin + dorsal -----------------------------------------------------
PLAN = np.asarray(Image.open('/home/claude/do328/livery/plan_top.png').convert('RGBA'))[..., 3] > 128
PM = json.load(open('/home/claude/do328/livery/plan_top_map.json'))
def fin(side):
    sh = Sheet(side, BLUE)
    for k, step, alpha in ((0, 0.25, 0.20), (1, 1.0, 0.42)):
        col = tuple(int(BLUE[i] + (LINE[i] - BLUE[i]) * alpha) for i in range(3))
        s = 13.0
        while s < 23.4: sh.line([(s, 2.6), (s, 8.3)], col, 0.006 if k == 0 else 0.010); s += step
        w = 3.0
        while w < 8.3: sh.line([(13.0, w), (23.4, w)], col, 0.006 if k == 0 else 0.010); w += step
    # the aircraft's own plan view, outline, nose pointing forward, ~2.5 m span, centred on the fin
    ys, xs = np.where(PLAN); crop = PLAN[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    from scipy.ndimage import binary_erosion
    span_px = crop.shape[1]; scale = 2.10 / (span_px * PM['S'])                       # model m -> drawing m
    hpx = int(M(crop.shape[0] * PM['S'] * scale)); wpx = int(M(crop.shape[1] * PM['S'] * scale))
    im = Image.fromarray((crop * 255).astype(np.uint8)).resize((wpx, hpx), Image.LANCZOS)
    a = np.asarray(im) > 128; edge = a & ~binary_erosion(a, iterations=max(2, int(M(0.012))))
    e = Image.fromarray((edge * 255).astype(np.uint8)).rotate(90, expand=True)          # nose up -> nose left (forward on the LH side)
    if side == 'RH': e = e.transpose(Image.FLIP_LEFT_RIGHT)
    cx, cy = X(20.55), Yp(5.05)
    sh.im.paste(Image.new('RGB', e.size, LINE), (int(cx - e.width / 2), int(cy - e.height / 2)), e)
    sh.line([(20.55 - 1.25, 5.05), (20.55 + 1.25, 5.05)], LINE, 0.006, dash=(0.10, 0.03))   # centre line
    sh.text(20.35, 5.05 - 1.16, 'PLAN', 0.07, LINE, FCB, 'mt')
    sh.text(20.35, 5.05 - 1.27, '1 : %.0f' % (1 / scale), 0.05, LINE, FM, 'mt')
    return sh
# ---------------------------------------------------------------- nacelles -----------------------------------------------------------
def nacelle(side):
    sh = Sheet(side, BLUE)
    for step, alpha in ((0.25, 0.10), (1.0, 0.18)):
        col = tuple(int(BLUE[i] + (LINE[i] - BLUE[i]) * alpha) for i in range(3)); s_ = 6.0
        while s_ < 11.0: sh.line([(s_, 1.5), (s_, 4.5)], col, 0.006); s_ += step
        w_ = 1.5
        while w_ < 4.5: sh.line([(6.0, w_), (11.0, w_)], col, 0.006); w_ += step
    for s, w in ((7.30, 0.03), (7.40, 0.010), (9.95, 0.010)):
        sh.line([(s, 1.5), (s, 4.5)], LINE, w)
    sh.text(8.45, 2.86, 'ENG 1' if side == 'LH' else 'ENG 2', 0.11, LINE, FCB, 'mm')
    return sh
if __name__ == '__main__':
    for side in ('LH', 'RH'):
        fuselage(side).save(OUT + '_fus_%s.png' % side); fin(side).save(OUT + '_fin_%s.png' % side); nacelle(side).save(OUT + '_nac_%s.png' % side)
    print('saved', OUT)
