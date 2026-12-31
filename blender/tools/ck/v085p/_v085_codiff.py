# read-only: every mesh of the saved main file vs the approved review copy (background, no save) - max vertex offset per mesh
import bpy, json, numpy as np
REV = r"C:\dev\do328jet\blender\review\v085p\DO328JET_review_v085p.blend"
names = [m.name for m in bpy.data.meshes]
main = {n: bpy.data.meshes[n] for n in names}
with bpy.data.libraries.load(REV, link=False) as (src, dst):
    common = [n for n in names if n in src.meshes]
    dst.meshes = list(common)
    only_rev = [n for n in src.meshes if n not in main]
R = {'n_main': len(names), 'n_common': len(common), 'only_main': [n for n in names if n not in common][:20], 'only_rev': only_rev[:20], 'diff': {}}
for n, m2 in zip(common, dst.meshes):
    m1 = main[n]
    if m2 is None: R['diff'][n] = 'load failed'; continue
    a = np.empty(len(m1.vertices) * 3, np.float32); m1.vertices.foreach_get('co', a)
    b = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get('co', b)
    if len(a) != len(b) or len(m1.polygons) != len(m2.polygons): R['diff'][n] = 'count %d/%d v, %d/%d f' % (len(a) // 3, len(b) // 3, len(m1.polygons), len(m2.polygons)); continue
    if len(a) == 0: continue
    d = float(np.abs(a - b).max())
    if d > 1e-7: R['diff'][n] = round(d * 1e6, 3)
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\v085p\_v085_codiff.json", 'w'), indent=1)
print('CODIFF_DONE', len(R['diff']))
