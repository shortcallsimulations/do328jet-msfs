# s3 squawk 3a: "slight gap in the geometry" at the cargo (baggage) door opening.  Read-only scan of the main (never saved):
#   blender -b <main.blend> --python cargo_gap_scan.py -- <out.npz> <report.json>
# Frames 0 (door closed) and 100 (open).  From 18 outside eye points (BL 3 / 5 m, STA 15.0 / 15.8 / 16.6, WL 1.2 / 2.2 / 3.4) rays are cast
# through a grid on the plane BL 1.0 covering the opening (STA 15.20-16.40, WL 1.50-3.50, 8 mm); each ray's first hit is classified by
# object + material + whether the face is seen from its back.  Seen-through slots show up as thin bands of hits on objects / back faces
# that should be hidden (structure behind the lining, the skin's inside, nothing = sky through the far side).
import bpy, sys, json, numpy as np, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
sc = bpy.context.scene
# what the sim draws: no hide_render objects / render-hidden collections, no cutters / references / collision, no environment occluder
hidcol = {c.name for c in bpy.data.collections if c.hide_render}
def excluded(o):
    if o.type != 'MESH' or o.hide_render: return True
    if o.name.startswith(('COLLISION_', 'REF_', 'CUT_', 'CUTC_')) or o.name == 'INT_EnvOccluder': return True
    return any(c.name in hidcol for c in o.users_collection)
for c in bpy.data.collections: c.hide_viewport = False
for o in bpy.data.objects:
    ex = excluded(o); o.hide_viewport = ex
    try: o.hide_set(ex)
    except Exception: pass
YS = np.arange(15.20, 16.40, 0.008); ZS = np.arange(1.50, 3.50, 0.008)
EYES = [(x, y, z) for x in (3.0, 5.0) for y in (15.0, 15.8, 16.6) for z in (1.2, 2.2, 3.4)]
classes = {}; R = {'t0': time.strftime('%H:%M:%S'), 'grid': [len(YS), len(ZS)], 'eyes': EYES, 'frames': {}}
arrs = {}
for fr in (0, 100):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    for ei, e in enumerate(EYES):
        E = Vector(e); g = np.zeros((len(ZS), len(YS)), np.uint16); dist = np.zeros((len(ZS), len(YS)), np.float32)
        for iz, z in enumerate(ZS):
            for iy, y in enumerate(YS):
                d = (Vector((1.0, y, z)) - E).normalized()
                ok, loc, nrm, idx, ob, M = sc.ray_cast(dg, E, d, distance=30.0)
                if not ok: key = ('<nothing>', '', 0)
                else:
                    mat = ''
                    try:
                        me = ob.data
                        if ob.type == 'MESH' and idx < len(me.polygons) and me.materials:
                            mm = me.materials[me.polygons[idx].material_index]; mat = mm.name if mm else ''
                    except Exception: pass
                    key = (ob.name, mat, 1 if nrm.dot(d) > 0 else 0)
                if key not in classes: classes[key] = len(classes)
                g[iz, iy] = classes[key]; dist[iz, iy] = (loc - E).length if ok else -1
        arrs['f%d_e%d' % (fr, ei)] = g; arrs['d%d_e%d' % (fr, ei)] = dist
    R['frames'][fr] = 'done ' + time.strftime('%H:%M:%S')
np.savez_compressed(OUT, YS=YS, ZS=ZS, **arrs)
R['classes'] = [[k[0], k[1], k[2], v] for k, v in classes.items()]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(REP, 'w'), indent=1); print('CARGO_SCAN_DONE', len(classes))
