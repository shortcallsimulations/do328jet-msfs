# pf_rend.py <dump> <tag> <views>  close-ups of the pedestal flood light (flat colours; slot plate black, panels navy)
import sys, math, numpy as np; sys.path[:0] = ['/home/claude/do328/sq146', '/home/claude/do328/v1462']
import rend_l2 as RL
from pf_geom import MW
dump, tag, views = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
C = MW[:3, :3] @ np.array([0, -0.0005, 0.004]) + MW[:3, 3]; Xl, Yl, Zl = MW[:3, 0], MW[:3, 1], MW[:3, 2]
def V(off, fov, tgt=C, w=1400, h=1400, up=None):
    e = tgt + off; d = tgt - e; d = d / np.linalg.norm(d)
    u = Yl if up is None else up; u = u - (u @ d) * d; u /= np.linalg.norm(u)
    eye = RL.gb(e); return dict(eye=eye, at=[eye[i] + RL.gd(d)[i] for i in range(3)], up=RL.gd(u), fov=fov, w=w, h=h, near=0.005, far=50, bg=[0.62, 0.68, 0.72])
VIEWS = {'pfN': V(Zl * 0.30, 19.0),                                                  # straight on (aft at the top, F/O right)
         'pfDS': V(Zl * 0.20 - Xl * 0.17 + Yl * 0.03, 22.0),                          # datasheet-photo angle (from the unit's left)
         'pfDR': V(Zl * 0.20 + Xl * 0.17 + Yl * 0.03, 22.0),                          # mirror (from the F/O side)
         'pfCap': V(np.array([0.40, 4.28, 2.98]) - C, 7.5, up=np.array([0, 0, 1.0])), # captain eye
         'pfFO': V(np.array([-0.40, 4.28, 2.98]) - C, 7.5, up=np.array([0, 0, 1.0])),
         'pfFwd': V(Zl * 0.18 - Yl * 0.16, 24.0),                                     # from forward (side view of knob / wedge)
         'pfPh': V(Zl * 0.33 + Yl * 0.17, 16.0)}                                      # Drejing-photo angle (from aft-below)
P, m, mats, N = RL.build(dump, r'.*(EFB|Harness|CKPT_Seat|INT_EnvOccluder|Rack_|CAB_|DOOR_)', r'CKPT_WinMould|CKPT_Liner|CKPT_Lining')
def s(c): return [c[0] ** (1 / 2.2), c[1] ** (1 / 2.2), c[2] ** (1 / 2.2), 1.0]
COL = {'M_OH_TX': [0.20, 0.25, 0.40, 1], 'M_OH_DeadFront': s((0.028, 0.045, 0.114)), 'M_OH_Knob': [0.17, 0.17, 0.18, 1], 'M_OH_KnobLine': [0.95, 0.95, 0.93, 1],
       'M_OH_Chrome': [0.90, 0.91, 0.93, 1], 'M_OH_Screw': [0.86, 0.87, 0.89, 1], 'M_OH_Nut': [0.66, 0.67, 0.70, 1], 'M_OH_NutDark': [0.32, 0.32, 0.34, 1],
       'M_OH_PanelBlack': [0.10, 0.10, 0.11, 1], 'M_OH_FloodLens': [0.80, 0.85, 0.92, 1], 'M_OH_Paint': [0.92, 0.92, 0.92, 1], 'M_OH_Lens': [0.10, 0.10, 0.12, 1],
       'M_OH_CapBody': [0.12, 0.12, 0.13, 1], 'M_OH_Dzus': s((0.58, 0.64, 0.74)), 'M_OH_Bezel': [0.15, 0.15, 0.16, 1], 'M_OH_LegW': [0.9, 0.9, 0.9, 1]}
for mm in mats:
    if 'CkLiner' in mm['name']: mm['c'] = [0.80, 0.84, 0.88, 1.0]
    if mm['name'] in COL: mm['c'] = COL[mm['name']]
    if mm['name'].startswith('M_OH_Lit') or mm['name'].startswith('M_LTX_CAP_LIT'): mm['hide'] = True
# slot plate = black in the atlas: recolour the PEDFLOOD panel's TX triangles
import json; M = json.load(open(dump + '.json'))
names = [n for n in M if not any(__import__('re').match(r, n) for r in [r'.*(EFB|Harness|CKPT_Seat|INT_EnvOccluder|Rack_|CAB_|DOOR_)'])]
cnt = 0; start = 0; slot_ix = None
for n in M:
    if __import__('re').match(r'.*(EFB|Harness|CKPT_Seat|INT_EnvOccluder|Rack_|CAB_|DOOR_)', n): continue
    k = M[n].get('n', 0)
    if n == 'OH_PEDFLOOD_Panel': slot_ix = (start, k)
    start += k
mats.append(dict(name='SLOT', ds=True, c=[0.07, 0.07, 0.08, 1], skip=False, em=[0, 0, 0], gauge=False, hide=False))
if slot_ix and start == len(m):
    a, k = slot_ix; seg = m[a:a + k]; tx = [i for i, mm in enumerate(mats) if mm['name'] == 'M_OH_TX']
    if tx: seg[seg == tx[0]] = len(mats) - 1
else: print('slot recolour skipped', start, len(m))
jobs = [(VIEWS[k], ['ck'], '/tmp/claude-0/sim146/pf_%s_%s.png' % (tag, k)) for k in views]
RL.render({'ck': (P, m, mats, N)}, jobs, tmp='/tmp/claude-0/sim146/gl_pf_' + tag)
