# debug (background on the gbe review copy, nothing saved): why Pack Islands left the islands at ~4 % coverage
import bpy, sys, json, math, traceback
OUT = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; R = {}
T = json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))
objs = [D.objects[n] for n in T['ENGINE']['objects'] if D.objects.get(n)]
def cov():
    tot = 0.0; lo = [9, 9]; hi = [-9, -9]
    for o in objs:
        me = o.data; ul = me.uv_layers['UV_TEX'].data
        for p in me.polygons:
            u = [ul[i].uv for i in p.loop_indices]
            for k in range(1, len(u) - 1): tot += abs((u[k].x - u[0].x) * (u[k + 1].y - u[0].y) - (u[k + 1].x - u[0].x) * (u[k].y - u[0].y)) * 0.5
            for q in u: lo = [min(lo[0], q.x), min(lo[1], q.y)]; hi = [max(hi[0], q.x), max(hi[1], q.y)]
    return round(tot, 4), [round(x, 4) for x in lo], [round(x, 4) for x in hi]
R['before'] = cov()
vl = bpy.context.view_layer
for x in vl.objects: x.select_set(False)
for o in objs: o.select_set(True)
vl.objects.active = objs[0]
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
R['props'] = [p.identifier for p in bpy.ops.uv.pack_islands.get_rna_type().properties if p.identifier != 'rna_type']
for i, kw in enumerate([dict(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False, margin_method='FRACTION', margin=0.0025, pin=False, shape_method='CONCAVE'),
                        dict(rotate=True, scale=True, margin_method='FRACTION', margin=0.0025, shape_method='AABB'),
                        dict()]):
    try:
        r = bpy.ops.uv.pack_islands(**kw); R['try%d' % i] = [str(r), cov()]
    except Exception:
        R['try%d' % i] = traceback.format_exc()[-600:]
bpy.ops.object.mode_set(mode='OBJECT')
json.dump(R, open(OUT, 'w'), indent=1)
