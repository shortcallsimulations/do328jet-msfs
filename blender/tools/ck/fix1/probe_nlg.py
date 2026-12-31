# probe (read-only, background): NLG moving parts vs the bay roof zone over the whole gear animation; static bay parts above WL 1.94
import bpy, json, sys, re
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
scn = bpy.context.scene; vl = bpy.context.view_layer
STATIC = {'NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing'}
objs = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('NLG')]
R = {'actions': {}, 'static': {}, 'moving': {}}
fr = set()
for o in objs:
    ad = o.animation_data
    if ad and ad.action:
        a = ad.action; R['actions'][o.name] = [a.name, list(a.frame_range)]; fr.update(range(int(a.frame_range[0]), int(a.frame_range[1]) + 1))
    p = o.parent
    while p is not None and not (p.animation_data and p.animation_data.action): p = p.parent
    if p is not None: R['actions'].setdefault(o.name, ['via ' + p.name, list(p.animation_data.action.frame_range)])
dg = bpy.context.evaluated_depsgraph_get()
def wverts(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    V = [M @ v.co for v in me.vertices]; oe.to_mesh_clear(); return V
scn.frame_set(0); vl.update()
for o in objs:
    if o.name in STATIC:
        V = [v for v in wverts(o) if v.y > 2.78 and v.z > 1.94]
        bins = {}
        for v in V:
            k = (round(abs(v.x) / 0.04) * 0.04, round(v.y / 0.05) * 0.05)
            bins[k] = max(bins.get(k, -9), v.z)
        R['static'][o.name] = {'n': len(V), 'zmax': max((v.z for v in V), default=None),
                               'bins': sorted([[round(k[0], 2), round(k[1], 2), round(z, 4)] for k, z in bins.items() if z > 1.975])}
frames = sorted(fr) if fr else [0]
step = max(1, len(frames) // 60)
for f in frames[::step] + [frames[-1]]:
    scn.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.name in STATIC: continue
        V = [v for v in wverts(o) if v.y > 2.78]
        if not V: continue
        z = max(V, key=lambda v: v.z)
        cur = R['moving'].get(o.name)
        if cur is None or z.z > cur[0]: R['moving'][o.name] = [round(z.z, 4), f, round(z.x, 3), round(z.y, 3)]
scn.frame_set(0)
R['frames'] = [frames[0], frames[-1], step]
json.dump(R, open(OUT, 'w'), indent=1)
