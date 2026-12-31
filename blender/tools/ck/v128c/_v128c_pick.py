# ray-pick objects at given pixels of the v128 review cameras (background on a candidate)
import bpy, sys, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
V = {'junc': ((0.52, 3.80, 3.00), (0.70, 3.50, 2.88), 40), 'fo_junc': ((-0.52, 3.80, 3.00), (-0.70, 3.50, 2.88), 40), 'capt': ((0.466, 4.15, 3.163), (0.70, 3.47, 2.92), 50)}
PIX = [('junc', 284, 730), ('junc', 290, 720), ('fo_junc', 1034, 546), ('fo_junc', 1040, 540), ('capt', 520, 590)]
for o in bpy.data.objects:
    if 'EFB' in o.name.upper(): o.hide_render = True; o.hide_set(True)
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; out = []
for k, px, py in PIX:
    e, t, fov = V[k]; e = Vector(e); t = Vector(t); q = (t - e).to_track_quat('-Z', 'Y')
    th = math.tan(math.radians(fov) / 2); xn = ((px + 0.5) / 1400 * 2 - 1) * th; yn = (1 - (py + 0.5) / 900 * 2) * th * 900 / 1400
    d = q @ Vector((xn, yn, -1)); d.normalize()
    hit, loc, nor, idx, ob, mw = sc.ray_cast(dg, e, d)
    out.append({'view': k, 'px': [px, py], 'hit': hit, 'obj': ob.name if ob else None, 'loc': [round(x, 4) for x in loc] if hit else None, 'face': idx})
json.dump(out, open(OUT, 'w'), indent=1)
