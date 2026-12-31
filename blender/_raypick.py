# DO328JET - photo pixel -> model surface: cast camera rays (R rows x right / y down / z fwd, C, f px, pp) into the evaluated scene.
# exec() with PICK = {'R','C','f','pp', 'px': [[x, y, label], ...]}; result in RAYPICK (list of dicts).  Glass / cutters / refs skipped.
import bpy
from mathutils import Vector
def _pick(P):
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene; R = P['R']; C = Vector(P['C']); out = []
    X = Vector(R[0]); Y = Vector(R[1]); Z = Vector(R[2])
    for x, y, lab in P['px']:
        d = (X*((x-P['pp'][0])/P['f'])+Y*((y-P['pp'][1])/P['f'])+Z).normalized(); o = C.copy(); hit = None
        for _ in range(40):
            h, loc, nrm, fi, ob, M = sc.ray_cast(dg, o, d, distance=5.0)
            if not h: break
            if ob.name.startswith(('GLASS', 'CUT', 'REF_', 'BAKE_', 'BP_', 'INT_EnvOccluder')+tuple(P.get('skip', ()))) or 'Glass' in ob.name or ob.hide_render:
                o = loc+d*1e-4; continue
            hit = dict(lab=lab, ob=ob.name, p=[round(c, 4) for c in loc], n=[round(c, 3) for c in nrm]); break
        out.append(hit or dict(lab=lab, ob=None))
    return out
RAYPICK = _pick(PICK)
