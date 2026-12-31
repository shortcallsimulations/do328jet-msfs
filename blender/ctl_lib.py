# DO328JET - control / small-part geometry toolkit (split out of build_overhead.py v2, 2026-10-07).
# exec() AFTER eng_lib.py (needs MB, PALETTE).  Local coordinates in mm, output metres; loops CCW seen from +Z.
# Used by build_overhead.py (overhead v2) and build_glare.py (compass / pillars / glareshield).
import math
from mathutils import Vector, Matrix, Quaternion
mm = 0.001
def xform(V, M): return [tuple(M @ Vector(v)) for v in V]
I4 = Matrix.Identity(4)
def T(x=0.0, y=0.0, z=0.0): return Matrix.Translation((x*mm, y*mm, z*mm))
def rr_loop(hx, hy, r, n=4):
    """rounded rectangle (mm), CCW seen from +Z, 4 corners x (n+1) points"""
    r = max(0.0, min(r, hx-1e-4, hy-1e-4)); pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        cx, cy = sx*(hx-r), sy*(hy-r)
        for k in range(n+1): t = math.radians(a0+90*k/n); pts.append((cx+r*math.cos(t), cy+r*math.sin(t)))
    return pts
def circ(r, n=24, c=(0.0, 0.0), ph=0.0): return [(c[0]+r*math.cos(ph+2*math.pi*k/n), c[1]+r*math.sin(ph+2*math.pi*k/n)) for k in range(n)]
def ell(ax, ay, n=24): return [(ax*math.cos(2*math.pi*k/n), ay*math.sin(2*math.pi*k/n)) for k in range(n)]
def offset(loop, d):
    """offset a closed CCW loop by d (mm, + = outward) along mitred vertex normals"""
    n = len(loop); out = []
    for i in range(n):
        p0, p1, p2 = Vector(loop[i-1]), Vector(loop[i]), Vector(loop[(i+1) % n])
        e1 = (p1-p0); e2 = (p2-p1)
        n1 = Vector((e1.y, -e1.x)).normalized() if e1.length > 1e-9 else None
        n2 = Vector((e2.y, -e2.x)).normalized() if e2.length > 1e-9 else None
        nv = (n1 or n2)+(n2 or n1); nv = nv.normalized() if nv.length > 1e-9 else (n1 or Vector((1, 0)))
        c = max(0.35, nv.dot(n1 or nv)); out.append((p1.x+nv.x*d/c, p1.y+nv.y*d/c))
    return out
def scale_loop(loop, k): return [(x*k, y*k) for x, y in loop]
def hull(pts):
    P_ = sorted(set((round(x, 6), round(y, 6)) for x, y in pts))
    def cr(o, a_, b_): return (a_[0]-o[0])*(b_[1]-o[1])-(a_[1]-o[1])*(b_[0]-o[0])
    lo, up = [], []
    for p in P_:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P_):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]
def resample(loop, n):
    L = [0.0]; m = len(loop)
    for i in range(m): L.append(L[-1]+(Vector(loop[(i+1) % m])-Vector(loop[i])).length)
    out = []; j = 0
    for k in range(n):
        s = L[-1]*k/n
        while L[j+1] < s: j += 1
        t = (s-L[j])/max(1e-12, L[j+1]-L[j]); a_, b_ = Vector(loop[j]), Vector(loop[(j+1) % m])
        out.append(tuple(a_+(b_-a_)*t))
    return out
def loft(rings, cap0=True, cap1=True, mats=None):
    """rings: [(loop_mm, z_mm)] equal point counts, bottom -> top; closed side + optional n-gon caps.
       mats: (side, cap0, cap1) material names -> returns (V, F, M)"""
    n = len(rings[0][0]); V = []; F = []; Mt = []
    sm, m0, m1 = mats if mats else (None, None, None)
    for loop, z in rings: V += [(x*mm, y*mm, z*mm) for x, y in loop]
    for i in range(len(rings)-1):
        for k in range(n): F.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k)); Mt.append(sm)
    if cap0: F.append(tuple(reversed(range(n)))); Mt.append(m0)
    if cap1: F.append(tuple(range((len(rings)-1)*n, len(rings)*n))); Mt.append(m1)
    return V, F, Mt
def ring_loft(seq, mat):
    """closed tube in cross-section: seq [(loop, z)] traversed outer-up, top, inner-down, bottom (all loops CCW)"""
    n = len(seq[0][0]); V = []; F = []
    for loop, z in seq: V += [(x*mm, y*mm, z*mm) for x, y in loop]
    m = len(seq)
    for i in range(m):
        j = (i+1) % m
        for k in range(n): F.append((i*n+k, i*n+(k+1) % n, j*n+(k+1) % n, j*n+k))
    return V, F, [mat]*len(F)
def prism(loop, z0, z1, bev=0.0, nb=2, draft=1.0, mats=('M', 'M', 'M'), bev0=0.0):
    """extruded loop with a rounded (quarter-round) bevel on the top edge; draft scales the top"""
    rings = []
    if bev0 > 0: rings.append((offset(loop, -bev0), z0)); rings.append((loop, z0+bev0))
    else: rings.append((loop, z0))
    top = scale_loop(loop, draft)
    if bev > 0:
        rings.append((top, z1-bev))
        for k in range(1, nb+1):
            t = math.pi/2*k/nb; rings.append((offset(top, -bev*(1-math.cos(t))), z1-bev+bev*math.sin(t)))
    else: rings.append((top, z1))
    return loft(rings, True, True, mats)
