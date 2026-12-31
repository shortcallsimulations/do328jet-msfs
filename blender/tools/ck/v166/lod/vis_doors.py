# DO328JET interior LODs v2 - step 2b: interior triangles seen through the OPEN doors (main door + airstair, service door, baggage door,
# both Type III exits) from outside: cameras around each opening (2.5 - 60 m, +-70 deg about the door normal, -10..35 deg up), the
# doors-open exterior as occluder.  Adds to the closed-door pass: <scene>/vis_count_closed.u32 (copy of vis_pass.py's) + vis_count_doors.u32
# -> vis_count.u32 = sum.   python3 vis_doors.py <scene dir>
import json, os, sys, time, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lodrun import View, g
# door centres (Blender: BL +left, STA, WL) and outward side (+1 = LH, -1 = RH), from flight_model.cfg interactive points
DOORS = {'main': (1.20, 5.48, 2.55, 1), 'service': (-1.20, 14.11, 2.50, -1), 'baggage': (1.19, 15.80, 2.45, 1),
         'exit_l': (1.18, 11.96, 2.75, 1), 'exit_r': (-1.18, 5.45, 2.75, -1)}

def cameras():
    C = []
    for nm, (bl, sta, wl, s) in DOORS.items():
        tgt = np.array([bl - s * 0.9, sta, wl])                     # 0.9 m inside the opening
        for d in (2.5, 4.0, 7.0, 12.0, 20.0, 35.0, 60.0):
            fov = float(np.clip(np.degrees(2 * np.arctan(2.2 / d)), 6, 70))
            for az in range(-70, 71, 14):
                for el in (-10, 5, 20, 35):
                    a, e = np.radians(az), np.radians(el)
                    eye = np.array([bl + s * d * np.cos(e) * np.cos(a), sta + d * np.cos(e) * np.sin(a), wl + d * np.sin(e)])
                    if eye[2] < 0.3: continue
                    C.append(dict(eye=g(*eye), at=g(*tgt), fov=fov, w=800, h=600))
    return C

if __name__ == '__main__':
    S = sys.argv[1]; sc = json.load(open(os.path.join(S, 'scene.json'))); cams = cameras(); print('door cameras', len(cams), flush=True)
    if not os.path.exists(os.path.join(S, 'vis_count_closed.u32')):
        shutil.copy(os.path.join(S, 'vis_count.u32'), os.path.join(S, 'vis_count_closed.u32'))
    with View(S) as v:
        v.load('int', 'int_pos.f32', 'int_mat.u16', sc['int_mats']); v.load('ext', 'extopen_pos.f32', 'extopen_mat.u16', sc['extopen_mats'])
        tot = np.zeros(sc['int_tris'], np.uint64); t0 = time.time(); B = 25
        for k in range(0, len(cams), B):
            tot += v.vis(cams[k:k + B], 'int', 'ext')
            if (k // B) % 8 == 0: print('%d/%d  %.0f s  visible %d' % (min(k + B, len(cams)), len(cams), time.time() - t0, int((tot > 0).sum())), flush=True)
        if v.errs: print('errors', v.errs[:5])
    np.minimum(tot, 2**32 - 1).astype(np.uint32).tofile(os.path.join(S, 'vis_count_doors.u32'))
    closed = np.fromfile(os.path.join(S, 'vis_count_closed.u32'), np.uint32).astype(np.uint64)
    both = np.minimum(closed + tot, 2**32 - 1).astype(np.uint32); both.tofile(os.path.join(S, 'vis_count.u32'))
    print('done: closed', int((closed > 0).sum()), 'doors', int((tot > 0).sum()), 'union', int((both > 0).sum()), 'of', sc['int_tris'])
