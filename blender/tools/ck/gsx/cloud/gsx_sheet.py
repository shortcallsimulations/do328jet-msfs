"""Review sheet for the GSX audit: main-door airstair cross-section with the current / proposed GSX passenger path, plus the point table.
Run: python3 -I gsx_sheet.py measure.json audit.json out.png   (model data only - no photos)"""
import json, sys, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

m = json.load(open(sys.argv[1])); a = json.load(open(sys.argv[2])); out = sys.argv[3]
CUR, NEW, INK, INK2, GRID, SURF = '#eb6834', '#2a78d6', '#0b0b0b', '#52514e', '#e4e3df', '#fcfcfb'
GROUND, WL_REF = 0.53, 2.27

fig = plt.figure(figsize=(17, 10), dpi=110, facecolor=SURF)
ax = fig.add_axes([0.045, 0.30, 0.50, 0.62], facecolor=SURF)
ax.set_aspect('equal')
ax.set_xlim(0.55, 3.35); ax.set_ylim(0.40, 2.15)
ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
for s in ax.spines.values(): s.set_color(GRID)
ax.tick_params(colors=INK2, labelsize=9)
ax.set_xlabel('BL - outboard of the centreline, LH side (m)', color=INK2, fontsize=10)
ax.set_ylabel('WL (m)', color=INK2, fontsize=10)
ax.set_title('Main door airstair, section at STA 5.48 looking aft (door open, v1.19 model)', color=INK, fontsize=12, loc='left')

# fuselage section: circle fitted to the two measured skin points (BL 0.910 @ WL 1.75, 0.724 @ WL 3.43)
c, r = 2.498, 1.178
th = [math.radians(t) for t in range(-90, 91)]
pts = [(r * math.cos(t), c + r * math.sin(t)) for t in th]
ax.plot([p[0] for p in pts if p[1] <= 2.15], [p[1] for p in pts if p[1] <= 2.15], color=INK2, lw=1.2, ls=(0, (4, 3)))
ax.text(0.60, 2.06, 'fuselage skin (approx.)', color=INK2, fontsize=8.5)
# ground
ax.axhline(GROUND, color=INK2, lw=1.6)
ax.add_patch(Rectangle((0.55, 0.40), 2.8, GROUND - 0.40, color='#ecebe7', zorder=0))
ax.text(0.60, GROUND + 0.02, 'ground WL 0.53', color=INK2, fontsize=8.5, ha='left', va='bottom')
# sill / threshold
ax.plot([0.91, 1.12], [1.73, 1.72], color=INK, lw=3, solid_capstyle='butt')
ax.text(0.90, 1.785, 'sill WL 1.73', color=INK, fontsize=8.5, ha='right')
# treads + risers (measured walking surfaces)
tr = a['treads']
prev = (1.12, 1.72)
for i, (b0, b1, wl) in enumerate(tr):
    ax.plot([prev[0], prev[0]], [prev[1], wl], color=INK, lw=1.4)            # riser
    ax.plot([b0, b1], [wl, wl], color=INK, lw=3.2, solid_capstyle='butt')   # tread
    prev = (b1, wl)
    if i == len(tr) - 1:
        ax.text(b1 + 0.03, wl + 0.01, 'flip step  %.2f' % wl, color=INK2, fontsize=8, ha='left', va='bottom')
    else:
        ax.text(b0 + 0.02, wl - 0.04, 'tread %d  %.2f' % (i + 1, wl), color=INK2, fontsize=8, ha='left', va='top')
ax.plot([prev[0], prev[0]], [prev[1], prev[1] - 0.06], color=INK, lw=1.4)

def path(tag, col, ls, lab):
    p = a[tag]; d = p['exit1']['model']; s0 = p['stair']['start_model']; s1 = p['stair']['end_model']
    ax.plot([d[0], s0[0]], [d[2], s0[2]], color=col, lw=2, ls=ls)
    ax.plot([s0[0], s1[0]], [s0[2], s1[2]], color=col, lw=2, ls=ls, label=lab)
    if s1[2] > GROUND + 0.01:
        ax.plot([s1[0], s1[0]], [s1[2], GROUND], color=col, lw=1.2, ls=':')
    for q, mk in ((s0, 'o'), (s1, 's')):
        ax.plot(q[0], q[2], mk, ms=8, color=col, mec=SURF, mew=2, zorder=5)
    return d, s0, s1

