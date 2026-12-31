# DO328JET ext5: find INTERIOR parts that poke out through the exterior skin (BACKGROUND, read-only).
#   blender -b <main.blend> --python _ext5_poke.py -- <out.json>
# For every vertex of an interior / cabin / cockpit / bag object between STA 2.4 and 17.5 with radius > R_MIN from the fuselage axis
# (BL 0, WL 2.5), cast a ray outward (radially, in the frame plane). If it hits no exterior shell part (skin, dorsal / belly fairings,
# radome, doors, hatches, glass), the vertex is OUTSIDE the aircraft. Report per object: count, max depth outside (distance back to the
# skin along the inward ray), worst vertex.
import bpy, sys, json, time, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--')+1]
T0 = time.time(); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
INT_PREFIX = ('CKPT_', 'OH_', 'CAB_', 'INT_', 'PED_', 'MP_', 'GS_', 'EFB', 'LIGHT_Int', 'BAG_')
def is_interior(o):
    cs = [c.name for c in o.users_collection]
    return any(c.startswith(('INT_', 'CAB_', 'CKPT')) for c in cs) or o.name.startswith(INT_PREFIX)
SHELL = ('FUS_', 'DOOR_', 'HATCH_', 'GLASS_', 'EMP_DorsalFin', 'WING_Main', 'PYL_', 'NLG_', 'MLG_', 'BAY_', 'PANEL_', 'LIGHT_', 'DET_', 'ANT_')
R_MIN = 0.80; AX_Z = 2.5
rep = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or not is_interior(o): continue
    ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
    n = 0; worst = None; wd = 0.0
    for v in me.vertices:
        p = mw @ v.co
        if not (2.4 < p.y < 17.5): continue
        d = Vector((p.x, 0.0, p.z - AX_Z)); r = d.length
        if r < R_MIN: continue
        d.normalize()
        ok, loc, nn, fi, ob, M = sc.ray_cast(dg, p + d*0.0002, d, distance=3.0)
        hit_shell = False
        while ok:
            if ob.name.startswith(SHELL) and not is_interior(ob): hit_shell = True; break
            ok, loc, nn, fi, ob, M = sc.ray_cast(dg, loc + d*0.0002, d, distance=3.0)
        if hit_shell: continue
        # outside: depth = distance back to the first shell surface inward
        ok2, loc2, nn2, fi2, ob2, M2 = sc.ray_cast(dg, p, -d, distance=0.5)
        depth = 0.0
        while ok2:
            if ob2.name.startswith(SHELL) and not is_interior(ob2): depth = (loc2 - p).length; break
            ok2, loc2, nn2, fi2, ob2, M2 = sc.ray_cast(dg, loc2 - d*0.0002, -d, distance=0.5)
        n += 1
        if depth > wd: wd = depth; worst = [round(c, 4) for c in p]
    ev.to_mesh_clear()
    if n: rep[o.name] = {'n_out': n, 'max_depth_mm': round(wd*1000, 1), 'worst': worst, 'colls': [c.name for c in o.users_collection]}
json.dump({'objects': rep, 'sec': round(time.time()-T0, 1)}, open(OUT, 'w'), indent=1)
