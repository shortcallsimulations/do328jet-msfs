# glass-region boundary points for a solved camera: for each column, scan down from y_start until the first ray that does not reach glass;
# record (u, v, occluder name, 3D hit).  rows: scan along x from x_start in direction dx until glass ends.
import bpy, math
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
        h, l, n, i, ob, _m = sc.ray_cast(dg, o, d, distance=8)
        if not h: return None, None
        nm = ob.name
        if nm.startswith(SKIP) or 'Lit' in nm or 'Click' in nm or 'Observer' in nm: o = l+d*1e-4; continue
        return nm, l
    return None, None
def col_scan(p, W, H, cols, y0, y1, dy):
    C, ray = make(p, W, H); out = []
    for x in cols:
        prev = None
        for y in range(y0, y1, dy):
            nm, l = first(C, ray(x, y))
            g = bool(nm and nm.startswith('GLASS'))
            if prev is True and not g: out.append([x, y, nm, [round(c, 5) for c in l] if l else None]); break
            prev = g
    return out
def row_scan(p, W, H, rows, x0, x1, dx):
    C, ray = make(p, W, H); out = []
    for y in rows:
        prev = None
        for x in range(x0, x1, dx):
            nm, l = first(C, ray(x, y))
            g = bool(nm and nm.startswith('GLASS'))
            if prev is True and not g: out.append([x, y, nm, [round(c, 5) for c in l] if l else None]); break
            prev = g
    return out
