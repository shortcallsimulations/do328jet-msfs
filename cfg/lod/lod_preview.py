# DO328JET interior LODs - review renders: each LOD with the exterior, same cameras, plus each LOD at the distance where the sim would
# switch to it (screen-size curve, 45 deg vertical FOV, 1440 px high), cropped to the aircraft.  python3 lod_preview.py <scene> <lod dir> <out>
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf
from dump_scene import mat_info, dump
from lodrun import View, g
from PIL import Image
S, LD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(OUT, exist_ok=True)
sc = json.load(open(os.path.join(S, 'scene.json')))
names = ['LOD01', 'LOD02', 'LOD03', 'LOD04']; mats = {}
for n in names:
    gl = Gltf(os.path.join(LD, 'DO328JET_Interior_%s.gltf' % n)); mats[n] = mat_info(gl)
    for m in mats[n]: m['skip'] = False
    dump(gl, mats[n], n, S)
CAMS = {'cockpit_34': dict(eye=g(4.2, -2.5, 3.6), at=g(0, 2.7, 2.85), fov=34),
        'cockpit_side': dict(eye=g(5.5, 2.9, 3.0), at=g(0, 2.9, 2.85), fov=34),
        'cabin_side': dict(eye=g(9.0, 9.5, 3.0), at=g(0, 9.5, 2.75), fov=40),
        'cabin_low': dict(eye=g(6.0, 13.0, 1.4), at=g(0, 9.0, 2.75), fov=40)}
with View(S) as v:
    v.load('ext', 'ext_pos.f32', 'ext_mat.u16', sc['ext_mats']); v.load('LOD00', 'int_pos.f32', 'int_mat.u16', sc['int_mats'])
    for n in names:
        v.load(n, n + '_pos.f32', n + '_mat.u16', mats[n])
    for cn, c in CAMS.items():
        for n in ['LOD00'] + names:
            v.shot(dict(c, w=1400, h=900), ['ext', n], os.path.join(OUT, '%s_%s.png' % (cn, n)))
    # each LOD at its switching distance (screen sizes Ultra column: 150k 42 %, 30k 8.5 %, 5k 1.4 %), aircraft-centred crop, 2x
    R = 8.01; t = np.tan(np.radians(22.5))
    for n, pct in (('LOD00', 165), ('LOD01', 42), ('LOD02', 8.5), ('LOD03', 1.4)):
        d = 2 * R / (pct / 100 * 2 * t); dirv = np.array([0.55, -0.6, 0.25]); dirv /= np.linalg.norm(dirv)
        ctr = np.array([0.0, 7.5, 2.8]); eye = ctr + dirv * d
        fn = os.path.join(OUT, 'dist_%s.png' % n)
        v.shot(dict(eye=g(*eye), at=g(*ctr), fov=45, w=2560, h=1440), ['ext', n], fn)
        im = Image.open(fn); W, H = im.size; half = max(60, int(H * pct / 100 * 0.55))
        box = (max(0, W // 2 - half * 16 // 9), max(0, H // 2 - half), min(W, W // 2 + half * 16 // 9), min(H, H // 2 + half))
        im.crop(box).resize((1280, 720), Image.NEAREST if pct < 10 else Image.LANCZOS).save(fn.replace('.png', '_crop.png'))
        print(n, 'distance %.0f m' % d)
    print(v.errs[:5])
