# DO328JET - glareshield body v7 (2026-10-11).  exec'd by build_glare.py section 1 when GLARE['v7'] is set (needs its namespace: GL, MB,
# mat, C_CK, C_GS, made, glass_bottom, kill).  PANEL FRAME: _register.py lifts the panel group by reg_dz afterwards, so the airframe
# references (windshield glass) are taken down by reg_dz here.
#   section per |u| (STA, WL): face (navy, the FGP plane) zb -> crease zt; level underside (navy, shaded) aft to a 13 mm black rubber
#   bead whose aft edge is the lip line; black deck from the bead top forward to the windshield bottom; closed underneath.
#   top lines flat to |u| 0.22, then straight (the author: 'They should pretty much be perfectly straight'); face ends at |u| 0.62 in a
#   short black end; outboard of it only the underside + bead + deck, to the lip end (0.678) and the post (0.715).
#   CKPT_GSEar_<L|R>: light-grey lining under each end (the author's red outline): from the black trim (face-plane strip T -> hook) and the
#   lip down to the measured seam line (v7.1, 2026-10-11 'This can use another pass'), a ledge / skirt from the seam to the panel-wing
#   top; the dark soffit end between the face bottom and the trim; the trim itself (black tube).
V7 = GL['v7']; RDZ = V7['reg_dz']
def v7_zt(u):
    return V7['zt_c']-V7['zt_k']*max(0.0, abs(u)-V7['zt_u0'])
def v7_zb(u):
    a = abs(u)
    if a <= V7['zb_u1']: return GL['zb_c']
    t = min(1.0, (a-V7['zb_u1'])/(V7['face_end_u']-V7['zb_u1'])); return GL['zb_c']+(V7['zb_end']-GL['zb_c'])*t
def v7_lipy(u):
    t = max(0.0, min(1.0, (abs(u)-V7['zt_u0'])/(V7['lip_end_u']-V7['zt_u0']))); return V7['lipy_c']+(V7['lipy_end']-V7['lipy_c'])*t
def face_y(z): return GL['lip_sta']-GL['lean_k']*(z-GL['zb_c'])
def g_zt(u): return v7_zt(u)
def g_h(u): return max(0.0, v7_zt(u)-v7_zb(u))
r_ = V7['bead_r']; ue = V7['face_end_u']; ul = V7['lip_end_u']; upost = V7['post_u']
_up = sorted(set([round(0.02*k, 4) for k in range(int(ue/0.02)+1)] +
                 [V7['zt_u0'], V7['zb_u1'], ue-0.004, ue, ue+0.006, 0.64, 0.66, ul, 0.697, upost]))
us = sorted(set([-u for u in _up if u > 0] + _up))
RINGS = []
for u in us:
    a = abs(u); zt = v7_zt(u); ly = v7_lipy(u)
    zb = v7_zb(u) if a <= ue+1e-6 else zt-0.004
    yb = face_y(zb); yt = face_y(zt)
    gy, gz = glass_bottom(u); gz -= RDZ
    cy, cz = ly-r_, zt+r_
    bead = [(cy+r_*math.cos(math.radians(t_)), cz+r_*math.sin(math.radians(t_))) for t_ in (-90, -45, 0, 45, 90)]
    dy = gy+0.006; dz = min(gz-0.006, zt+2*r_-0.002)
    low = min(zb-0.002, dz-0.02)
    prof = [(yb, zb), (yt, zt), (cy-0.003, zt)]+bead+[(cy-0.006, zt+2*r_), (dy, dz), (dy, low)]
    RINGS.append([(u, y, z) for y, z in prof])
NR = len(RINGS[0])
SEGM = ['M_CkGlare', 'M_GS_Under']+['M_GS_Top']*7+['M_GS_Under', 'M_GS_Under']     # underside: shaded navy
Vg = [p for rr in RINGS for p in rr]; Fg = []; Mg = []
for i in range(len(RINGS)-1):
    a0, a1 = NR*i, NR*(i+1)
    tip = abs(RINGS[i][0][0]) > ue+1e-6 or abs(RINGS[i+1][0][0]) > ue+1e-6
    for k in range(NR):
        Fg.append((a0+k, a0+(k+1) % NR, a1+(k+1) % NR, a1+k))
        Mg.append('M_GS_Top' if (k == 0 and tip) else SEGM[k])
