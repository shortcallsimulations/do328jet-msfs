# read-only: max vertex offset between the saved main file's meshes and the review copy's (background, no save)
import bpy, json, numpy as np
REV = r"C:\dev\do328jet\blender\review\v084n\DO328JET_review_v084n.blend"
NAMES = ['CKPT_PED_TRIM', 'OH_APU_Panel', 'OH_CVR_Panel', 'OH_ELEC_Panel', 'OH_ENGLT_Panel', 'OH_FIRE_Panel', 'OH_ICEFUEL_Panel', 'OH_OXYECS_Panel']
main = {n: bpy.data.meshes[n] for n in NAMES}
with bpy.data.libraries.load(REV, link=False) as (src, dst):
    dst.meshes = list(NAMES)
R = {}
for n, m2 in zip(NAMES, dst.meshes):
    m1 = main[n]
    a = np.empty(len(m1.vertices) * 3, np.float32); m1.vertices.foreach_get('co', a)
    b = np.empty(len(m2.vertices) * 3, np.float32); m2.vertices.foreach_get('co', b)
    if len(a) != len(b): R[n] = 'vcount %d vs %d' % (len(a) // 3, len(b) // 3); continue
    d = np.linalg.norm((a - b).reshape(-1, 3), axis=1)
    R[n] = {'max_um': round(float(d.max()) * 1e6, 3), 'n_moved_1um': int((d > 1e-6).sum()), 'nv': len(d)}
json.dump(R, open(r"C:\dev\do328jet\blender\tools\ck\v084n\_v084_codiff.json", 'w'), indent=1)
print('CODIFF', R)
