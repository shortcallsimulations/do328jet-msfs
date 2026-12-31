# the windshield corner: model glass outline (cockpit_geom WS) projected into both photos vs the real corner
import numpy as np, json, math
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
exec(open('gs3/oh_tri2.py').read().split("d=json.load(open('gs3/overhang_px.json'))")[0])
OUT = '/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/oh/'
plt.rcParams['font.family'] = 'DejaVu Sans'
def ws_y(x, z): return 2.770+0.869262*(x-0.06)+1.078460*(z-2.836)
WS = [(0.06, 2.836), (0.8243, 2.8674), (0.6216, 3.2641), (0.06, 3.2378)]
def edge(p, q, n=40): return [(p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t) for t in np.linspace(0, 1, n)]
def to_px(c, cam, x, z):
    q = proj(cam, np.array([-x, ws_y(x, z), z]));  return q[0], q[1]-(corr[c][0]+corr[c][1]*(q[0]-cam['pp'][0]))
corner = np.array([-0.715, 3.513, 2.752])
fig, axs = plt.subplots(1, 2, figsize=(16, 6.6), dpi=110)
for ax, (c, cam, img, box, cpx, title) in zip(axs, (
        ('F', CF, 'gs3/gs_front.jpg', (1700, 0, 2576, 760), (2533, 568), 'Your straight-on photo (RH end)'),
        ('U', CU, 'uhq2/uhq_undist_half.jpg', (1900, 300, 2910, 960), (2543, 699), 'UHQ seat photo (RH end)'))):
    im = Image.open(img).convert('RGB'); x0, y0, x1, y1 = box
    ax.imshow(np.array(im.crop(box)), extent=(x0, x1, y1, y0))
    for p, q in ((WS[0], WS[1]), (WS[1], WS[2])):
        pts = np.array([to_px(c, cam, x, z) for x, z in edge(p, q)]); ax.plot(pts[:, 0], pts[:, 1], '--', color='#ff2d55', lw=2.4)
    m = to_px(c, cam, *WS[1]); ax.plot(*m, 'o', ms=11, mfc='none', mec='#ff2d55', mew=2.5)
    ax.plot(*cpx, 'o', ms=11, mfc='none', mec='#34c759', mew=2.5)
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0); ax.axis('off'); ax.set_title(title, fontsize=12.5, fontweight='bold', loc='left')
    inb = m[0] > x1
    ax.annotate('model windshield corner' + (' (off the photo)' if inb else ''), (min(m[0], x1-5), max(m[1], y0+5)),
                (x0+30, y0+60), color='white', fontsize=10.5, fontweight='bold', arrowprops=dict(arrowstyle='->', color='#ff2d55', lw=1.5),
                bbox=dict(boxstyle='round,pad=0.25', fc='#ff2d55', ec='none'))
    ax.annotate('real corner', cpx, (cpx[0]-300, cpx[1]+120), color='white', fontsize=10.5, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#34c759', lw=1.5), bbox=dict(boxstyle='round,pad=0.25', fc='#34c759', ec='none'))
fig.text(0.01, 0.015, 'Red dashed = the model\'s windshield glass edge (bottom + outboard side) drawn into each photo with the same solved camera.  '
         'Real corner (both photos, +-1 cm): BL 0.715, STA 3.51, WL 2.752.\nModel corner: BL 0.824, STA 3.47, WL 2.867 - about 11 cm further outboard and 11 cm higher, '
         'so the glareshield end has nothing to meet where the photos show it.', fontsize=11)
fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.12, wspace=0.03)
fig.savefig(OUT+'corner_mismatch.png', dpi=110); print('ok')
