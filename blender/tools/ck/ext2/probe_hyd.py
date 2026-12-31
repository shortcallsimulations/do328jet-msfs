# probe the hydraulic doors at frame 0: axis, vent recess, door thickness at the planned sight-window spots (photo hydraulic compartment decal)
import bpy, bmesh, json, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; REP = argv[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
R = {}
SPOTS = {'DOOR_HydA_L': [(11.243, 1.772), (11.236, 1.656), (11.375, 1.744), (11.593, 1.683), (11.597, 1.549), (11.19, 1.29), (11.80, 1.325)]}
for name in ('DOOR_HydA_L', 'DOOR_HydB_R'):
    o = bpy.data.objects[name]; mw = o.matrix_world.copy(); me = o.data
    mats = [s.material.name if s.material else None for s in o.material_slots]
    bm = bmesh.new(); bm.from_mesh(me); bm.transform(mw); bm.normal_update(); bm.faces.ensure_lookup_table()
    bi = mats.index('M_Blockout'); vi = mats.index('M_InletDark') if 'M_InletDark' in mats else -1
    acc = Vector()
    for f in bm.faces:
        if f.material_index == bi: acc += f.normal * f.calc_area()
    ax = acc.normalized()
    outer = [f for f in bm.faces if f.material_index == bi and f.normal.dot(ax) >= 0.5]
    verts = [v.co.copy() for v in bm.verts]
    To = BVHTree.FromPolygons(verts, [[v.index for v in f.verts] for f in outer])
    allf = list(bm.faces); Tall = BVHTree.FromPolygons(verts, [[v.index for v in f.verts] for f in allf])
    vf = [f for f in bm.faces if f.material_index == vi]
    dep = sorted(To.find_nearest(f.calc_center_median())[3] for f in vf)
    ys = [v.co.y for f in outer for v in f.verts]; zs = [v.co.z for f in outer for v in f.verts]; xs = [v.co.x for f in outer for v in f.verts]
    r = {'axis': [round(c, 3) for c in ax], 'door_sta': [round(min(ys), 3), round(max(ys), 3)], 'door_wl': [round(min(zs), 3), round(max(zs), 3)],
         'door_bl': [round(min(xs), 3), round(max(xs), 3)], 'mats': mats, 'n_vent': len(vf),
         'vent_depth_mm': [round(dep[0] * 1e3, 1), round(dep[len(dep) // 2] * 1e3, 1), round(dep[-1] * 1e3, 1)] if dep else None,
         'vent_sta': [round(min(f.calc_center_median().y for f in vf), 3), round(max(f.calc_center_median().y for f in vf), 3)] if vf else None,
         'vent_wl': [round(min(f.calc_center_median().z for f in vf), 3), round(max(f.calc_center_median().z for f in vf), 3)] if vf else None}
    sg = 1 if ax.x > 0 else -1
    sp = []
    for sta, wl in SPOTS.get(name, []):
        org = Vector((sg * 2.0, sta, wl)); d = Vector((-sg, 0, 0))
        loc, nrm, idx, dist = To.ray_cast(org, d)
        if loc is None: sp.append({'sta': sta, 'wl': wl, 'hit': None}); continue
        # thickness: next surface along -normal
        loc2, n2, i2, d2 = Tall.ray_cast(loc - nrm * 0.0005, -nrm, 0.2)
        sp.append({'sta': sta, 'wl': wl, 'hit': [round(c, 4) for c in loc], 'n': [round(c, 3) for c in nrm], 'thick_mm': round((d2 + 0.0005) * 1e3, 1) if loc2 is not None else None,
                   'next_mat': mats[allf[i2].material_index] if loc2 is not None else None})
    r['spots'] = sp
    R[name] = r; bm.free()
R['frame'] = sc.frame_current
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
