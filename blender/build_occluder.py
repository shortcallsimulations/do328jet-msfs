# DO328JET - cockpit / cabin ENVIRONMENT OCCLUDER (v0.18, 2026-10-07)
# A closed low-poly shell just inside the fuselage skin, from the FR1 bulkhead to the aft end of the cabin.  The exporter
# (msfs_export.py) gives its material M_EnvOccluder the glTF extension ASOBO_material_environment_occluder, as in the working 2024
# aircraft checked on the author's machine (CTL FA50 'environtment_occluder', Black Square Starship / Duke 'EnvironmentalOccluder': closed
# meshes of 200-400 triangles around the cabin).  Without it the sim lights the cockpit with the OUTSIDE sky / reflection probe:
# washed-out interior, and black screens reflecting a tan sky (the author, sim test 2026-10-07).
#
# Shape: per station Y, the evaluated FUS_Body is sliced (edge / plane intersections) and turned into r(theta) about the section
# centre; empty theta bins (window and windshield holes) are interpolated in theta, so the shell follows the skin across the
# openings instead of cutting a chord inside it.  Then r -> r - INSET.  Every interior vertex must lie inside: check() reports any
# that do not (station, angle, how far out).
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix

NA = 48                      # points per ring
INSET = 0.006                # m inside the outer skin (cabin lining sits ~2 cm inside)
Y0, Y1 = 2.050, None         # front cap just ahead of the FR1 bulkhead face (2.044-2.046 -> interior starts at 2.06); Y1 = aft end (auto)
NAME = 'INT_EnvOccluder'

def body_edges():
    dg = bpy.context.evaluated_depsgraph_get(); b = bpy.data.objects['FUS_Body']
    me = bpy.data.meshes.new_from_object(b.evaluated_get(dg), depsgraph=dg); me.transform(b.matrix_world)
    V = np.array([v.co[:] for v in me.vertices]); E = np.array([e.vertices[:] for e in me.edges]); bpy.data.meshes.remove(me)
    return V[E[:, 0]], V[E[:, 1]]