d, c0, c1 = path('current', CUR, (0, (6, 3)), 'current profile (the author\'s 3D-editor fit, pre-v0.60)')
_, n0, n1 = path('proposed', NEW, '-', 'proposed')
ax.plot(d[0], d[2], 'D', ms=9, color=INK, mec=SURF, mew=2, zorder=6)
ax.annotate('exit1 door marker (kept)\nBL %.3f WL %.2f' % (d[0], d[2]), (d[0], d[2]), (1.30, 1.98), color=INK, fontsize=8.5,
            arrowprops=dict(arrowstyle='-', color=INK2, lw=0.8))
ax.annotate('current start\nBL %.2f WL %.2f' % (c0[0], c0[2]), (c0[0], c0[2]), (1.95, 1.72), color=CUR, fontsize=8.5,
            arrowprops=dict(arrowstyle='-', color=CUR, lw=0.8))
ax.annotate('current end - %.2f m in the air\nBL %.2f WL %.2f' % (c1[2] - GROUND, c1[0], c1[2]), (c1[0], c1[2]), (2.62, 1.12), color=CUR, fontsize=8.5,
            arrowprops=dict(arrowstyle='-', color=CUR, lw=0.8))
ax.annotate('proposed start (threshold)\nBL 1.00 WL 1.72', (n0[0], n0[2]), (0.60, 1.36), color=NEW, fontsize=8.5,
            arrowprops=dict(arrowstyle='-', color=NEW, lw=0.8))
ax.annotate('proposed end: feet on the ground\nBL 3.08 WL 0.53', (n1[0], n1[2]), (2.45, 0.495), color=NEW, fontsize=8.5, va='top',
            arrowprops=dict(arrowstyle='-', color=NEW, lw=0.8))
leg = ax.legend(loc='upper right', fontsize=9, frameon=False)
for t in leg.get_texts(): t.set_color(INK)

# right: tables
tx = fig.add_axes([0.575, 0.08, 0.41, 0.84]); tx.axis('off')
y = 1.0
def line(txt, col=INK, size=9.5, w='normal', dy=0.034, fam='DejaVu Sans'):
    global y
    tx.text(0, y, txt, color=col, fontsize=size, fontweight=w, va='top', family=fam, transform=tx.transAxes); y -= dy

line('Passenger path vs the treads (foot height minus tread top, at each tread centre)', w='bold', size=10.5, dy=0.045)
line('%-10s %8s %10s %10s' % ('', 'top WL', 'current', 'proposed'), INK2, fam='DejaVu Sans Mono', size=9.5)
cd = a['current']['stair']['tread_dev']; nd = a['proposed']['stair']['tread_dev']
# current: treads 1-2 lie on the door -> start leg
dm, sm = a['current']['exit1']['model'], a['current']['stair']['start_model']
for (nm, cB, wl, dv), (_, _, _, nv) in zip(cd, nd):
    if dv is None:
        t = (cB - dm[0]) / (sm[0] - dm[0]); dv = dm[2] + t * (sm[2] - dm[2]) - wl
    line('%-10s %8.2f %+9.0f cm %+9.0f cm' % (nm, wl, dv * 100, nv * 100), fam='DejaVu Sans Mono', size=9.5)
line('%-10s %8s %+7.0f cm %+7.0f cm' % ('end', 'WL 0.53', a['current']['stair']['end_above_ground'] * 100, a['proposed']['stair']['end_above_ground'] * 100), fam='DejaVu Sans Mono', size=9.5)
line('%-10s %8s %10s %10s' % ('slope', '29 deg', '%.0f deg' % a['current']['stair']['slope_deg'],
                              '%.0f deg' % a['proposed']['stair']['slope_deg']), fam='DejaVu Sans Mono', size=9.5, dy=0.05)

