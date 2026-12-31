# figure for the author: what the yellow band is made of (straight-on photo, centre column) + measured section vs the v6.0 trial
import numpy as np, json, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyArrowPatch
from PIL import Image
OUT = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/oh/'
plt.rcParams['font.family'] = 'DejaVu Sans'
F = Image.open('gs3/gs_front.jpg').convert('RGB')
fig = plt.figure(figsize=(16, 9.0), dpi=110)
# ---------------------------------------------------------------- A: photo, centre region, with the four edges
x0, y0, x1, y1 = 1150, 395, 2520, 625
hh = 0.96*16/9.0*(y1-y0)/(x1-x0); ax = fig.add_axes([0.02, 0.985-hh, 0.96, hh])
ax.imshow(np.array(F.crop((x0, y0, x1, y1))), extent=(x0, x1, y1, y0)); ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.axis('off')
d = json.load(open('gs3/overhang_px.json')); fr = [r for r in d['front'] if x0 <= r['x'] <= x1]
def med(a, k=2): a = np.asarray(a, float); return np.array([np.median(a[max(0, i-k):i+k+1]) for i in range(len(a))])
fx = np.array([r['x'] for r in fr])
for r in fr:
    if r['x'] < 1630: r['top'], r['bb'], r['cr'] = 419.5, 440.5, 458.0

cols = {'top': '#ff3b30', 'bb': '#34c759', 'cr': '#ffcc00'}
for k in ('top', 'bb', 'cr'): ax.plot(fx, med([r[k] for r in fr]), '-', color=cols[k], lw=1.6)
ax.plot([974, 1583], [482.7, 484.3], '-', color='#0a84ff', lw=1.6)
lab = [('top of the black rubber lip', 'top', 1720, -40), ('bottom of the lip = aft edge of the overhang', 'bb', 1960, -48),
       ('face top: underside meets face', 'cr', 2100, 30)]
TP = {'top': (1760, 420), 'bb': (2010, 448), 'cr': (2120, 600)}
for t, k, x, dy in lab:
    yv = np.interp(x, fx, med([r[k] for r in fr]))
    ax.annotate(t, (x, yv), TP[k], color='white', fontsize=10.5, fontweight='bold',
                arrowprops=dict(arrowstyle='-', color=cols[k], lw=1.2), bbox=dict(boxstyle='round,pad=0.25', fc=cols[k], ec='none', alpha=0.85))
ax.annotate('FGP top', (1450, 484), (1300, 520), color='white', fontsize=10.5, fontweight='bold', arrowprops=dict(arrowstyle='-', color='#0a84ff', lw=1.2),
            bbox=dict(boxstyle='round,pad=0.25', fc='#0a84ff', ec='none', alpha=0.85))
ax.text(x0+8, y1-8, 'Your straight-on photo (2x).  The camera is ~13 cm BELOW the lip, so it looks up into the overhang:\n'
        'red-green = the rubber lip, green-yellow = the UNDERSIDE of the overhang, yellow-blue = the visible face above the FGP',
        color='white', fontsize=11, va='bottom', bbox=dict(boxstyle='round,pad=0.35', fc='black', ec='none', alpha=0.7))