def ring(A, B, y):
    y = y + 0.00071                                       # off any vertex ring of the body (an edge ending ON the plane is missed)
    s = (A[:, 1] - y) * (B[:, 1] - y); m = s < 0
    if m.sum() < 12: return None
    t = (y - A[m, 1]) / (B[m, 1] - A[m, 1]); P = A[m] + (B[m] - A[m]) * t[:, None]
    zc = 0.5 * (P[:, 2].min() + P[:, 2].max())
    th = np.arctan2(P[:, 2] - zc, P[:, 0]); r = np.hypot(P[:, 0], P[:, 2] - zc)
    k = np.floor((th + math.pi) / (2 * math.pi) * NA).astype(int) % NA
    R = np.full(NA, np.nan)
    for i in range(NA):
        if np.any(k == i): R[i] = r[k == i].max()
    good = ~np.isnan(R)
    if good.sum() < NA // 3: return None
    med = np.median(R[good]); good &= ~(R < 0.75 * med)    # bins holding only inner structure (no skin there: a cut-out) -> holes
    R[~good] = np.nan
    idx = np.arange(NA); gi = idx[good]
    R = np.interp(idx, np.concatenate([gi - NA, gi, gi + NA]), np.tile(R[good], 3))
    # symmetric (the body is): average each bin with its mirror (theta -> pi - theta)
    mir = (NA // 2 - 1 - idx) % NA
    R = np.maximum(R, R[mir])
    thc = -math.pi + (idx + 0.5) * 2 * math.pi / NA
    return zc, thc, R

def interior_points():
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for cn in ('INT_Cabin', 'INT_Cockpit'):
        c = bpy.data.collections.get(cn)
        if not c: continue
        for o in c.all_objects:
            if o.type != 'MESH' or o.hide_render or o.name == NAME or o.name.startswith(('CUT', 'BAKE_', 'REF_')): continue
            me = o.evaluated_get(dg).data; n = len(me.vertices)
            if n == 0: continue
            co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
            if n > 4000: co = co[:: max(1, n // 4000)]
            M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
            pts.append(co)
    return np.concatenate(pts)

def stations(A, B):
    ys = list(np.round(np.arange(2.06, 4.70, 0.10), 3)) + list(np.round(np.arange(5.0, 22.0, 0.5), 3))
    out = []
    for y in ys:
        rg = ring(A, B, y)
        if rg is None: break
        out.append((y, rg))
    return out

def build(y_end):
    A, B = body_edges(); S = [(y, rg) for y, rg in stations(A, B) if y <= y_end + 1e-6]
    ys = [y for y, _ in S]
    if ys[-1] < y_end:                                    # last ring exactly at y_end
        S.append((y_end, ring(A, B, y_end)))
    S[0] = (Y0, ring(A, B, 2.06))                         # front cap ring sits ahead of the bulkhead
    verts, faces = [], []
    for y, (zc, th, R) in S:
        for t, r in zip(th, R - INSET):
            verts.append((r * math.cos(t), y, zc + r * math.sin(t)))
    nr = len(S)
    for j in range(nr - 1):
        for i in range(NA):
            a, b = j * NA + i, j * NA + (i + 1) % NA
            faces.append((a, b, b + NA, a + NA))
    cf = len(verts); verts.append((0.0, S[0][0], S[0][1][0])); cb = len(verts); verts.append((0.0, S[-1][0], S[-1][1][0]))
    for i in range(NA):
        faces.append((cf, (i + 1) % NA, i))
        faces.append((cb, (nr - 1) * NA + i, (nr - 1) * NA + (i + 1) % NA))
    me = bpy.data.meshes.get(NAME + '_mesh') or bpy.data.meshes.new(NAME + '_mesh')
    me.clear_geometry(); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.normal_flip()                   # normals point INTO the cabin (FA50 occluder: vertex normals inward)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True             # shared vertices (the shading is never seen)
    o = bpy.data.objects.get(NAME)
    if o is None:
        o = bpy.data.objects.new(NAME, me); bpy.data.collections['INT_Cabin'].objects.link(o)
    o.data = me; o.matrix_world = Matrix.Identity(4)
    mat = bpy.data.materials.get('M_EnvOccluder') or bpy.data.materials.new('M_EnvOccluder')
    mat.diffuse_color = (0.0, 0.8, 0.0, 0.25)
    me.materials.clear(); me.materials.append(mat)
    o.hide_render = False; o.display_type = 'WIRE'; o.hide_select = True; o.hide_set(True)
    o['msfs_env_occluder'] = True
    return o, S

def check(o, S):
    P = interior_points(); out = []
    ys = np.array([y for y, _ in S])
    inside_y = (P[:, 1] >= ys[0]) & (P[:, 1] <= ys[-1])
    beyond = int((~inside_y).sum())
    Q = P[inside_y]
    for (y0, (z0, th, R0)), (y1, (z1, _, R1)) in zip(S[:-1], S[1:]):
        m = (Q[:, 1] >= y0) & (Q[:, 1] <= y1)
        if not m.any(): continue
        q = Q[m]; f = (q[:, 1] - y0) / max(1e-9, y1 - y0)
        zc = z0 + (z1 - z0) * f
        t = np.arctan2(q[:, 2] - zc, q[:, 0]); r = np.hypot(q[:, 0], q[:, 2] - zc)
        tt = np.concatenate([th - 2 * math.pi, th, th + 2 * math.pi])
        Ra = np.interp(t, tt, np.tile(R0 - INSET, 3)); Rb = np.interp(t, tt, np.tile(R1 - INSET, 3))
        lim = np.minimum(Ra, Rb)                         # conservative: the smaller end ring
        d = r - lim
        if d.max() > 0.0:
            i = int(np.argmax(d)); out.append((round(y0, 2), round(float(math.degrees(t[i])), 0), round(float(d[i]), 3), int((d > 0).sum())))
    return {'n_pts': len(P), 'pts_outside_y': beyond, 'y_range': [float(ys[0]), float(ys[-1])], 'violations': out[:40]}

def run(y_end=None):
    A, B = body_edges(); S = stations(A, B)
    if y_end is None: y_end = S[-1][0]
    o, S = build(y_end)
    r = check(o, S); r['rings'] = len(S); r['tris'] = len(o.data.polygons) * 2; r['y_end'] = y_end
    return r
