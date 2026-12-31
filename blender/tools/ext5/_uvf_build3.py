# DO328JET texture set FUSELAGE (8K) - UV layout r5 (r4 + smoothed envelope arc, in-place edges), LIVERY-PAINTER FRIENDLY (the author 2026-10-21: "Go ahead and do the uv unwrap. If it
# changes anything I'd like it to be very friendly for future livery painters").  Background on a COPY of the main file; never saves it.
#   r3 lesson: the dorsal fairing (FUS_DorsalQuad = cockpit roof + wing-root fairing, a 2 cm shell over the fuselage crown, plus a second
#   shell under it) HIDES the top ~1.1 m of the fuselage skin from STA 3.7 to 14.4, and the belly fairing hides the fuselage bottom - the r3
#   side template had ~25 m2 of invisible skin in it and the visible fairings as separate pieces.  r4 maps what you SEE:
#   * ENVELOPE: per 1 cm station and 0.5 deg round the section centre (0, y, zc(y)), the OUTERMOST surface (ray cast from outside in) of
#     fuselage + dorsal + belly fairing + radome + closed doors / hatches + window glass + MLG upper doors; belly-fairing holes (gear bays)
#     bridged.  v = arc length along that envelope.
#   * LH SIDE / RH SIDE = every visible outer face of fuselage, dorsal, belly fairing and radome + the in-place doors / hatches / retainers
#     / screws / grilles, one piece per side from the radome tip to the tail cone, seen from outside (LH nose LEFT, RH nose RIGHT), upright:
#       u = station (radome: meridian length forward of the radome joint, so the nose cone is not squashed),
#       v = arc length along the envelope measured from the fuselage's horizontal centre line (the point level with the section centre,
#           v = 0, up +).  In the cabin a horizontal line in the template = a constant WL on the aircraft (window line, cheatline); toward
#           the nose / tail cone it follows the fuselage centre line (stripes sweep down to the nose and up the tail cone like the real
#           aircraft); the template's top edge is the crown over the dorsal hump, the bottom edge the belly-fairing centre line.
#   * covered skin (fuselage crown under the dorsal, fuselage bottom inside the belly fairing, the dorsal's inner shell, insides) -> hidden
#     pack at 1/8; a face is hidden only if ALL its corners are covered (no unpainted slivers at fairing edges).
#   * everything else (door insides, stairs, frames, arms, liners, APU, jambs, scoops ...) packed below at the same texel density.
#   usage: blender -b <main.blend> --python _uvf_build3.py -- <args.json>
import bpy, bmesh, math, json, sys, os, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
UVN = 'UV_TEX'; RES = 8192; R = {'t0': time.time(), 'rev': A.get('rev', 'r5'), 'args': A}
SETL = [n for n in json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']]
INPLACE = A['inplace']; ENVDOORS = A['env_doors']; ENVX = A.get('env_extra', [])
MARG = A.get('margin_px', 32) / RES; GAP = A.get('gap_px', 8) / RES; TOL = A.get('cover_tol', 0.008)
MAIN = ('FUS_Fuselage', 'FUS_DorsalQuad', 'FUS_BellyQuad', 'FUS_Radome')
def T(): return round(time.time() - R['t0'], 1)
try:
    sc = bpy.context.scene; sc.frame_set(0)
    objs = [bpy.data.objects[n] for n in SETL if bpy.data.objects.get(n) is not None and bpy.data.objects[n].type == 'MESH']
    R['missing'] = [n for n in SETL if bpy.data.objects.get(n) is None]
    OB = {o.name: o for o in objs}
    fu = OB['FUS_Fuselage']; rad = OB['FUS_Radome']
    def wverts(o):
        me = o.data; co = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        Mn = np.array(o.matrix_world); return co @ Mn[:3, :3].T + Mn[:3, 3]
    # ------------------------------------------------------------ section centre zc(y): fuselage tube + radome, 5 cm bins, median + smooth
    P = np.concatenate([wverts(fu), wverts(rad)]); kb = np.floor(P[:, 1] / 0.05).astype(int); k0, k1 = kb.min(), kb.max()
    zmin = np.full(k1-k0+1, np.nan); zmax = np.full(k1-k0+1, np.nan)
    order = np.argsort(kb); kbs = kb[order]; zs = P[order, 2]; cut = np.searchsorted(kbs, np.arange(k0, k1+2))
    for i in range(k1-k0+1):
        if cut[i+1] > cut[i]: zmin[i] = zs[cut[i]:cut[i+1]].min(); zmax[i] = zs[cut[i]:cut[i+1]].max()
    yc = (np.arange(k0, k1+1) + 0.5) * 0.05; zr = 0.5*(zmin + zmax); g = ~np.isnan(zr); zr = np.interp(yc, yc[g], zr[g])
    zm = np.array([np.median(zr[max(0, i-2):i+3]) for i in range(len(zr))])
    ker = np.exp(-0.5*(np.arange(-6, 7)/2.0)**2); ker /= ker.sum(); zp = np.pad(zm, 6, mode='edge'); ZC = np.convolve(zp, ker, mode='valid')
    ZY = yc
    def zcv(y): return np.interp(y, ZY, ZC)
    def zc(y): return float(np.interp(y, ZY, ZC))
    R['zc'] = {'y': [round(float(v), 2) for v in ZY[::20]], 'z': [round(float(v), 3) for v in ZC[::20]]}
    # ------------------------------------------------------------ face data (world), outer rule
    def poly_arrays(o):
        me = o.data; n = len(me.polygons); ls = np.zeros(n, np.int64); lt = np.zeros(n, np.int64)
        me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
        cen = np.zeros(n*3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
        Mn = np.array(o.matrix_world); cen = cen @ Mn[:3, :3].T + Mn[:3, 3]; return ls, lt, cen
    def face_normals(o):
        me = o.data; nr = np.zeros(len(me.polygons)*3); me.polygons.foreach_get('normal', nr); nr = nr.reshape(-1, 3)
        R3 = np.array(o.matrix_world)[:3, :3]; nr = nr @ np.linalg.pinv(R3); nn = np.linalg.norm(nr, axis=1, keepdims=True); return nr / np.maximum(nn, 1e-12)
    def faces_area(o):
        me = o.data; a = np.zeros(len(me.polygons)); me.polygons.foreach_get('area', a)
        dt = abs(np.linalg.det(np.array(o.matrix_world)[:3, :3]))      # DOOR_MainRails_L is scaled to 0 at frame 0: keep its own size
        return a * dt ** (2.0/3.0) if dt > 1e-9 else a
    def loop_verts(o):
        me = o.data; lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv); return lv
    def radial(Pw):
        """(n,3) -> theta deg (signed, + = LH +x), r, unit radial dir (n,3)"""
        dz = Pw[:, 2] - zcv(Pw[:, 1]); r = np.hypot(Pw[:, 0], dz); th = np.degrees(np.arctan2(Pw[:, 0], dz))
        d = np.stack([Pw[:, 0], np.zeros(len(Pw)), dz], 1) / np.maximum(r, 1e-9)[:, None]; return th, r, d
    def outer_mask(o):
        me = o.data
        if o.name == 'FUS_Fuselage':
            vals = np.zeros(len(me.polygons), np.int32); me.attributes['fq_part'].data.foreach_get('value', vals); return vals == 0
        ls, lt, cen = poly_arrays(o); nr = face_normals(o); th, r, d = radial(cen)
        return (r > 1e-6) & ((nr * d).sum(1) > 0.1)
    OUTM = {o.name: outer_mask(o) for o in objs}
    # ------------------------------------------------------------ BVHs
    def bvh_multi(items):
        V = []; Pl = []
        for o, mask in items:
            me = o.data; W = wverts(o); b = len(V); V.extend(Vector(w) for w in W)
            for p in me.polygons:
                if mask is None or mask[p.index]: Pl.append([b + i for i in p.vertices])
        return BVHTree.FromPolygons(V, Pl, all_triangles=False), len(Pl)
    env_items = [(fu, OUTM['FUS_Fuselage'])] + [(OB[n], None) for n in ('FUS_DorsalQuad', 'FUS_BellyQuad', 'FUS_Radome')]
    env_names = []
    for n in ENVDOORS + ENVX:
        o = bpy.data.objects.get(n)
        if o is not None and o.type == 'MESH': env_items.append((o, None)); env_names.append(n)
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith('GLASS_') and not o.hide_render: env_items.append((o, None)); env_names.append(o.name)
    ENV, nenv = bvh_multi(env_items); BELB, _ = bvh_multi([(OB['FUS_BellyQuad'], None)])
    setitems = [(o, None) for o in objs] + [(bpy.data.objects[n], None) for n in env_names if n.startswith('GLASS_')]
    SETB, _ = bvh_multi(setitems)
    R['env'] = {'faces': nenv, 'extra': env_names}; R['bvh_s'] = T()
    # ------------------------------------------------------------ envelope tables r(y, theta) and arc length S(y, theta)
    DT = 0.5; TH = np.arange(-180.0, 180.0 + 1e-9, DT); NT = len(TH); DY = 0.01; RO = 3.0
    allW = np.concatenate([wverts(OB[n]) for n in MAIN]); Y0 = float(allW[:, 1].min()); Y1 = float(allW[:, 1].max())
    YS = np.arange(Y0 - 0.005, Y1 + 0.015, DY); NY = len(YS)
    DIRS = [Vector((math.sin(math.radians(t)), 0.0, math.cos(math.radians(t)))) for t in TH]
    def cast(bv, ys):
        out = np.full((len(ys), NT), np.nan)
        for i, y in enumerate(ys):
            c = Vector((0.0, float(y), zc(float(y))))
            for j, d in enumerate(DIRS):
                h = bv.ray_cast(c + d*RO, -d, RO - 0.02)
                if h[0] is not None: out[i, j] = RO - h[3]
        return out
    RAW = cast(ENV, YS); R['cast_env_s'] = T()
    bW = wverts(OB['FUS_BellyQuad']); bi = np.where((YS >= bW[:, 1].min() - 0.01) & (YS <= bW[:, 1].max() + 0.01))[0]
    BELR = np.full((NY, NT), np.nan); BELR[bi] = cast(BELB, YS[bi]); R['cast_bel_s'] = T()
    def fill_gaps(row, maxw_deg):
        """periodic: fill NaN runs bounded by valid samples on both sides and shorter than maxw_deg (linear in theta)"""
        v = ~np.isnan(row)
        if v.sum() < 2 or v.all(): return row
        row = row.copy(); n = len(row) - 1                  # TH[-1] == TH[0] + 360 (same direction): work on 0..n-1
        rr = row[:n]; vv = ~np.isnan(rr); idx = np.where(vv)[0]
        for a, b in zip(idx, np.roll(idx, -1)):
            gap = (b - a) % n
            if gap <= 1 or gap * DT >= maxw_deg: continue
            for t in range(1, gap):
                rr[(a + t) % n] = rr[a] + (rr[b] - rr[a]) * t / gap
        row[:n] = rr; row[n] = rr[0]; return row
    nb = 0
    for i in bi:
        f = fill_gaps(BELR[i], A.get('bel_gap_deg', 70.0)); nb += int(np.isnan(BELR[i]).sum() - np.isnan(f).sum()); BELR[i] = f
    R['bel_gap_filled'] = nb
    RENV = np.fmax(RAW, BELR); good = np.zeros(NY, bool)
    for i in range(NY):
        row = RENV[i]; v = ~np.isnan(row[:-1])
        if v.sum() < 8: continue
        th = TH[:-1][v]; rv = row[:-1][v]; RENV[i, :-1] = np.interp(TH[:-1], th, rv, period=360.0); RENV[i, -1] = RENV[i, 0]; good[i] = True
    gi = np.where(good)[0]
    for i in np.where(~good)[0]: RENV[i] = RENV[gi[np.argmin(np.abs(gi - i))]]
    R['env_bins'] = [int(NY), int(good.sum())]
    # r5: arc length on an edge-preserving SMOOTHED envelope - median over +-4 deg and +-2 cm: small openings / scoops (ECS inlets, the
    # roof-hatch recess edge, panel gaps) no longer add their depth twice to the arc (r4 had a 0.8 m spike at the crown at the ECS inlets)
    from numpy.lib.stride_tricks import sliding_window_view as _swv
    MW = int(A.get('median_deg', 4.0) / DT); MY = int(A.get('median_y_bins', 2))
    rp = np.concatenate([RENV[:, -1-MW:-1], RENV[:, :-1], RENV[:, :MW]], 1)          # periodic in theta (last column == first)
    RS = np.median(_swv(rp, 2*MW + 1, axis=1), axis=-1); RS = np.concatenate([RS, RS[:, :1]], 1)
    rq = np.pad(RS, ((MY, MY), (0, 0)), mode='edge'); RS = np.median(_swv(rq, 2*MY + 1, axis=0), axis=-1)
    R['smooth_max_dr'] = round(float(np.nanmax(np.abs(RS - RENV))), 3)
    # arc length (exact chords in the section plane), S = 0 at the crown (theta 0)
    tr = np.radians(DT); S = np.zeros((NY, NT))
    for i in range(NY):
        r = RS[i]; seg = np.sqrt(np.maximum(r[1:]**2 + r[:-1]**2 - 2*r[1:]*r[:-1]*math.cos(tr), 0.0))
        cum = np.concatenate([[0.0], np.cumsum(seg)]); S[i] = cum - cum[int(np.argmin(np.abs(TH)))]
    # extended theta -270..270 for loops unwrapped past the belly seam
    THE = np.arange(-270.0, 270.0 + 1e-9, DT); girth = S[:, -1] - S[:, 0]
    def ext(Q, periodic_add):
        out = np.zeros((NY, len(THE)))
        for j, t in enumerate(THE):
            if t > 180.0: jj = int(round((t - 360.0 + 180.0) / DT)); out[:, j] = Q[:, jj] + (periodic_add if periodic_add is not None else 0.0)
            elif t < -180.0: jj = int(round((t + 360.0 + 180.0) / DT)); out[:, j] = Q[:, jj] - (periodic_add if periodic_add is not None else 0.0)
            else: out[:, j] = Q[:, int(round((t + 180.0) / DT))]
        return out
    SE = ext(S, girth); RENVE = ext(RENV, None)
    # meridian (radome): u_eff = FY0 - meridian length to the radome joint (fuselage start FY0), measured along the envelope at fixed theta
    FY0 = float(wverts(fu)[:, 1].min()); i0 = int(np.searchsorted(YS, FY0)); YE = np.repeat(YS[:, None], NT, 1).astype(float)
    Pz = lambda i: (RS[i] * np.sin(np.radians(TH)), np.full(NT, YS[i]), zc(float(YS[i])) + RS[i] * np.cos(np.radians(TH)))
    acc = np.zeros(NT)
    for i in range(i0 - 1, -1, -1):
        a = Pz(i); b = Pz(i + 1); acc = acc + np.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2); YE[i] = YS[i0] - acc
    YEE = ext(YE, None)
    def bil(Q, y, th):
        fi = np.clip((y - YS[0]) / DY, 0, NY - 1.000001); i0_ = np.floor(fi).astype(int); f = fi - i0_
        tj = np.clip((th + 270.0) / DT, 0, len(THE) - 1.000001); j0 = np.floor(tj).astype(int); gg = tj - j0
        a = Q[i0_, j0]*(1-gg) + Q[i0_, j0+1]*gg; b = Q[i0_+1, j0]*(1-gg) + Q[i0_+1, j0+1]*gg; return a*(1-f) + b*f
    def anchor(y, side):
        return bil(SE, y, np.full(len(y), 90.0 if side > 0 else -90.0))
    R['tables_s'] = T()
    R['girth_m'] = {'min': round(float(girth[good].min()), 3), 'max': round(float(girth[good].max()), 3)}
    # ------------------------------------------------------------ classify faces: side (envelope) / hidden / other
    UV = {o.name: np.full((len(o.data.loops), 2), np.nan) for o in objs}
    CLS = {o.name: np.full(len(o.data.polygons), 3, np.int8) for o in objs}       # 0 side, 2 hidden, 3 other
    GROUPC = {o.name: np.zeros(len(o.data.polygons), np.int8) for o in objs}      # 1 LH, 2 RH, 5 in-place, 6 other, 7 hidden
    def covered_verts(o):
        W = wverts(o); th, r, d = radial(W); cov = np.zeros(len(W), bool); rh = np.zeros(len(W))
        for i in range(len(W)):
            dv = Vector(d[i]); c = Vector((0.0, float(W[i, 1]), zc(float(W[i, 1]))))
            h = ENV.ray_cast(c + dv*RO, -dv, RO - 0.02)
            rh[i] = (RO - h[3]) if h[0] is not None else 0.0
        cov = r < rh - TOL; return cov, r, rh
    def escapes(o, fidx):
        ls, lt, cen = poly_arrays(o); nr = face_normals(o); out = np.zeros(len(fidx), bool)
        for k_, f in enumerate(fidx):
            n_ = Vector(nr[f]); h = SETB.ray_cast(Vector(cen[f]) + n_*0.002, n_, A.get('escape_m', 0.6)); out[k_] = h[0] is None
        return out
    sideL = []; sideR = []; stat_cls = {}
    for o in objs:
        n = o.name
        if n not in MAIN and n not in INPLACE: continue
        me = o.data; om = OUTM[n]; lv = loop_verts(o); ls, lt, cen = poly_arrays(o)
        cov, rv, rh = covered_verts(o)
        allcov = np.array([cov[lv[ls[f]:ls[f]+lt[f]]].all() for f in range(len(ls))])
        thc, rc, dc = radial(cen); rhc = bil(RENVE, cen[:, 1], thc)
        if n in MAIN:
            side = om & ~allcov
            hid = ~side & (~om | allcov)
            if n == 'FUS_Fuselage':
                vals = np.zeros(len(me.polygons), np.int32); me.attributes['fq_part'].data.foreach_get('value', vals)
                hid = ~side & ((vals == 1) | (om & allcov))           # jambs / FR1 ring stay full density
            # covered outer faces that still see the sky (concave pockets) -> other at full density
            cand = np.where(hid & om)[0]
            if len(cand):
                esc = escapes(o, cand); hid[cand[esc]] = False
            CLS[n][hid] = 2; CLS[n][side] = 0
        else:
            near = rc <= rhc + A.get('inplace_proud_m', 0.06)
            # r5: edges / walls of in-place items too (door gaps, scoop sides, screw heads): any face not facing the section centre
            nrm_ = face_normals(o); fwd = (nrm_ * dc).sum(1) > A.get('inplace_min_dot', -0.2)
            side = fwd & ~allcov & near
            CLS[n][side] = 0
        stat_cls[n] = {'side': int((CLS[n] == 0).sum()), 'hidden': int((CLS[n] == 2).sum()), 'other': int((CLS[n] == 3).sum())}
        # ---- side mapping (metres): per face, loops unwrapped in theta round the face centre
        fidx = np.where(CLS[n] == 0)[0]
        if not len(fidx): continue
        Pw = wverts(o)[lv]; li = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in fidx]); fo = np.concatenate([np.full(lt[f], f) for f in fidx])
        thl, rl, dl = radial(Pw[li]); thf = thc[fo]; thl = thf + ((thl - thf + 180.0) % 360.0 - 180.0)
        y = Pw[li, 1]; s = bil(SE, y, thl); ue = bil(YEE, y, thl); sd = np.where(cen[fo, 0] >= 0, 1, -1)
        vL = anchor(y, 1) - s; vR = s - anchor(y, -1)
        UV[n][li, 0] = ue; UV[n][li, 1] = np.where(sd > 0, vL, vR)
        GROUPC[n][fidx] = np.where(cen[fidx, 0] >= 0, 1, 2) if n in MAIN else 5
        for f in fidx: (sideL if cen[f, 0] >= 0 else sideR).append((n, f))
    R['classes'] = stat_cls; R['classify_s'] = T()
    # ------------------------------------------------------------ texel density from the side length (radome tip .. tail)
    def loops_of(n, fs):
        ls, lt, cen = poly_arrays(OB[n]); return np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in fs])
    def group_loops(lst):
        mem = {}
        for n, f in lst: mem.setdefault(n, []).append(f)
        return {n: loops_of(n, fs) for n, fs in mem.items()}
    GL = group_loops(sideL); GR = group_loops(sideR)
    allu = np.concatenate([UV[n][li, 0] for G in (GL, GR) for n, li in G.items()]); UMIN = float(allu.min()); UMAX = float(allu.max())
    d = math.floor((RES - 2*A.get('margin_px', 32)) / (UMAX - UMIN)); k = d / RES; R['px_per_m'] = d; R['side_len_m'] = round(UMAX - UMIN, 3)
    for o in objs:
        me = o.data
        if me.uv_layers.get(UVN) is None: me.uv_layers.new(name=UVN)
        me.uv_layers.active = me.uv_layers[UVN]
    # ------------------------------------------------------------ everything else: Blender unwraps, read back
    def edit_select(o, mask):
        for x in bpy.context.view_layer.objects: x.select_set(False)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.mode_set(mode='OBJECT')
        o.data.polygons.foreach_set('select', np.asarray(mask, bool)); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    sc.tool_settings.use_uv_select_sync = True
    for o in objs:
        n = o.name; me = o.data; c = CLS[n]
        if not (c != 0).any(): continue
        # seams between classes; FUS inner skin also cut along the crown / belly centre line
        bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); Mw = o.matrix_world
        for e in bm.edges:
            fs = e.link_faces
            if len(fs) == 2 and c[fs[0].index] != c[fs[1].index]: e.seam = True
            elif n == 'FUS_Fuselage':
                a_, b_ = Mw @ e.verts[0].co, Mw @ e.verts[1].co
                if abs(a_.x) < 0.0005 and abs(b_.x) < 0.0005: e.seam = True
        bm.to_mesh(me); bm.free()
        for cl in (2, 3):
            m = c == cl
            if not m.any(): continue
            edit_select(o, m)
            if n == 'FUS_Fuselage' and cl == 2: bpy.ops.uv.unwrap(method='CONFORMAL', fill_holes=True, margin=0.0)
            else: bpy.ops.uv.smart_project(angle_limit=math.radians(40 if cl == 3 else 50), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode='OBJECT')
        tmp = np.zeros(len(me.loops)*2); me.uv_layers[UVN].data.foreach_get('uv', tmp); tmp = tmp.reshape(-1, 2)
        ls, lt, cen = poly_arrays(o)
        for f in np.where(c != 0)[0]: UV[n][ls[f]:ls[f]+lt[f]] = tmp[ls[f]:ls[f]+lt[f]]
    R['unwrap_s'] = T()
    # ------------------------------------------------------------ islands of the unwrapped rest (UV connectivity), scaled to the density
    items = []
    def uv_poly_area(uv, ls, lt, f):
        pts = uv[ls[f]:ls[f]+lt[f]]; x = pts[:, 0]; y = pts[:, 1]; return 0.5*abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    for o in objs:
        n = o.name; me = o.data; rest = CLS[n] != 0
        if not rest.any(): continue
        ls, lt, cen = poly_arrays(o); uv = UV[n]; ar = faces_area(o); lv = loop_verts(o)
        par = np.arange(len(me.polygons))
        def f_(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        edge_map = {}
        for f in np.where(rest)[0]:
            L = list(range(ls[f], ls[f]+lt[f]))
            for a_, b_ in zip(L, L[1:] + L[:1]):
                key = (min(lv[a_], lv[b_]), max(lv[a_], lv[b_]))
                ua = tuple(np.round(uv[a_], 7)); ub = tuple(np.round(uv[b_], 7)); uvk = (ua, ub) if lv[a_] < lv[b_] else (ub, ua)
                if key in edge_map:
                    g, uvk2 = edge_map[key]
                    if uvk2 == uvk:
                        ra, rb = f_(g), f_(f)
                        if ra != rb: par[ra] = rb
                else: edge_map[key] = (f, uvk)
        groups = {}
        for f in np.where(rest)[0]: groups.setdefault(f_(f), []).append(f)
        Pw = wverts(o)[lv]
        for g in groups.values():
            g = np.array(g); a3 = ar[g].sum(); au = sum(uv_poly_area(uv, ls, lt, f) for f in g)
            if a3 < 1e-10 or au < 1e-14:            # degenerate: park on one texel in the corner margin
                li = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in g]); uv[li] = 0.5*MARG; GROUPC[n][g] = 7
                R['degenerate_faces'] = R.get('degenerate_faces', 0) + int(len(g)); continue
            sc_ = math.sqrt(a3 / au) * k; ishid = bool((CLS[n][g] == 2).all())
            if not ishid and a3 > 0.5:          # big visible free island: station along +u, seen from outside (not mirrored)
                li0 = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in g]); q = uv[li0] - uv[li0].mean(0); yy = Pw[li0, 1] - Pw[li0, 1].mean()
                gu = np.linalg.lstsq(q, yy, rcond=None)[0]; ang = math.atan2(gu[1], gu[0]); ca, sa = math.cos(-ang), math.sin(-ang)
                q = q @ np.array([[ca, sa], [-sa, ca]])
                sgn = 0.0; off = 0
                for f in g:
                    p = q[off:off+lt[f]]; off += lt[f]
                    sgn += 0.5*(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))
                if sgn < 0: q[:, 1] *= -1.0
                uv[li0] = q + uv[li0].mean(0)
                R.setdefault('aligned', []).append({'obj': n, 'faces': int(len(g)), 'area_m2': round(float(a3), 3), 'mirrored_fixed': bool(sgn < 0)})
            if ishid: sc_ *= A.get('hid_scale', 0.125)
            li = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in g]); c = uv[li].mean(axis=0); uv[li] = (uv[li] - c) * sc_
            GROUPC[n][g] = 7 if ishid else 6
            items.append({'kind': 'hid' if ishid else 'part', 'members': [(n, g)]})
    R['items'] = len(items)
    # ------------------------------------------------------------ place the two sides at the top of the tile
    def bbox(G):
        allp = np.concatenate([UV[n][li] for n, li in G.items()]); return allp.min(axis=0), allp.max(axis=0)
    lo, hi = bbox(GL); hL = (hi[1] - lo[1]) * k; LH_v0 = 1.0 - MARG - hi[1] * k
    for n, li in GL.items(): UV[n][li, 0] = MARG + (UV[n][li, 0] - UMIN) * k; UV[n][li, 1] = 1.0 - MARG - (hi[1] - UV[n][li, 1]) * k
    lo2, hi2 = bbox(GR); vtopR = 1.0 - MARG - hL - 4*GAP; RH_v0 = vtopR - hi2[1] * k
    for n, li in GR.items(): UV[n][li, 0] = MARG + (UMAX - UV[n][li, 0]) * k; UV[n][li, 1] = vtopR - (hi2[1] - UV[n][li, 1]) * k
    hR = (hi2[1] - lo2[1]) * k; vfree = vtopR - hR - 4*GAP
    R['sides'] = {'LH_px': [round((UMAX-UMIN)*d), round(hL*RES)], 'RH_px': [round((UMAX-UMIN)*d), round(hR*RES)], 'free_top_v': round(vfree, 4),
                  'LH_v_m': [round(float(lo[1]), 3), round(float(hi[1]), 3)], 'RH_v_m': [round(float(lo2[1]), 3), round(float(hi2[1]), 3)]}
    R['map'] = {'k': k, 'MARG': MARG, 'UMIN': UMIN, 'UMAX': UMAX, 'FY0': FY0, 'LH_v0': LH_v0, 'RH_v0': RH_v0,
                'note': 'LH: U = MARG + (STA - UMIN) k, V = LH_v0 + v k;  RH: U = MARG + (UMAX - STA) k, V = RH_v0 + v k;  v metres above the fuselage centre line along the skin'}
    # anchor / crown lines for the sheet (v of the crown and of the bottom centre line per station)
    ys_ = np.arange(math.ceil(YS[0]*10)/10, YS[-1], 0.1)
    R['edges'] = {'y': [round(float(v), 2) for v in ys_],
                  'crownL': [round(float(v), 3) for v in (anchor(ys_, 1) - bil(SE, ys_, np.zeros(len(ys_))))],
                  'botL': [round(float(v), 3) for v in (anchor(ys_, 1) - bil(SE, ys_, np.full(len(ys_), 180.0)))]}
    # ------------------------------------------------------------ shelf-pack the other items into [MARG, 1-MARG] x [MARG, vfree]
    for it in items:
        pts = np.concatenate([UV[n][loops_of(n, fs)] for n, fs in it['members']]); it['lo'] = pts.min(axis=0); it['hi'] = pts.max(axis=0)
        w, h = it['hi'] - it['lo']; it['rot'] = bool(h > w); it['w'], it['h'] = (h, w) if it['rot'] else (w, h)
    items.sort(key=lambda it: -it['h'])
    x = MARG; y = MARG; shelf = 0.0; over = 0; xmax = 1.0 - MARG
    for it in items:
        if x + it['w'] > xmax: x = MARG; y += shelf + GAP; shelf = 0.0
        it['pos'] = (x, y); x += it['w'] + GAP; shelf = max(shelf, it['h'])
        if y + it['h'] > vfree: over += 1
        for n, fs in it['members']:
            li = loops_of(n, fs); p = UV[n][li] - it['lo']
            if it['rot']: p = np.stack([p[:, 1], (it['hi'] - it['lo'])[0] - p[:, 0]], axis=1)
            UV[n][li] = p + np.array(it['pos'])
    R['pack'] = {'items': len(items), 'overflow_items': over, 'used_top_v': round(y + shelf, 4), 'free_top_v': round(vfree, 4)}
    # ------------------------------------------------------------ write UVs, stats
    st = {}
    for o in objs:
        n = o.name; me = o.data; uv = UV[n]
        if np.isnan(uv).any(): R.setdefault('nan_loops', {})[n] = int(np.isnan(uv).any(axis=1).sum()); uv = np.nan_to_num(uv); UV[n] = uv
        me.uv_layers[UVN].data.foreach_set('uv', uv.astype(np.float32).ravel())
        ls, lt, cen = poly_arrays(o); ar = faces_area(o); vis = GROUPC[n] != 7
        au = np.array([uv_poly_area(uv, ls, lt, f) for f in range(len(ls))])
        sg = np.array([0.5*(np.dot(uv[ls[f]:ls[f]+lt[f], 0], np.roll(uv[ls[f]:ls[f]+lt[f], 1], -1)) - np.dot(uv[ls[f]:ls[f]+lt[f], 1], np.roll(uv[ls[f]:ls[f]+lt[f], 0], -1))) for f in range(len(ls))])
        m = vis & (ar > 1e-6)
        if m.any():
            dens = np.sqrt(au[m] / ar[m]) * RES; sm = m & (CLS[n] == 0)
            st[n] = {'px_per_m': round(float(np.sqrt(au[m].sum()/ar[m].sum())*RES)), 'p5': round(float(np.percentile(dens, 5))), 'p95': round(float(np.percentile(dens, 95))),
                     'flipped': int((sg[m] < 0).sum()), 'flipped_area_m2': round(float(ar[m & (sg < 0)].sum()), 4),
                     'groups': {int(g): int((GROUPC[n] == g).sum()) for g in np.unique(GROUPC[n])}}
            if sm.any():
                ds = np.sqrt(au[sm] / ar[sm]) * RES; st[n]['side_p1_p5_p95_p99'] = [round(float(np.percentile(ds, q))) for q in (1, 5, 95, 99)]
    R['stats'] = st
    np.savez_compressed(os.path.join(OUT, 'uvf_dump.npz'), **{('uv__' + n): UV[n].astype(np.float32) for n in UV},
                        **{('ls__' + n): poly_arrays(OB[n])[0].astype(np.int32) for n in UV},
                        **{('lt__' + n): poly_arrays(OB[n])[1].astype(np.int16) for n in UV},
                        **{('gc__' + n): GROUPC[n] for n in UV})
    for o in objs: o['tex_set'] = 'FUSELAGE'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_uvf5.blend'), copy=True)
    R['saved_copy'] = True; R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]
R['sec'] = T()
json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
print('UVF5', R.get('ok'), R['sec'])
