# DO328JET NS5 - READ-ONLY radial clearance check on the CURRENT main file (live exec, seconds): for every rendered interior vertex
# (INT_*) in the nose zone where NS5 LOWERS the skin (dr < 0 at its STA / polar angle), cast a ray outward along the section radius;
# the first hit on FUS_Fuselage is the inner wall -> gap now; gap after NS5 = gap + dr.  Also: faces of FUS_Fuselage that NS5 tilts most.
import bpy, bmesh, json, numpy as np, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
FJ = r"C:\dev\do328jet\blender\tools\ck\nd\_ns5_field.json"; OUT = r"C:\dev\do328jet\blender\tools\ck\nd\_nd5_radclr.json"
F = json.load(open(FJ)); FY = np.array(F['Y']); FTH = np.array(F['TH']); FZC = np.array(F['ZC']); FR0 = np.array(F['R0']); FR1 = np.array(F['R1'])
def field(W):
    x = np.abs(W[:, 0]); y = W[:, 1]; z = W[:, 2]
    ok = (y > FY[0]) & (y < FY[-1])
    i = np.clip(np.searchsorted(FY, y)-1, 0, len(FY)-2); t = np.clip((y-FY[i])/(FY[i+1]-FY[i]), 0, 1)
    zc = FZC[i]*(1-t)+FZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
    j = np.clip(np.searchsorted(FTH, th)-1, 0, len(FTH)-2); u = np.clip((th-FTH[j])/(FTH[j+1]-FTH[j]), 0, 1)
    def bil(A): return (A[i, j]*(1-u)+A[i, j+1]*u)*(1-t)+(A[i+1, j]*(1-u)+A[i+1, j+1]*u)*t
    r0 = bil(FR0); dr = np.where(ok, bil(FR1)-r0, 0.0)
    return dr, th, zc
dg = bpy.context.evaluated_depsgraph_get()
o = bpy.data.objects['FUS_Fuselage']; oe = o.evaluated_get(dg); me = oe.to_mesh()
bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); oe.to_mesh_clear(); bvh = BVHTree.FromBMesh(bm)
res = []; nchk = 0
for c in [c for c in bpy.data.collections if c.name.startswith('INT_')]:
    for ob in c.all_objects:
        if ob.type != 'MESH' or ob.hide_render: continue
        bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
        if max(v.y for v in bb) < 2.1 or min(v.y for v in bb) > 3.75 or max(v.z for v in bb) < 2.3: continue
        oe = ob.evaluated_get(dg); m2 = oe.to_mesh(); n = len(m2.vertices)
        if n == 0: oe.to_mesh_clear(); continue
        co = np.empty(n*3); m2.vertices.foreach_get('co', co); oe.to_mesh_clear(); co = co.reshape(-1, 3)
        M = np.array(ob.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]
        dr, th, zc = field(W); sel = dr < -1e-4
        for p, d, a, z0 in zip(W[sel], dr[sel], th[sel], zc[sel]):
            e = Vector((math.copysign(math.sin(a), p[0]), 0, math.cos(a))); nchk += 1
            h = bvh.ray_cast(Vector(p), e, 0.25)
            if h[0] is None: continue
            g = (h[0]-Vector(p)).length
            if g + d < 0.004: res.append((round((g+d)*1000, 2), round(g*1000, 2), round(d*1000, 2), ob.name, [round(float(v), 3) for v in p]))
res.sort()
# faces most tilted by the field (outer skin only, |dr| > 0)
me2 = o.data; co = np.empty(len(me2.vertices)*3); me2.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
M = np.array(o.matrix_world); W = co @ M[:3, :3].T + M[:3, 3]; dr, th, zc = field(W)
E = np.stack([np.sign(W[:, 0])*np.sin(th), np.zeros_like(th), np.cos(th)], 1); W2 = W + dr[:, None]*E
tilt = []
for f in me2.polygons:
    vi = list(f.vertices)
    if np.abs(dr[vi]).max() < 1e-5: continue
    a0 = np.cross(W[vi[1]]-W[vi[0]], W[vi[2]]-W[vi[0]]); a1 = np.cross(W2[vi[1]]-W2[vi[0]], W2[vi[2]]-W2[vi[0]])
    if np.linalg.norm(a0) < 1e-12 or np.linalg.norm(a1) < 1e-12: continue
    c_ = float(a0 @ a1/np.linalg.norm(a0)/np.linalg.norm(a1)); tilt.append((math.degrees(math.acos(max(-1, min(1, c_)))), f.index, [round(float(v), 3) for v in W[vi].mean(0)], round(float(np.linalg.norm(a0))*1e6, 1)))
tilt.sort(reverse=True)
bm.free()
json.dump({'checked': nchk, 'gap_after_lt4mm': res[:40], 'n_lt4mm': len(res), 'n_lt0': sum(1 for r in res if r[0] < 0),
           'tilt_top': tilt[:25], 'n_tilt_gt3deg': sum(1 for t in tilt if t[0] > 3), 'n_faces_changed': len(tilt)}, open(OUT, 'w'), indent=1)
RESULT = {'checked': nchk, 'n_lt4mm': len(res), 'n_lt0': sum(1 for r in res if r[0] < 0), 'tilt_max': tilt[0][:3] if tilt else None,
          'n_tilt_gt3deg': sum(1 for t in tilt if t[0] > 3)}
