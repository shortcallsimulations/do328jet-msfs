# DO328JET - exterior pass step 3, OPTION: shade the quad aft skin with today's surface normals (custom split normals on the outer face
# corners), so the coarser quads (30-80 mm on a 0.17-1.1 m section radius) shade like the fine 81-line surface (the APU exhaust frame
# on the cone top showed a faint shading line: vertex normals up to ~6 deg off the true surface there; barrel <= 1.7 deg).
# Review only: makes FUSQ_AftN (copy of FUSQ_Aft) in QUAD_Aft.  Normal = finite differences on FUS_Body's ring grid (signed girth, so
# crown and keel stay symmetric; +-0.05 m along the STA, +-0.02 of the girth = smooth across the 81-point rings); STA > Y_N (the tip under
# the nav light) keeps its own normals.  exec() with optional SRC='FUSQ_Aft', DST='FUSQ_AftN', COLL, Y_FROM (only corners at STA >= Y_FROM;
# default all), REG (STA ranges for the per-region error report).
import bpy, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SRC = globals().get('SRC', 'FUSQ_Aft'); DST = globals().get('DST', 'FUSQ_AftN'); COLL = globals().get('COLL', 'QUAD_Aft')
Y_N = 22.30; DY, DG = 0.05, 0.02
Y_FROM = globals().get('Y_FROM', -1e9); REG = globals().get('REG', [(-1e9, 1e9)])
R = {}
FB = bpy.data.objects['FUS_Body']; M = FB.matrix_world
NR = (len(FB.data.vertices)-2)//81
co = np.array([(M @ v.co)[:] for v in FB.data.vertices[:NR*81]]).reshape(NR, 81, 3)
RY = co[:, 0, 1]; IDX = np.arange(81, dtype=float)
_RC = {}
def rinfo(y):
    key = round(float(y), 7)
    if key not in _RC:
        k = int(np.clip(np.searchsorted(RY, y)-1, 0, NR-2)); t = (y-RY[k])/(RY[k+1]-RY[k]); r = co[k]*(1-t)+co[k+1]*t
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))])
        _RC[key] = (r, s/s[-1], float(s[-1]))
    return _RC[key]
def pt(y, sg, side=1):
    r, sn, L = rinfo(y); u = float(np.interp(sg, sn, IDX)); j = min(int(u), 79); t = u-j; q = r[j]*(1-t)+r[j+1]*t
    return Vector((side*q[0], y, q[2]))
def sig_z(y, z):
    r, sn, L = rinfo(y); u = float(np.interp(-z, -r[:, 2], IDX)); return float(np.interp(u, IDX, sn))
def P(y, g):
    if g > 1: g = -(2-g)
    if g < -1: g = 2+g
    return pt(y, abs(g), 1 if g >= 0 else -1)
def snorm(p):
    y = p.y; s = sig_z(y, p.z); g = s if p.x >= 0 else -s
    y0 = max(y-DY, RY[0]); y1 = min(y+DY, RY[-1])
    ty = P(y1, g)-P(y0, g); ts = P(y, g+DG)-P(y, g-DG)
    n = ts.cross(ty).normalized()
    r = rinfo(y)[0]; rad = Vector((p.x, 0.0, p.z-0.5*(r[0, 2]+r[80, 2])))
    return n if n.dot(rad) > 0 else -n
src = bpy.data.objects[SRC]
old = bpy.data.objects.get(DST)
if old:
    m_ = old.data; bpy.data.objects.remove(old, do_unlink=True)
    if m_.users == 0: bpy.data.meshes.remove(m_)
me = src.data.copy(); me.name = DST; ob = bpy.data.objects.new(DST, me); bpy.data.collections[COLL].objects.link(ob)
ob.matrix_world = src.matrix_world.copy()
part = me.attributes['fq_part'].data
cn = [Vector(c.vector) for c in me.corner_normals]
VN = {}; nset = 0
mw = ob.matrix_world; rot = mw.to_3x3()
for poly in me.polygons:
    if part[poly.index].value != 0: continue
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index; p = mw @ me.vertices[vi].co
        if p.y > Y_N or p.y < Y_FROM: continue
        if vi not in VN: VN[vi] = (rot.inverted() @ snorm(p)).normalized()
        cn[li] = VN[vi]; nset += 1
me.normals_split_custom_set([tuple(c) for c in cn])
# check: shading normal vs FUS_Body's facet normal (same reference as the build check), before / after
VB = [Vector(q) for q in co.reshape(-1, 3)]; F = []
for k in range(NR-1):
    for j in range(80):
        a = k*81+j; F.append((a, a+1, a+82, a+81))
TB = BVHTree.FromPolygons(VB, F)
def err(mesh, obj):
    out = []; ys = []; cnn = mesh.corner_normals; prt = mesh.attributes['fq_part'].data; seen = set()
    for poly in mesh.polygons:
        if prt[poly.index].value != 0: continue
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            if vi in seen: continue
            seen.add(vi); p = obj.matrix_world @ mesh.vertices[vi].co
            if p.y > Y_N: continue
            h = TB.find_nearest(Vector((abs(p.x), p.y, p.z))); n = h[1].copy()
            if p.x < 0: n.x = -n.x
            sn = (rot @ Vector(cnn[li].vector)).normalized()
            if sn.dot(n) < 0: n = -n
            out.append(math.degrees(sn.angle(n))); ys.append(p.y)
    a = np.array(out); yy = np.array(ys); res = {}
    for lo, hi in REG:
        b = a[(yy >= lo) & (yy < hi)]
        if len(b): res['%g-%g' % (lo, hi)] = [round(float(np.percentile(b, 95)), 2), round(float(np.percentile(b, 99)), 2), round(float(b.max()), 2)]
    return res
R.update(obj=DST, corners_set=nset, verts=len(VN), err_before_deg=err(src.data, src), err_after_deg=err(me, ob))
result = R
