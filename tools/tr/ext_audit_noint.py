# Triangle audit pass 3 (option 3, fuselage inner skin): the deployed exterior with NO interior occluder - the worst case for what shows
# through the cabin / cockpit windows and open doors (an interior LOD without walls).  Outside cameras only (vis_pass + the two spheres;
# no cockpit / cabin eyes), poses rest and every clip at its end.   python3 ext_audit_noint.py <exterior dir> <work dir>
import json, os, sys, time
import numpy as np
sys.path.insert(0, '/home/claude/do328/lodi')
from gltf_io import Gltf
from dump_scene import mat_info, dump
from pose_dump import pose
from lodrun import View, g
from vis_pass import cameras as ext_cams
EXT, W = sys.argv[1:3]; os.makedirs(W, exist_ok=True)
ge = Gltf(os.path.join(EXT, 'DO328JET_Exterior.gltf')); me = mat_info(ge)
r_rest, n_rest = dump(ge, me, 'ext', W)
clips = [a['name'] for a in ge.j.get('animations', [])]
ge2 = Gltf(os.path.join(EXT, 'DO328JET_Exterior.gltf')); pose(ge2, set(clips), 1.0); r_open, n_open = dump(ge2, me, 'extopen', W)
np.array([[1e4, 1e4, 1e4] * 3], np.float32).tofile(os.path.join(W, 'none_pos.f32')); np.zeros(1, np.uint16).tofile(os.path.join(W, 'none_mat.u16'))
nm = [dict(name='none', ds=False, c=[0, 0, 0, 1], skip=False, em=[0, 0, 0], gauge=False)]
names = [n.get('name', '') for n in ge.j['nodes']]
json.dump(dict(ext_runs=r_rest, ext_tris=n_rest, extopen_runs=r_open, extopen_tris=n_open, ext_mats=me, names=names, clips=clips), open(os.path.join(W, 'scene.json'), 'w'))
C = ext_cams()
for dist, fov in ((6.0, 60), (14.0, 36)):
    for az in range(0, 360, 12):
        for el in (-70, -45, -20, 10, 40, 75):
            a, e = np.radians(az), np.radians(el); c = (0.0, 10.0, 2.8)
            eye = (c[0] + dist * 1.6 * np.cos(e) * np.sin(a), c[1] - dist * 1.6 * np.cos(e) * np.cos(a), c[2] + dist * np.sin(e))
            C.append(dict(eye=g(*eye), at=g(*c), fov=fov, w=800, h=600))
# close window / door looks (eye 1.5-2.5 m outside each window belt, low / level / high)
for s in (1, -1):
    for sta in np.arange(2.5, 16.6, 0.5):
        for wl, at_wl in ((1.2, 2.9), (2.7, 2.6), (4.2, 2.3)):
            C.append(dict(eye=g(s * 3.0, sta, wl), at=g(-s * 0.4, sta + 0.3, at_wl), fov=60, w=800, h=600))
print('cameras', len(C), 'ext tris', n_rest, flush=True)
t0 = time.time(); B = 25
with View(W) as v:
    v.load('none', 'none_pos.f32', 'none_mat.u16', nm)
    for tag in ('ext', 'extopen'):
        tot = np.zeros(n_rest if tag == 'ext' else n_open, np.uint64)
        v.load(tag, tag + '_pos.f32', tag + '_mat.u16', me)
        for k in range(0, len(C), B):
            tot += v.vis(C[k:k + B], tag, 'none')
            if (k // B) % 8 == 0: print(tag, '%d/%d  %.0f s  seen %d' % (min(k + B, len(C)), len(C), time.time() - t0, int((tot > 0).sum())), flush=True)
        v.unload(tag); np.minimum(tot, 2**32 - 1).astype(np.uint32).tofile(os.path.join(W, tag + '_vis.u32'))
    errs = v.errs[:5]
print('done %.0f s' % (time.time() - t0), 'errors', errs, flush=True)
