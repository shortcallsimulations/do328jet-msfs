# GSX profile check (2026-10-25, the author: "Are you able to take a look at the gsx door and pax stair locations?"): measures the doors, their
# openings and the airstair (door_main frame 100) in the main file - read only (BACKGROUND, never saved).
#   blender -b <main.blend> --factory-startup --python _gsx_measure.py -- <out.json>
import bpy, sys, json, math, traceback
from mathutils import Vector
from mathutils.bvhtree import BVHTree
OUT = sys.argv[sys.argv.index('--') + 1:][0]; R = {}
try:
    D = bpy.data; scn = bpy.context.scene; vl = bpy.context.view_layer
    def wverts(o):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
        V = [M @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; N = [M.to_3x3() @ p.normal for p in me.polygons]
        C = [M @ p.center for p in me.polygons]; oe.to_mesh_clear(); return V, F, N, C
    def bb(V): return [round(min(v.x for v in V), 4), round(max(v.x for v in V), 4)], [round(min(v.y for v in V), 4), round(max(v.y for v in V), 4)], [round(min(v.z for v in V), 4), round(max(v.z for v in V), 4)]
    scn.frame_set(0); vl.update()
    skin = D.objects['FUS_Fuselage']; Vs, Fs, _, _ = wverts(skin); TS = BVHTree.FromPolygons(Vs, Fs)
    def skin_x(y, z, side):
        h = TS.ray_cast(Vector((side * 3.0, y, z)), Vector((-side, 0, 0)), 4.0)
        return round(h[0].x, 4) if h[0] is not None else None
    doors = {}
    for nm, side in (('DOOR_Main_L', 1), ('DOOR_Service_R', -1), ('DOOR_Baggage_L', 1)):
        o = D.objects[nm]; V, F, N, C = wverts(o)
        # outward faces (normal pointing away from the axis, |nx| dominant) -> the door's outer panel outline
        out = [c for c, n in zip(C, N) if n.x * side > 0.7]
        xs, ys, zs = bb(V)
        ob = bb(out) if out else None
        yc = 0.5 * (ys[0] + ys[1])
        doors[nm] = {'bbox_BL': xs, 'bbox_STA': ys, 'bbox_WL': zs, 'outer_panel_bbox': ob, 'STA_mid': round(yc, 4),
                     'skin_BL_at': {str(z): skin_x(yc, z, side) for z in (round(zs[0] + 0.02, 3), round(0.5 * (zs[0] + zs[1]), 3), round(zs[1] - 0.02, 3))}}
    # skin openings (cutters) if present
    cuts = {}
    for o in D.objects:
        if o.name.startswith(('CUT_DOOR_', 'CUTP_DOOR_')) and o.type == 'MESH':
            V, F, N, C = wverts(o); cuts[o.name] = dict(zip(('BL', 'STA', 'WL'), bb(V)))
    R['doors'] = doors; R['cuts'] = cuts
    # airstair open: door_main clip frame 100
    scn.frame_set(100); vl.update()
    st = {}
    for nm in ('DOOR_MainStairs_L', 'DOOR_MainFlipStep_L', 'DOOR_Main_L', 'DOOR_MainRails_L'):
        o = D.objects.get(nm)
        if not o: continue
        V, F, N, C = wverts(o)
        up = [(c, f) for c, n, f in zip(C, N, F) if n.z > 0.9]                    # tread tops
        lv = {}
        for c, f in up:
            k = round(c.z, 2); lv.setdefault(k, []).append(c)
        levels = []
        for k in sorted(lv):
            cs = lv[k]
            if len(cs) < 2: continue
            levels.append({'WL': k, 'n': len(cs), 'BL': [round(min(c.x for c in cs), 3), round(max(c.x for c in cs), 3)], 'STA': [round(min(c.y for c in cs), 3), round(max(c.y for c in cs), 3)]})
        st[nm] = {'bbox': dict(zip(('BL', 'STA', 'WL'), bb(V))), 'up_levels': levels[:14]}
    R['stairs_open'] = st
    scn.frame_set(0); vl.update()
    R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT, 'w'), indent=1)
