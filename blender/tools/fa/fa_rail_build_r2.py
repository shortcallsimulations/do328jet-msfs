# DO328JET FA jump seat reshape r1 + main-door folded handrail r2 (2026-11-16; r2 = rail closer to the stairs, the author: "railing looks like it's too
# far out compared to the pic" - see section B; the author: "Are we happy with the shape of the flight attendant
# jumpseat" + photos IMG_9393 / 9395 / FullSizeRender, "Also need to check the position of the door railing when it's closed" + jet-pano
# 'entrance' screenshot; "Yes build and send both").  Background on the MAIN file, saves a REVIEW COPY (+ <out>.json for _v112_swap.py).
#   blender -b <main.blend> --python fa_rail_build_r2.py -- <out.blend>
# Seat (same footprint, cabin_geom.FA_SEAT; photos = reference only):
#   - CAB_FASeatCushions: back cushion contoured (centre panel + side bolsters, stitched seams, slight crown), headrest thicker (8.5 cm) with a
#     lighter band near the top, shoulder straps re-laid on the new surface (charcoal), rotary buckle moved onto it.
#   - CAB_FASeatPan: padded shell with a D-shaped free end (R 0.11 corners), light shell + rim under a 4.4 cm cushion with rounded edges;
#     same hinge / local frame / envelope (folded: STA 5.13-5.21) so the rail clearance stays; lap belt + buckle draped on the cushion.
#   - M_FACushionDark -> charcoal leather (was near-black); new M_FAStrap (charcoal) replaces M_FAStrapNavy; new M_FABand; seams M_SeatSeam.
# Rail (DOOR_MainRailsStowed_L = the folded rails, door closed; FUSELAGE texture set):
#   - forward tube r2: hugs the step noses from the (unchanged) top fitting, S-bend 4.5 cm inboard WL 2.75-2.62, J into a pivot at WL 2.29
#     (yellow collar M_RailYellow tex_keep + boss), link plate (lightening hole) down to the stair stack's bottom box; old bottom fitting gone.
#     New faces take ONE UV point of the tube's own FUSELAGE island (the tube's painted grey-white) - no new texels.
#   - aft tube unchanged (not visible in the pano - ask for a photo).
import bpy, bmesh, sys, os, json, math, time, hashlib, traceback
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; os.makedirs(os.path.dirname(OUT), exist_ok=True)
D = bpy.data; sc = bpy.context.scene; R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': []}
def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def mat(name, col, rough=0.5, metal=0.0, **props):
    m = D.materials.get(name) or D.materials.new(name)
    m.diffuse_color = col; m.roughness = rough; m.metallic = metal
    for k, v in props.items(): m[k] = v
    return m
def smooth(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
def fp():
    out = {}
    for o in D.objects:
        e = [o.type, tuple(round(x, 5) for r in o.matrix_world for x in r), tuple(s.material.name if s.material else '' for s in o.material_slots)]
        if o.type == 'MESH':
            co = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); e += [len(o.data.vertices), hashlib.md5(np.round(co, 5).tobytes()).hexdigest()]
        out[o.name] = tuple(e)
    return out
