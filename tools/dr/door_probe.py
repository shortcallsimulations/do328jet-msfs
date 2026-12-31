# Main door swing probe (read only, background): where the moving door / stairs parts touch the fixed frame / jamb / sill / skin.
#   blender -b <blend> --python door_probe.py -- <out.json> [f0 f1 step]
# Per frame: overlapping triangle pairs per object pair, the world bbox of the overlapping triangles on each side, and the depth:
# the deepest vertex of the moving object behind the fixed surface (signed distance along the fixed face normal, nearest point).
import bpy, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
F0, F1, ST = (int(a[1]), int(a[2]), int(a[3])) if len(a) > 3 else (16, 56, 2)
D = bpy.data; sc = bpy.context.scene; O = D.objects
for o in O:
    if o.name.startswith('DOOR_Main'): continue
    ad = o.animation_data
    if ad is not None: ad.action = None
MOV = [n for n in ('DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainHandle_L', 'DOOR_MainHandleLever_L', 'DOOR_MainStairs_L', 'DOOR_MainFlipStep_L',
                   'DOOR_MainFlipStepUnder_L', 'DOOR_MainStepLights_L', 'DOOR_MainStepRecess_L', 'DOOR_MainRails_L', 'DOOR_MainRailsStowed_L') if n in O]
FIX = [n for n in ('FUS_DoorFrameMain_L', 'FUS_DoorJambMain_L', 'FUS_DoorSillMain_L', 'FUS_Fuselage') if n in O]
def world(o):
    M = o.matrix_world
    if abs(M.to_3x3().determinant()) < 1e-9: return None
    V = [M @ v.co for v in o.data.vertices]; P = [tuple(p.vertices) for p in o.data.polygons]
    return V, P, BVHTree.FromPolygons(V, P)
sc.frame_set(0); FW = {n: world(O[n]) for n in FIX}
R = {'src': D.filepath, 'frames': {}}
for f in range(F0, F1 + 1, ST):
    sc.frame_set(f); fr = {}
    for m in MOV:
        w = world(O[m])
        if w is None: continue
        Vm, Pm, Bm = w
        for n in FIX:
            Vf, Pf, Bf = FW[n]; pairs = Bm.overlap(Bf)
            if not pairs: continue
            mi = {i for i, j in pairs}; fj = {j for i, j in pairs}
            mv = {k for i in mi for k in Pm[i]}
            def bb(V, idx):
                xs = [V[k] for k in idx]; return [[round(min(p[c] for p in xs), 3) for c in range(3)], [round(max(p[c] for p in xs), 3) for c in range(3)]]
            depth = 0.0
            for k in mv:
                loc, nor, idx, dist = Bf.find_nearest(Vm[k])
                if loc is None: continue
                s = (Vm[k] - loc).dot(nor)
                if s < depth: depth = s
            fr['%s|%s' % (m, n)] = {'pairs': len(pairs), 'moving_bbox': bb(Vm, mv), 'fixed_bbox': bb(Vf, {k for j in fj for k in Pf[j]}),
                                    'depth_m': round(depth, 4), 'fixed_faces': sorted(fj)[:12]}
    R['frames'][f] = fr
sc.frame_set(0)
json.dump(R, open(OUT, 'w'), indent=1); print('DOOR_PROBE_DONE')
