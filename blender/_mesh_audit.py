# DO328JET - mesh hygiene audit before UV unwrapping (texture plan, 2026-10-11; the author: 'Before we unwrap we'll triple check the mesh to
# get it exactly where we want it and as detailed as possible').  Pass 1 of the three-pass audit (hygiene; pass 2 = photo overlays,
# pass 3 = detail decisions).  Read-only: changes nothing in the scene.  exec() from execute_blender_code; runs on a timer (~20 s for
# the whole scene) and writes _mesh_audit.json:
#   objects: name -> [collection, verts, faces, ngons, tris, zero-area faces, uv layers, modifiers, non-unit scale, negative scale,
#                     hidden in render, non-manifold edges (> 2 faces), boundary edges, loose verts, duplicate faces]
#   by_coll: totals per collection + world-space surface area (m2, evaluated mesh, all faces - closed parts count both sides)
# PREFIX (optional global) limits the audit to objects whose name starts with it, e.g. 'CKPT_'.
import bpy, bmesh, json, os, time
from collections import defaultdict
SCR = r"C:\dev\do328jet\blender"; OUT = SCR + r"\_mesh_audit.json"
EXCL = ('CUT', 'BAKE_', 'REF_', 'BP_', 'PrevCam', 'CmpCam', '_')
PREFIX = globals().get('PREFIX', '')
def _run():
    t0 = time.time(); objs = {}; agg = defaultdict(lambda: defaultdict(float)); dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith(EXCL) or not o.name.startswith(PREFIX): continue
        me = o.data; coll = o.users_collection[0].name if o.users_collection else '-'
        ng = sum(1 for p in me.polygons if len(p.vertices) > 4); tri = sum(1 for p in me.polygons if len(p.vertices) == 3)
        zero = sum(1 for p in me.polygons if p.area < 1e-9); mods = sorted({m.type for m in o.modifiers}); sc = o.scale
        nonu = int(max(abs(sc.x - 1), abs(sc.y - 1), abs(sc.z - 1)) > 1e-4); neg = int(sc.x * sc.y * sc.z < 0)
        nm = bd = loose = dup = 0
        if me.polygons:
            bm = bmesh.new(); bm.from_mesh(me); seen = set()
            nm = sum(1 for e in bm.edges if not e.is_manifold and not e.is_boundary and len(e.link_faces) > 2)
            bd = sum(1 for e in bm.edges if e.is_boundary); loose = sum(1 for v in bm.verts if not v.link_edges)
            for f in bm.faces:
                k = tuple(sorted((round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)) for v in f.verts))
                if k in seen: dup += 1
                else: seen.add(k)
            bm.free()
        objs[o.name] = [coll, len(me.vertices), len(me.polygons), ng, tri, zero, len(me.uv_layers), ','.join(mods), nonu, neg,
                        int(o.hide_render), nm, bd, loose, dup]
        a = agg[coll]
        for key, val in (('objs', 1), ('verts', len(me.vertices)), ('faces', len(me.polygons)), ('ngons', ng), ('zero', zero),
                         ('with_uv', int(len(me.uv_layers) > 0)), ('booleans', int('BOOLEAN' in mods)), ('nonmanifold', nm),
                         ('loose', loose), ('dup', dup), ('scale', nonu)):
            a[key] += val
        if not o.hide_render:
            try:
                oe = o.evaluated_get(dg); m2 = oe.to_mesh(); M = o.matrix_world; ar = 0.0
                for p in m2.polygons:
                    vs = [M @ m2.vertices[i].co for i in p.vertices]
                    for k in range(1, len(vs) - 1): ar += ((vs[k] - vs[0]).cross(vs[k + 1] - vs[0])).length / 2
                a['area_m2'] += ar; oe.to_mesh_clear()
            except Exception: pass
    json.dump({'t': round(time.time() - t0, 1), 'prefix': PREFIX, 'objects': objs,
               'by_coll': {k: {kk: round(vv, 2) for kk, vv in v.items()} for k, v in agg.items()}}, open(OUT, 'w'))
    return None
if os.path.exists(OUT): os.remove(OUT)
bpy.app.timers.register(_run, first_interval=0.3)
