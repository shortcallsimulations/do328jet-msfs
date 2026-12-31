# DO328JET cockpit rebuild step 2b (2026-10-17) - record of the inline edits done after cr_clip.py (REVIEW, live session only).
# 1) per-object re-clip behind the windshield inner plane (cr_clip.py logic, SMIN per object):
#    CKPT_Glareshield 0.007; CKPT_GSEnd_L/R, CKPT_GSEar_L/R, CKPT_GS_Soffit, CKPT_GSBead_L/R, CKPT_Panel 0.005
# 2) WSFrame stretch: CKPT_WSFrame_L/R stay on the glass; vertices with z - zb(|x|) > 0.012 move up the glass plane by DZ2:
#    z += 0.048, y += 0.048 * 0.6358 / 0.5831 (= 0.0523); tag ['cr_wsf'] = count (308 each).
#    zb(x) = 2.836 + 0.0142 * (|x| - 0.06); windshield inner plane E0 (0.834, 3.479, 2.847), nW (-0.5057, 0.5831, -0.6358), RH mirrored.
import bpy
from mathutils import Vector
DZ2 = 0.048
def zb(ax): return 2.836 + 0.0142 * (ax - 0.06)
R = {}
for n in ('CKPT_WSFrame_L', 'CKPT_WSFrame_R'):
    o = bpy.data.objects[n]
    if o.get('cr_wsf'): R[n] = 'skip'; continue
    me = o.data
    if me.users > 1: o.data = me = me.copy()
    M = o.matrix_world; Mi = M.inverted(); k = 0
    for v in me.vertices:
        P = M @ v.co
        if P.z - zb(abs(P.x)) > 0.012:
            v.co = Mi @ (P + Vector((0, DZ2 * 0.6358 / 0.5831, DZ2))); k += 1
    me.update(); o['cr_wsf'] = k; R[n] = k
result = R
