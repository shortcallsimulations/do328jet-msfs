# DO328JET FA jump seat reshape r1 + main-door folded handrail r1 (2026-11-16; the author: "Are we happy with the shape of the flight attendant
# jumpseat" + photos IMG_9393 / 9395 / FullSizeRender, "Also need to check the position of the door railing when it's closed" + jet-pano
# 'entrance' screenshot; "Yes build and send both").  Background on the MAIN file, saves a REVIEW COPY (+ <out>.json for _v112_swap.py).
#   blender -b <main.blend> --python fa_rail_build_r1.py -- <out.blend>
# Seat (same footprint, cabin_geom.FA_SEAT; photos = reference only):
#   - CAB_FASeatCushions: back cushion contoured (centre panel + side bolsters, stitched seams, slight crown), headrest thicker (8.5 cm) with a
#     lighter band near the top, shoulder straps re-laid on the new surface (charcoal), rotary buckle moved onto it.
#   - CAB_FASeatPan: padded shell with a D-shaped free end (R 0.11 corners), light shell + rim under a 4.4 cm cushion with rounded edges;
#     same hinge / local frame / envelope (folded: STA 5.13-5.21) so the rail clearance stays; lap belt + buckle draped on the cushion.
#   - M_FACushionDark -> charcoal leather (was near-black); new M_FAStrap (charcoal) replaces M_FAStrapNavy; new M_FABand; seams M_SeatSeam.
# Rail (DOOR_MainRailsStowed_L = the folded rails, door closed; FUSELAGE texture set):
#   - forward tube: S-bend 4.5 cm inboard over the lower third, J-return into the bottom fitting (jet-pano), same top / bottom fittings;
#   - yellow collar above the bottom fitting (M_RailYellow, tex_keep), link plate with a lightening hole from the bottom fitting to the stair
#     stack's bottom box.  New faces take ONE UV point of the tube's own FUSELAGE island (the tube's painted grey-white) - no new texels.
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
    # ======================================================================================== B. DOOR_MainRailsStowed_L forward tube
    orl = D.objects['DOOR_MainRailsStowed_L']; mer = orl.data; sl = [s.material.name for s in orl.material_slots]
    if any(abs(x - (1.0 if i % 5 == 0 else 0.0)) > 1e-6 for i, x in enumerate([orl.matrix_world[r][c] for r in range(4) for c in range(4)][:16])): R['problems'].append('rail object not identity at frame 0')
    cs = comps(mer)
    tubes = [c for c in cs if sl[mer.polygons[c[1][0]].material_index] == 'M_Chrome']
    fwd = min(tubes, key=lambda c: np.mean([mer.vertices[i].co.y for i in c[0]]))
    P = np.array([mer.vertices[i].co[:] for i in fwd[0]]); C0 = P.mean(0); uu, ss, vt = np.linalg.svd(P - C0); ax = vt[0] * (1 if vt[0][2] > 0 else -1)
    pr = (P - C0) @ ax; bot = P[pr < pr.min() + 0.004].mean(0); top = P[pr > pr.max() - 0.004].mean(0)
    rad = float(np.median(np.linalg.norm((P - C0) - np.outer(pr, ax), axis=1))); L = float(np.linalg.norm(top - bot)); ax = (top - bot) / L
    nin = np.array([-ax[2], 0.0, ax[0]]); nin = nin if nin[0] < 0 else -nin; nin /= np.linalg.norm(nin); bvec = np.cross(ax, nin)
    R['rail_axis'] = {'bot': np.round(bot, 4).tolist(), 'top': np.round(top, 4).tolist(), 'r': round(rad, 4), 'L': round(L, 4), 'inboard': np.round(nin, 3).tolist()}
    uvl = mer.uv_layers['UV_TEX']; mid_face = min(fwd[1], key=lambda fi: abs(float((np.array(mer.polygons[fi].center[:]) - C0) @ ax)))
    UV0 = tuple(uvl.data[mer.polygons[mid_face].loop_indices[0]].uv); R['uv_point'] = [round(UV0[0], 5), round(UV0[1], 5)]
    J = 0.045
    def off(s):
        if s >= 0.40: return 0.0
        if s >= 0.30: return J * smooth((0.40 - s) / 0.10)
        if s >= 0.10: return J
        return J * smooth(s / 0.10)
    def pt(s): return bot + ax * s + nin * off(s)
    S = sorted(set([0.0] + [round(x, 3) for x in np.arange(0.005, 0.10, 0.005)] + [0.10, 0.30] + [round(x, 3) for x in np.arange(0.305, 0.40, 0.005)] + [0.40, L]))
    bm = bmesh.from_edit_mesh(mer) if False else bmesh.new(); bm.from_mesh(mer)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in fwd[0]], context='VERTS')
    uv = bm.loops.layers.uv['UV_TEX']; i_tube = sl.index('M_Chrome'); i_alu = sl.index('M_Alu')
    if 'M_RailYellow' not in sl: mer.materials.append(mYel)
    i_yel = [m.name for m in mer.materials].index('M_RailYellow')
    NS = 12; ringsv = []
    for s in S:
        ds = 0.002; t = pt(min(L, s + ds)) - pt(max(0.0, s - ds)); t /= np.linalg.norm(t); m_ = np.cross(t, bvec); m_ /= np.linalg.norm(m_); b_ = np.cross(m_, t)
        c = pt(s); ringsv.append([bm.verts.new(tuple(c + rad * (math.cos(2 * math.pi * k / NS) * b_ + math.sin(2 * math.pi * k / NS) * m_))) for k in range(NS)])
    newf = []
    for r0, r1 in zip(ringsv[:-1], ringsv[1:]):
        for k in range(NS): newf.append(bm.faces.new((r0[k], r0[(k + 1) % NS], r1[(k + 1) % NS], r1[k])))
    newf.append(bm.faces.new(list(reversed(ringsv[0])))); newf.append(bm.faces.new(ringsv[-1]))
    for f in newf: f.material_index = i_tube
    # yellow collar s 0.024..0.042
    yel = []
    for s0, s1 in ((0.024, 0.042),):
        rr = []
        for s in np.linspace(s0, s1, 4):
            t = pt(s + 0.002) - pt(s - 0.002); t /= np.linalg.norm(t); m_ = np.cross(t, bvec); m_ /= np.linalg.norm(m_); b_ = np.cross(m_, t); c = pt(s)
            rr.append([bm.verts.new(tuple(c + (rad + 0.0045) * (math.cos(2 * math.pi * k / NS) * b_ + math.sin(2 * math.pi * k / NS) * m_))) for k in range(NS)])
        for r0, r1 in zip(rr[:-1], rr[1:]):
            for k in range(NS): yel.append(bm.faces.new((r0[k], r0[(k + 1) % NS], r1[(k + 1) % NS], r1[k])))
        yel.append(bm.faces.new(list(reversed(rr[0])))); yel.append(bm.faces.new(rr[-1]))
    for f in yel: f.material_index = i_yel
    # link plate: bottom fitting centre -> stair stack bottom box (BL 0.787 inner face), lightening hole, + foot down the box face
    stairs = D.objects['DOOR_MainStairs_L']; SV = np.array([stairs.matrix_world @ v.co for v in stairs.data.vertices])
    q = (SV[:, 2] < 1.95) & (SV[:, 1] < 5.40); box_in = float(SV[q, 0].min()); box_bot = float(SV[q, 2].min()); R['stair_box'] = (round(box_in, 4), round(box_bot, 4))
    y0, y1 = float(bot[1]) - 0.004, float(bot[1]) + 0.004
    A2 = np.array([bot[0], bot[2]]); B2 = np.array([box_in + 0.003, box_bot + 0.035]); W2 = 0.022
    dvec = (B2 - A2) / np.linalg.norm(B2 - A2); nvec = np.array([-dvec[1], dvec[0]]); Lp = float(np.linalg.norm(B2 - A2)); HC = A2 + dvec * Lp * 0.52
    def cap_pt(th):                                           # capsule boundary hit from the hole centre at angle th
        dirv = np.array([math.cos(th), math.sin(th)]); lo, hi = 0.0, 0.3
        for _ in range(40):
            mid = (lo + hi) / 2; p = HC + dirv * mid; tt = np.clip((p - A2) @ dvec, 0, Lp); inside = np.linalg.norm(p - (A2 + dvec * tt)) <= W2
            lo, hi = (mid, hi) if inside else (lo, mid)
        return HC + dirv * lo
    NH = 48; HR = 0.011; plate = []
    O = [cap_pt(2 * math.pi * k / NH) for k in range(NH)]; I = [HC + HR * np.array([math.cos(2 * math.pi * k / NH), math.sin(2 * math.pi * k / NH)]) for k in range(NH)]
    def v3(p2, y): return bm.verts.new((float(p2[0]), y, float(p2[1])))
    Of, Ob, If, Ib = [v3(p, y0) for p in O], [v3(p, y1) for p in O], [v3(p, y0) for p in I], [v3(p, y1) for p in I]
    for k in range(NH):
        k1 = (k + 1) % NH
        plate += [bm.faces.new((Of[k], Of[k1], If[k1], If[k])), bm.faces.new((Ob[k1], Ob[k], Ib[k], Ib[k1])),
                  bm.faces.new((Of[k1], Of[k], Ob[k], Ob[k1])), bm.faces.new((If[k], If[k1], Ib[k1], Ib[k]))]
    # (r1: no foot down the box face - it swept through FUS_DoorFrameMain_L at door frames 45-48)
    fz0 = fz1 = None
    for f in plate: f.material_index = i_alu
    for f in newf + yel + plate:
        for l in f.loops: l[uv].uv = UV0
    bmesh.ops.recalc_face_normals(bm, faces=newf + yel + plate)
    bm.to_mesh(mer); bm.free()
    for p in mer.polygons:
        if p.material_index in (i_tube, i_yel) and len(p.vertices) <= 4: p.use_smooth = True
    R['plate'] = {'A': np.round(A2, 4).tolist(), 'B': np.round(B2, 4).tolist(), 'width': 2 * W2, 'hole_r': HR}
    orl['rail_r1'] = 'fa_rail_build_r1: forward folded rail S-bend 4.5 cm inboard over the lower third + J-return, yellow collar, link plate to the stair bottom box (jet-pano entrance, ESTIMATED)'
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
