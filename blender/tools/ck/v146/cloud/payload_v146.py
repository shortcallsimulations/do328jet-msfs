# v1.46 payload: cockpit lining "rebuild as one" (reviews 1-6), as diffs against the v1.45 named dump (ck_objs_v145 = main .blend a46d0eec).
# Final preview dump /tmp/claude-0/sq147/d_v146_final.npz = v146b (B2 doc recess / door / frame, B3 slot strips) + liner2 recut + edits_v2
# (StowWall return band navy, WingLower side/top navy) + AirflowSide plates + WinMould r7n (device-decimated 10 %) + stow_trim + gsend_v6.
#   delete    whole objects
#   new       triangle meshes (world coords), existing materials
#   replace   object kept (origin, parent, children, collections, animation); mesh data rebuilt from world triangles at frame 0
#   mould     CKPT_WinMould mesh = the decimated indexed mesh itself
#   face_del  triangle centroids to remove (+ append triangles) on CKPT_SidePanel_L (keeps its UVs)
#   matrule   WingLower_L/R: base polygons with M_CkLiner facing inboard (n.x*sg < -0.7) or up (n.z > 0.7) -> M_CkPanel (keeps UVs / modifiers)
# Output: v146_payload.json (meta) + v146_payload.npz (arrays).
import sys, json, hashlib, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from dumpedit import Dump
BASE = '/mnt/user-data/uploads/do328jet/_stage/v145/ck_objs_v145.npz'; FIN = '/tmp/claude-0/sq147/d_v146_final.npz'
OUT = '/mnt/user-data/outputs/v146/v146_payload'
A = Dump(BASE); B = Dump(FIN); V6 = json.load(open('/home/claude/do328/sq146/v146b/v146b_payload.json'))
TAG = 'v1.46 (2026-10-28) cockpit lining rebuilt as one (reviews 1-6): '
meta = {'tag': TAG, 'delete': ['CKPT_DocAlcove', 'CKPT_DocBackWall', 'CKPT_DocRimReturn_L', 'CKPT_DocDoor_Cable', 'CKPT_FootwellFill_L', 'CKPT_FootwellFill_R'],
        'new': {}, 'replace': {}, 'mould': {}, 'face_del': {}, 'matrule': {}, 'info': {}}
arr = {}
for n in meta['delete']: assert n in A.M and n not in B.M, n
# ---- new
NEW = {'CKPT_DocRecess': ('INT_SideWall', 'LH document compartment: one tombstone recess (lining skirt, walls, back wall, door socket, hinge bar + 2 clips)'),
       'CKPT_AirflowSide_L': ('INT_Cockpit', 'one flat navy plate on the AIRFLOW panel inboard side, panel face to the footwell front (replaces FootwellFill)'),
       'CKPT_AirflowSide_R': ('INT_Cockpit', 'one flat navy plate on the AIRFLOW panel inboard side, panel face to the footwell front (replaces FootwellFill)')}
for n, (coll, note) in NEW.items():
    assert n not in A.M and n in B.M, n
    T, mi = B.tris(n); arr['new__%s__T' % n] = T.astype(np.float64); arr['new__%s__mi' % n] = mi.astype(np.int16)
    meta['new'][n] = {'coll': coll, 'mats': list(B.mats(n)), 'smooth': False, 'weld': 1e-5, 'note': note}; meta['info'][n] = len(T)
