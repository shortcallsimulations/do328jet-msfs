# survey (background, nothing saved) for batch C: floor contacts, NLG bay roof, pedestal body / trim profile, strip above the audio panels
import bpy, sys, json
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; R = {'floor_contacts': {}, 'nlg': {}, 'ped': {}, 'top_strip': {}, 'trim_profile': []}
dg = bpy.context.evaluated_depsgraph_get()
def wbb(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    lo, hi = wbb(o)
    if o.name in ('CKPT_Floor',): continue
    # objects standing on the forward floor (bottom 2.150 .. 2.180, STA 2.1 .. 3.805)
    if 2.150 < lo[2] < 2.180 and lo[1] < 3.805 and hi[1] > 2.1:
        mw = o.matrix_world; n = sum(1 for v in o.data.vertices if (mw @ v.co).z < lo[2] + 0.003)
        R['floor_contacts'][o.name] = dict(lo=[round(x, 3) for x in lo], hi=[round(x, 3) for x in hi], low_verts=n, par=o.parent.name if o.parent else '')
    if 'NLG' in o.name.upper() and hi[2] > 1.95 and lo[1] < 4.0 and hi[1] > 2.5:
        R['nlg'][o.name] = dict(lo=[round(x, 3) for x in lo], hi=[round(x, 3) for x in hi], par=o.parent.name if o.parent else '')
    if o.name.startswith(('CKPT_Pedestal', 'CKPT_PED_Body', 'CKPT_PedBody', 'CKPT_PED_Base', 'CKPT_PED_Quad', 'CKPT_PED_TQ')) or (o.name.startswith('CKPT_Ped') and len(o.data.polygons) > 300 and not o.name.startswith('CKPT_PED_')):
        R['ped'][o.name] = dict(lo=[round(x, 3) for x in lo], hi=[round(x, 3) for x in hi], f=len(o.data.polygons), mats=[m.name for m in o.data.materials if m][:6],
                                detail=str(o.get('detail', ''))[:160])
    if abs((lo[0] + hi[0]) / 2) < 0.25 and lo[1] < 3.215 and hi[1] > 3.17 and lo[2] < 2.60 and hi[2] > 2.555 and hi[0] - lo[0] > 0.05:
        R['top_strip'][o.name] = dict(lo=[round(x, 3) for x in lo], hi=[round(x, 3) for x in hi], f=len(o.data.polygons), mats=[m.name for m in o.data.materials if m][:5],
                                      detail=str(o.get('detail', ''))[:160])
# trim profile: per y band, the max z of trim verts at |x| > 0.15 (side rims) and the max z of the body near x = 0
t = bpy.data.objects.get('CKPT_PedestalTrim')
if t:
    mw = t.matrix_world; W = [mw @ v.co for v in t.data.vertices]; bands = {}
    for p in W:
        b = round(p.y, 2); s = bands.setdefault(b, [-9, 9, 0])
        s[0] = max(s[0], p.z); s[1] = min(s[1], p.z); s[2] = max(s[2], abs(p.x))
    R['trim_profile'] = sorted([[k] + [round(x, 4) for x in v] for k, v in bands.items()])
json.dump(R, open(out, 'w'), indent=0)
print('C_SURVEY_DONE')
