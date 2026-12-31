# DO328JET probe (background, nothing saved): clearance of the gust-lock T-bar at candidate OFF angles vs the panel / pedestal parts,
# and vs the power levers at a candidate TAKE OFF angle; renders the left-seat photo camera at each candidate. Args: OUT
import bpy, json, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
dg = bpy.context.evaluated_depsgraph_get()
G = bpy.data.objects['CKPT_PED_GUST']; g0 = G.rotation_euler.x
PW = [bpy.data.objects['CKPT_PED_PWR_L'], bpy.data.objects['CKPT_PED_PWR_R']]
res = {'gust_rest_deg': math.degrees(g0), 'gust_loc': list(G.location), 'pwr_loc': [list(p.location) for p in PW]}
def bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); return BVHTree.FromObject(o, dg)
others = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() and o.name != G.name and not o.name.startswith('CKPT_PED_GUST')
          and (o.name.startswith(('CKPT_SEL', 'CKPT_PED', 'CKPT_CDU', 'CKPT_RMU', 'CKPT_Pedestal', 'CKPT_MP', 'CKPT_GS')))]
# candidate: gust OFF angle (deg, same frame as the object rotation) / power lever TO angle
cands = [(-31.875, None), (-36.0, None), (-38.0, None), (-38.5, -31.7), (-39.5, -31.7), (-40.5, -31.7)]
res['cands'] = []
for gd, tod in cands:
    G.rotation_euler.x = math.radians(gd)
    for p in PW: p.rotation_euler.x = math.radians(tod) if tod is not None else math.radians(48.946)
    bpy.context.view_layer.update()
    tg = bvh(G); hits = []; near = []
    for o in others:
        if o.name in ('CKPT_PED_PWR_L', 'CKPT_PED_PWR_R') and tod is None: continue
        try: t = bvh(o)
        except Exception: continue
        ov = tg.overlap(t)
        if ov: hits.append([o.name, len(ov)])
    # nearest distance from gust verts to selected parts
    me = G.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); mw = G.matrix_world
    W = [mw @ v.co for v in me.vertices]
    for nm in [o.name for o in others if o.name.startswith(('CKPT_SEL', 'CKPT_PED_BLANK', 'CKPT_PED_LDGEMG', 'CKPT_PED_PWR', 'CKPT_CDU'))]:
        o = bpy.data.objects[nm]; t = bvh(o); dmin = 9
        for w in W:
            r = t.find_nearest(w, 0.05)
            if r[0] is not None: dmin = min(dmin, r[3])
        if dmin < 0.02: near.append([nm, round(dmin * 1000, 1)])
    G.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    res['cands'].append({'gust': gd, 'to': tod, 'overlaps': hits, 'near_mm': sorted(near, key=lambda a: a[1])[:12],
                         'bar_world_bbox': [[round(min(w[i] for w in W), 4) for i in range(3)], [round(max(w[i] for w in W), 4) for i in range(3)]]})
json.dump(res, open(os.path.join(OUT, '_probe_gust.json'), 'w'), indent=1)
# renders from the left-seat camera at the current and a candidate stowed position
CAM = json.load(open(os.path.join(OUT, '_probe_cams.json')))
HIDE = ['CAB_FCD_Door', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'CAB_BulkheadEntranceL']
for gd in (-31.875, -38.5):
    G.rotation_euler.x = math.radians(gd)
    for p in PW: p.rotation_euler.x = math.radians(48.946)
    bpy.context.view_layer.update()
    cs = [dict(c, name='%s_g%d' % (c['name'], int(round(-gd * 10)))) for c in CAM]
    g = {'__name__': '__main__', 'CAMS': cs, 'OUT': OUT, 'MODES': ['mat'], 'HIDE': HIDE}
    exec(open(r"C:\dev\do328jet\blender\tools\ck\cr\rend_photocam_far.py", encoding='utf-8').read(), g)
print('PROBE_DONE')