# ---- replace (world triangles)
REP = {'CKPT_Liner': (40.0, 1e-6, True, 'liner recut against the one-piece window moulding (liner2) + doc recess bits removed'),
       'CKPT_StowWall_L': (60.0, 1e-6, True, 'stow wall: doc recess rim cut + slot strip (B3), return band navy, tip trimmed clear of the PFD bezel (UHQ photo edge)'),
       'CKPT_StowWall_R': (60.0, 1e-6, True, 'stow wall: slot strip (B3), return band navy, tip trimmed clear of the PFD bezel (UHQ photo edge)'),
       'CKPT_GSEnd5_Face_L': (50.0, 1e-6, True, 'navy glareshield lip continued outboard to a rounded D end (UHQ photo), closed underside, skirt over GSUnder10'),
       'CKPT_GSEnd5_Face_R': (50.0, 1e-6, True, 'navy glareshield lip continued outboard to a rounded D end (UHQ photo), closed underside, skirt over GSUnder10'),
       'CKPT_Seal_Windshield_L': (35.0, 1e-6, True, 'windshield seal strip outboard of |BL| 0.60 removed (showed as a dashed line)'),
       'CKPT_Seal_Windshield_R': (35.0, 1e-6, True, 'windshield seal strip outboard of |BL| 0.60 removed (showed as a dashed line)'),
       'CKPT_DocDoor_Inner': (35.0, 1e-5, False, 'tombstone door filling the new recess (2 mm seam); latch pad / slot / holes kept; hinge origin, clip and latch child kept'),
       'CKPT_DocDoor_Frame': (35.0, 1e-5, False, 'hatch frame ring, front lip clamped to the new door socket floor')}
for n, (sd, weld, smooth, note) in REP.items():
    T, mi = B.tris(n); mats = list(B.mats(n)); used = sorted(set(mi.tolist()))
    if None in mats:                                               # drop empty / unused slots (Liner: M_CkLiner, M_Cutter, None - all faces 0)
        keep = [i for i in range(len(mats)) if i in used]; remap = {o: k for k, o in enumerate(keep)}; mi = np.array([remap[i] for i in mi], np.int16); mats = [mats[i] for i in keep]
    arr['rep__%s__T' % n] = T.astype(np.float64); arr['rep__%s__mi' % n] = mi.astype(np.int16)
    meta['replace'][n] = {'mats': mats, 'sharp_deg': sd, 'weld': weld, 'smooth': smooth, 'note': note}; meta['info'][n] = [len(A.tris(n)[0]), len(T)]
# ---- moulding (indexed)
Z = np.load('/mnt/user-data/uploads/do328jet/_stage/v146/mould7n_h3_d10.npz'); arr['mould__V'] = Z['V'].astype(np.float64); arr['mould__F'] = Z['F'].astype(np.int32)
meta['mould'] = {'name': 'CKPT_WinMould', 'mats': ['M_CkLiner'], 'sharp_deg': 60.0, 'weld': 1e-7,
                 'note': 'one-piece window moulding r7n: r6 sill / A-post junction, cove under the glareshield ends, light wedge above each PFD (UHQ photo), no PFD cut'}
Tm, _ = B.tris('CKPT_WinMould'); assert len(Tm) == len(Z['F'])
# ---- SidePanel_L: face_del + append (v146b, keeps UVs)
fd = np.array(V6['face_del']['CKPT_SidePanel_L'], float); ap = np.array(V6['append']['CKPT_SidePanel_L']['tris'], float)
arr['fdel__CKPT_SidePanel_L__C'] = fd; arr['app__CKPT_SidePanel_L__T'] = ap
meta['face_del']['CKPT_SidePanel_L'] = {'append_mat': 'M_CkLiner', 'note': 'doc recess rim cut (B2)'}
TA, _ = A.tris('CKPT_SidePanel_L'); TB, _ = B.tris('CKPT_SidePanel_L')
assert len(TA) - len(fd) + len(ap) == len(TB), (len(TA), len(fd), len(ap), len(TB))
# ---- WingLower material rule
for s, sg in (('L', 1), ('R', -1)):
    meta['matrule']['CKPT_WingLower_' + s] = {'from': 'M_CkLiner', 'to': 'M_CkPanel', 'sg': sg, 'nx_lt': -0.7, 'nz_gt': 0.7,
                                              'note': 'AIRFLOW panel inboard side and top -> navy so it runs on to the nose in one colour'}
np.savez_compressed(OUT + '.npz', **arr)
md = hashlib.md5(open(OUT + '.npz', 'rb').read()).hexdigest(); meta['npz_md5'] = md
json.dump(meta, open(OUT + '.json', 'w'), indent=1)
print('npz', md, round(len(open(OUT + '.npz', 'rb').read()) / 1e6, 2), 'MB'); print(json.dumps(meta['info']))
