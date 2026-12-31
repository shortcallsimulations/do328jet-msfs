# per-column hit segments for a solved camera (geo.Cam convention, k1 radial), live Blender scene
import bpy, math, json
from mathutils import Vector
def make(p, W, H):
    def axes(yaw, pitch, roll):
        F = Vector((math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)))
        R0 = F.cross(Vector((0, 0, 1))).normalized(); U0 = R0.cross(F)
        return F, math.cos(roll)*R0+math.sin(roll)*U0, -math.sin(roll)*R0+math.cos(roll)*U0
    F, Rv, U = axes(*p[3:6]); f = p[6]; k1 = p[9]; C = Vector(p[0:3])
    def ray(u, v):
        xd = (u-W/2-p[7])/f; yd = (v-H/2-p[8])/f; xn, yn = xd, yd
        for _ in range(20):
            s = 1+k1*(xn*xn+yn*yn); xn, yn = xd/s, yd/s
        return (F+xn*Rv-yn*U).normalized()
    return C, ray
SKIP = ('BAKE_', 'CUT', 'REF_', 'BP_')
def first(C, d):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); o = C.copy()
    for _ in range(12):
        h, l, n, i, ob, _m = sc.ray_cast(dg, o, d, distance=6)
        if not h: return None, None
        nm = ob.name
        if nm.startswith(SKIP) or 'Lit' in nm or 'Click' in nm: o = l+d*1e-4; continue
        return nm, l
    return None, None
def segs(p, W, H, cols, y0, y1, step=1):
    C, ray = make(p, W, H); out = {}
    for x in cols:
        s = []; last = '#'
        for y in range(y0, y1, step):
            nm, l = first(C, ray(x, y))
            if nm != last: s.append([y, nm, [round(c, 4) for c in l] if l else None]); last = nm
        out[x] = s
    return out