def comps(me):
    """connected components -> list of (vert index list, face index list)"""
    par = list(range(len(me.vertices)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for p in me.polygons:
        vs = list(p.vertices)
        for v in vs[1:]:
            ra, rb = find(vs[0]), find(v)
            if ra != rb: par[ra] = rb
    g = {}
    for i in range(len(me.vertices)): g.setdefault(find(i), [[], []])[0].append(i)
    for p in me.polygons: g[find(p.vertices[0])][1].append(p.index)
    return list(g.values())
def world_bvh(o, frame=None):
    if frame is not None: sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world.copy()
    vs = [mw @ v.co for v in me.vertices]; fs = [list(p.vertices) for p in me.polygons]; ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs, epsilon=0.0), vs
try:
    R['base_md5'] = md5f(D.filepath)
    sc.frame_set(0)
    F0 = fp()
    # ----------------------------------------------------------------------------------------- materials
    mLeather = D.materials['M_FACushionDark']; R['leather_was'] = list(mLeather.diffuse_color)
    mLeather.diffuse_color = (0.050, 0.053, 0.058, 1.0); mLeather.roughness = 0.5
    mStrap = mat('M_FAStrap', (0.045, 0.046, 0.050, 1.0), 0.75)
    mBand = mat('M_FABand', (0.26, 0.265, 0.275, 1.0), 0.5)
    mSeam = D.materials['M_SeatSeam']; mMetal = D.materials['M_FAMetal']; mUnit = D.materials['M_FAUnit']
    mYel = mat('M_RailYellow', (0.80, 0.52, 0.01, 1.0), 0.45, tex_keep=1)
    # ----------------------------------------------------------------------------------------- old geometry for the clearance baseline
    CHK = ['CAB_FASeatUnit', 'CAB_FASeatPanel', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_PartitionFwd', 'CAB_PartitionFwdTrim', 'FUS_DoorFrameMain_L',
           'CAB_Floor', 'CAB_MainDoorSill', 'CAB_Liner', 'CAB_FCD_PocketSkin']
    CHK = [n for n in CHK if D.objects.get(n)]
    DOORP = ['DOOR_MainStairs_L', 'DOOR_MainStructure_L', 'DOOR_Main_L', 'DOOR_MainRails_L', 'DOOR_MainFlipStep_L', 'DOOR_MainStepLights_L']
    def rail_clash(frames):
        out = {}
        for f in frames:
            rb, _ = world_bvh(D.objects['DOOR_MainRailsStowed_L'], f)
            row = {}
            for n in CHK:
                ob, _ = world_bvh(D.objects[n]); pr_ = rb.overlap(ob); k = len(pr_)
                if k:
                    row[n] = k
                    if DIAG: R.setdefault('diag', {})['%d|%s' % (f, n)] = sorted({tuple(round(x, 3) for x in D.objects['DOOR_MainRailsStowed_L'].data.polygons[i].center) for i, _ in pr_})[:8]
            out[f] = row
        return out
    FR = list(range(0, 76, 3)); DIAG = False
    R['rail_clash_old'] = rail_clash(FR)
    def seat_clash(frames):
        out = {}
        for f in frames:
            row = {}
            for sn in ('CAB_FASeatCushions', 'CAB_FASeatPan'):
                sb, _ = world_bvh(D.objects[sn], f)
                for n in DOORP + ['DOOR_MainRailsStowed_L']:
                    ob, _ = world_bvh(D.objects[n]); k = len(sb.overlap(ob))
                    if k: row[sn + '|' + n] = k
            out[f] = row
        return out
    FRS = list(range(0, 101, 5))
    R['seat_clash_old'] = seat_clash(FRS)
    sc.frame_set(0)
    def min_dist(a_name, b_name):
        ab, av = world_bvh(D.objects[a_name], 0); bb, bv = world_bvh(D.objects[b_name], 0)
        d = min((bb.find_nearest(v)[3] or 9) for v in av)
        return round(d, 4)
    R['rail_pan_dist_old'] = min_dist('DOOR_MainRailsStowed_L', 'CAB_FASeatPan')
    R['rail_cush_dist_old'] = min_dist('DOOR_MainRailsStowed_L', 'CAB_FASeatCushions')
    # ======================================================================================== A. CAB_FASeatCushions (world = local)
    oc = D.objects['CAB_FASeatCushions']; mec = oc.data
    old = comps(mec)
    def cbbox(c): P = np.array([mec.vertices[i].co[:] for i in c[0]]); return P.min(0), P.max(0)
    buckle = [c for c in old if oc.material_slots[mec.polygons[c[1][0]].material_index].material.name == 'M_FAMetal'][0]
    bk_v = np.array([mec.vertices[i].co[:] for i in buckle[0]]); bk_f = [[buckle[0].index(v) for v in mec.polygons[fi].vertices] for fi in buckle[1]]
    BACK = 5.062
    def cushion(bm, bl0, bl1, z0, z1, depth, crown, edge_r, edge_min, bolster, groove_fn, nu, nv, mi_main, mi_seam, mi_band=None, band_fn=None):
        U = np.linspace(bl0, bl1, nu + 1); V = np.linspace(z0, z1, nv + 1)
        def dep(u, v):
            s = (u - bl0) / (bl1 - bl0); t = (v - z0) / (z1 - z0)
            e = min(u - bl0, bl1 - u, v - z0, z1 - v)
            r = math.sqrt(max(0.0, 1 - (1 - min(e / edge_r, 1.0)) ** 2))
            d = depth + crown * math.sin(math.pi * s) * math.sin(math.pi * t)
            if bolster: d += bolster * (math.sin(math.pi * min(1, s / 0.18)) if s < 0.18 else (math.sin(math.pi * min(1, (1 - s) / 0.18)) if s > 0.82 else 0.0))
            d -= groove_fn(s, t) if groove_fn else 0.0
            return edge_min + (d - edge_min) * r
        F = [[bm.verts.new((u, BACK + dep(u, v), v)) for u in U] for v in V]
        B = [[None] * (nu + 1) for _ in V]
        for j in range(nv + 1):
            for i in range(nu + 1):
                if i in (0, nu) or j in (0, nv): B[j][i] = bm.verts.new((U[i], BACK, V[j]))
        for j in range(nv):
            for i in range(nu):
                f = bm.faces.new((F[j][i], F[j][i + 1], F[j + 1][i + 1], F[j + 1][i]))
                s = (U[i] + U[i + 1]) / 2; t = (V[j] + V[j + 1]) / 2; sn = (s - bl0) / (bl1 - bl0); tn = (t - z0) / (z1 - z0)
                f.material_index = mi_main
                if groove_fn and groove_fn(sn, tn) > 0.0015: f.material_index = mi_seam
                if band_fn and band_fn(sn, tn): f.material_index = mi_band
        ring_f = [F[0][i] for i in range(nu + 1)] + [F[j][nu] for j in range(1, nv + 1)] + [F[nv][i] for i in range(nu - 1, -1, -1)] + [F[j][0] for j in range(nv - 1, 0, -1)]
        ring_b = [B[0][i] for i in range(nu + 1)] + [B[j][nu] for j in range(1, nv + 1)] + [B[nv][i] for i in range(nu - 1, -1, -1)] + [B[j][0] for j in range(nv - 1, 0, -1)]
        n = len(ring_f)
        for k in range(n):
            f = bm.faces.new((ring_f[k], ring_b[k], ring_b[(k + 1) % n], ring_f[(k + 1) % n])); f.material_index = mi_main
        f = bm.faces.new(list(reversed(ring_b))); f.material_index = mi_main
        return dep
    bm = bmesh.new()
    # slots: 0 leather, 1 strap, 2 metal, 3 seam, 4 band
    def g_back(s, t):
        g = 0.004 * (math.exp(-((s - 0.18) / 0.022) ** 2) + math.exp(-((s - 0.82) / 0.022) ** 2))
        if 0.2 < s < 0.8: g += 0.003 * (math.exp(-((t - 0.36) / 0.016) ** 2) + math.exp(-((t - 0.70) / 0.016) ** 2))
        return g
    dep_back = cushion(bm, 0.305, 0.635, 2.21, 2.82, 0.055, 0.006, 0.020, 0.010, 0.020, g_back, 40, 56, 0, 3)
    def g_head(s, t): return 0.003 * (math.exp(-((t - 0.585) / 0.02) ** 2) + math.exp(-((t - 0.815) / 0.02) ** 2))
    dep_head = cushion(bm, 0.34, 0.60, 2.84, 3.10, 0.080, 0.008, 0.030, 0.012, 0.0, g_head, 30, 30, 0, 3, 4, lambda s, t: 0.60 < t < 0.80)   # band 17-40 % from the top (photo)
    # straps on the back cushion (z 2.56 -> 2.84), 2 mm thick, 1.5 mm proud
    for uc in (0.395, 0.5445):
        zs = list(np.arange(2.56, 2.8401, 0.01)); us = (uc - 0.022, uc + 0.022); rows = []
        for z in zs:
            dz = dep_back if z <= 2.82 else (lambda u, v: max(0.010, dep_back(u, 2.82) * (1 - (v - 2.82) / 0.02)))
            fr = [bm.verts.new((u, BACK + dz(u, min(z, 2.8199) if z <= 2.82 else z) + 0.0035, z)) for u in us]
            bk = [bm.verts.new((u, BACK + dz(u, min(z, 2.8199) if z <= 2.82 else z) + 0.0015, z)) for u in us]
            rows.append((fr, bk))
        for k in range(len(rows) - 1):
            (f0, b0), (f1, b1) = rows[k], rows[k + 1]
            for q in ((f0[0], f0[1], f1[1], f1[0]), (b0[1], b0[0], b1[0], b1[1]), (f0[0], f1[0], b1[0], b0[0]), (f0[1], b0[1], b1[1], f1[1])):
                bm.faces.new(q).material_index = 1
        for (fr, bk) in (rows[0], rows[-1]): bm.faces.new((fr[0], fr[1], bk[1], bk[0])).material_index = 1
    # buckle: old geometry moved in STA onto the new surface
    cu, cz = float(bk_v[:, 0].mean()), float(bk_v[:, 2].mean()); shift = (BACK + dep_back(cu, cz) + 0.001) - float(bk_v[:, 1].min()); R['buckle_shift'] = round(shift, 4)
    bv = [bm.verts.new((x, y + shift, z)) for x, y, z in bk_v]
    for f in bk_f: bm.faces.new([bv[i] for i in f]).material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mec.materials.clear()                                      # materials first: Mesh.materials.clear() drops the material indices
    for m in (mLeather, mStrap, mMetal, mSeam, mBand): mec.materials.append(m)
    mec.clear_geometry(); bm.to_mesh(mec); bm.free()
    for p in mec.polygons: p.use_smooth = len(p.vertices) <= 4          # n-gon caps flat (smooth n-gon caps shade dark)
    oc['detail'] = ('r1 2026-11-16 (the author photos): contoured back cushion 0.45-1.06 above the carpet with side bolsters + stitched seams, headrest '
                    '1.08-1.34 (8.5 cm thick, lighter band), charcoal shoulder straps + rotary buckle (stowed). Dimensions ESTIMATED')
    # ======================================================================================== A2. CAB_FASeatPan (local frame: x BL, y along the pan, z up when deployed)
    op = D.objects['CAB_FASeatPan']; mep = op.data; oldp = comps(mep); sl = [s.material.name for s in op.material_slots]
    keep = [c for c in oldp if sl[mep.polygons[c[1][0]].material_index] in ('M_FAStrapNavy', 'M_FAMetal')]
    keep_geo = []
    for c in keep:
        P = np.array([mep.vertices[i].co[:] for i in c[0]]); Fi = [[c[0].index(v) for v in mep.polygons[fi].vertices] for fi in c[1]]
        keep_geo.append((sl[mep.polygons[c[1][0]].material_index], P, Fi))
    def rounded_poly(pts, radii, seg=10):
        out = []; n = len(pts)
        for i in range(n):
            P = np.array(pts[i], float); Q = np.array(pts[i - 1], float); N = np.array(pts[(i + 1) % n], float); r = radii[i]
            u1 = (Q - P) / np.linalg.norm(Q - P); u2 = (N - P) / np.linalg.norm(N - P); ph = math.acos(max(-1, min(1, float(u1 @ u2))))
            t = r / math.tan(ph / 2); T1 = P + u1 * t; T2 = P + u2 * t; bis = (u1 + u2) / np.linalg.norm(u1 + u2); C = P + bis * (r / math.sin(ph / 2))
            a1 = math.atan2(*(T1 - C)[::-1]); a2 = math.atan2(*(T2 - C)[::-1]); da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
            for k in range(seg + 1): ang = a1 + da * k / seg; out.append(C + r * np.array([math.cos(ang), math.sin(ang)]))
        return np.array(out)
    OUTL = rounded_poly([(-0.16, -0.05), (0.09, -0.05), (0.14, 0.19), (0.14, 0.32), (-0.16, 0.32)], [0.03, 0.03, 0.05, 0.11, 0.11], 10)
    if 0.5 * float(np.sum(OUTL[:, 0] * np.roll(OUTL[:, 1], -1) - np.roll(OUTL[:, 0], -1) * OUTL[:, 1])) < 0: OUTL = OUTL[::-1]   # CCW
    def inset(poly, d):
        n = len(poly); out = []
        for i in range(n):
            e1 = poly[i] - poly[i - 1]; e2 = poly[(i + 1) % n] - poly[i]
            n1 = np.array([-e1[1], e1[0]]) / (np.linalg.norm(e1) + 1e-12); n2 = np.array([-e2[1], e2[0]]) / (np.linalg.norm(e2) + 1e-12)
            nn = n1 + n2; nn /= (np.linalg.norm(nn) + 1e-12); c = max(0.3, float(nn @ n1)); out.append(poly[i] + nn * d / c)   # CCW: left normal = inward
        return np.array(out)
    bm = bmesh.new()
    def rings(levels, mi):
        rs = [[bm.verts.new((float(p[0]), float(p[1]), z)) for p in inset(OUTL, ins)] for z, ins in levels]
        for a_, b_ in zip(rs[:-1], rs[1:]):
            n = len(a_)
            for k in range(n): bm.faces.new((a_[k], a_[(k + 1) % n], b_[(k + 1) % n], b_[k])).material_index = mi
        bm.faces.new(list(reversed(rs[0]))).material_index = mi; bm.faces.new(rs[-1]).material_index = mi
    # slots: 0 leather, 1 unit (shell), 2 strap, 3 metal
    rings([(-0.012, 0.006), (-0.0095, 0.0), (0.004, 0.0), (0.0065, 0.0025), (0.0065, 0.006)], 1)                      # shell + rim (folded: aft face STA 5.2085 as before)
    CR = 0.018; CI = 0.007; ZT = 0.050
    lev = [(0.0068, CI + 0.001), (0.0085, CI)] + [(ZT - CR + CR * math.sin(math.radians(th)), CI + CR * (1 - math.cos(math.radians(th)))) for th in range(0, 91, 10)]
    rings(lev, 0)
    # belt + buckle draped onto the rounded cushion top
    E = np.concatenate([OUTL, OUTL[:1]])
    def dist_in(x, y):
        p = np.array([x, y]); d = 9.0
        for k in range(len(E) - 1):
            a0, a1 = E[k], E[k + 1]; t = np.clip(((p - a0) @ (a1 - a0)) / ((a1 - a0) @ (a1 - a0)), 0, 1); d = min(d, float(np.linalg.norm(p - (a0 + t * (a1 - a0)))))
        return d
    def top_h(x, y):
        e = dist_in(x, y) - CI
        if e >= CR: return ZT
        if e <= 0: return ZT - CR
        th = math.acos(1 - e / CR); return ZT - CR + CR * math.sin(th)
    sl_new = {'M_FAStrapNavy': 2, 'M_FAMetal': 3}; R['pan_drape_max'] = 0.0
    for mn, P, Fi in keep_geo:
        vs = []
        for x, y, z in P:
            dz = ZT - top_h(x, y); R['pan_drape_max'] = max(R['pan_drape_max'], round(dz, 4)); vs.append(bm.verts.new((x, y, z - dz)))
        for f in Fi: bm.faces.new([vs[i] for i in f]).material_index = sl_new[mn]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mep.materials.clear()
    for m in (mLeather, mUnit, mStrap, mMetal): mep.materials.append(m)
    mep.clear_geometry(); bm.to_mesh(mep); bm.free()
    for p in mep.polygons: p.use_smooth = len(p.vertices) <= 4
    op['detail'] = ('r1 2026-11-16 (the author photos): folding pan 0.30 x 0.37, padded cushion (4.4 cm, rounded edges) on a light shell with rim, '
                    'D-shaped free end (R 0.11 corners); lap belt + buckle; hinge axis along BL at STA 5.197 / 0.38 above the carpet; deployed top '
                    '0.43 above the carpet; rotation X +90 deg = folded (default, auto-return). ESTIMATED')
    # ======================================================================================== B. DOOR_MainRailsStowed_L forward rail (r2)
    # r2 (the author on the r1 sheet: "railing looks like it's too far out compared to the pic"): the upper rail now HUGS the stair stack's step
    # noses (6 mm clear, steepest line from the unchanged top fitting that still clears the stairs), S-bend 4.5 cm inboard between WL 2.75 and
    # 2.62 (pano: just above the 2nd step light), lower straight to 2.36, J back onto the line at the pivot WL 2.29 (yellow collar + pivot boss),
    # long link plate from the pivot down to the stair stack's bottom box; the old floating bottom fitting of this rail is removed.
    orl = D.objects['DOOR_MainRailsStowed_L']; mer = orl.data; sl = [s_.material.name for s_ in orl.material_slots]
    if any(abs(x - (1.0 if i % 5 == 0 else 0.0)) > 1e-6 for i, x in enumerate([orl.matrix_world[r][c] for r in range(4) for c in range(4)])): R['problems'].append('rail object not identity at frame 0')
    cs = comps(mer)
    tubes = [c for c in cs if sl[mer.polygons[c[1][0]].material_index] == 'M_Chrome']
    fwd = min(tubes, key=lambda c: np.mean([mer.vertices[i].co.y for i in c[0]]))
    P = np.array([mer.vertices[i].co[:] for i in fwd[0]]); C0 = P.mean(0); uu, ss, vt = np.linalg.svd(P - C0); ax = vt[0] * (1 if vt[0][2] > 0 else -1)
    pr = (P - C0) @ ax; bot = P[pr < pr.min() + 0.004].mean(0); top = P[pr > pr.max() - 0.004].mean(0)
    rad = float(np.median(np.linalg.norm((P - C0) - np.outer(pr, ax), axis=1)))
    alus = [c for c in cs if sl[mer.polygons[c[1][0]].material_index] == 'M_Alu']
    fbot = min(alus, key=lambda c: float(np.linalg.norm(np.array([mer.vertices[i].co[:] for i in c[0]]).mean(0) - bot)))
    fbc = np.array([mer.vertices[i].co[:] for i in fbot[0]]).mean(0)
    if np.linalg.norm(fbc - bot) > 0.03 or fbc[2] > 1.95: R['problems'].append('forward bottom fitting not found: %s' % np.round(fbc, 3).tolist())
    uvl = mer.uv_layers['UV_TEX']; mid_face = min(fwd[1], key=lambda fi: abs(float((np.array(mer.polygons[fi].center[:]) - C0) @ ax)))
    UV0 = tuple(uvl.data[mer.polygons[mid_face].loop_indices[0]].uv); R['uv_point'] = [round(UV0[0], 5), round(UV0[1], 5)]
    YC = float(top[1]); TB, TZ = float(top[0]), float(top[2])
    stairs = D.objects['DOOR_MainStairs_L']; SVw = [stairs.matrix_world @ v.co for v in stairs.data.vertices]
    st_bvh = BVHTree.FromPolygons(SVw, [list(p.vertices) for p in stairs.data.polygons], epsilon=0.0)
    ZP, ZJ, ZB, ZA = 2.29, 2.36, 2.62, 2.75; J = 0.045; CLR = rad + 0.006
    def line(z, sl_): return TB + sl_ * (TZ - z)
    zs_chk = list(np.arange(ZA, TZ - 0.06, 0.004))          # r2b: the UPPER straight hugs the noses (the top 6 cm stay as built)
    def clear(sl_): return min(st_bvh.find_nearest(Vector((line(z, sl_), YC, z)))[3] for z in zs_chk)
    lo_, hi_ = 0.10, 0.40
    if clear(lo_) < CLR: R['problems'].append('even slope 0.10 hits the stairs: %.4f' % clear(lo_))
    for _ in range(30):
        mid_ = (lo_ + hi_) / 2
        if clear(mid_) >= CLR: lo_ = mid_
        else: hi_ = mid_
    SL = lo_; R['rail2'] = {'slope': round(SL, 4), 'slope_r1': round(float((bot[0] - top[0]) / (top[2] - bot[2])), 4), 'clear_axis': round(clear(SL), 4), 'r': round(rad, 4)}
    def dpt(bl, z): return st_bvh.find_nearest(Vector((bl, YC, z)))[3]
    lo_, hi_ = 0.0, J                                        # pivot: J returns towards the stairs as far as the boss (r 19 mm) clears them by 4 mm
    if dpt(line(ZP, SL) - hi_, ZP) < 0.023: R['problems'].append('pivot cannot clear the stairs even at J')
    if dpt(line(ZP, SL), ZP) >= 0.023: hi_ = 0.0
    for _ in range(30):
        mid_ = (lo_ + hi_) / 2
        if dpt(line(ZP, SL) - mid_, ZP) >= 0.023: hi_ = mid_
        else: lo_ = mid_
    JP = hi_; R['rail2']['pivot_offset'] = round(JP, 4)
    def off(z):
        if z >= ZA: return 0.0
        if z >= ZB: return J * smooth((ZA - z) / (ZA - ZB))
        if z >= ZJ: return J
        return JP + (J - JP) * smooth((z - ZP) / (ZJ - ZP))
    def pz(z): return np.array([line(z, SL) - off(z), YC, z])
    lowc = min(dpt(float(pz(z)[0]), z) for z in np.arange(ZP + 0.03, ZA, 0.004)); R['rail2']['lower_clear_axis'] = round(lowc, 4)
    if lowc < CLR - 0.0005: R['problems'].append('lower rail too close to the stairs: %.4f' % lowc)
    R['rail2'].update({'top': [round(TB, 4), round(TZ, 4)], 'pivot': [round(float(pz(ZP)[0]), 4), ZP], 'at_2.5': round(float(pz(2.5)[0]), 4), 'at_2.9': round(float(pz(2.9)[0]), 4),
                       'r1_at_2.5': round(float(top[0] + (bot[0] - top[0]) * (TZ - 2.5) / (TZ - bot[2])), 4), 'r1_at_2.9': round(float(top[0] + (bot[0] - top[0]) * (TZ - 2.9) / (TZ - bot[2])), 4)})
    ZS = sorted(set([ZP] + [round(x, 4) for x in np.arange(ZP + 0.005, ZJ, 0.005)] + [ZJ, ZB] + [round(x, 4) for x in np.arange(ZB + 0.005, ZA, 0.005)] + [ZA, TZ]))
    bm = bmesh.new(); bm.from_mesh(mer); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in fwd[0] + fbot[0]], context='VERTS')
    uv = bm.loops.layers.uv['UV_TEX']; i_tube = sl.index('M_Chrome'); i_alu = sl.index('M_Alu')
    if 'M_RailYellow' not in sl: mer.materials.append(mYel)
    i_yel = [m.name for m in mer.materials].index('M_RailYellow')
    bvec = np.array([0.0, 1.0, 0.0]); NS = 12
    def ring(z, rr_):
        t = pz(min(TZ, z + 0.002)) - pz(max(ZP, z - 0.002)); t /= np.linalg.norm(t); m_ = np.cross(t, bvec); m_ /= np.linalg.norm(m_); b_ = np.cross(m_, t); c = pz(z)
        return [bm.verts.new(tuple(c + rr_ * (math.cos(2 * math.pi * k / NS) * b_ + math.sin(2 * math.pi * k / NS) * m_))) for k in range(NS)]
    def tube(zlist, rr_):
        rs = [ring(z, rr_) for z in zlist]; fs = []
        for r0, r1 in zip(rs[:-1], rs[1:]):
            for k in range(NS): fs.append(bm.faces.new((r0[k], r0[(k + 1) % NS], r1[(k + 1) % NS], r1[k])))
        fs.append(bm.faces.new(list(reversed(rs[0])))); fs.append(bm.faces.new(rs[-1])); return fs
    newf = tube(ZS, rad)
    for f in newf: f.material_index = i_tube
    yel = tube(list(np.linspace(ZP + 0.012, ZP + 0.030, 4)), rad + 0.0045)
    for f in yel: f.material_index = i_yel
    # pivot boss: cylinder along STA at the pivot
    PB = pz(ZP); boss = []; NB = 16
    cf = [bm.verts.new((float(PB[0] + 0.019 * math.cos(2 * math.pi * k / NB)), YC - 0.019, float(PB[2] + 0.019 * math.sin(2 * math.pi * k / NB)))) for k in range(NB)]
    cb = [bm.verts.new((float(PB[0] + 0.019 * math.cos(2 * math.pi * k / NB)), YC + 0.019, float(PB[2] + 0.019 * math.sin(2 * math.pi * k / NB)))) for k in range(NB)]
    for k in range(NB): boss.append(bm.faces.new((cf[k], cf[(k + 1) % NB], cb[(k + 1) % NB], cb[k])))
    boss.append(bm.faces.new(list(reversed(cf)))); boss.append(bm.faces.new(cb))
    # r2b hinge arm (the author's photos: a curved white arm with lightening holes at the forward stair / door-sill corner): circular-arc strip
    # 45 mm wide, 8 mm thick, from the pivot down to the stair stack's bottom box, bowed 5 cm INBOARD (clear of the step noses), 3 holes
    SV = np.array([v[:] for v in SVw]); q = (SV[:, 2] < 1.95) & (SV[:, 1] < 5.40); box_in = float(SV[q, 0].min()); box_bot = float(SV[q, 2].min()); R['stair_box'] = (round(box_in, 4), round(box_bot, 4))
    y0, y1 = YC - 0.004, YC + 0.004
    A2 = np.array([PB[0], PB[2]]); B2 = np.array([box_in + 0.003, box_bot + 0.035]); W2 = 0.0225; BOW = 0.05
    ch = B2 - A2; Lc = float(np.linalg.norm(ch)); cu = ch / Lc; nrm = np.array([-cu[1], cu[0]])
    if nrm[0] > 0: nrm = -nrm                                   # bow towards the cabin (-BL)
    M2 = (A2 + B2) / 2 + nrm * BOW
    def circ(p1, p2, p3):
        ax_, ay_ = p1; bx_, by_ = p2; cx_, cy_ = p3; d_ = 2 * (ax_ * (by_ - cy_) + bx_ * (cy_ - ay_) + cx_ * (ay_ - by_))
        ux = ((ax_**2 + ay_**2) * (by_ - cy_) + (bx_**2 + by_**2) * (cy_ - ay_) + (cx_**2 + cy_**2) * (ay_ - by_)) / d_
        uy = ((ax_**2 + ay_**2) * (cx_ - bx_) + (bx_**2 + by_**2) * (ax_ - cx_) + (cx_**2 + cy_**2) * (bx_ - ax_)) / d_
        return np.array([ux, uy])
    CC = circ(A2, M2, B2); RR = float(np.linalg.norm(A2 - CC))
    t0 = math.atan2(*(A2 - CC)[::-1]); tm = math.atan2(*(M2 - CC)[::-1]); t1 = math.atan2(*(B2 - CC)[::-1])
    def unwrap(t, ref):
        while t - ref > math.pi: t -= 2 * math.pi
        while t - ref < -math.pi: t += 2 * math.pi
        return t
    tm = unwrap(tm, t0); t1 = unwrap(t1, tm)
    NA = 48; TT = np.linspace(t0, t1, NA + 1)
    def apt(t, rr_): return CC + rr_ * np.array([math.cos(t), math.sin(t)])
    outer = [apt(t, RR + W2) for t in TT] + [apt(t, RR - W2) for t in TT[::-1]]
    # rounded ends: replace the end segments by semicircles
    def endcap(t, sgn):
        c = apt(t, RR); tg = np.array([-math.sin(t), math.cos(t)]) * (1 if t1 > t0 else -1) * sgn; rad_dir = (c - CC) / RR
        return [c + W2 * (math.cos(a_) * rad_dir + math.sin(a_) * tg) for a_ in np.linspace(0, math.pi, 13)[1:-1]]
    outer = [apt(t, RR + W2) for t in TT] + endcap(t1, 1) + [apt(t, RR - W2) for t in TT[::-1]] + endcap(t0, -1)[::-1]
    holes = [[apt(t0 + (t1 - t0) * fr, RR) + 0.012 * np.array([math.cos(2 * math.pi * k / 24), math.sin(2 * math.pi * k / 24)]) for k in range(24)] for fr in (0.30, 0.52, 0.74)]
    def v3(p2, y): return bm.verts.new((float(p2[0]), y, float(p2[1])))
    edges = []
    for loop in [outer] + holes:
        vs = [v3(p_, y0) for p_ in loop]
        for k in range(len(vs)): edges.append(bm.edges.new((vs[k], vs[(k + 1) % len(vs)])))
    tf = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    ff = [g for g in tf['geom'] if isinstance(g, bmesh.types.BMFace)]
    HCS = [np.mean(np.array(h), 0) for h in holes]
    inh = [f for f in ff if any(np.linalg.norm(np.array([f.calc_center_median().x, f.calc_center_median().z]) - hc) < 0.0115 for hc in HCS)]
    R['arm_hole_faces_removed'] = len(inh)
    if inh: bmesh.ops.delete(bm, geom=inh, context='FACES_ONLY')
    ff = [f for f in ff if f not in set(inh)]
    ex = bmesh.ops.extrude_face_region(bm, geom=ff, use_keep_orig=True)
    exv = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
    for v in exv: v.co.y = y1
    plate = list({f for v in exv for f in v.link_faces} | set(ff))
    R['arm'] = {'R': round(RR, 4), 'chord': round(Lc, 4), 'bow': BOW, 'faces': len(plate)}
    for f in plate + boss: f.material_index = i_alu
    for f in newf + yel + plate + boss:
        for l in f.loops: l[uv].uv = UV0
    bmesh.ops.recalc_face_normals(bm, faces=newf + yel + plate + boss)
    # clearances of the new parts vs the stairs / flip step / door structure (same parent, frame 0): the tube must not touch them, the plate
    # may only touch the stair box at its lower (mounting) end
    def bvh_of(faces): 
        vs = []; ix = {}; fl = []
        for f in faces:
            row = []
            for v in f.verts:
                if v not in ix: ix[v] = len(vs); vs.append(v.co.copy())
                row.append(ix[v])
            fl.append(row)
        return BVHTree.FromPolygons(vs, fl, epsilon=0.0), [f.calc_center_median().copy() for f in faces]
    tb, _ = bvh_of(newf + yel + boss); pb_, pc_ = bvh_of(plate)
    R['rail2']['touch'] = {}
    for n in ('DOOR_MainStairs_L', 'DOOR_MainFlipStep_L', 'DOOR_MainStructure_L', 'DOOR_MainStepLights_L', 'DOOR_Main_L'):
        o_ = D.objects[n]; ob_ = BVHTree.FromPolygons([o_.matrix_world @ v.co for v in o_.data.vertices], [list(p.vertices) for p in o_.data.polygons], epsilon=0.0)
        kt = len(tb.overlap(ob_)); kp = [pc_[i] for i, _ in pb_.overlap(ob_)]; kp_hi = [c for c in kp if c.z > B2[1] + 0.08]
        R['rail2']['touch'][n] = {'tube': kt, 'plate': len(kp), 'plate_above_mount': len(kp_hi)}
        if kt or kp_hi: R['problems'].append('rail r2 touches %s: tube %d, plate above the mount %d' % (n, kt, len(kp_hi)))
    bm.to_mesh(mer); bm.free()
    for p in mer.polygons:
        if p.material_index in (i_tube, i_yel) and len(p.vertices) <= 4: p.use_smooth = True
    R['plate'] = {'A': np.round(A2, 4).tolist(), 'B': np.round(B2, 4).tolist(), 'width': 2 * W2, 'bow': BOW}
    orl['rail_r2'] = ('fa_rail_build_r2b: forward folded rail hugs the step noses (6 mm) above WL 2.75, S-bend 4.5 cm inboard WL 2.75-2.62, J to the '
                      'pivot WL 2.29 (yellow collar, boss), curved hinge arm with 3 holes to the stair bottom box (jet-pano + photos, ESTIMATED)')
    # ======================================================================================== checks
    sc.frame_set(0)
    DIAG = True; R['rail_clash_new'] = rail_clash(FR)
    R['seat_clash_new'] = seat_clash(FRS)
    sc.frame_set(0)
    R['rail_pan_dist_new'] = min_dist('DOOR_MainRailsStowed_L', 'CAB_FASeatPan')
    R['rail_cush_dist_new'] = min_dist('DOOR_MainRailsStowed_L', 'CAB_FASeatCushions')
    def worse(o_, n_):
        bad = []
        for f in n_:
            for k, v in n_[f].items():
                if v > o_.get(f, {}).get(k, 0): bad.append((f, k, o_.get(f, {}).get(k, 0), v))
        return bad
    R['rail_clash_worse'] = worse(R['rail_clash_old'], R['rail_clash_new']); R['seat_clash_worse'] = worse(R['seat_clash_old'], R['seat_clash_new'])
    if R['rail_clash_worse']: R['problems'].append('rail overlaps new / worse: %s' % R['rail_clash_worse'][:6])
    if R['seat_clash_worse']: R['problems'].append('seat overlaps new / worse: %s' % R['seat_clash_worse'][:6])
    for n in ('CAB_FASeatCushions', 'CAB_FASeatPan'):
        o = D.objects[n]; bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        R.setdefault('bbox', {})[n] = [[round(min(v[i] for v in bb), 4) for i in range(3)], [round(max(v[i] for v in bb), 4) for i in range(3)]]
        R.setdefault('counts', {})[n] = (len(o.data.vertices), len(o.data.polygons))
    R['counts']['DOOR_MainRailsStowed_L'] = (len(mer.vertices), len(mer.polygons))
    for n in ('CAB_FASeatCushions', 'CAB_FASeatPan', 'DOOR_MainRailsStowed_L'):
        me_ = D.objects[n].data; cnt = {}
        for p_ in me_.polygons: cnt[me_.materials[p_.material_index].name] = cnt.get(me_.materials[p_.material_index].name, 0) + 1
        R.setdefault('mat_faces', {})[n] = cnt
    if len(R['mat_faces']['CAB_FASeatCushions']) < 5 or len(R['mat_faces']['CAB_FASeatPan']) < 4: R['problems'].append('material indices lost: %s' % R['mat_faces'])
    if R['bbox']['CAB_FASeatPan'][1][1] > 5.2085: R['problems'].append('folded pan reaches aft of STA 5.2085')
    F1 = fp(); R['changed'] = sorted(k for k in set(F0) | set(F1) if F0.get(k) != F1.get(k))
    if set(R['changed']) - {'CAB_FASeatCushions', 'CAB_FASeatPan', 'DOOR_MainRailsStowed_L'}: R['problems'].append('other objects changed: %s' % R['changed'][:10])
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('FA_RAIL_BUILD_DONE', R.get('ok'))