line('GSX points (gsx.cfg, x right / y fwd / z = WL - 2.27)', w='bold', size=10.5, dy=0.045)
rows = [('exit1 main door', '-1.075 4.406 -0.54', 'sill 1.73, STA 5.48', 'keep', INK, ''),
        ('embedded stair', '-1.702 4.407 -0.74\n-2.436 4.411 -1.471', 'treads 1.56 - 0.91\nground 0.53',
         '-1.000 4.407 -0.55\n-3.080 4.407 -1.74', NEW, 'start on the threshold, end on the ground, along the treads'),
        ('service1 RH aft', '1.20 -4.219 -0.49', 'sill 1.73, STA 14.105', '1.20 -4.219 -0.54', NEW,
         '5 cm high: -0.49 was the door bottom before the v1.13 rebuild'),
        ('cargo1 baggage', '-1.19 -5.913 -0.62\nceiling 1.59', 'sill 1.79, STA 15.80\ndoor top 3.29', '-1.19 -5.913 -0.48\nceiling 1.50', NEW,
         'loader to the sill (1.79); -0.62 is the door skin bottom (1.65), 14 cm low'),
        ('door sizes', '0.76x1.72 / 0.64x1.41\n/ 0.94x1.59', 'cut-outs match', 'keep', INK, '')]
COL = (0.0, 0.215, 0.505, 0.745)
line('%s' % 'point', INK2, fam='DejaVu Sans Mono', size=8.6, dy=0)
for xx, hd in zip(COL[1:], ('current', 'model', 'proposed')):
    tx.text(xx, y, hd, fontsize=8.6, family='DejaVu Sans Mono', va='top', color=INK2, transform=tx.transAxes)
y -= 0.032
for nm, cu, mo, pr, col, note in rows:
    n = max(cu.count('\n'), mo.count('\n'), pr.count('\n')) + 1
    for xx, tt, cc in zip(COL, (nm, cu, mo, pr), (INK, INK2, INK2, col)):
        tx.text(xx, y, tt, fontsize=8.6, family='DejaVu Sans Mono', va='top', color=cc, transform=tx.transAxes)
    y -= 0.029 * n
    if note:
        tx.text(COL[1], y, note, fontsize=8.4, va='top', color=INK2, style='italic', transform=tx.transAxes); y -= 0.028
    y -= 0.010
y -= 0.015
line('MSFS interactive points (positions.py -> aircraft.cfg; jetways / native services)', w='bold', size=10.5, dy=0.045)
for nm, cu, pr, col in (('main door', 'WL 1.76', 'OK - keep', INK), ('service door', 'WL 1.89', 'WL 1.76  (sill 1.73)', NEW),
                        ('baggage door', 'WL 1.88', 'WL 1.82  (sill 1.79)', NEW)):
    tx.text(0.00, y, nm, fontsize=8.8, family='DejaVu Sans Mono', va='top', color=INK, transform=tx.transAxes)
    tx.text(0.215, y, cu, fontsize=8.8, family='DejaVu Sans Mono', va='top', color=INK2, transform=tx.transAxes)
    tx.text(0.505, y, pr, fontsize=8.8, family='DejaVu Sans Mono', va='top', color=col, transform=tx.transAxes)
    y -= 0.034
y -= 0.02
line('Packaging', w='bold', size=10.5, dy=0.045)
line('The developer gsx.cfg sits in the project root, outside PackageSources, so it is not in', size=9.2, dy=0.03)
line('the built package. Your %APPDATA% copy (same content) is what GSX loads today.', size=9.2, dy=0.03)

# bottom notes (reference frame)
nx = fig.add_axes([0.045, 0.03, 0.50, 0.20]); nx.axis('off')
notes = ["Vertical reference: GSX z = WL - 2.27, taking your 3D-editor door marker (z -0.54) as sitting on the sill (WL 1.73).",
         "The file header says 2.30 (3 cm); 2.27 errs towards feet just above the treads rather than in them.",
         "Cross-check: your PMDG 737-700 profile, with its door marker on Boeing's published door height (2.59-2.74 m), puts",
         "GSX's zero 0.28-0.43 m below that aircraft's static CG height; your door fit gives 0.38 m here - consistent.",
         "Lateral x values are each door's outermost BL (where a truck box or loader stops) - all match the model.",
         "Model data only (measured from the main .blend, door open at frame 100; baggage sill = BAG_DoorSill top face)."]
for i, t in enumerate(notes):
    nx.text(0, 1 - i * 0.16, t, fontsize=9.2, color=INK2 if i else INK, va='top', transform=nx.transAxes)
fig.text(0.045, 0.965, 'DO328JET - GSX door and passenger-stair audit (v1.19)', fontsize=15, color=INK, fontweight='bold')
fig.savefig(out, facecolor=SURF)
print('wrote', out)
