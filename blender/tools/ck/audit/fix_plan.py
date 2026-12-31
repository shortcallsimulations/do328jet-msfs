# Audit fix planning (read-only, background): per z-fight pair, the overlapping faces of both objects (frame 0, world space) with
# material, normal, area, base-mesh face index (no modifiers) / modifier list, and outward test; per dup / degenerate object: base-mesh
# counts, same-winding vs back-to-back duplicates, modifiers.   blender -b <main> --python fix_plan.py -- <out.json>
import bpy, bmesh, sys, json
import numpy as np
from mathutils.kdtree import KDTree
OUT = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
J = json.load(open(r'C:\dev\do328jet\blender\tools\ck\audit\ext_audit_r1.json'))
R = {'pairs': [], 'dup': {}, 'deg': {}, 'mods': {}}
def faces(o, base=False):
    if base: me = o.data
    else: me = o.evaluated_get(dg).to_mesh()
    M = o.matrix_world; N3 = M.inverted_safe().transposed().to_3x3()
    out = []
    for p in me.polygons:
        c = M @ p.center; n = (N3 @ p.normal).normalized()
        out.append((p.index, tuple(c), tuple(n), p.area * abs(M.to_3x3().determinant()) ** (2/3), o.material_slots[p.material_index].material.name if p.material_index < len(o.material_slots) and o.material_slots[p.material_index].material else None, [tuple(M @ me.vertices[v].co) for v in p.vertices]))
    if not base: o.evaluated_get(dg).to_mesh_clear()
    return out
for a, b, n, ar, c in J['zfight']:
    oa, ob = bpy.data.objects[a], bpy.data.objects[b]
    for o in (oa, ob): R['mods'][o.name] = [(m.type, m.name, m.show_render) for m in o.modifiers]
    Fa = faces(oa); Fb = faces(ob)
    kd = KDTree(len(Fb))
    for i, f in enumerate(Fb): kd.insert(f[1], i)
    kd.balance(); rows = []
    for f in Fa:
        if f[3] <= 1e-6: continue
        for co, j, d in kd.find_range(f[1], 0.0006):
            g = Fb[j]
            if g[3] <= 1e-6: continue
            dn = float(np.dot(f[2], g[2]))
            if abs(dn) < 0.98 or abs(float(np.dot(np.subtract(g[1], f[1]), f[2]))) > 3e-4: continue
            same_verts = sorted(tuple(round(x * 1e4) for x in v) for v in f[5]) == sorted(tuple(round(x * 1e4) for x in v) for v in g[5])
            rows.append({'fa': f[0], 'fb': g[0], 'ma': f[4], 'mb': g[4], 'na': [round(x, 3) for x in f[2]], 'dot': round(dn, 3), 'aa_cm2': round(f[3] * 1e4, 3), 'ab_cm2': round(g[3] * 1e4, 3),
                         'off_mm': round(float(np.dot(np.subtract(g[1], f[1]), f[2])) * 1e3, 3), 'same_verts': same_verts, 'ca': [round(x, 4) for x in f[1]]})
    R['pairs'].append({'a': a, 'b': b, 'n_audit': n, 'rows': rows, 'nfa': len(Fa), 'nfb': len(Fb), 'nfa_base': len(oa.data.polygons), 'nfb_base': len(ob.data.polygons)})
for name, nd in J['dup_faces']:
    if name == 'DOOR_MainRails_L': continue
    o = bpy.data.objects[name]; R['mods'][name] = [(m.type, m.name, m.show_render) for m in o.modifiers]
    F = faces(o, base=True); keys = {}
    for f in F:
        k = tuple(sorted(tuple(round(x * 1e4) for x in v) for v in f[5])); keys.setdefault(k, []).append(f)
    same = 0; b2b = 0; samemat = 0; ex = []
    for k, L in keys.items():
        if len(L) < 2: continue
        for g in L[1:]:
            d = float(np.dot(L[0][2], g[2]))
            if d > 0.5: same += 1; samemat += (L[0][4] == g[4])
            else: b2b += 1
            if len(ex) < 4: ex.append((L[0][0], g[0], L[0][4], g[4], round(d, 2)))
    R['dup'][name] = {'audit': nd, 'base_same_winding': same, 'base_back_to_back': b2b, 'same_mat': samemat, 'ex': ex, 'nf': len(F)}
for name, nd in J['degenerate']:
    o = bpy.data.objects[name]; R['mods'][name] = [(m.type, m.name, m.show_render) for m in o.modifiers]
    me = o.data; S = abs(o.matrix_world.to_3x3().determinant()) ** (2/3)
    R['deg'][name] = {'audit': nd, 'base_zero': sum(1 for p in me.polygons if p.area * S < 1e-8), 'nf': len(me.polygons), 'users': me.users}
json.dump(R, open(OUT, 'w'), indent=1); print('PLAN_DONE')
