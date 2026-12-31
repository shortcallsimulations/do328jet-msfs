# survey (background, nothing saved): cockpit floor levels - horizontal (up-facing) faces of floor-like objects by station (y) band
import bpy, sys, json
from collections import defaultdict
out = sys.argv[sys.argv.index('--') + 1]; R = {'objs': {}}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render: continue
    n = o.name; key = any(k in n.lower() for k in ('floor', 'step', 'plat', 'pedal', 'footrest', 'kick', 'riser', 'tread'))
    cs = [o.matrix_world @ __import__('mathutils').Vector(c) for c in o.bound_box]
    lo = [min(c[i] for c in cs) for i in range(3)]; hi = [max(c[i] for c in cs) for i in range(3)]
    if not key and not (hi[2] < 1.95 and lo[1] > 3.2 and hi[1] < 5.6 and (hi[0] - lo[0]) > 0.3): continue
    mw = o.matrix_world; R3 = mw.to_3x3(); bands = defaultdict(lambda: [0.0, 9, -9])
    for p in o.data.polygons:
        nw = (R3 @ p.normal).normalized()
        if nw.z < 0.95: continue
        c = mw @ p.center; b = round(c.y, 1); s = bands[b]; s[0] += p.area; s[1] = min(s[1], c.z); s[2] = max(s[2], c.z)
    R['objs'][n] = {'bb': [[round(x, 3) for x in lo], [round(x, 3) for x in hi]], 'mats': [m.name for m in o.data.materials if m][:4],
                    'up_faces_by_y': {k: [round(v[0], 4), round(v[1], 4), round(v[2], 4)] for k, v in sorted(bands.items()) if v[0] > 1e-4}}
json.dump(R, open(out, 'w'), indent=1)
print('FLOOR_SURVEY_DONE', len(R['objs']))
