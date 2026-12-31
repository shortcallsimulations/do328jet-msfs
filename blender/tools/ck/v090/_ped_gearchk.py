# DO328JET pedal rework helper: gear-up NLG envelope under the footwell (background, never saves)
import bpy, json, sys
from mathutils import Vector
D = bpy.data
out = {}
g = {'__name__': '__nlg__'}; pth = r"C:\dev\do328jet\blender\nlg_pose.py"; exec(compile(open(pth, encoding='utf-8').read(), pth, 'exec'), g)
def env(tag):
    dg = bpy.context.evaluated_depsgraph_get(); bins = {}
    for o in D.objects:
        if 'nlg_part' not in o.keys() or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world
        for v in m.vertices:
            q = mw @ v.co
            if q.y < 2.40 or q.y > 3.20: continue
            k = round(int(q.y / 0.02) * 0.02, 2)
            b = bins.setdefault(k, [-9, None, 9, -9])
            if q.z > b[0]: b[0] = round(q.z, 4); b[1] = o.name
            b[2] = min(b[2], round(q.x, 3)); b[3] = max(b[3], round(q.x, 3))
        oe.to_mesh_clear()
    out[tag] = sorted(bins.items())
g['nlg_pose'](98.0, 0.0, 0.0); env('up')
g['nlg_pose'](0.0, 1.0, 0.0); env('down')
# bay structure roof profile (max z per y bin, |x|<0.40)
dg = bpy.context.evaluated_depsgraph_get(); roof = {}
for nm in ('NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing', 'CKPT_NLGHump', 'CKPT_Floor', 'CKPT_FootwellFwd'):
    o = D.objects.get(nm)
    if not o: continue
    mw = o.matrix_world; r = {}
    for v in o.data.vertices:
        q = mw @ v.co
        if q.y < 2.40 or q.y > 3.20 or abs(q.x) > 0.80: continue
        k = round(int(q.y / 0.02) * 0.02, 2); r[k] = max(r.get(k, -9), round(q.z, 4))
    roof[nm] = sorted(r.items())
out['struct'] = roof
json.dump(out, open(r"C:\dev\do328jet\blender\tools\ck\v090\_ped_gearchk.json", 'w'), indent=0)
