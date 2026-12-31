# multi-hit ray picks (all layers along each ray) at given pixels of the v128 review cameras (background on a candidate)
import bpy, sys, json, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
V = {'junc': ((0.52, 3.80, 3.00), (0.70, 3.50, 2.88), 40), 'fo_junc': ((-0.52, 3.80, 3.00), (-0.70, 3.50, 2.88), 40),
     'capt': ((0.466, 4.15, 3.163), (0.70, 3.47, 2.92), 50), 'fo': ((-0.466, 4.15, 3.163), (-0.70, 3.47, 2.92), 50)}
PIX = [('capt', x, y) for y in (150, 300, 450) for x in (362, 372, 385, 398, 410, 425)] + [('capt', 415, 520), ('capt', 425, 540), ('capt', 435, 525)]
for o in bpy.data.objects:
    if 'EFB' in o.name.upper(): o.hide_render = True; o.hide_set(True)
dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; out = []
for k, px, py in PIX:
    e, t, fov = V[k]; e = Vector(e); t = Vector(t); q = (t - e).to_track_quat('-Z', 'Y')
    th = math.tan(math.radians(fov) / 2); xn = ((px + 0.5) / 1400 * 2 - 1) * th; yn = (1 - (py + 0.5) / 900 * 2) * th * 900 / 1400
    d = q @ Vector((xn, yn, -1)); d.normalize(); o = e.copy(); hits = []
    for _ in range(6):
        hit, loc, nor, idx, ob, mw = sc.ray_cast(dg, o, d)
        if not hit: break
        mat = None
        try:
            ev = ob.evaluated_get(dg); me = ev.data; mi = me.polygons[idx].material_index; mat = me.materials[mi].name if me.materials and me.materials[mi] else None
        except Exception: pass
        hits.append({'obj': ob.name, 'mat': mat, 'loc': [round(x, 4) for x in loc], 'facing': round(float(nor.dot(-d)), 2), 'hide_render': ob.hide_render})
        o = loc + d * 1e-4
    out.append({'view': k, 'px': [px, py], 'hits': hits})
json.dump(out, open(OUT, 'w'), indent=1)
