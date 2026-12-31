# read-only v0.87 audit (background, no save): args after '--': dump OUT.json | cmp REV.blend DUMP.json OUT.json
import bpy, json, sys, numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]
def mats(): return {o.name: [round(v, 6) for r in o.matrix_world for v in r] for o in bpy.data.objects}
if argv[0] == 'dump':
    json.dump(mats(), open(argv[1], 'w')); print('DUMP_DONE')
else:
    REV = argv[1]; names = [m.name for m in bpy.data.meshes]; main = {n: bpy.data.meshes[n] for n in names}
    with bpy.data.libraries.load(REV, link=False) as (src, dst):
        common = [n for n in names if n in src.meshes]; dst.meshes = list(common); only_rev = [n for n in src.meshes if n not in main]
    R = {'n_main': len(names), 'n_common': len(common), 'only_main': [n for n in names if n not in common][:40], 'only_rev': only_rev[:40], 'mesh_diff': {}}
    for n, m2 in zip(common, dst.meshes):
        m1 = main[n]
        if m2 is None: R['mesh_diff'][n] = 'load failed'; continue
        a = np.empty(len(m1.vertices) * 3, np.float32); m1.vertices.foreach_get('co', a)
        b = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get('co', b)
        if len(a) != len(b) or len(m1.polygons) != len(m2.polygons): R['mesh_diff'][n] = 'count'; continue
        if len(a) and float(np.abs(a - b).max()) > 1e-7: R['mesh_diff'][n] = round(float(np.abs(a - b).max()) * 1e6, 3)
    ref = json.load(open(argv[2])); cur = mats()
    R['n_obj_main'] = len(cur); R['n_obj_rev'] = len(ref)
    R['obj_only_main'] = [n for n in cur if n not in ref][:40]; R['obj_only_rev'] = [n for n in ref if n not in cur][:40]
    R['obj_diff'] = {n: round(max(abs(x - y) for x, y in zip(cur[n], ref[n])) * 1e6, 2) for n in cur if n in ref and max(abs(x - y) for x, y in zip(cur[n], ref[n])) > 2e-6}
    json.dump(R, open(argv[3], 'w'), indent=1); print('CODIFF_DONE', len(R['mesh_diff']), len(R['obj_diff']))
