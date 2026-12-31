# DO328JET probe 2 (background, nothing saved): WORLD-space clearance of the gust-lock lever at candidate OFF angles vs neighbours,
# with the power levers at the shifted TAKE OFF angle; also the stem's angular extent at the hump. Args: OUT
import bpy, json, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
AXY, AXZ = 3.49427, 2.32365
G = bpy.data.objects['CKPT_PED_GUST']
PW = [bpy.data.objects['CKPT_PED_PWR_L'], bpy.data.objects['CKPT_PED_PWR_R']]
def world_tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]; P = [list(p.vertices) for p in me.polygons]
    oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False, epsilon=0.0), V
names = ['CKPT_PED_SELECT', 'CKPT_PED_BLANK_C', 'CKPT_PED_LDGEMG', 'CKPT_PED_PWR_L', 'CKPT_PED_PWR_R', 'CKPT_PED_PWR_L_LATCH', 'CKPT_PED_PWR_R_LATCH',
         'CKPT_PED_CDU', 'CKPT_PED_RMU_L', 'CKPT_PED_RMU_R', 'CKPT_Pedestal', 'CKPT_PedestalTrim', 'CKPT_PED_PBRAKE']
names += [o.name for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('CKPT_PED_SEL') and o.name not in names]
names = [n for n in names if n in bpy.data.objects]
res = {'names': names, 'cands': []}
for gd in (-31.875, -35.0, -36.5, -37.5, -38.0, -38.5, -39.0, -40.0):
    for tod in (-31.7, 48.946):
        G.rotation_euler.x = math.radians(gd)
        for p in PW: p.rotation_euler.x = math.radians(tod)
        bpy.context.view_layer.update()
        tg, VG = world_tree(G)
        ov = []; near = []
        for n in names:
            t, VO = world_tree(bpy.data.objects[n])
            o_ = tg.overlap(t)
            if o_: ov.append([n, len(o_)])
            d = min((t.find_nearest(w, 0.03)[3] for w in VG if t.find_nearest(w, 0.03)[0] is not None), default=None)
            if d is not None: near.append([n, round(d * 1000, 1)])
        # stem / bar angular extent near the hump surface
        ang = [math.degrees(math.atan2(w.y - AXY, w.z - AXZ)) for w in VG if 0.102 < math.hypot(w.y - AXY, w.z - AXZ) < 0.110]
        res['cands'].append({'gust': gd, 'pwr': tod, 'overlaps': ov, 'near_mm': sorted(near, key=lambda a: a[1]),
                             'stem_ang_at_hump': [round(min(ang), 2), round(max(ang), 2)] if ang else None})
json.dump(res, open(os.path.join(OUT, '_probe_gust2.json'), 'w'), indent=1)
print('PROBE2_DONE')
