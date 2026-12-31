# DO328JET interior LODs - step 2: which interior triangles can be seen from outside (through the windows and open-able nothing else:
# doors at the exterior rest pose).  Triangle-ID renders from ~1000 exterior cameras (walk-around 3.5 m, chase 8 m, distant 18 m;
# both sides along the cabin, the nose sector), exterior opaque skin as the occluder; back faces of single-sided materials dropped as
# the sim does.  python3 vis_pass.py <scene dir>  ->  <scene dir>/vis_count.u32 (pixels per interior triangle, summed)
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lodrun import View, g

def cameras():
    C = []
    for s in (1, -1):
        for sta in np.arange(-1.0, 18.01, 0.75):
            for d, wls, fov, res in ((3.5, (1.2, 2.2, 3.2, 4.2), 62, (800, 600)), (8.0, (0.5, 2.5, 5.0, 8.0), 44, (800, 600)),
                                     (18.0, (0.0, 3.0, 9.0), 30, (800, 600))):
                for wl in wls:
                    C.append(dict(eye=g(s * (1.2 + d), sta, wl), at=g(0, sta, 2.75), fov=fov, w=res[0], h=res[1]))
        for sta in np.arange(0.0, 18.01, 1.5):
            for ds in (-4.0, 4.0):
                for wl in (1.8, 3.6):
                    C.append(dict(eye=g(s * 5.0, sta + ds, wl), at=g(0, sta, 2.7), fov=50, w=800, h=600))
    for dist, fov in ((4.0, 70), (9.0, 46), (20.0, 26)):
        for az in range(-110, 111, 10):
            for el in (-15, 0, 15, 30, 45, 65):
                a, e = np.radians(az), np.radians(el); c = (0.0, 2.6, 2.9)
                eye = (c[0] + dist * np.cos(e) * np.sin(a), c[1] - dist * np.cos(e) * np.cos(a), c[2] + dist * np.sin(e))
                C.append(dict(eye=g(*eye), at=g(*c), fov=fov, w=800, h=600))
    return C

if __name__ == '__main__':
    S = sys.argv[1]; sc = json.load(open(os.path.join(S, 'scene.json'))); cams = cameras()
    print('cameras', len(cams), flush=True)
    with View(S) as v:
        v.load('int', 'int_pos.f32', 'int_mat.u16', sc['int_mats']); v.load('ext', 'ext_pos.f32', 'ext_mat.u16', sc['ext_mats'])
        tot = np.zeros(sc['int_tris'], np.uint64); t0 = time.time(); B = 25
        for k in range(0, len(cams), B):
            tot += v.vis(cams[k:k + B], 'int', 'ext')
            print('%d/%d  %.0f s  visible %d' % (min(k + B, len(cams)), len(cams), time.time() - t0, int((tot > 0).sum())), flush=True)
        if v.errs:
            print('errors', v.errs[:5])
    np.minimum(tot, 2**32 - 1).astype(np.uint32).tofile(os.path.join(S, 'vis_count.u32'))
    print('done', int((tot > 0).sum()), 'of', sc['int_tris'])
