# object-id map for a solved camera on a pixel grid (live Blender); writes json {names: [...], grid: [[ids...]...]}
import bpy, math, json, sys
from mathutils import Vector
def idmap(p, W, H, x0, x1, y0, y1, step, out):
    def axes(yaw, pitch, roll):
        F = Vector((math.sin(yaw)*math.cos(pitch), math.cos(yaw)*math.cos(pitch), math.sin(pitch)))
        R0 = F.cross(Vector((0, 0, 1))).normalized(); U0 = R0.cross(F)
        return F, math.cos(roll)*R0+math.sin(roll)*U0, -math.sin(roll)*R0+math.cos(roll)*U0
    F, Rv, U = axes(*p[3:6]); f = p[6]; k1 = p[9]; C = Vector(p[0:3])
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    SKIP = ('BAKE_', 'CUT', 'REF_', 'BP_')
    names = {}; grid = []
    for y in range(y0, y1, step):
        row = []
        for x in range(x0, x1, step):
            xd = (x-W/2-p[7])/f; yd = (y-H/2-p[8])/f; xn, yn = xd, yd
            for _ in range(20):
                s = 1+k1*(xn*xn+yn*yn); xn, yn = xd/s, yd/s
            d = (F+xn*Rv-yn*U).normalized(); o = C.copy(); nm = None
            for _ in range(10):
                h, l, n, i, ob, _m = sc.ray_cast(dg, o, d, distance=8)
                if not h: break
                if ob.name.startswith(SKIP) or 'Lit' in ob.name or 'Click' in ob.name or 'Observer' in ob.name: o = l+d*1e-4; continue
                nm = ob.name; break
            row.append(names.setdefault(nm, len(names)))
        grid.append(row)
    json.dump({'names': list(names), 'grid': grid, 'box': [x0, x1, y0, y1, step]}, open(out, 'w'))
    return len(names)
