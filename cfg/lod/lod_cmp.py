# DO328JET interior LODs - close-up comparison renders for a review sheet: the exterior plus LOD00 / the deployed (old) LOD01-03 / the new
# LOD01-03 from the same cameras.  python3 lod_cmp.py <cmp dir with N0x_ / O0x_ dumps> <old lod dir> <new lod dir> <out dir>
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf
from dump_scene import mat_info
from lodrun import View, g
S, OLD, NEW, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
sc = json.load(open(os.path.join(S, 'scene.json')))
def mats(d, n):
    m = mat_info(Gltf(os.path.join(d, 'DO328JET_Interior_LOD%s.gltf' % n)))
    for x in m: x['skip'] = False
    return m
CAMS = {'windshield': dict(eye=g(2.4, 0.4, 3.45), at=g(0, 3.7, 2.95), fov=26),
        'side_window': dict(eye=g(3.6, 3.9, 3.25), at=g(0, 3.9, 2.9), fov=30),
        'overhead_view': dict(eye=g(1.2, 0.9, 2.65), at=g(0, 3.5, 3.3), fov=34),
        'cabin_windows': dict(eye=g(4.2, 8.5, 2.95), at=g(0, 8.5, 2.75), fov=30)}
if len(sys.argv) > 5:                                  # optional cameras json {name: [eye BL STA WL], [at ...], fov}
    CAMS = {k: dict(eye=g(*v[0]), at=g(*v[1]), fov=v[2]) for k, v in json.load(open(sys.argv[5])).items()}
with View(S) as v:
    v.load('ext', 'ext_pos.f32', 'ext_mat.u16', sc['ext_mats']); v.load('L00', 'int_pos.f32', 'int_mat.u16', sc['int_mats'])
    for n in ('01', '02', '03'):
        v.load('O' + n, 'O%s_pos.f32' % n, 'O%s_mat.u16' % n, mats(OLD, n)); v.load('N' + n, 'N%s_pos.f32' % n, 'N%s_mat.u16' % n, mats(NEW, n))
    for cn, c in CAMS.items():
        for s in ('L00', 'O01', 'N01', 'O02', 'N02'):
            v.shot(dict(c, w=1200, h=800), ['ext', s], os.path.join(OUT, '%s_%s.png' % (cn, s)))
    print(v.errs[:5])
