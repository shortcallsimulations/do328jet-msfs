# DO328JET texture set FUSELAGE (8K) - UV layout r3, LIVERY-PAINTER FRIENDLY (the author 2026-10-21: "Go ahead and do the uv unwrap. If it
# changes anything I'd like it to be very friendly for future livery painters").  Background on a COPY of the main file.
#   Painter template = what a livery painter expects to open in Photoshop:
#   * LH SIDE and RH SIDE: the whole fuselage skin nose to tail, one continuous piece per side, upright (crown at the top), seen from
#     outside (LH nose LEFT, RH nose RIGHT - text painted in 2D reads correctly on the aircraft), developed exactly: u = station (STA),
#     v = arc length round the skin from the crown line. A horizontal line in the image = a line at constant distance from the crown
#     (window line, cheatline); vertical lines = frames. No stretch round the girth; along the length only the surface slope
#     (nose / tail cone, <= ~13 % at the cockpit roof).
#   * Doors, hatches, the document / power doors, belly-fairing doors, window retainers and screws: their OUTER faces are mapped IN PLACE
#     inside the side / fairing they sit in -> a stripe painted across a door continues on the door (no separate door art).
#   * DORSAL fairing as seen from above (nose left, centreline straight), BELLY fairing as seen from below (nose left), RADOME free.
#   * Everything else (door insides, stairs, frames, arms, liners, APU, jambs ...) packed below at the same texel density; hidden faces
#     (inner skin, opening jambs, fairing undersides) at 1/8.  One texel density everywhere: d px/m at 8192.
#   usage: blender -b <main.blend> --python _uvf_build2.py -- <args.json>
import bpy, bmesh, math, json, sys, os, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = json.load(open(sys.argv[sys.argv.index('--')+1])); OUT = A['out']; os.makedirs(OUT, exist_ok=True)
UVN = 'UV_TEX'; RES = 8192; R = {'t0': time.time(), 'args': {k: v for k, v in A.items() if k != 'views'}}
SETL = [n for n in json.load(open(r"C:\dev\do328jet\blender\tools\ext5\texsets_draft.json"))['FUSELAGE']['objects']]
INPLACE = A['inplace']                      # objects whose outer faces are mapped in place
MARG = A.get('margin_px', 32) / RES; GAP = A.get('gap_px', 8) / RES
def T(): return time.time() - R['t0']
try:
    sc = bpy.context.scene; sc.frame_set(0)
    objs = [bpy.data.objects[n] for n in SETL if bpy.data.objects.get(n) is not None and bpy.data.objects[n].type == 'MESH']
    R['missing'] = [n for n in SETL if bpy.data.objects.get(n) is None]
    fu = bpy.data.objects['FUS_Fuselage']; MF = fu.matrix_world
    zb = {}
    for v in fu.data.vertices:
        p = MF @ v.co; k = int(math.floor(p.y/0.05)); a = zb.setdefault(k, [9e9, -9e9]); a[0] = min(a[0], p.z); a[1] = max(a[1], p.z)
    def zc(y):
        k = int(math.floor(y/0.05)); a = zb.get(k) or zb.get(k-1) or zb.get(k+1) or [2.0, 2.0]; return 0.5*(a[0]+a[1])
    def outer_mask(o):
        me = o.data; M = o.matrix_world; R3 = M.to_3x3(); m = np.zeros(len(me.polygons), bool)
        if o.name == 'FUS_Fuselage':
            at = me.attributes['fq_part']; vals = np.zeros(len(me.polygons), np.int32); at.data.foreach_get('value', vals); return vals == 0
        for p in me.polygons:
            c = M @ p.center; n = (R3 @ p.normal).normalized(); r = c - Vector((0, c.y, zc(c.y)))
            m[p.index] = r.length > 1e-6 and n.dot(r.normalized()) > 0.1
        return m
    def bvh_faces(o, mask):
        me = o.data; M = o.matrix_world; V = [M @ v.co for v in me.vertices]
        P = [list(p.vertices) for p in me.polygons if mask[p.index]]
        return BVHTree.FromPolygons(V, P, all_triangles=False)
    OUTM = {o.name: outer_mask(o) for o in objs}
    SURF = {'FUS': bpy.data.objects['FUS_Fuselage'], 'DOR': bpy.data.objects['FUS_DorsalQuad'], 'BEL': bpy.data.objects['FUS_BellyQuad']}
    BV = {k: bvh_faces(o, OUTM[o.name]) for k, o in SURF.items()}
    # ------------------------------------------------------------ contour tables: signed arc length s(theta) per 1 cm station bin
    DT = 0.5; TH = np.arange(-180.0, 180.0 + 1e-9, DT); DY = 0.01
    def table(key, down):
        o = SURF[key]; W = [o.matrix_world @ Vector(c) for c in o.bound_box]
        y0 = min(w.y for w in W) - 0.005; y1 = max(w.y for w in W) + 0.005; ys = np.arange(y0, y1 + DY, DY)
        S = np.zeros((len(ys), len(TH))); RR = np.zeros((len(ys), len(TH))); ok = np.zeros(len(ys), bool); bv = BV[key]
        for i, y in enumerate(ys):
            c = Vector((0.0, float(y), zc(float(y)))); r = np.full(len(TH), np.nan)
            for j, t in enumerate(TH):
                tr = math.radians(t); d = Vector((math.sin(tr), 0.0, -math.cos(tr) if down else math.cos(tr)))
                h = bv.ray_cast(c, d, 4.0)
                if h[0] is not None: r[j] = h[3]
            good = ~np.isnan(r)
            if good.sum() < 4: continue
            r = np.interp(TH, TH[good], r[good])                       # fill openings / ends
            seg = np.sqrt((r[1:]*math.radians(DT))**2 + np.diff(r)**2)  # arc length between samples
            cum = np.concatenate([[0.0], np.cumsum(seg)]); j0 = int(np.argmin(np.abs(TH))); S[i] = cum - cum[j0]; RR[i] = r; ok[i] = True
        # bins without a section: copy the nearest good bin
        gi = np.where(ok)[0]
        for i in np.where(~ok)[0]: S[i] = S[gi[np.argmin(np.abs(gi - i))]]; RR[i] = RR[gi[np.argmin(np.abs(gi - i))]]
        return {'y0': y0, 'ys': ys, 'S': S, 'RR': RR, 'down': down, 'y1': y1}
    TAB = {'FUS': table('FUS', False), 'BEL': table('BEL', True)}          # r3: the dorsal is unwrapped (minimum stretch), not analytic
    R['tables_s'] = round(T(), 1)
    def theta_of(key, P, side=None):
        tb = TAB[key]; zcv = np.array([zc(float(v)) for v in P[:, 1]]); dz = (P[:, 2] - zcv) * (-1.0 if tb['down'] else 1.0)
        if side is None: return np.degrees(np.arctan2(P[:, 0], dz)), np.hypot(P[:, 0], dz)
        # r3: a face's loops are taken on ITS side of the crown / belly seam (|x|): no +-180 deg wrap at the belly
        return side * np.degrees(np.arctan2(np.abs(P[:, 0]), dz)), np.hypot(P[:, 0], dz)
    def tab_interp(key, name, y, th):
        tb = TAB[key]; fi = np.clip((y - tb['y0']) / DY, 0, len(tb['ys']) - 1.000001); i0 = np.floor(fi).astype(int); f = fi - i0
        tj = np.clip((th + 180.0) / DT, 0, len(TH) - 1.000001); j0 = np.floor(tj).astype(int); g = tj - j0; Q = tb[name]
        a = Q[i0, j0]*(1-g) + Q[i0, j0+1]*g; b = Q[i0+1, j0]*(1-g) + Q[i0+1, j0+1]*g
        return a*(1-f) + b*f
    def s_of(key, P, side=None):
        """P (n,3) world -> signed arc length (n,) on that surface's table"""
        tb = TAB[key]; y = P[:, 1]
        th = theta_of(key, P, side)[0]
        fi = np.clip((y - tb['y0']) / DY, 0, len(tb['ys']) - 1.000001); i0 = np.floor(fi).astype(int); f = fi - i0
        tj = np.clip((th + 180.0) / DT, 0, len(TH) - 1.000001); j0 = np.floor(tj).astype(int); g = tj - j0
        S = tb['S']
        a = S[i0, j0]*(1-g) + S[i0, j0+1]*g; b = S[i0+1, j0]*(1-g) + S[i0+1, j0+1]*g
        return a*(1-f) + b*f
    # ------------------------------------------------------------ texel density from the side length
    W = [MF @ Vector(c) for c in fu.bound_box]; FY0 = min(w.y for w in W); FY1 = max(w.y for w in W)
    d = math.floor((RES - 2*A.get('margin_px', 32)) / (FY1 - FY0)); k = d / RES; R['px_per_m'] = d; R['fus_len'] = round(FY1 - FY0, 3)
    for o in objs:
        me = o.data
        if me.uv_layers.get(UVN) is None: me.uv_layers.new(name=UVN)
        me.uv_layers.active = me.uv_layers[UVN]
    def loops_world(o):
        me = o.data; M = o.matrix_world; nv = len(me.vertices); co = np.zeros(nv*3); me.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3); Mn = np.array(M); co = co @ Mn[:3, :3].T + Mn[:3, 3]
        lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv); return co[lv]
    def poly_arrays(o):
        me = o.data; ls = np.zeros(len(me.polygons), np.int64); lt = np.zeros(len(me.polygons), np.int64)
        me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt)
        cen = np.zeros(len(me.polygons)*3); me.polygons.foreach_get('center', cen); cen = cen.reshape(-1, 3)
        Mn = np.array(o.matrix_world); cen = cen @ Mn[:3, :3].T + Mn[:3, 3]; return ls, lt, cen
    UV = {o.name: np.full((len(o.data.loops), 2), np.nan) for o in objs}      # final UVs (loops)
    DONE = {o.name: np.zeros(len(o.data.polygons), bool) for o in objs}
    GROUPC = {o.name: np.zeros(len(o.data.polygons), np.int8) for o in objs}   # 1 LH, 2 RH, 3 dorsal, 4 belly, 5 in-place door, 6 other, 7 hidden
    # ------------------------------------------------------------ which surface each in-place object sits on
    PLACE = {}
    for n in INPLACE:
        o = bpy.data.objects.get(n)
        if o is None: continue
        ls, lt, cen = poly_arrays(o); m = OUTM[n]
        if not m.any(): continue
        best = None; C = cen[m]
        for key in ('FUS', 'BEL'):
            tb = TAB[key]
            if C[:, 1].min() < tb['y0'] or C[:, 1].max() > tb['y1']: continue
            th, rr = theta_of(key, C); rt = tab_interp(key, 'RR', C[:, 1], th); err = float(np.median(np.abs(rr - rt)))
            if best is None or err < best[1]: best = (key, err)
        R.setdefault('inplace_err', {})[n] = None if best is None else [best[0], round(best[1], 4)]
        if best and best[1] < 0.03: PLACE[n] = best[0]
    R['inplace'] = {n: PLACE.get(n, 'none') for n in INPLACE}
    # ------------------------------------------------------------ analytic islands (local metres, origin at their own min corner)
    # FUS LH / RH sides: (u, v) metres; LH u = y - FY0, v = -s (crown 0, going down negative); RH u = FY1 - y, v = s (s < 0 on RH)
    sideL = []; sideR = []; fairD = []; fairB = []          # lists of (obj name, face mask)
    def assign(o, mask_faces, key):
        n = o.name; ls, lt, cen = poly_arrays(o); P = loops_world(o); uv = UV[n]
        fidx = np.where(mask_faces)[0]
        if len(fidx) == 0: return
        loop_ids = np.concatenate([np.arange(ls[f], ls[f] + lt[f]) for f in fidx])
        face_of = np.concatenate([np.full(lt[f], f) for f in fidx])
        y = P[loop_ids, 1]
        if key == 'FUS':
            side = np.where(cen[face_of, 0] >= 0, 1, -1)            # face side by its centre
            s = s_of(key, P[loop_ids], side)
        else:
            s = s_of(key, P[loop_ids])
        if key == 'FUS':
            # a loop on the other side of the crown/belly than its face: keep its s continuous across the seam
            u = np.where(side > 0, y - FY0, FY1 - y); v = np.where(side > 0, -s, s)
            uv[loop_ids, 0] = u; uv[loop_ids, 1] = v
            GROUPC[n][fidx] = np.where(cen[fidx, 0] >= 0, 1, 2)
            if o.name != 'FUS_Fuselage': GROUPC[n][fidx] = 5
            for f in fidx: (sideL if cen[f, 0] >= 0 else sideR).append((n, f))
        elif key == 'DOR':
            uv[loop_ids, 0] = y; uv[loop_ids, 1] = -s; GROUPC[n][fidx] = 3 if o.name == 'FUS_DorsalQuad' else 5
            fairD.extend((n, f) for f in fidx)
        else:
            uv[loop_ids, 0] = y; uv[loop_ids, 1] = s; GROUPC[n][fidx] = 4 if o.name == 'FUS_BellyQuad' else 5
            fairB.extend((n, f) for f in fidx)
        DONE[n][fidx] = True
    assign(SURF['FUS'], OUTM['FUS_Fuselage'], 'FUS'); assign(SURF['BEL'], OUTM['FUS_BellyQuad'], 'BEL')
    for n, key in PLACE.items(): assign(bpy.data.objects[n], OUTM[n], key)
    R['analytic_s'] = round(T(), 1)
    # ------------------------------------------------------------ everything else: Blender unwraps into the UV layer, then read back
    def edit_select(o, mask):
        for x in bpy.context.view_layer.objects: x.select_set(False)
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.mode_set(mode='OBJECT')
        sel = np.asarray(mask, bool); o.data.polygons.foreach_set('select', sel)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    sc.tool_settings.use_uv_select_sync = True
    HIDF = {}
    for o in objs:
        n = o.name; me = o.data; rest = ~DONE[n]
        if not rest.any(): continue
        if n == 'FUS_DorsalQuad':
            om = OUTM[n]; HIDF[n] = ~om
            bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table()
            for e in bm.edges:
                fs = e.link_faces
                if len(fs) == 2 and om[fs[0].index] != om[fs[1].index]: e.seam = True
            bm.to_mesh(me); bm.free()
            edit_select(o, om)
            try: bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, margin=0.0, iterations=20, no_flip=True)
            except Exception: bpy.ops.uv.unwrap(method='CONFORMAL', fill_holes=True, margin=0.0)
            bpy.ops.object.mode_set(mode='OBJECT')
            edit_select(o, ~om); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode='OBJECT')
        elif n in ('FUS_Fuselage', 'FUS_BellyQuad'):
            hid = rest.copy(); HIDF[n] = hid
            if n == 'FUS_Fuselage':
                at = me.attributes['fq_part']; vals = np.zeros(len(me.polygons), np.int32); at.data.foreach_get('value', vals)
                inner = vals == 1; misc = vals >= 2
                # inner skin: conformal with crown / belly / class seams
                bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); Mw = o.matrix_world
                for e in bm.edges:
                    fs = e.link_faces
                    if len(fs) == 2 and vals[fs[0].index] != vals[fs[1].index]: e.seam = True; continue
                    a, b = Mw @ e.verts[0].co, Mw @ e.verts[1].co
                    if abs(a.x) < 0.0005 and abs(b.x) < 0.0005: e.seam = True
                bm.to_mesh(me); bm.free()
                edit_select(o, inner); bpy.ops.uv.unwrap(method='CONFORMAL', fill_holes=True, margin=0.0); bpy.ops.object.mode_set(mode='OBJECT')
                edit_select(o, misc); bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
                bpy.ops.object.mode_set(mode='OBJECT')
            else:
                edit_select(o, rest); bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
                bpy.ops.object.mode_set(mode='OBJECT')
        elif n == 'FUS_Radome':
            # cut along the bottom centreline, conformal; hidden inside faces separate
            bm = bmesh.new(); bm.from_mesh(me); bm.edges.ensure_lookup_table(); Mw = o.matrix_world; om = OUTM[n]
            for e in bm.edges:
                fs = e.link_faces
                if len(fs) == 2 and om[fs[0].index] != om[fs[1].index]: e.seam = True; continue
                a, b = Mw @ e.verts[0].co, Mw @ e.verts[1].co
                if abs(a.x) < 0.0005 and abs(b.x) < 0.0005 and a.z < zc(a.y) and b.z < zc(b.y): e.seam = True
            bm.to_mesh(me); bm.free()
            edit_select(o, rest); bpy.ops.uv.unwrap(method='CONFORMAL', fill_holes=True, margin=0.0); bpy.ops.object.mode_set(mode='OBJECT')
            HIDF[n] = ~om
        else:
            edit_select(o, rest); bpy.ops.uv.smart_project(angle_limit=math.radians(40), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
            bpy.ops.object.mode_set(mode='OBJECT')
        lay = me.uv_layers[UVN].data; tmp = np.zeros(len(me.loops)*2); lay.foreach_get('uv', tmp); tmp = tmp.reshape(-1, 2)
        ls, lt, cen = poly_arrays(o)
        for f in np.where(rest)[0]: UV[n][ls[f]:ls[f]+lt[f]] = tmp[ls[f]:ls[f]+lt[f]]
    R['unwrap_s'] = round(T(), 1)
    # ------------------------------------------------------------ islands of the unwrapped rest (UV connectivity), scaled to the density
    items = []          # dict(kind, members [(obj, faces np.array)], uv bbox in UV units, rot)
    def faces_area(o):
        me = o.data; a = np.zeros(len(me.polygons)); me.polygons.foreach_get('area', a); return a
    def uv_poly_area(uv, ls, lt, f):
        pts = uv[ls[f]:ls[f]+lt[f]]; x = pts[:, 0]; y = pts[:, 1]; return 0.5*abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    for o in objs:
        n = o.name; me = o.data; rest = ~DONE[n]
        if not rest.any(): continue
        ls, lt, cen = poly_arrays(o); uv = UV[n]; ar = faces_area(o); hid = HIDF.get(n, np.zeros(len(me.polygons), bool))
        # union-find over faces that share an edge with identical UVs
        par = np.arange(len(me.polygons))
        def f_(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        edge_map = {}
        lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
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
        Pw = loops_world(o)
        for g in groups.values():
            g = np.array(g); a3 = ar[g].sum(); au = sum(uv_poly_area(uv, ls, lt, f) for f in g)
            if a3 < 1e-10 or au < 1e-14: continue
            sc_ = math.sqrt(a3 / au) * k; ishid = bool(hid[g].all())
            if not ishid and a3 > 0.5:          # r3: big visible free island (dorsal, radome): station along +u, as seen from outside
                li0 = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in g]); q = uv[li0] - uv[li0].mean(0); yy = Pw[li0, 1] - Pw[li0, 1].mean()
                gu = np.linalg.lstsq(q, yy, rcond=None)[0]; ang = math.atan2(gu[1], gu[0]); ca, sa = math.cos(-ang), math.sin(-ang)
                q = q @ np.array([[ca, sa], [-sa, ca]])
                # winding check: q rows are the faces of g in order (li0 = concatenated loops), signed area < 0 = mirrored -> flip v
                sgn = 0.0; off = 0
                for f in g:
                    p = q[off:off+lt[f]]; off += lt[f]
                    sgn += 0.5*(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))
                if sgn < 0: q[:, 1] *= -1.0
                R.setdefault('aligned', []).append({'obj': n, 'faces': int(len(g)), 'area_m2': round(float(a3), 3), 'mirrored_fixed': bool(sgn < 0)})
                uv[li0] = q + uv[li0].mean(0)
            if ishid: sc_ *= A.get('hid_scale', 0.125)
            li = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in g]); c = uv[li].mean(axis=0); uv[li] = (uv[li] - c) * sc_
            GROUPC[n][g] = 7 if ishid else (3 if n == 'FUS_DorsalQuad' else 6)
            items.append({'kind': 'hid' if ishid else 'part', 'members': [(n, g)]})
    # analytic fairing islands (dorsal / belly incl. their in-place doors) -> UV units
    for lst, kind in ((fairD, 'dorsal'), (fairB, 'belly')):
        if not lst: continue
        mem = {}
        for n, f in lst: mem.setdefault(n, []).append(f)
        members = [(n, np.array(fs)) for n, fs in mem.items()]
        for n, fs in members:
            ls, lt, cen = poly_arrays(bpy.data.objects[n]); li = np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in fs]); UV[n][li] *= k
        items.append({'kind': kind, 'members': members})
    R['items'] = len(items)
    # ------------------------------------------------------------ place the two sides at the top of the tile
    def loops_of(n, fs):
        ls, lt, cen = poly_arrays(bpy.data.objects[n]); return np.concatenate([np.arange(ls[f], ls[f]+lt[f]) for f in fs])
    def group_loops(lst):
        mem = {}
        for n, f in lst: mem.setdefault(n, []).append(f)
        return {n: loops_of(n, fs) for n, fs in mem.items()}
    GL = group_loops(sideL); GR = group_loops(sideR)
    def bbox(G):
        allp = np.concatenate([UV[n][li] for n, li in G.items()]); return allp.min(axis=0), allp.max(axis=0)
    # LH: v = -s (<= 0 below the crown); top of the tile = crown at 1 - MARG
    lo, hi = bbox(GL); hL = (hi[1] - lo[1]) * k
    for n, li in GL.items(): UV[n][li, 0] = MARG + (UV[n][li, 0] - 0.0) * k; UV[n][li, 1] = 1.0 - MARG - (hi[1] - UV[n][li, 1]) * k
    lo2, hi2 = bbox(GR); vtopR = 1.0 - MARG - hL - 4*GAP
    for n, li in GR.items(): UV[n][li, 0] = MARG + (UV[n][li, 0] - 0.0) * k; UV[n][li, 1] = vtopR - (hi2[1] - UV[n][li, 1]) * k
    hR = (hi2[1] - lo2[1]) * k; vfree = vtopR - hR - 4*GAP
    R['sides'] = {'LH_px': [round((FY1-FY0)*d), round(hL*RES)], 'RH_px': [round((FY1-FY0)*d), round(hR*RES)], 'free_top_v': round(vfree, 4)}
    # ------------------------------------------------------------ shelf-pack the other items into [MARG, 1-MARG] x [MARG, vfree]
    for it in items:
        pts = np.concatenate([UV[n][loops_of(n, fs)] for n, fs in it['members']]); it['lo'] = pts.min(axis=0); it['hi'] = pts.max(axis=0)
        w, h = it['hi'] - it['lo']; it['rot'] = bool(h > w and it['kind'] in ('part', 'hid')); it['w'], it['h'] = (h, w) if it['rot'] else (w, h)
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
    st = {}; flips = {}
    for o in objs:
        n = o.name; me = o.data; uv = UV[n]
        if np.isnan(uv).any(): R.setdefault('nan_loops', {})[n] = int(np.isnan(uv).any(axis=1).sum()); uv = np.nan_to_num(uv)
        me.uv_layers[UVN].data.foreach_set('uv', uv.astype(np.float32).ravel())
        ls, lt, cen = poly_arrays(o); ar = faces_area(o); vis = GROUPC[n] != 7
        au = np.array([uv_poly_area(uv, ls, lt, f) for f in range(len(ls))])
        sg = np.array([0.5*(np.dot(uv[ls[f]:ls[f]+lt[f], 0], np.roll(uv[ls[f]:ls[f]+lt[f], 1], -1)) - np.dot(uv[ls[f]:ls[f]+lt[f], 1], np.roll(uv[ls[f]:ls[f]+lt[f], 0], -1))) for f in range(len(ls))])
        m = vis & (ar > 1e-6)
        if m.any():
            dens = np.sqrt(au[m] / ar[m]) * RES
            st[n] = {'px_per_m': round(float(np.sqrt(au[m].sum()/ar[m].sum())*RES)), 'p5': round(float(np.percentile(dens, 5))), 'p95': round(float(np.percentile(dens, 95))),
                     'flipped': int((sg[m] < 0).sum()), 'groups': {int(g): int((GROUPC[n] == g).sum()) for g in np.unique(GROUPC[n])}}
    R['stats'] = st
    np.savez_compressed(os.path.join(OUT, 'uvf_dump.npz'), **{('uv__' + n): UV[n].astype(np.float32) for n in UV},
                        **{('ls__' + n): poly_arrays(bpy.data.objects[n])[0].astype(np.int32) for n in UV},
                        **{('lt__' + n): poly_arrays(bpy.data.objects[n])[1].astype(np.int16) for n in UV},
                        **{('gc__' + n): GROUPC[n] for n in UV})
    for o in objs: o['tex_set'] = 'FUSELAGE'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'DO328JET_review_uvf2.blend'), copy=True)
    R['saved_copy'] = True; R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]
R['sec'] = round(T(), 1)
json.dump(R, open(os.path.join(OUT, 'report.json'), 'w'), indent=1, default=str)
print('UVF2', R.get('ok'), R['sec'])
