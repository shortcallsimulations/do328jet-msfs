# read-only: saved main file vs the approved DU UV review copy - every mesh's positions, and UV_TEX where present
import bpy, json, numpy as np
REV = r"C:\dev\do328jet\blender\review\du_uv\DO328JET_review_du_uv.blend"
names = [m.name for m in bpy.data.meshes]; main = {n: bpy.data.meshes[n] for n in names}
with bpy.data.libraries.load(REV, link=False) as (src, dst):
    common = [n for n in names if n in src.meshes]; dst.meshes = list(common)
R = {'n_main': len(names), 'n_common': len(common), 'pos_diff': {}, 'uv_meshes': 0, 'uv_diff': {}, 'uv_missing': []}
for n, m2 in zip(common, dst.meshes):
    m1 = main[n]
    a = np.empty(len(m1.vertices) * 3, np.float32); m1.vertices.foreach_get('co', a)
    b = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get('co', b)
    if len(a) != len(b): R['pos_diff'][n] = 'count'; continue
    if len(a) and float(np.abs(a - b).max()) > 1e-7: R['pos_diff'][n] = float(np.abs(a - b).max())
    if 'UV_TEX' in m2.uv_layers:
        if 'UV_TEX' not in m1.uv_layers: R['uv_missing'].append(n); continue
        u1 = np.empty(len(m1.loops) * 2, np.float32); m1.uv_layers['UV_TEX'].data.foreach_get('uv', u1)
        u2 = np.empty(len(m2.loops) * 2, np.float32); m2.uv_layers['UV_TEX'].data.foreach_get('uv', u2)
        R['uv_meshes'] += 1
        if float(np.abs(u1 - u2).max()) > 1e-7: R['uv_diff'][n] = float(np.abs(u1 - u2).max())
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\du_uv\_du_uv_codiff.json", 'w'), indent=1)
print('DUUV_CODIFF_DONE')
