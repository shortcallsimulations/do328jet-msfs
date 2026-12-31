# DO328JET interior LODs v2 (2026-11-13, the author: "the cabin and baggage area still disappear too soon with the doors open").
# Dumps the exterior occluder with the doors OPEN (glTF clips sampled at their last key) next to the closed one from dump_scene.py:
#   <scene dir>/extopen_pos.f32 / extopen_mat.u16 and scene.json 'extopen_tris'.   python3 pose_dump.py <export dir> <scene dir>
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf
from dump_scene import mat_info, dump
OPEN = ['door_main', 'door_service', 'door_baggage', 'hatch_typeiii_l', 'hatch_typeiii_r']

def qslerp(a, b, t):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); d = float(a @ b)
    if d < 0: b, d = -b, -d
    if d > 0.9995: r = a + t * (b - a); return r / np.linalg.norm(r)
    th = np.arccos(d); return (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)

def pose(g, clips, frac=1.0):
    for a in g.j['animations']:
        if a['name'] not in clips: continue
        for c in a['channels']:
            s = a['samplers'][c['sampler']]; T = g.acc(s['input']).astype(np.float64).ravel(); V = g.acc(s['output']).astype(np.float64)
            t = T.min() + frac * (T.max() - T.min()); k = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 2)); u = 0.0 if T[k + 1] == T[k] else (t - T[k]) / (T[k + 1] - T[k]); u = float(np.clip(u, 0, 1))
            path = c['target']['path']; n = g.j['nodes'][c['target']['node']]
            if path == 'rotation': val = qslerp(V[k], V[k + 1], u)
            else: val = V[k] * (1 - u) + V[k + 1] * u
            n.pop('matrix', None); n[path] = [float(x) for x in val]
    g._world = None

if __name__ == '__main__':
    src, outd = sys.argv[1], sys.argv[2]
    ge = Gltf(os.path.join(src, 'DO328JET_Exterior.gltf')); me = mat_info(ge)
    pose(ge, OPEN, 1.0)
    runs, n = dump(ge, me, 'extopen', outd)
    sc = json.load(open(os.path.join(outd, 'scene.json'))); sc['extopen_tris'] = n; sc['extopen_mats'] = me; sc['open_clips'] = OPEN
    json.dump(sc, open(os.path.join(outd, 'scene.json'), 'w'))
    print('exterior (doors open) tris', n)
