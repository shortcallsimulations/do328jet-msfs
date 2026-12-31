# cloud look-alike renders of the v1.13 model (interior + exterior, flat material colours) from solved photo cameras.
#   python3 crend.py <out dir> <cam.json> [cam.json ...]   (cam json: camsolve.cam_json; roll ignored, no lens distortion)
import sys, os, json, math
import numpy as np
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from lodrun import View, g
S = '/tmp/claude-0/cab/scene'
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
sc = json.load(open(os.path.join(S, 'scene.json')))
with View(S) as v:
    v.load('ext', 'ext_pos.f32', 'ext_mat.u16', sc['ext_mats']); v.load('int', 'int_pos.f32', 'int_mat.u16', sc['int_mats'])
    for cj in sys.argv[2:]:
        c = json.load(open(cj)); C = np.array(c['C']); R = np.array(c['R']); fwd = R[2]
        fov = math.degrees(2 * math.atan(c['H'] / 2 / c['f']))
        cam = dict(eye=g(*C), at=g(*(C + fwd)), fov=fov, w=c['W'], h=c['H'], near=0.02)
        fn = os.path.join(OUT, os.path.basename(cj).replace('.json', '.png')); v.shot(cam, ['ext', 'int'], fn); print(fn)
    print(v.errs[:3])