Fg.append(tuple(reversed(range(NR)))); Mg.append('M_GS_Top'); Fg.append(tuple(range(NR*(len(RINGS)-1), NR*len(RINGS)))); Mg.append('M_GS_Top')
kill("CKPT_Glareshield")
gb = MB(); gb.add(Vg, Fg, Mg, smooth=False)
gob = gb.build("CKPT_Glareshield", C_CK, sharp=30); made.append(gob.name)
gob["detail"] = ("Glareshield v7 (photo overhang measurement, the author's straight lines): navy face %.3f-%.3f (panel frame) on the FGP plane, "
                 "level underside to a %.0f mm black rubber bead at STA %.2f-%.2f (overhang ~%.0f mm at the centre), top lines flat to |BL| %.2f "
                 "then %.2f m/m down, face end |BL| %.2f, lip end %.3f, deck to the windshield bottom; registered +%.3f m by _register.py"
                 % (GL['zb_c'], V7['zt_c'], 2000*r_, V7['lipy_c'], V7['lipy_end'], (V7['lipy_c']-face_y(V7['zt_c']))*1000, V7['zt_u0'],
                    V7['zt_k'], ue, ul, RDZ))
cnt = [Mg.count('M_CkGlare'), Mg.count('M_GS_Top'), Mg.count('M_GS_Under')]
# ------------------------------------------------------------------ ears (light-grey lining under each end) + trim + soffit end
def _res(P, n):
    P = [Vector(p) for p in P]; L = [0.0]
    for a_, b_ in zip(P[:-1], P[1:]): L.append(L[-1]+(b_-a_).length)
    out = []
    for k in range(n):
        s_ = L[-1]*k/(n-1); j = max(i for i in range(len(L)-1) if L[i] <= s_+1e-12) if s_ < L[-1] else len(L)-2
        t_ = (s_-L[j])/max(1e-9, L[j+1]-L[j]); out.append(P[j].lerp(P[j+1], t_))
    return out
