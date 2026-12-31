# background, nothing saved: NLG gear-up envelope vs the bay roof and the cockpit floor, per 0.1 m STA bin (|BL| <= 0.36).
#   blender -b <main> --python _nlg_clear.py -- <out.json>
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]
g = {'__name__': '__nlg__'}; p = r"C:\dev\do328jet\blender\nlg_pose.py"; exec(compile(open(p, encoding='utf-8').read(), p, 'exec'), g)
R = {'pose': g['nlg_pose'](98.0, 0.0, 0.0)}
dg = bpy.context.evaluated_depsgraph_get()
def bins(objs, key):
    B = {}
    for o in objs:
        if o.type != 'MESH': continue
        oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world
        for v in m.vertices:
            q = mw @ v.co
            if abs(q.x) > 0.36 or not (2.0 <= q.y <= 3.9): continue
            b = round(int(q.y * 10) / 10.0, 1); cur = B.get(b)
            B[b] = q.z if cur is None else (max(cur, q.z) if key == 'max' else min(cur, q.z))
        oe.to_mesh_clear()
    return {str(k): round(v, 4) for k, v in sorted(B.items())}
gear = [o for o in bpy.data.objects if 'nlg_part' in o.keys()]
R['gear_up_max_z'] = bins(gear, 'max')
for nm in ('NLG_Bay', 'NLG_BayFittings', 'NLG_BayPlumbing'):
    o = bpy.data.objects.get(nm)
    if o: R[nm + '_min_z'] = bins([o], 'min'); R[nm + '_max_z'] = bins([o], 'max')
for nm in ('CKPT_NLGHump', 'CKPT_Floor', 'CKPT_FloorAft'):
    o = bpy.data.objects.get(nm)
    if o: R[nm + '_min_z'] = bins([o], 'min'); R[nm + '_max_z'] = bins([o], 'max')
R['gear_objs'] = len(gear)
json.dump(R, open(out, 'w'), indent=1)
