# READ-ONLY probe: did the r6 edits change the SHADING (corner normals) of faces they did not reshape?  For each edited object, faces
# present in both files (same vertex positions) are matched and their corner normals compared.  Opens <a>, records, opens <b>, compares.
#   blender -b --python r6_nprobe.py -- <before.blend> <after.blend> <out.json>
import bpy, sys, json, math
a = sys.argv[sys.argv.index('--') + 1:]; A, B, OUT = a
NAMES = ['FUS_DoorFrameMain_L', 'FUS_DoorSillMain_L', 'FUS_Fuselage', 'FUS_DoorSeals', 'CAB_MainDoorSill', 'CAB_Floor', 'CAB_Liner',
         'DOOR_MainStructure_L', 'DOOR_MainStairs_L', 'DOOR_MainRails_L', 'DOOR_MainStepLights_L']
def rec():
    dg = bpy.context.evaluated_depsgraph_get(); out = {}
    for n in NAMES:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        me = o.evaluated_get(dg).to_mesh(); cn = [c.vector[:] for c in me.corner_normals]; F = {}
        for p in me.polygons:
            vs = [tuple(round(c, 5) for c in me.vertices[v].co) for v in p.vertices]
            F[tuple(sorted(vs))] = {vs[i]: cn[l] for i, l in enumerate(p.loop_indices)}
        out[n] = {'F': F, 'custom': me.has_custom_normals, 'nf': len(me.polygons)}
        o.evaluated_get(dg).to_mesh_clear()
    return out
bpy.ops.wm.open_mainfile(filepath=A); RA = rec()
bpy.ops.wm.open_mainfile(filepath=B); RB = rec()
res = {}
for n in NAMES:
    if n not in RA or n not in RB: res[n] = 'missing'; continue
    FA, FB = RA[n]['F'], RB[n]['F']; common = set(FA) & set(FB); worst = 0.0; bad = 0; where = []
    for k in common:
        for v, na in FA[k].items():
            nb = FB[k].get(v)
            if nb is None: continue
            d = sum(x * y for x, y in zip(na, nb)); d = max(-1.0, min(1.0, d)); ang = math.degrees(math.acos(d))
            if ang > worst: worst = ang
            if ang > 1.0:
                bad += 1
                if len(where) < 12: where.append([round(c, 3) for c in v] + [round(ang, 1)])
    res[n] = {'custom_before': RA[n]['custom'], 'custom_after': RB[n]['custom'], 'faces': [RA[n]['nf'], RB[n]['nf']], 'common_faces': len(common),
              'max_dev_deg': round(worst, 2), 'corners_over_1deg': bad, 'examples_xyz_deg': where}
json.dump(res, open(OUT, 'w'), indent=1); print('NPROBE_DONE')
