# structural checks of the exterior LOD files against LOD00
import json, sys, os, numpy as np
sys.path.insert(0, '/home/claude/do328/lodx')
from lodx import Src
src, outd = sys.argv[1], sys.argv[2]
S0 = Src(os.path.join(src, 'DO328JET_Exterior.gltf')); j0 = S0.j
def bbox(S):
    lo = np.full(3, np.inf); hi = -lo.copy()
    for m in S.j['meshes']:
        for p in m['primitives']:
            a = S.j['accessors'][p['attributes']['POSITION']]; lo = np.minimum(lo, a['min']); hi = np.maximum(hi, a['max'])
    return lo, hi
res = {}
for f in sorted(os.listdir(outd)):
    if not f.endswith('.gltf'): continue
    S = Src(os.path.join(outd, f)); j = S.j; bad = []
    if [n.get('name') for n in j['nodes']] != [n.get('name') for n in j0['nodes']]: bad.append('node names differ')
    for k in ('animations', 'skins', 'materials', 'images', 'textures', 'samplers', 'scenes', 'extensionsUsed'):
        a = j.get(k); b = j0.get(k)
        if k == 'animations':
            if [x['name'] for x in a] != [x['name'] for x in b] or [x['channels'] for x in a] != [x['channels'] for x in b] or \
               [x.get('extensions') for x in a] != [x.get('extensions') for x in b]: bad.append('animations differ')
            for x, y in zip(a, b):
                for s1, s2 in zip(x['samplers'], y['samplers']):
                    if not (np.array_equal(S.raw(s1['input'])[0], S0.raw(s2['input'])[0]) and np.array_equal(S.raw(s1['output'])[0], S0.raw(s2['output'])[0])):
                        bad.append('anim data ' + x['name']); break
        elif k == 'skins':
            for x, y in zip(a, b):
                if x['joints'] != y['joints'] or not np.array_equal(S.raw(x['inverseBindMatrices'])[0], S0.raw(y['inverseBindMatrices'])[0]): bad.append('skin ' + x['name'])
        elif a != b: bad.append(k + ' differ')
    nv = nt = 0
    for m in j['meshes']:
        for p in m['primitives']:
            cnt = {k: S.raw(v)[0].shape[0] for k, v in p['attributes'].items()}
            if len(set(cnt.values())) != 1: bad.append('attr counts ' + m['name'])
            n = cnt['POSITION']; I = S.raw(p['indices'])[0]
            if I.max() >= n: bad.append('index range ' + m['name'])
            if not np.isfinite(S.raw(p['attributes']['POSITION'])[0]).all(): bad.append('nan ' + m['name'])
            if 'JOINTS_0' in p['attributes']:
                Jt = S.raw(p['attributes']['JOINTS_0'])[0]; W = S.raw(p['attributes']['WEIGHTS_0'])[0].astype(float)
                if S.j['accessors'][p['attributes']['WEIGHTS_0']].get('normalized'): W = W / {np.uint8: 255.0, np.uint16: 65535.0}.get(W.dtype.type, 1.0)
            nv += n; nt += len(I) // 3
    # skinned nodes must still have a mesh with joints
    for n0, n1 in zip(j0['nodes'], j['nodes']):
        if 'skin' in n1 and 'mesh' not in n1: bad.append('skin without mesh ' + n1.get('name', ''))
    lo, hi = bbox(S); lo0, hi0 = bbox(S0)
    res[f] = dict(verts=nv, tris=nt, prims=sum(len(m['primitives']) for m in j['meshes']), meshless_nodes=sum(1 for n0, n1 in zip(j0['nodes'], j['nodes']) if 'mesh' in n0 and 'mesh' not in n1),
                  bbox_delta=float(max(np.abs(lo - lo0).max(), np.abs(hi - hi0).max())), problems=bad)
    print(f, res[f])
json.dump(res, open(os.path.join(outd, 'validate.json'), 'w'), indent=1)
