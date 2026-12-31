# make the v1.46.2 preview dump: d_v1461_G + pedestal flood rebuild (pf_geom) -> /tmp/claude-0/sim146/d_v1462_<tag>.npz
import sys; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/v1462']
import numpy as np, importlib
from dumpedit import Dump
tag = sys.argv[1] if len(sys.argv) > 1 else 'A'
import pf_geom; out, info = pf_geom.build_all()
D = Dump('/tmp/claude-0/sim146/d_v1461_G.npz')
T, mi = D.tris('OH_PEDFLOOD_Panel'); ms = D.mats('OH_PEDFLOOD_Panel')
keep = np.array([ms[k] != 'M_OH_Chrome' for k in mi]); print('panel chrome tris dropped', int((~keep).sum()), 'of', len(T), ms)
D.set('OH_PEDFLOOD_Panel', T[keep], mi[keep], ms)
import os, math
KD = float(os.environ.get('KNOB_DEG', '0'))            # preview only: knob turned by KD deg about its axis (135 = OFF)
if KD:
    Mk = pf_geom.MW.copy(); Mk[:3, 3] = pf_geom.MW[:3, :3] @ np.array([pf_geom.KNOB[0], pf_geom.KNOB[1], 0]) * 1e-3 + pf_geom.MW[:3, 3]
    c, s_ = math.cos(math.radians(KD)), math.sin(math.radians(KD)); Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]])
    R = Mk[:3, :3] @ Rz @ Mk[:3, :3].T
    T0, m0, ms0 = out['OH_PEDFLOOD_PED_FLOOD_DIM']; out['OH_PEDFLOOD_PED_FLOOD_DIM'] = ((T0 - Mk[:3, 3]) @ R.T + Mk[:3, 3], m0, ms0)
for n, (Tw, m, mats) in out.items():
    old = D.M.get(n); colls = old['colls'] if old else ['OH_PEDFLOOD']
    D.set(n, Tw, m, mats, colls=colls)
    if not old: D.M[n]['colls'] = ['OH_PEDFLOOD']; D.M[n]['parent'] = None
if hasattr(pf_geom, 'console_patch'):                      # rev C: hole in the OH_Console back plate behind the pocket
    Tc, mc = D.tris('OH_Console'); msc = D.mats('OH_Console'); P = pf_geom.MW
    L = ((Tc.reshape(-1, 3) - P[:3, 3]) @ P[:3, :3]).reshape(-1, 3, 3) * 1e3
    big = (np.abs(L[..., 2] + 4.4).max(1) < 0.05) | (np.abs(L[..., 2] + 6.4).max(1) < 0.05)
    big &= (L[..., 0].max(1) - L[..., 0].min(1)) > 300
    print('console plate tris removed', int(big.sum()))
    Tn, mn = pf_geom.console_patch(); k = msc.index('M_OH_Back')
    D.set('OH_Console', np.concatenate([Tc[~big], Tn]), np.concatenate([mc[~big], np.full(len(Tn), k, np.int16)]), msc)
D.save('/tmp/claude-0/sim146/d_v1462_%s.npz' % tag); print(info)
