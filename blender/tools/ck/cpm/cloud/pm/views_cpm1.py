# cabin photo-match round 1 views: solved cameras (p49, p50) + look-alike close-ups -> device views JSON + cloud preview cams
import json, math, sys, numpy as np
sys.path.insert(0, '/home/claude/do328/cabin')
from camsolve import blender_matrix, R_of
def look(cam, tgt, up=(0, 0, 1)):
    C = np.array(cam, float); f = np.array(tgt, float) - C; f /= np.linalg.norm(f); u = np.array(up, float)
    r = np.cross(f, u); r /= np.linalg.norm(r); uu = np.cross(r, f)
    R = np.array([r, -uu, f]); M = np.eye(4); M[:3, 0] = r; M[:3, 1] = uu; M[:3, 2] = -f; M[:3, 3] = C
    return R, M
V = []
for name, cj, extra in (('p49_aft', 'cam49_k2.json', {}), ('p50_fwd', 'cam50.json', {'hide': ['CAB_Galley']})):
    c = json.load(open(cj)); R = np.array(c['R']); M = np.eye(4); M[:3, 0] = R[0]; M[:3, 1] = -R[1]; M[:3, 2] = -R[2]; M[:3, 3] = c['C']
    V.append(dict(name=name, M=M.tolist(), lens=c['f'] / c['W'] * 36, W=c['W'], H=c['H'], scale=1.0, photo=name[:3], **extra, _R=R.tolist(), _C=c['C'], _f=c['f']))
LA = [  # name, cam, tgt, lens mm, W, H, up, extra
    ('p45_psu', (-0.50, 8.96, 2.72), (-0.50, 8.965, 3.19), 22, 810, 1080, (0, -1, 0), {}),
    ('p51_window', (0.50, 9.796, 2.74), (1.15, 9.796, 2.76), 30, 810, 1080, (0, 0, 1), {}),
    ('p40_seats', (-0.12, 9.05, 2.50), (0.90, 9.75, 2.20), 18, 1440, 1080, (0, 0, 1), {}),
    ('p27_seatback', (0.72, 10.35, 2.85), (0.72, 9.35, 2.2), 22, 810, 1080, (0, 0, 1), {}),
    ('p20_galley', (0.35, 14.35, 3.15), (-0.95, 13.85, 2.45), 16, 810, 1080, (0, 0, 1), {}),
    ('p35_lav', (-0.30, 14.42, 3.10), (-0.62, 15.15, 2.25), 16, 1440, 1080, (0, 0, 1), {'hide': ['CAB_LavDoor']}),
    ('p22_ckptdoor', (0.15, 7.9, 3.25), (0.0, 4.6, 2.95), 24, 1024, 703, (0, 0, 1), {}),
    ('p43_bins_open', (0.35, 13.1, 3.05), (-0.45, 9.6, 3.35), 18, 1600, 1067, (0, 0, 1), {'frame': 100, 'anim_only': ['CAB_BinDoor']}),
]
for name, cam, tgt, lens, W, H, up, extra in LA:
    R, M = look(cam, tgt, up)
    V.append(dict(name=name, M=M.tolist(), lens=lens, W=W, H=H, scale=1.0, photo=name[:3], **extra, _R=R.tolist(), _C=list(cam), _f=lens / 36 * W))
json.dump(V, open('views_cpm1_all.json', 'w'), indent=0)
dev = {'world': 0.35, 'world_ext': 1.2, 'cabin_lights': 30.0, 'fill_w': 2.0, 'exposure': 0.0, 'samples': 32,
       'views': [{k: v for k, v in x.items() if not k.startswith('_') and k != 'photo'} for x in V]}
json.dump(dev, open('cab_cpm1_views.json', 'w'), indent=1)
for x in V:
    json.dump({'C': x['_C'], 'R': x['_R'], 'f': x['_f'], 'k1': 0, 'W': x['W'], 'H': x['H']}, open('pv_%s.json' % x['name'], 'w'))
print([x['name'] for x in V])