def lathe(prof, n=24, c=(0.0, 0.0), mat='M'):
    """profile [(z, r)] mm from the axis (bottom) to the axis (top); r = 0 points become poles"""
    V = []; F = []; rings = []
    for z, r in prof:
        if r < 1e-6: rings.append([len(V)]); V.append((c[0]*mm, c[1]*mm, z*mm))
        else:
            ids = []
            for k in range(n):
                t = 2*math.pi*k/n; ids.append(len(V)); V.append(((c[0]+r*math.cos(t))*mm, (c[1]+r*math.sin(t))*mm, z*mm))
            rings.append(ids)
    for A, B in zip(rings[:-1], rings[1:]):
        if len(A) == 1 and len(B) == 1: continue
        if len(A) == 1: F += [(A[0], B[k], B[(k+1) % n]) for k in range(n)]
        elif len(B) == 1: F += [(A[k], A[(k+1) % n], B[0]) for k in range(n)]
        else: F += [(A[k], A[(k+1) % n], B[(k+1) % n], B[k]) for k in range(n)]
    return V, F, [mat]*len(F)
def box(x0, x1, y0, y1, z0, z1, mat, r=0.0):
    lp = rr_loop((x1-x0)/2, (y1-y0)/2, r, 2 if r > 0 else 0) if r > 0 else [((x1-x0)/2, (y1-y0)/2), (-(x1-x0)/2, (y1-y0)/2), (-(x1-x0)/2, -(y1-y0)/2), ((x1-x0)/2, -(y1-y0)/2)]
    lp = [(x+(x0+x1)/2, y+(y0+y1)/2) for x, y in lp]
    return loft([(lp, z0), (lp, z1)], True, True, (mat, mat, mat))
def cyl_x(x0, x1, y, z, r, n=12, mat='M'):
    """cylinder along local X (hinge barrels)"""
    V = []; F = []
    for x in (x0, x1):
        for k in range(n): t = 2*math.pi*k/n; V.append((x*mm, (y+r*math.cos(t))*mm, (z+r*math.sin(t))*mm))
    F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]+[tuple(range(n)), tuple(reversed(range(n, 2*n)))]
    return V, F, [mat]*len(F)
def fluted(r0, nfl, depth, n):
    return [((r0*(1-depth*0.5+depth*0.5*math.cos(nfl*2*math.pi*k/n)))*math.cos(2*math.pi*k/n),
             (r0*(1-depth*0.5+depth*0.5*math.cos(nfl*2*math.pi*k/n)))*math.sin(2*math.pi*k/n)) for k in range(n)]
def clip_poly(poly, x0, x1, y0, y1):
    def clip(pl, inside, inter):
        out = []
        for i in range(len(pl)):
            cur, prv = pl[i], pl[i-1]
            if inside(cur):
                if not inside(prv): out.append(inter(prv, cur))
                out.append(cur)
            elif inside(prv): out.append(inter(prv, cur))
        return out
    def ix(xc):
        return lambda p, q: (xc, p[1]+(q[1]-p[1])*(xc-p[0])/(q[0]-p[0]))
    def iy(yc):
        return lambda p, q: (p[0]+(q[0]-p[0])*(yc-p[1])/(q[1]-p[1]), yc)
    pl = poly
    for ins, it in ((lambda p: p[0] >= x0, ix(x0)), (lambda p: p[0] <= x1, ix(x1)), (lambda p: p[1] >= y0, iy(y0)), (lambda p: p[1] <= y1, iy(y1))):
        if not pl: break
        pl = clip(pl, ins, it)
    return pl
class Acc:
    """geometry accumulator in a given frame (world matrix W): add(V, F, M) with V in that frame's local metres"""
    def __init__(s, W, mb=None): s.W = W; s.mb = mb or MB()
    def add(s, VFM, smooth=False):
        V, F, Mt = VFM; s.mb.add(xform(V, s.W), F, list(Mt), smooth=smooth); return s

# v0.22 (2026-10-07): boolean helper for recessed / flush-mounted units (overhead display windows, main panel DU / standby holes)
def bool_cut(mb, cut, coll, name='_BOOLTMP'):
    """MB minus MB (both in world coordinates, closed solids) with the EXACT solver; the faces made by the cutter (the hole walls)
    take the cutter's materials.  Returns a new MB (world coordinates).  An empty cutter returns mb unchanged."""
    if not cut.f: return mb
    a = mb.build(name+'_A', coll, sharp=None); b = cut.build(name+'_B', coll, sharp=None)
    md = a.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = b
    try: md.material_mode = 'TRANSFER'
    except Exception: pass
    b.hide_render = True
    dg = bpy.context.evaluated_depsgraph_get(); ae = a.evaluated_get(dg); me = ae.to_mesh()
    names = [m.name if m else 'M_Blockout' for m in me.materials] or ['M_Blockout']
    out = MB()
    out.add([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons],
            [names[min(p.material_index, len(names)-1)] for p in me.polygons], smooth=False)
    ae.to_mesh_clear()
    for o in (a, b):
        d_ = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if d_ and d_.users == 0: bpy.data.meshes.remove(d_)
    return out
