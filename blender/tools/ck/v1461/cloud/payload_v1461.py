# v1.46.1 payload (rev G, the author 2026-10-28 "You can build and deploy for now it can be a placeholder"), as diffs against the built v1.46
# dump (ck_objs_v146 = main .blend 697f836f).  Preview dump /tmp/claude-0/sim146/d_v1461_G.npz (final1461g.sh).
#   replace   object kept, mesh rebuilt from world triangles at frame 0: Liner (lin3 add-back), GSEnd5_Face_L/R (lip shell re-run against
#             the new moulding), StowWall_L/R (v1.46 walls trimmed at |BL| 0.725)
#   mould     CKPT_WinMould = r7g decimated indexed mesh (flattened frame face, islands < 200 tris dropped)
#   new       CKPT_PanelFill_L/R (navy plate behind the frame / panel-wing gap)
import sys, json, hashlib, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from dumpedit import Dump
BASE = '/mnt/user-data/uploads/do328jet/_stage/v146/ck_objs_v146.npz'; FIN = '/tmp/claude-0/sim146/d_v1461_G.npz'
OUT = '/mnt/user-data/outputs/v1461/v1461_payload'
A = Dump(BASE); B = Dump(FIN)
TAG = 'v1.46.1 (2026-10-28) window frame / side-wall seam: '
meta = {'tag': TAG, 'delete': [], 'new': {}, 'replace': {}, 'mould': {}, 'face_del': {}, 'matrule': {}, 'info': {}}
arr = {}
NEW = {'CKPT_PanelFill_L': ('INT_MainPanel', 'navy plate 3 mm forward of the main panel face behind the frame / panel-wing gap (where the stow wall tip was)'),
       'CKPT_PanelFill_R': ('INT_MainPanel', 'navy plate 3 mm forward of the main panel face behind the frame / panel-wing gap (where the stow wall tip was)')}
for n, (coll, note) in NEW.items():
    assert n not in A.M and n in B.M, n
    T, mi = B.tris(n); arr['new__%s__T' % n] = T.astype(np.float64); arr['new__%s__mi' % n] = mi.astype(np.int16)
    meta['new'][n] = {'coll': coll, 'mats': list(B.mats(n)), 'smooth': False, 'weld': 1e-5, 'note': note}; meta['info'][n] = len(T)
REP = {'CKPT_Liner': (40.0, 1e-6, True, 'liner leaves re-added where the moulding runs just behind the wall (lin3) - no staircase holes along the moulding seam'),
       'CKPT_GSEnd5_Face_L': (50.0, 1e-6, True, 'glareshield lip shell re-fitted to the new window moulding'),
       'CKPT_GSEnd5_Face_R': (50.0, 1e-6, True, 'glareshield lip shell re-fitted to the new window moulding'),
       'CKPT_StowWall_L': (60.0, 1e-6, True, 'stow wall trimmed at |BL| 0.725 so the window frame alone comes down to the panel at the PFD corner'),
       'CKPT_StowWall_R': (60.0, 1e-6, True, 'stow wall trimmed at |BL| 0.725 so the window frame alone comes down to the panel at the PFD corner')}
for n, (sd, weld, smooth, note) in REP.items():
    T, mi = B.tris(n); mats = list(B.mats(n)); used = sorted(set(mi.tolist()))
    keep = [i for i in range(len(mats)) if i in used and mats[i] is not None]; remap = {o: k for k, o in enumerate(keep)}
    mi = np.array([remap[i] for i in mi], np.int16); mats = [mats[i] for i in keep]
    arr['rep__%s__T' % n] = T.astype(np.float64); arr['rep__%s__mi' % n] = mi.astype(np.int16)
    meta['replace'][n] = {'mats': mats, 'sharp_deg': sd, 'weld': weld, 'smooth': smooth, 'note': note}; meta['info'][n] = [len(A.tris(n)[0]), len(T)]
Z = np.load('/tmp/claude-0/sim146/mould7g_d10_flat.npz'); V = Z['V'].astype(np.float64); F = Z['F'].astype(np.int64); nv = len(V)
r = np.r_[F[:, 0], F[:, 1], F[:, 2]]; c = np.r_[F[:, 1], F[:, 2], F[:, 0]]
_, lab = connected_components(coo_matrix((np.ones(len(r)), (r, c)), shape=(nv, nv)), directed=False); fl = lab[F[:, 0]]; F = F[np.bincount(fl)[fl] >= 200]
used = np.unique(F); rm = -np.ones(nv, np.int64); rm[used] = np.arange(len(used)); V = V[used]; F = rm[F]
Tm, _ = B.tris('CKPT_WinMould'); assert len(Tm) == len(F), (len(Tm), len(F))
assert np.abs(np.sort(V[F].mean(1), 0) - np.sort(Tm.mean(1), 0)).max() < 1e-5
arr['mould__V'] = V; arr['mould__F'] = F.astype(np.int32)
meta['mould'] = {'name': 'CKPT_WinMould', 'mats': ['M_CkLiner'], 'sharp_deg': 60.0, 'weld': 1e-7,
                 'note': 'one-piece window moulding r7g: kept 1.5 mm off the side wall (clean seam, no z-fight), frame plate carried down to the main panel where the light deflector sits (placeholder until the detail pass)'}
meta['info']['CKPT_WinMould'] = [len(A.tris('CKPT_WinMould')[0]), len(F)]
np.savez_compressed(OUT + '.npz', **arr)
md = hashlib.md5(open(OUT + '.npz', 'rb').read()).hexdigest(); meta['npz_md5'] = md
json.dump(meta, open(OUT + '.json', 'w'), indent=1)
print('npz', md, round(len(open(OUT + '.npz', 'rb').read()) / 1e6, 2), 'MB'); print(json.dumps(meta['info']))