# ---------------------------------------------------------------- B: section at BL 0
bx = fig.add_axes([0.06, 0.07, 0.58, 0.985-hh-0.14])
def mm(v): return v*1000
# measured
fgp_face = 3.366; fgp_top = 2.8118; fgp_bot = 2.7422
bx.add_patch(Rectangle((mm(3.30), mm(fgp_bot)), mm(fgp_face-3.30), mm(fgp_top-fgp_bot), fc='#3a3a3c', ec='none'))
bx.add_patch(Rectangle((mm(fgp_face), mm(2.770)), 22, 14, fc='#2c2c2e', ec='none'))     # a knob
bx.text(mm(3.305), mm(2.775), 'FGP', color='white', fontsize=11, fontweight='bold')
crease = (3.370, 2.8272); lipb = (3.450, 2.8285); r = 0.0075
navy = '#1f3d8a'
face = [(3.370, 2.7285), (3.370, 2.742), (fgp_face, 2.742)]
bx.plot([mm(3.37), mm(3.37)], [mm(fgp_top), mm(crease[1])], color=navy, lw=4, solid_capstyle='butt')
bx.plot([mm(3.37), mm(lipb[0]-r)], [mm(crease[1]), mm(crease[1])], color=navy, lw=4, solid_capstyle='butt')
bx.add_patch(Circle((mm(lipb[0]-r), mm(crease[1]+r)), mm(r), fc='black', ec='none'))
bx.plot([mm(lipb[0]-r), mm(3.17)], [mm(crease[1]+2*r), mm(2.836)], color='black', lw=4)
bx.text(mm(3.20), mm(2.842)+3, 'black top (deck) on to the windshield - shape not measured', fontsize=10)
# depth band (uncertainty)
bx.add_patch(Rectangle((mm(3.43), mm(2.8272)), mm(0.06), mm(0.016), fc='#34c759', alpha=0.25, ec='none'))
bx.text(mm(3.46), mm(2.849), 'lip somewhere in here', ha='center', fontsize=9, color='#1d7a33')
bx.annotate('', (mm(3.37), mm(2.8145)), (mm(3.45), mm(2.8145)), arrowprops=dict(arrowstyle='<->', color='#1d7a33', lw=1.6))
bx.text(mm(3.41), mm(2.806), 'overhang ~80 mm\n(60-120 mm)', ha='center', va='top', fontsize=11, color='#1d7a33', fontweight='bold')
bx.annotate('', (mm(3.505), mm(fgp_top)), (mm(3.505), mm(crease[1])), arrowprops=dict(arrowstyle='<->', color='#b58900', lw=1.4))
bx.text(mm(3.509), mm(2.8195), '15 mm', fontsize=10, color='#b58900', va='center')
bx.plot([mm(3.37), mm(3.55)], [mm(fgp_top)]*2, ':', color='#888', lw=1)
bx.annotate('', (mm(3.545), mm(fgp_top)), (mm(3.545), mm(2.8435)), arrowprops=dict(arrowstyle='<->', color='#c0392b', lw=1.4))
bx.text(mm(3.549), mm(2.828), '32 mm\nFGP top to\nlip top', fontsize=10, color='#c0392b', va='center')
bx.plot([mm(3.443), mm(3.55)], [mm(2.8435)]*2, ':', color='#888', lw=1)
# v6.0 trial
G = dict(lip_sta=3.3787, zt_c=2.843, zb_c=2.7285, lean_k=0.269, rim_up=0.013, rim_fwd=0.016, brow=0.006)
lip = G['lip_sta']; zb = G['zb_c']; zt = G['zt_c']; ft = lip-G['lean_k']*(zt-zb); rim = ft-G['rim_fwd']; ru = G['rim_up']; bo = G['brow']
P = [(lip, zb), (ft, zt), (ft+0.45*bo, zt+0.004), (ft+0.95*bo, zt+0.30*ru), (ft+bo, zt+0.60*ru), (ft+0.55*bo, zt+0.93*ru), (ft-0.10*bo, zt+ru), (rim, zt+ru), (3.17, zt+ru-0.009)]
zf = 2.812; yf = lip-G['lean_k']*(zf-zb); P = [(yf, zf)]+P[1:]
bx.plot([mm(p[0]) for p in P], [mm(p[1]) for p in P], '--', color='#ff2d55', lw=2)
bx.text(mm(3.322), mm(2.861), 'trial v6.0 (what you saw)', color='#ff2d55', fontsize=10.5, fontweight='bold')
bx.set_xlim(mm(3.17), mm(3.60)); bx.set_ylim(mm(2.735), mm(2.875)); bx.set_aspect('equal')
bx.set_xlabel('station (mm)  - forward  |  aft, towards the pilot +', fontsize=10); bx.set_ylabel('waterline (mm)', fontsize=10)
bx.set_title('Section on the centreline - measured (solid) vs trial v6.0 (dashed)', fontsize=12.5, fontweight='bold', loc='left')
bx.grid(alpha=0.25)
# ---------------------------------------------------------------- C: notes
cx = fig.add_axes([0.665, 0.07, 0.33, 0.985-hh-0.10]); cx.axis('off')
notes = ("How it was measured\n"
         "- 4 edges traced along the span in your straight-on photo\n  and in the UHQ seat photo (both cameras solved on the DUs)\n"
         "- heights from both photos, referenced to the FGP top\n  (camera tilt errors cancel): face top 2.827 m in BOTH\n"
         "- depth from how much underside each photo sees:\n  straight-on (13 cm below) ~90 mm, seat (5 cm below)\n  ~120 mm, both together 60 mm -> ~80 mm, +-30 mm\n\n"
         "Along the span\n"
         "- underside stays level; lip bottom = face top height:\n  flat to BL 0.22, then down ~20 mm per 100 mm to\n  WL ~2.75 at the face tip (BL 0.61)\n"
         "- the lip runs almost straight in plan (STA 3.45 ->\n  3.51) into the windshield corner at BL 0.715,\n  WL 2.752, STA 3.51 (both photos, +-1 cm)\n\n"
         "vs trial v6.0\n"
         "- v6 face goes 31 mm above the FGP (real 15 mm)\n  and its brow leans FORWARD - no overhang at all\n"
         "- v6 lip top 2.856 (real 2.843)")
cx.text(0, 1, notes, va='top', fontsize=10.6, family='DejaVu Sans', linespacing=1.32)
fig.savefig(OUT+'overhang_measure.png', dpi=110)
print('ok')
