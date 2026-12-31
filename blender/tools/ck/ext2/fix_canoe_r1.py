"""DO328JET ext2 canoe r1 (2026-10-29, squawk #3 "flap track doesn't show in exterior view like it does in walkaround pics").
Inboard flap-track fairing: WING_FlapCanoeFwd_In_L/R = the fixed front part (no parent), WING_FlapCanoeAft_In_L/R rides on the flap.
Walkaround photo 'fairing flap track' (RH; camera fitted to 5 windows + the service door, rms 9 px; the flap outline lands on the
photo's flap): the joint between the parts is at STA 10.906 / keel WL 3.423 (ours 10.90 / 3.427 - matches), but the fixed part runs
forward to STA 10.39 where it meets the wing, with a straight sloping lower edge (black rubbing strip).  Ours ends at 10.704.
Rebuild of the fixed part only:
  rings every 20 mm from STA 10.40 (tip) to 10.90 (the mating ring, unchanged); each section = the existing 13-vertex section
  (U shape: vertical sides + r 50 mm half-round keel, 100 mm wide, top 30 mm inside the wing) scaled to the local half-width w and
  keel height; keel = straight line from the joint (WL 3.427) to the wing at the tip, rounded over the first ~30 mm at the joint;
  w tapers to the tip (sqrt); the nose closes with a fan; the 10.90 end cap is kept.  UV_TEX re-mapped from the old island
  (stretched along STA; every new face maps inside one old quad - the old UVs are per-quad islands) - the canoe stays in the
  WINGS texture set.  Sharp edges as before (top corners, end cap, nose top).
Usage: blender -b <in.blend> --factory-startup --python fix_canoe.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
S_TIP, S_END, DS, E = 10.40, 10.90, 0.02, 0.06
R = {'mode': MODE, 'sides': {}}
def wing_z(bl, s, skip):
    org = Vector((bl, s, 3.0)); d = Vector((0, 0, 1))
    for _ in range(6):
        ok, loc, nrm, idx, ob, mx = sc.ray_cast(dg, org, d, distance=1.5)
        if not ok: return None, None
        if ob in skip: org = loc + d * 1e-4; continue
        return loc.z, ob.name
    return None, None
def g(u):   # 0 -> 1, rounded start, then straight
    u = min(max(u, 0.0), 1.0); return (math.sqrt(u * u + E * E) - E) / (math.sqrt(1 + E * E) - E)
def build(name, aftname):
    o = bpy.data.objects[name]; me = o.data; mw = o.matrix_world.copy(); iw = mw.inverted()
    co = [mw @ v.co for v in me.vertices]
    ys = [round(p.y, 3) for p in co]; rings = sorted(set(ys)); nr = len(rings)
    ring_idx = {s: sorted(i for i, y in enumerate(ys) if y == s) for s in rings}
    assert all(len(v) == 13 for v in ring_idx.values()), 'ring sizes'
    T = [co[i] for i in ring_idx[rings[-1]]]
    c = T[6].x; zb0 = T[6].z; w0 = abs(T[0].x - c); zt0 = T[0].z; r0 = T[1].z - zb0
    skip = {o, bpy.data.objects[aftname]}
    uvl = me.uv_layers['UV_TEX']
    pos = {i: (rings.index(ys[i]), ring_idx[ys[i]].index(i)) for i in range(len(co))}
    quadUV = {}; nose_uv = []; endcap = []
    for p in me.polygons:
        ks = {pos[v][0] for v in p.vertices}
        cor = {pos[me.loops[li].vertex_index]: tuple(uvl.data[li].uv) for li in p.loop_indices}
        if len(ks) == 2:
            k0 = min(ks); js = sorted({pos[v][1] for v in p.vertices})
            j0 = js[0] if js[1] - js[0] == 1 else js[1]
            quadUV[(k0, j0)] = cor
        elif ks == {nr - 1}: endcap.append([(pos[v][1], tuple(uvl.data[li].uv)) for v, li in zip(p.vertices, p.loop_indices)])
        elif ks == {0}: nose_uv += list(cor.values())
    def old_uv(s_new, j, jo, s_mid):
        # (new STA, vertex j) -> old ring space; the old island is fragmented (per-quad islands), so every corner of a new face is
        # mapped inside ONE old quad - the one under the face centre (s_mid) - bilinear along STA, clamped to that quad
        xm = (s_mid - S_TIP) / (S_END - S_TIP) * (nr - 1); k = min(int(xm), nr - 2)
        x = (s_new - S_TIP) / (S_END - S_TIP) * (nr - 1); f = min(max(x - k, 0.0), 1.0)
        key = min(j, jo) if abs(j - jo) == 1 else max(j, jo)
        q = quadUV.get((k, key))
        if q is None or (k, j) not in q or (k + 1, j) not in q: return None
        return Vector(q[(k, j)]).lerp(Vector(q[(k + 1, j)]), f)
    S = [round(S_TIP + i * DS, 4) for i in range(int(round((S_END - S_TIP) / DS)) + 1)]
    zw = {}; wob = {}
    for s in S: zw[s], wob[s] = wing_z(c, s, skip)
    ztip = zw[S_TIP] - 0.004
    def section(s):
        if s >= S_END - 1e-6: return list(T), zt0, zb0, w0
        zt = zw[s] + 0.03
        zb = zb0 + (ztip - zb0) * g((S_END - s) / (S_END - S_TIP))
        w = w0 * math.sqrt(min(1.0, max(0.02, (s - S_TIP) / (10.75 - S_TIP))))
        r = min(w, max(0.002, 0.5 * (zt - zb)))
        pts = []
        for j, t in enumerate(T):
            x = c + (t.x - c) * (w / w0)
            z = zt if j in (0, 12) else zb + r + (t.z - (zb0 + r0)) * (r / r0)
            pts.append(Vector((x, s, z)))
        return pts, zt, zb, w
    bm = bmesh.new(); uvn = bm.loops.layers.uv.new('UV_TEX')
    ringsV = []; prof = []
    for s in S:
        pts, zt, zb, w = section(s)
        ringsV.append([bm.verts.new(iw @ p) for p in pts]); prof.append((s, round(zb, 4), round(zt, 4), round(w, 4), round(zw[s], 4), wob[s]))
    nf = 0; nouv = 0
    for a in range(len(S) - 1):
        for j in range(13):
            jn = (j + 1) % 13
            f = bm.faces.new([ringsV[a][j], ringsV[a][jn], ringsV[a + 1][jn], ringsV[a + 1][j]]); nf += 1
            sm = 0.5 * (S[a] + S[a + 1])
            for l, (aa, jj, jo) in zip(f.loops, ((a, j, jn), (a, jn, j), (a + 1, jn, j), (a + 1, j, jn))):
                uv = old_uv(S[aa], jj, jo, sm)
                if uv is None: nouv += 1
                else: l[uvn].uv = uv
    tipc = sum((p for p in section(S_TIP)[0]), Vector()) / 13
    apex = bm.verts.new(iw @ Vector((c, S_TIP - 0.006, tipc.z)))
    fan = []
    for j in range(13):
        jn = (j + 1) % 13
        f = bm.faces.new([ringsV[0][jn], ringsV[0][j], apex]); nf += 1; fan.append(f)
        ua = old_uv(S_TIP, jn, j, S_TIP + 1e-4); ub = old_uv(S_TIP, j, jn, S_TIP + 1e-4)   # nose: the old first quad of this edge
        if ua is None or ub is None: nouv += 3; continue
        for l, uv in zip(f.loops, (ua, ub, (ua + ub) / 2)): l[uvn].uv = uv
    capf = []
    for cap in endcap:
        f = bm.faces.new([ringsV[-1][j] for j, _ in cap]); nf += 1; capf.append(f)
        for l, (_, uv) in zip(f.loops, cap): l[uvn].uv = uv
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    # keel faces (lowest, at the joint) must face down; top faces (inside the wing) up
    kf = [f for f in bm.faces if (mw @ f.calc_center_median()).z < zb0 + 0.01]
    keel_nz = sum((mw.to_3x3() @ f.normal).z for f in kf)
    flipped = False
    if keel_nz > 0: bmesh.ops.reverse_faces(bm, faces=list(bm.faces)); bm.normal_update(); flipped = True
    for f in bm.faces: f.smooth = f not in capf
    # sharp edges as the old mesh: the top corner lines (j 0 and 12), the end cap rim, the nose top
    sharp = set()
    def E2(a, b):
        e = bm.edges.get((a, b)); return e
    for a in range(len(S) - 1):
        for j in (0, 12): sharp.add(E2(ringsV[a][j], ringsV[a + 1][j]))
    for j in range(13): sharp.add(E2(ringsV[-1][j], ringsV[-1][(j + 1) % 13]))
    for (p, q) in ((0, 1), (11, 12), (12, 0)): sharp.add(E2(ringsV[0][p], ringsV[0][q]))
    for j in (0, 12): sharp.add(E2(ringsV[0][j], apex))
    sharp.discard(None)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    # overlap with other visible meshes near the canoe (the top 30 mm inside the wing is expected)
    tris = [[(mw @ l.vert.co) for l in t] for t in [lt for lt in bm.calc_loop_triangles()]]
    vb = [v for t in tris for v in t]
    Tb = BVHTree.FromPolygons(vb, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))])
    lo = Vector((min(v.x for v in vb), min(v.y for v in vb), min(v.z for v in vb))); hi = Vector((max(v.x for v in vb), max(v.y for v in vb), max(v.z for v in vb)))
    ov = {}
    for ob in sc.objects:
        if ob.type != 'MESH' or ob in skip or ob.hide_render or ob.name.startswith(('CUT', 'BAKE_', 'REF_', 'BP_', 'LIVE_', 'INT_')): continue
        bb = [ob.matrix_world @ Vector(x) for x in ob.bound_box]
        if any(max(p[i] for p in bb) < lo[i] - 0.01 or min(p[i] for p in bb) > hi[i] + 0.01 for i in range(3)): continue
        oe = ob.evaluated_get(dg); m = oe.to_mesh(); m.calc_loop_triangles()
        P = [ob.matrix_world @ v.co for v in m.vertices]; F = [tuple(t.vertices) for t in m.loop_triangles]; oe.to_mesh_clear()
        if not F: continue
        pairs = Tb.overlap(BVHTree.FromPolygons(P, F))
        if pairs:
            zs = [min(v.z for v in tris[i]) for i, _ in pairs]
            # how far below the wing do the overlapping canoe tris reach?
            ov[ob.name] = {'pairs': len(pairs), 'canoe_tri_min_z': round(min(zs), 4), 'sta': [round(min(min(v.y for v in tris[i]) for i, _ in pairs), 3), round(max(max(v.y for v in tris[i]) for i, _ in pairs), 3)]}
    for e in bm.edges: e.smooth = e not in sharp
    if MODE == 'save':
        bm.to_mesh(me); me.update()
    nsh = len(sharp)
    bm.free()
    return {'rings': len(S), 'faces': nf, 'verts': 13 * len(S) + 1, 'flipped_after_recalc': flipped, 'keel_nz_sum': round(keel_nz, 3), 'nonmanifold': nonman,
            'uv_missing_loops': nouv, 'sharp_edges': nsh, 'profile_sta_zb_zt_w_wing': prof[::2] + [prof[-1]], 'tip_wing_z': zw[S_TIP],
            'old': {'rings': nr, 'sta': [rings[0], rings[-1]], 'quads_mapped': len(quadUV), 'endcap_faces': len(endcap)}, 'overlaps': ov}
for side in ('R', 'L'):
    R['sides'][side] = build('WING_FlapCanoeFwd_In_' + side, 'WING_FlapCanoeAft_In_' + side)
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
