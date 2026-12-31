import bpy, sys, json
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
sc = bpy.context.scene
R = {}
for n in ('WING_Flap_R', 'WING_Flap_L'):
    o = bpy.data.objects[n]; ad = o.animation_data; act = ad.action if ad else None
    fr = [int(x) for x in act.frame_range] if act else [0, 0]
    sc.frame_set(0); m0 = o.matrix_world.copy(); inv0 = m0.inverted()
    sgn = -1 if n.endswith('R') else 1
    # local points of the flap's inboard end (frame-0 world -> local)
    P0 = {'lower_1.22_11.10': Vector((1.22 * sgn, 11.10, 3.83)), 'lower_1.22_11.25': Vector((1.22 * sgn, 11.25, 3.83)), 'lower_1.22_10.95': Vector((1.22 * sgn, 10.95, 3.82)),
          'te_1.22': Vector((1.22 * sgn, 11.48, 3.84))}
    L = {k: inv0 @ v for k, v in P0.items()}
    path = {}
    for f in range(fr[0], fr[1] + 1, max(1, (fr[1] - fr[0]) // 20)):
        sc.frame_set(f); mw = o.matrix_world
        path[f] = {k: [round(x, 4) for x in (mw @ v)] for k, v in L.items()}
    R[n] = {'action': act.name if act else None, 'range': fr, 'path': path, 'parent': o.parent.name if o.parent else ''}
sc.frame_set(0)
json.dump(R, open(OUT, 'w'), indent=1)
