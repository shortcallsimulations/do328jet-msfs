# DO328JET v1.30 step B - glareshield to the D-CIRJ pano (FGP corners + lip line, rms 11 px): relative to the step-A panel the glareshield
# group sits 2.5 cm forward / 4.3 cm higher (the author 2026-10-26: "fix to make as accurate as possible").  Moves INT_Glareshield (all),
# CKPT_Glareshield, CKPT_GS_Soffit, GS_FloodLens_Lit by (0, DY, DZ); stretches the CKPT_Panel top edge (world WL > 2.795) up by DZ so the
# panel face meets the raised soffit.  Tag ['v130_regB'].  GSEnd3 / GSCloseout (lining junction) are left for the junction rebuild.
#   blender -b <step-A.blend> --factory-startup --python _v130_regB.py -- <out.blend> <report.json>
import bpy, sys, json
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
DY, DZ = -0.025, 0.043
D = bpy.data; R = {'moved': [], 'panel_verts': 0}
if any(o.get('v130_regB') is not None for o in D.objects): raise RuntimeError('step B already applied')
S = {o.name for o in D.collections['INT_Glareshield'].all_objects} | {'CKPT_Glareshield', 'CKPT_GS_Soffit', 'GS_FloodLens_Lit'}
t = Vector((0, DY, DZ))
for n in sorted(S):
    o = D.objects.get(n)
    if o is None: continue
    p = o.parent; anc = False
    while p is not None:
        if p.name in S: anc = True; break
        p = p.parent
    if not anc: o.matrix_world = Matrix.Translation(t) @ o.matrix_world; R['moved'].append(n)
    o['v130_regB'] = [0.0, DY, DZ]
bpy.context.view_layer.update()
o = D.objects['CKPT_Panel']; me = o.data
if me.users > 1: o.data = me = me.copy()
M = o.matrix_world; dl = M.inverted().to_3x3() @ Vector((0, 0, DZ)); k = 0
for v in me.vertices:
    if (M @ v.co).z > 2.795: v.co += dl; k += 1
me.update(); o['v130_regB_stretch'] = DZ; R['panel_verts'] = k
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
R['n'] = len(R['moved']); json.dump(R, open(REP, 'w'), indent=0); print('V130REGB', R['n'], k)
