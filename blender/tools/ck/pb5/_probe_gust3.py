# DO328JET probe 3 (background, nothing saved): world-space clearance of the stowed gust-lock bar (rest) and two alternatives,
# power levers at TO -30.8 and at rest. Args: OUT
import bpy, json, math, os, sys
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
G = bpy.data.objects['CKPT_PED_GUST']; g0 = G.rotation_euler.x
PW = [bpy.data.objects['CKPT_PED_PWR_L'], bpy.data.objects['CKPT_PED_PWR_R']]; p0 = [p.rotation_euler.x for p in PW]
def world_tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]; P = [list(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False, epsilon=0.0), V
names = [n for n in ('CKPT_PED_SELECT', 'CKPT_PED_SELECT_ATTHDG', 'CKPT_PED_SELECT_DAU', 'CKPT_PED_SELECT_ADC', 'CKPT_PED_BLANK_C', 'CKPT_PED_LDGEMG',
                     'CKPT_PED_PWR_L', 'CKPT_PED_PWR_R', 'CKPT_PED_PWR_L_LATCH', 'CKPT_PED_PWR_R_LATCH', 'CKPT_PED_PWR_L_TOGA', 'CKPT_PED_PWR_R_TOGA') if n in bpy.data.objects]
res = {'gust_rest': math.degrees(g0), 'pwr_rest': [math.degrees(x) for x in p0], 'cands': []}
for gd in (math.degrees(g0), -36.5, -36.0):
    for pd in (-30.8, math.degrees(p0[0])):
        G.rotation_euler.x = math.radians(gd)
        for p in PW: p.rotation_euler.x = math.radians(pd)
        bpy.context.view_layer.update()
        tg, VG = world_tree(G); ov = []; near = []
        for n in names:
            t, _ = world_tree(bpy.data.objects[n])
            o_ = tg.overlap(t)
            if o_: ov.append([n, len(o_)])
            ds = [t.find_nearest(w, 0.03) for w in VG]; ds = [d[3] for d in ds if d[0] is not None]
            if ds: near.append([n, round(min(ds) * 1000, 1)])
        res['cands'].append({'gust': round(gd, 2), 'pwr': round(pd, 2), 'overlaps': ov, 'near_mm': sorted(near, key=lambda a: a[1])})
G.rotation_euler.x = g0
for p, r in zip(PW, p0): p.rotation_euler.x = r
json.dump(res, open(os.path.join(OUT, '_probe_gust3.json'), 'w'), indent=1)
print('PROBE3_DONE')