def _ear_v70(sg, em):
    """v7 ear (arc-length ruled between ear_top and ear_bot) - kept for reference / GL['v7']['ear_v'] < 71"""
    NE = 28; ROWS = 6
    top = _res(V7['ear_top'], NE); bot = _res(V7['ear_bot'], NE)
    grid_ = [[top[j].lerp(bot[j], i/ROWS) for j in range(NE)] for i in range(ROWS+1)]
    V = [(sg*p.x, p.y, p.z) for row in grid_ for p in row]; F = []
    for i in range(ROWS):
        for j in range(NE-1):
            a_, b_, c_, d_ = i*NE+j, i*NE+j+1, (i+1)*NE+j+1, (i+1)*NE+j
            f = (a_, b_, c_) if j == 0 else (a_, b_, c_, d_)
            F.append(f if sg > 0 else tuple(reversed(f)))
    v0, v1, v2 = (Vector(V[k]) for k in F[len(F)//2][:3]); nrm = (v1-v0).cross(v2-v0)
    if nrm.y+nrm.z < 0: F = [tuple(reversed(f)) for f in F]
    em.add(V, F, 'M_CkLiner', smooth=True)
# ---- v7.1 ear (see mainpanel_geom GLARE['v7'] comment): rows per BL station, no duplicate faces (the exporter already makes open
#      meshes double-sided; v7's reversed copies only z-fought).  Scene reads: the panel / wing / fairing top edge (minus their reg_dz) and
#      the airframe lining CKPT_Liner (never registered; compared in the panel frame as z - reg_dz).
_LIN = bpy.data.objects.get("CKPT_Liner"); _LBVH = None
if _LIN is not None:                    # the UNCUT lining (liner_earcut.py keeps it as mesh CKPT_Liner__src), world frame
    from mathutils.bvhtree import BVHTree
    _lme = bpy.data.meshes.get("CKPT_Liner__src") or _LIN.data; _LM = _LIN.matrix_world
    _LBVH = BVHTree.FromPolygons([_LM @ v.co for v in _lme.vertices], [tuple(pg.vertices) for pg in _lme.polygons])
def _liner_z(x, y, z_from):
    """panel-frame height of the airframe lining under (x, y), searching down from panel-frame z_from (None: no lining there)"""
    if _LBVH is None: return None
    loc, nrm_, fi, dist = _LBVH.ray_cast(Vector((x, y, z_from+RDZ)), Vector((0.0, 0.0, -1.0)), 0.6)
    return loc.z-RDZ if loc is not None else None
def _liner_up(x, y, z_below):
    """panel-frame height of the lining's CABIN-side surface above (x, y), searching up from panel-frame z_below (None: none)"""
    if _LBVH is None: return None
    loc, nrm_, fi, dist = _LBVH.ray_cast(Vector((x, y, z_below+RDZ)), Vector((0.0, 0.0, 1.0)), 0.5)
    return loc.z-RDZ if loc is not None else None
def _wing_top(tag, u):
    """panel-frame top-aft edge of the panel / panel wing / wing fairing at |BL| u (section through the evaluated meshes)"""
    dg_ = bpy.context.evaluated_depsgraph_get(); X = (1 if tag == 'L' else -1)*u; P_ = []
    for n in ('CKPT_Panel', 'CKPT_PanelWing_'+tag, 'CKPT_PanelWing_'+tag+'_Fairing'):
        o = bpy.data.objects.get(n)
        if o is None: continue
        rz = float(o.get('reg_dz', 0.0)); oe = o.evaluated_get(dg_); me = oe.to_mesh(); M = o.matrix_world; VV = [M @ v.co for v in me.vertices]
        for pg in me.polygons:
            vs = [VV[i] for i in pg.vertices]
            for a_, b_ in zip(vs, vs[1:]+vs[:1]):
                da, db = a_.x-X, b_.x-X
                if (da < 0) != (db < 0):
                    q = a_.lerp(b_, da/(da-db))
                    if 3.0 < q.y < 3.30: P_.append(Vector((q.x, q.y, q.z-rz)))
        oe.to_mesh_clear()
    if not P_: return None
    zt_ = max(p.z for p in P_); q = max([p for p in P_ if p.z > zt_-0.003], key=lambda p: p.y)
    # v7.3 (v0.60): a wing top beyond the lining (where the lifted panel group finally sits) is not a ledge target - the v0.59 wings
    # stood through the lining and the skin there, and the ledge followed them 2 cm out of the nose (build_glare runs before
    # build_mainpanel, so it sees the previous wing)
    if _LBVH is not None:
        sg_ = 1.0 if tag == 'L' else -1.0
        h_ = _LBVH.ray_cast(Vector((sg_*0.40, q.y, q.z+RDZ)), Vector((sg_, 0.0, 0.0)), 1.0)
        if h_[0] is not None and abs(h_[0].x) < abs(q.x)-0.004: return None
    return q
def _seam(u):
    if V7.get('ear_v72'):                         # v7.2: on the straight-on photo's rays at the lining (mainpanel_geom ear_seam_pts)
        P = V7['ear_seam_pts']
        if u <= P[0][0]: return Vector(P[0])
        for a_, b_ in zip(P[:-1], P[1:]):
            if a_[0] <= u <= b_[0]: return Vector(a_).lerp(Vector(b_), (u-a_[0])/max(1e-9, b_[0]-a_[0]))
        a_, b_ = Vector(P[-2]), Vector(P[-1]); return b_+(b_-a_)*((u-b_.x)/max(1e-9, b_.x-a_.x))
    a0, uk, k = V7['ear_seam_sta']; c2, c1, c0 = V7['ear_seam_wl']; tip = Vector(V7['ear_tip']); u0 = V7['ear_seam_u0']
    if u < u0:
        s0 = Vector((u0, a0, c2*u0*u0+c1*u0+c0)); t = (u-tip.x)/(u0-tip.x); return tip.lerp(s0, max(0.0, t))
    return Vector((u, a0+k*max(0.0, u-uk), c2*u*u+c1*u+c0))
def _top(u):
    P = V7['ear_top']
    if u <= P[0][0]: return Vector(P[0])
    for a_, b_ in zip(P[:-1], P[1:]):
        if a_[0] <= u <= b_[0]:
            t = (u-a_[0])/max(1e-9, b_[0]-a_[0]); return Vector(a_).lerp(Vector(b_), t)
    return Vector(P[-1])
def _plin(P, u, extrap=True):
    """point on a polyline sorted by x (= |BL|) at x = u; None outside unless extrap"""
    if u < P[0][0]-1e-9 or u > P[-1][0]+1e-9:
        if not extrap: return None
        a_, b_ = (Vector(P[0]), Vector(P[1])) if u < P[0][0] else (Vector(P[-2]), Vector(P[-1]))
        return b_+(b_-a_)*((u-b_.x)/max(1e-9, b_.x-a_.x)) if u > P[-1][0] else a_+(b_-a_)*((u-a_.x)/max(1e-9, b_.x-a_.x))
    for a_, b_ in zip(P[:-1], P[1:]):
        if a_[0] <= u <= b_[0]: return Vector(a_).lerp(Vector(b_), (u-a_[0])/max(1e-9, b_[0]-a_[0]))
    return Vector(P[-1])
def _seam2(u):
    """v7.5: the seam in the author's 2026-10-14 photo (lining above / light lip bar below); outboard of its last point it runs parallel to
    the v7.2 seam (same offset)"""
    P = V7['ear_seam2_pts']
    if u < P[0][0]-1e-9: return None
    if u <= P[-1][0]: return _plin(P, u)
    return _seam(u)+(Vector(P[-1])-_seam(P[-1][0]))
def _tpar(p, a, b):
    d = b-a; L2 = d.dot(d)
    return 0.0 if L2 < 1e-12 else max(0.0, min(1.0, (p-a).dot(d)/L2))
EAR_INFO = {}
def _ear_v71(sg, tag, em):
    tip = Vector(V7['ear_tip']); uo = V7['ear_u_out']; up = V7['ear_post_u']; NRw = V7['ear_rows']; clr = V7['ear_clear']
    a = math.radians(V7['ear_slope_deg']); dr = Vector((0.0, math.cos(a), math.sin(a)))
    us_ = sorted(set([round(x, 4) for x in [tip.x, 0.506, 0.510, 0.515, 0.520, 0.528, 0.535, 0.545, V7['ear_seam_u0'], V7['ear_strip_u']+0.008] +
                      [0.56+0.01*k for k in range(int(round((uo-0.56)/0.01))+1)] + [p[0] for p in V7['ear_top']] + [up, up+0.005]]))
    us_ = [u for u in us_ if tip.x-1e-9 <= u <= uo+1e-9]
    E = []; Lw = []; nclamp = 0; ntuck = 0; us_strip = V7['ear_strip_u']; h0, h1 = V7['ear_flange']; u0s = V7['ear_seam_u0']
    def flange_h(u):                            # the light strip under the seam (both photos): a vertical lip, 6 -> 16 mm, ends at ear_strip_u
        if u <= u0s: return h0*max(0.0, (u-tip.x)/(u0s-tip.x))
        if u <= us_strip: return h0+(h1-h0)*(u-u0s)/(us_strip-u0s)
        ho = V7.get('ear_wall_out', h1)                # v7.2: outboard of the strip end only a thin lip (the seam still reads as a line)
        return h1+(ho-h1)*min(1.0, (u-us_strip)/0.008)
    v72 = bool(V7.get('ear_v72')); cab = V7.get('ear_cabin', 0.005)
    v75 = bool(V7.get('ear_v75')); ST = []
    if v75: NRw = 9                               # 10 rows per station (see below): 0 .. groove .. trim .. top
    for u in us_:
        sm = _seam(u)
        if u <= up+1e-9:
            T = _top(u)
        elif v72:                               # v7.2: beyond the lip end the top runs on the lining's cabin side to ear_top_y
            lz = _liner_up(sg*u, V7['ear_top_y'], sm.z-0.10)
            T = Vector((u, V7['ear_top_y'], (lz-cab) if lz is not None else sm.z+0.10)); ntuck += 1
        else:                                   # beyond the lip end: on along the ear slope, tucked ear_tuck behind the lining
            T = None
            for k in range(1, 121):
                q = sm+dr*(0.005*k); lz = _liner_z(sg*u, q.y, q.z+0.10)
                if lz is not None and q.z < lz:
                    T = sm+dr*(0.005*k+V7['ear_tuck']); ntuck += 1; break
            if T is None: T = sm+dr*0.30
        if v75:
            # v7.5 (the author's photo 2026-10-14): rows split at the photo seam (groove), the photo bead (trim) and the top; per-row materials
            L_ = max(1e-6, (T-sm).length); g_ = V7['ear_groove']/L_; S2 = _seam2(u); TR = _plin(V7['ear_trim_pts'], u, extrap=False)
            if u > V7.get('ear_v75_umax', 9.0):        # outboard of the photo's seam: the v7.2 even rows, lining colour (tucked part)
                pr = [i/NRw for i in range(NRw+1)]; ST.append('out')
            elif S2 is None:
                pr = [i/NRw for i in range(NRw+1)]; ST.append(None)
            else:
                tn = min(max(_tpar(S2, sm, T), g_+0.01), 0.97-g_)
                tr = 1.0 if TR is None else max(_tpar(TR, sm, T), tn+g_+0.01)
                if TR is None and u < V7['ear_trim_pts'][0][0]: tr = tn+g_+0.01
                tr = min(tr, 1.0)
                pr = [0.0, 0.5*(tn-g_), tn-g_, tn+g_]+[tn+g_+(tr-tn-g_)*k/5.0 for k in (1, 2, 3, 4)]+[tr, 1.0]
                ST.append((tn, tr))
            rows = [sm.lerp(T, t_) for t_ in pr]
        else:
            rows = [sm.lerp(T, i/NRw) for i in range(NRw+1)]
        if v72 and u > tip.x+1e-6:              # v7.2: every row ear_cabin on the cabin side of the lining (none over the glareshield opening)
            for i in range(NRw+1):
                lz = _liner_up(sg*u, rows[i].y, rows[i].z-0.10)
                if lz is not None and rows[i].z > lz-cab: rows[i].z = lz-cab; nclamp += 1
            # v7.4 (v0.61, the author's v0.60 sim test: 'some clipping and funkiness near glareshield'): the 5 mm above were VERTICAL - where
            # the lining is a steep side wall that left the ear 1 mm off it (normal) and the two light surfaces crossed in shards.  Now
            # every row also keeps ear_cabin_n along the lining's normal, on its cabin side (towards the cockpit axis)
            if _LBVH is not None:
                cabn = V7.get('ear_cabin_n', 0.006)
                for i in range(NRw+1):
                    pw = Vector((sg*rows[i].x, rows[i].y, rows[i].z+RDZ))
                    loc, nrm_, fi, dist = _LBVH.find_nearest(pw, 0.10)
                    if loc is None: continue
                    nc = nrm_ if nrm_.dot(Vector((0.0, loc.y, 2.60))-loc) > 0 else -nrm_
                    sd = (pw-loc).dot(nc)
                    if sd < cabn:
                        pw = pw+nc*(cabn-sd); rows[i] = Vector((sg*pw.x, pw.y, pw.z-RDZ)); nclamp += 1
        if clr is not None and u > tip.x+1e-6:  # (optional) keep the ear clear of the lining - off since v7.1b: the lining under the ear is cut away
            last = NRw if u <= up+1e-9 else 1
            for i in range(last):
                lz = _liner_z(sg*u, rows[i].y, rows[i].z+0.10)
                if lz is not None and rows[i].z < lz+clr: rows[i].z = lz+clr; nclamp += 1
        E.append(rows)
        w = _wing_top(tag, u) if u > tip.x+1e-6 else None
        sm2 = rows[0]
        if w is None: Lw.append(sm2.copy())
        elif u <= us_strip+1e-9: Lw.append(Vector((u, w.y-0.003, min(sm2.z, w.z+0.002))))   # ledge at the seam height to the wing top edge;
                                                                      # v7.3: down to the wing top where that is lower (outboard of ~|BL| 0.66 a level
                                                                      # ledge ran forward out of the skin under the windshield sill)
        elif v72: Lw.append(sm2.copy())                                               # v7.2: no ledge / wall into the lining outboard
        else:                                                                         # v7.1c: vertical wall under the seam down into the
            lz = _liner_z(sg*u, sm2.y, sm2.z+0.02)                                     # lining (the darker band under the seam outboard of
            Lw.append(Vector((u, sm2.y, lz-V7['ear_wall_tuck'])) if lz is not None and lz < sm2.z else   # the strip in both photos)
                      Vector((u, w.y-0.003, min(w.z+0.002, sm2.z))))
    n = len(us_); R = len(E[0])
    def band_mat(u):                             # v7.5: the strip between the v7.2 seam and the photo seam
        if u < V7['ear_bar_u'][0]: return 'M_CkPanel'           # inboard of the photo's lip bar: panel colour (the panel shows there)
        return 'M_CkLiner'                                       # the light lip bar; outboard of it the lining
    # ear surface (seam -> lip / tuck)
    V = [(sg*p.x, p.y, p.z) for rows in E for p in rows]; F = []; FM = []
    for i in range(n-1):
        for r in range(R-1):
            a_, b_, c_, d_ = i*R+r, (i+1)*R+r, (i+1)*R+r+1, i*R+r+1
            F.append((a_, b_, c_) if i == 0 else (a_, b_, c_, d_))        # station 0 is the tip (all rows meet)
            if v75:
                um = 0.5*(us_[i]+us_[i+1]); none_ = ST[i] is None or ST[i+1] is None; out_ = ST[i] == 'out' or ST[i+1] == 'out'
                if out_: FM.append('M_CkLiner')
                elif none_: FM.append('M_CkPanel')
                elif r <= 1: FM.append(band_mat(um))
                elif r == 2: FM.append('M_GS_Top')                         # the seam line (dark groove)
                elif r >= 8: FM.append('M_CkGlare')                        # above the bead: the glareshield end comes down to it
                else: FM.append('M_CkLiner')
            else: FM.append('M_CkLiner')
    # ledge (inboard: seam -> wing top edge) / wall (outboard: seam straight down into the lining), own vertices so the seam reads as a crease
    V2 = []
    for i in range(n): V2 += [(sg*Lw[i].x, Lw[i].y, Lw[i].z), (sg*E[i][0].x, E[i][0].y, E[i][0].z)]
    F2 = [((2*i, 2*(i+1), 2*(i+1)+1, 2*i+1) if i > 0 else (0, 2, 3)) for i in range(n-1)
          if not (v72 and us_[i+1] > us_strip+1e-9)]
    # flange: vertical lip at the seam plane, tip .. ear_strip_u (the bright strip under the seam line in both photos)
    V4 = []; fi_ = [i for i in range(n) if us_[i] <= us_strip+1e-9 or v72]
    for i in fi_: s_ = E[i][0]; V4 += [(sg*s_.x, s_.y, s_.z), (sg*s_.x, s_.y, s_.z-flange_h(us_[i]))]
    F4 = [((2*k, 2*(k+1), 2*(k+1)+1, 2*k+1) if k > 0 else (0, 2, 3)) for k in range(len(fi_)-1)]
    # outboard end cap (wing top, seam ... top)
    cap = ([E[-1][0]-Vector((0, 0, flange_h(us_[-1])))] if v72 else [Lw[-1]])+E[-1]; V3 = [(sg*p.x, p.y, p.z) for p in cap]; F3 = [tuple(range(len(V3)))]
    def orient(VV, FF, want):                    # want +1: normal towards aft / up (the cabin); -1: outboard
        k = len(FF)//2; v0, v1, v2 = (Vector(VV[j]) for j in FF[k][:3]); nrm = (v1-v0).cross(v2-v0)
        ok = (nrm.y+nrm.z > 0) if want > 0 else (nrm.x*sg > 0)
        return FF if ok else [tuple(reversed(f)) for f in FF]
    em.add(V, orient(V, F, 1), FM, smooth=True)
    # v7.5: ledge in panel colour inboard of ear_ledge_u (the photo shows the blue panel under the lip bar there), flange dark under the
    # lip bar (its shadow line), panel colour inboard of it
    F2m = []
    for i in range(n-1):
        if v72 and us_[i+1] > us_strip+1e-9: continue
        um = 0.5*(us_[i]+us_[i+1]); F2m.append('M_CkPanel' if (v75 and um < V7['ear_ledge_u']) else 'M_CkLiner')
    em.add(V2, orient(V2, F2, 1), F2m, smooth=True)
    em.add(V3, orient(V3, F3, -1), 'M_CkLiner', smooth=False)
    if F4:
        F4m = []
        for k in range(len(fi_)-1):
            um = 0.5*(us_[fi_[k]]+us_[fi_[k+1]]); b0, b1 = V7.get('ear_bar_u', (0.0, 0.0))
            F4m.append(('M_CkPanel' if um < b0 else 'M_GS_Under' if um <= b1 else 'M_CkLiner') if v75 else 'M_CkLiner')
        em.add(V4, F4, F4m, smooth=False)
    i75 = min(range(n), key=lambda i: abs(us_[i]-0.75)); i65 = min(range(n), key=lambda i: abs(us_[i]-0.65))
    EAR_INFO[tag] = dict(stations=n, clamped=nclamp, tucked=ntuck, seam_075=[round(c, 4) for c in E[i75][0]], top_end=[round(c, 4) for c in E[-1][-1]],
                         ledge_065=[round(c, 4) for c in Lw[i65]], seam_065=[round(c, 4) for c in E[i65][0]])
for sg, tag in ((1, 'L'), (-1, 'R')):
    kill("CKPT_GSEar_"+tag)
    em = MB()
    if V7.get('ear_v', 70) >= 71: _ear_v71(sg, tag, em)
    else: _ear_v70(sg, em)
    # dark soffit end: from the face bottom (zb, face plane) down to the trim, |u| tip..hook (the existing soffit covers |u| < 0.50)
    tr = _res(V7['ear_top'][1:6] if V7.get('ear_v75') else V7['ear_top'][:5], 12); sv = []; sf = []   # v7.5: from the tongue tip
    for p in tr:
        zb_ = v7_zb(p.x); sv += [(sg*p.x, face_y(zb_)-0.002, zb_-0.001), (sg*p.x, p.y-0.002, p.z+0.002)]
    for k in range(len(tr)-1):
        a_ = 2*k; f = (a_, a_+2, a_+3, a_+1) if sg > 0 else (a_, a_+1, a_+3, a_+2); sf.append(f)
    em.add(sv, sf, 'M_CkGlare' if V7.get('ear_v75') else 'M_GS_Under', smooth=False)   # v7.5: glareshield colour (photo: blue down to the bead)
    # black rubber trim along T -> hook top (tube, r 4 mm); v7.5: along the photo's bead from the tongue tip to the rounded end
    trim = _res(V7['ear_trim_pts'], 20) if V7.get('ear_v75') else _res(V7['ear_top'][:6], 16); R4 = 0.004; NS = 8; tv = []; tf = []
    for k, p in enumerate(trim):
        t_ = (trim[min(k+1, len(trim)-1)]-trim[max(k-1, 0)]).normalized(); a_ = t_.cross(Vector((1, 0, 0)))
        if a_.length < 1e-6: a_ = t_.cross(Vector((0, 1, 0)))
        a_.normalize(); b_ = t_.cross(a_)
        for m_ in range(NS):
            ang = 2*math.pi*m_/NS; q = p+a_*R4*math.cos(ang)+b_*R4*math.sin(ang); tv.append((sg*q.x, q.y, q.z))
    for k in range(len(trim)-1):
        for m_ in range(NS):
            a_, b_ = k*NS+m_, k*NS+(m_+1) % NS; f = (a_, b_, b_+NS, a_+NS); tf.append(f if sg > 0 else tuple(reversed(f)))
    em.add(tv, tf, 'M_GS_Top', smooth=True)
    eo = em.build("CKPT_GSEar_"+tag, C_GS, recalc=False, sharp=40); made.append(eo.name)
    eo["detail"] = ("Light-grey lining under the glareshield %s end (v7.1: the author's outline for the trim / hook / lip; lower edge = the seam line "
                    "triangulated in both photos (WL fit rms 0.9 mm), ruled per BL; light ledge forward to the panel-wing top inboard, skirt "
                    "down to the wing / fairing outboard; clear of the airframe lining, tucked behind it past the lip end), dark soffit end, "
                    "black rubber trim" % ('LH' if sg > 0 else 'RH'))
