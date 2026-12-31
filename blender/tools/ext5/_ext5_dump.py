# DO328JET exterior step 5/6 survey dump (BACKGROUND, read-only):
#   blender -b <main.blend> --python _ext5_dump.py -- <out_dir>
# 1) hygiene stats for every visible exterior object (collections EXT_* / any object not in INT_* / CAB_* / CKPT_* / OH_*):
#    verts, faces, tris, n-gons (>4), largest n-gon, non-manifold / boundary edges, zero-area faces, loose verts, live booleans,
#    modifiers, materials, UV layers, parent, collection, hide_render;
# 2) full evaluated geometry (world space, polygons kept, material index per face) for the step-5/6 candidates:
#    WING_*, EMP_*, FUS_Radome*, DOOR_Refuel*, BAY_Refuel*, light lens / housing objects near the wing tips / tail cone.
# Never saves the .blend.
import bpy, bmesh, sys, os, json, time, math
argv = sys.argv[sys.argv.index('--')+1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
T0 = time.time(); dg = bpy.context.evaluated_depsgraph_get()
INT_PREFIX = ('CKPT_', 'OH_', 'CAB_', 'INT_', 'PED_', 'MP_', 'GS_', 'EFB', 'LIGHT_Int', 'BAG_')
def is_interior(o):
    cs = [c.name for c in o.users_collection]
    return any(c.startswith(('INT_', 'CAB_', 'CKPT')) for c in cs) or o.name.startswith(INT_PREFIX)
def stats(o):
    ev = o.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me)
    ng = [len(f.verts) for f in bm.faces if len(f.verts) > 4]
    nm = sum(1 for e in bm.edges if not e.is_manifold); bd = sum(1 for e in bm.edges if e.is_boundary)
    za = sum(1 for f in bm.faces if f.calc_area() < 1e-8); lv = sum(1 for v in bm.verts if not v.link_edges)
    r = {'verts': len(bm.verts), 'faces': len(bm.faces), 'tris': sum(len(f.verts)-2 for f in bm.faces), 'ngons': len(ng), 'max_ngon': max(ng) if ng else 0,
         'tri_faces': sum(1 for f in bm.faces if len(f.verts) == 3), 'non_manifold': nm, 'boundary': bd, 'zero_area': za, 'loose_verts': lv,
         'mods': [(m.type, m.name, getattr(m, 'show_render', True)) for m in o.modifiers], 'booleans': sum(1 for m in o.modifiers if m.type == 'BOOLEAN' and m.show_render),
         'mats': [s.material.name if s.material else None for s in o.material_slots], 'uv': [u.name for u in o.data.uv_layers] if o.type == 'MESH' else [],
         'parent': o.parent.name if o.parent else None, 'coll': [c.name for c in o.users_collection], 'hide_render': o.hide_render, 'bbox': None}
    if len(me.vertices):
        import numpy as np
        co = np.array([(o.matrix_world @ v.co)[:] for v in me.vertices]); r['bbox'] = [co.min(0).round(4).tolist(), co.max(0).round(4).tolist()]
    bm.free(); ev.to_mesh_clear(); return r
GEOM_PREFIX = ('WING_', 'EMP_', 'FUS_Radome', 'DOOR_Refuel', 'BAY_Refuel', 'LT_', 'LIGHT_', 'LENS_', 'NAV_', 'STROBE_')
def geom(o):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    V = [[round(c, 6) for c in (mw @ v.co)] for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]; M = [p.material_index for p in me.polygons]
    sh = [bool(p.use_smooth) for p in me.polygons]
    sharp = []
    if 'sharp_edge' in me.attributes:
        sharp = [list(me.edges[i].vertices) for i, a in enumerate(me.attributes['sharp_edge'].data) if a.value]
    ev.to_mesh_clear()
    return {'verts': V, 'faces': F, 'mat_idx': M, 'smooth': sh, 'sharp_edges': sharp, 'mats': [s.material.name if s.material else None for s in o.material_slots]}
S = {}; G = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or is_interior(o): continue
    try: S[o.name] = stats(o)
    except Exception as e: S[o.name] = {'err': str(e)}
    if o.name.startswith(GEOM_PREFIX) and not o.hide_render:
        try: G[o.name] = geom(o)
        except Exception as e: G[o.name] = {'err': str(e)}
json.dump(S, open(os.path.join(OUT, 'ext_stats.json'), 'w'))
for n, g in G.items(): json.dump(g, open(os.path.join(OUT, 'geom_%s.json' % n), 'w'))
json.dump({'file': bpy.data.filepath, 'n_stats': len(S), 'n_geom': len(G), 'geom': sorted(G), 'sec': round(time.time()-T0, 1)}, open(os.path.join(OUT, 'done.json'), 'w'))
