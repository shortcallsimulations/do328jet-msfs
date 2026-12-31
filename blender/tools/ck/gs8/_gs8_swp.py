# DO328JET gs8 MOCK (background render only, never saved): angle the glareshield's outer face sections forward by ARGS['psi'] deg about a
# crease on the face plane at |BL| ARGS['u_c'] (direction = up the face).  Face + recessed items rotate fully; the brow deck aft of the face
# ramps out over 5 cm (bead fixed); the underside ramps from the face bottom edge (full) to STA ARGS['y_fix'] (fixed) so the facets narrow.
import bpy, math
from mathutils import Vector, Matrix
psi = math.radians(ARGS.get('psi', 10.0)); UC = ARGS.get('u_c', 0.21); YFIX = ARGS.get('y_fix', 3.16)
O = Vector((0.0, 3.36611, 2.9383)); YF = Vector((0.0, -0.2601, 0.96558)); ZF = Vector((0.0, 0.96558, 0.2601))
def yface(z): return O.y - 0.26937*(z - O.z)
def rot_about(p, side, a):
    piv = Vector((side*UC, O.y, O.z))
    return Matrix.Translation(piv) @ Matrix.Rotation(-side*a, 4, YF) @ Matrix.Translation(-piv)
def weight(p):
    s = (p - O).dot(ZF)
    if s >= -0.004:
        if s <= 0.004: return 1.0
        return max(0.0, 1.0 - (s - 0.004)/0.046)
    if p.z < 2.905:
        yf = yface(p.z); return max(0.0, min(1.0, (p.y - YFIX)/max(1e-6, yf - YFIX)))
    return 0.0
moved = {}
for name in ('CKPT_Glareshield', 'CKPT_GS_Soffit'):
    o = bpy.data.objects.get(name)
    if not o: continue
    mw = o.matrix_world; mi = mw.inverted(); n = 0
    for v in o.data.vertices:
        p = mw @ v.co
        if abs(p.x) <= UC: continue
        side = 1.0 if p.x > 0 else -1.0
        w = weight(p)
        if w <= 0.0: continue
        v.co = mi @ (rot_about(p, side, w*psi) @ p); n += 1
    o.data.update(); moved[name] = n
for name in ('GS_Chrono_L', 'GS_GSCNCL_L', 'GS_MWC_L', 'GS_Chrono_R', 'GS_GSCNCL_R', 'GS_MWC_R'):
    o = bpy.data.objects.get(name)
    if not o: continue
    side = 1.0 if name.endswith('_L') else -1.0
    o.matrix_world = rot_about(o.matrix_world.translation, side, psi) @ o.matrix_world; moved[name] = 'rigid'
RESULT = {'psi': ARGS.get('psi', 10.0), 'u_c': UC, 'moved': moved}
