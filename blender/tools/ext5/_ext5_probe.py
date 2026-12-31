# DO328JET ext5 probe (BACKGROUND, read-only): dump objects (evaluated, world + local coords, faces, materials, matrices, parent,
# custom props, animation keyframes) by name and/or by world bbox intersection.
#   blender -b <main.blend> --python _ext5_probe.py -- <args.json>
# args: {"out": dir, "names": [...], "boxes": [[[x0,y0,z0],[x1,y1,z1]], ...], "max_diag": 4.0, "mats": [...], "frames": [0, 50, 100]}
import bpy, sys, os, json, time
from mathutils import Vector
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
T0 = time.time(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
def bbox(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(v[i] for v in bb) for i in range(3)], [max(v[i] for v in bb) for i in range(3)]
sel = set(A.get('names', []))
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    mn, mx = bbox(o)
    if (Vector(mx)-Vector(mn)).length > A.get('max_diag', 4.0): continue
    for b in A.get('boxes', []):
        if all(mn[i] <= b[1][i] and mx[i] >= b[0][i] for i in range(3)): sel.add(o.name)
def anim(o):
    ad = o.animation_data
    if not ad or not ad.action: return None
    out = {'action': ad.action.name, 'fc': []}
    try:
        fcs = ad.action.fcurves
    except Exception:
        fcs = []
        for layer in getattr(ad.action, 'layers', []):
            for strip in layer.strips:
                for cb in strip.channelbags: fcs += list(cb.fcurves)
    for fc in fcs:
        out['fc'].append({'path': fc.data_path, 'i': fc.array_index, 'k': [[round(k.co[0], 3), round(k.co[1], 6)] for k in fc.keyframe_points]})
    return out
idx = {}
for n in sorted(sel):
    o = bpy.data.objects.get(n)
    if o is None: continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    g = {'name': n, 'local': [[round(c, 6) for c in v.co] for v in me.vertices], 'faces': [list(p.vertices) for p in me.polygons],
         'mat_idx': [p.material_index for p in me.polygons], 'smooth': [bool(p.use_smooth) for p in me.polygons],
         'mats': [m.name if m else None for m in me.materials], 'matrix_world': [list(r) for r in mw], 'matrix_local': [list(r) for r in o.matrix_local],
         'matrix_parent_inverse': [list(r) for r in o.matrix_parent_inverse],
         'parent': o.parent.name if o.parent else None, 'children': [c.name for c in o.children], 'colls': [c.name for c in o.users_collection],
         'hide_render': o.hide_render, 'props': {k: str(o[k])[:600] for k in o.keys()}, 'anim': anim(o),
         'loc': list(o.location), 'rot': list(o.rotation_euler), 'rot_mode': o.rotation_mode, 'scale': list(o.scale), 'mods': [(m.type, m.name) for m in o.modifiers]}
    g['world'] = [[round(c, 6) for c in (mw @ v.co)] for v in me.vertices]
    ev.to_mesh_clear()
    json.dump(g, open(os.path.join(OUT, 'p_%s.json' % n), 'w')); idx[n] = len(g['local'])
for c in A.get('crops', []):
    o = bpy.data.objects.get(c['name'])
    if o is None: continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world; b = c['box']
    V = [mw @ v.co for v in me.vertices]; F = []; Mi = []
    for p in me.polygons:
        cc = mw @ p.center
        if all(b[0][i] <= cc[i] <= b[1][i] for i in range(3)): F.append(list(p.vertices)); Mi.append(p.material_index)
    used = sorted(set(i for f in F for i in f)); rm = {i: k for k, i in enumerate(used)}
    g = {'name': c['name'], 'world': [[round(x, 6) for x in V[i]] for i in used], 'faces': [[rm[i] for i in f] for f in F], 'mat_idx': Mi,
         'mats': [m.name if m else None for m in me.materials]}
    ev.to_mesh_clear(); json.dump(g, open(os.path.join(OUT, 'c_%s.json' % c['key']), 'w')); idx['crop:'+c['key']] = len(F)
mats = {}
for n in A.get('mats', []):
    m = bpy.data.materials.get(n)
    if m: mats[n] = {'diffuse': list(m.diffuse_color), 'metal': m.metallic, 'rough': m.roughness}
json.dump({'objects': idx, 'mats': mats, 'sec': round(time.time()-T0, 1), 'frame': sc.frame_current}, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)
