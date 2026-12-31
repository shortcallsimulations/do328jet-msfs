# ext3 probe: door cutouts in FUS_Fuselage vs the doors (frame 0) - boundary loops, door edge, gap, what is behind
import bpy, bmesh, sys, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
R = {}
fus = bpy.data.objects['FUS_Fuselage']; fe = fus.evaluated_get(dg); fm = fe.to_mesh(); mw = fus.matrix_world
bm = bmesh.new(); bm.from_mesh(fm); bm.transform(mw)
bnd = [e for e in bm.edges if e.is_boundary]
# loops of boundary edges
seen = set(); loops = []
for e in bnd:
    if e.index in seen: continue
    comp = []; st = [e]
    while st:
        x = st.pop()
        if x.index in seen: continue
        seen.add(x.index); comp.append(x)
        for v in x.verts:
            for y in v.link_edges:
                if y.is_boundary and y.index not in seen: st.append(y)
    P = [v.co.copy() for x in comp for v in x.verts]
    lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
    loops.append({'n': len(comp), 'lo': [round(x, 3) for x in lo], 'hi': [round(x, 3) for x in hi]})
R['fus_boundary_loops'] = sorted(loops, key=lambda l: -l['n'])[:30]
R['fus'] = {'verts': len(bm.verts), 'faces': len(bm.faces), 'mods': [m.type for m in fus.modifiers], 'mats': [s.material.name if s.material else None for s in fus.material_slots]}
doors = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('DOOR_', 'HATCH_', 'BAG_Jamb', 'DOOR_Main')) ) and not o.hide_render]
D = {}
for o in doors:
    oe = o.evaluated_get(dg); m = oe.to_mesh(); W = [o.matrix_world @ v.co for v in m.vertices]
    if not W: oe.to_mesh_clear(); continue
    lo = [min(p[i] for p in W) for i in range(3)]; hi = [max(p[i] for p in W) for i in range(3)]
    D[o.name] = {'lo': [round(x, 3) for x in lo], 'hi': [round(x, 3) for x in hi], 'nv': len(W), 'parent': o.parent.name if o.parent else '',
                 'mats': [s.material.name if s.material else None for s in o.material_slots], 'coll': [c.name for c in o.users_collection],
                 'anim': bool(o.animation_data and o.animation_data.action)}
    oe.to_mesh_clear()
R['doors'] = D
bm.free(); fe.to_mesh_clear()
json.dump(R, open(REP, 'w'), indent=1)
