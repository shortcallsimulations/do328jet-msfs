"""DO328JET glareshield coaming - flat sections r6 (r5 + glass-foot strip wherever the deck meets the glass higher than today: no gap above the seal)
r5: (r4 + GSCoaming overlap under the deck edge snapped onto the deck edge line: no step)
r4: (r3 + no bevel / sharp on the deck edge where GSCoaming now continues it flush)
r3: (r2 + continuous glass strip rule, centre-post deck edge kept, end face shortened 4.7 cm to the photo end, rounded nose kept)
r2: (r1 + coaming strip kept on the glass, slab strip at the glass, lip plan notch at |x| 0.47 smoothed, end-face plane fix)
r1 doc: (proposal; nothing is deployed).
Underside and top become three flat planes each (centre + two sides), folds on the vertical planes |x| = XF (existing mesh station),
values from the I-AIRX + clean photo fits (gs_design.py):
  underside  U(x,y) = U0 + SU (y - YF0) + BU max(|x| - XF, 0)
  deck (top) T(x,y) = AT + CT y      + BU max(|x| - XF, 0)       AT so the lip bead (13 mm) sits between them
Lip bead profile, plan shape (rounded tips), face bottoms, FGP / clocks / switches unchanged.  The face tops slide up/down in their own
face planes to meet U.  The deck (glareshield top + GSCoaming + end slabs) meets the windshield where its plane hits the glass (ray cast),
GSCoaming / slab rows are re-spaced in plan between that contact and the lip, the windshield seal strip follows the contact.
Usage: blender -b <main.blend> --factory-startup --python coaming_flat_r6.py -- <out.blend> <report.json>
"""
import bpy, bmesh, sys, json, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = argv[0], argv[1]
t0 = time.time()
XF, U0, SU, YF0, BU, CT, BEAD = 0.22, 2.9731, 0.2235, 3.4612, -0.2089, 0.240, 0.013
AT = U0 + SU * (3.5495 - YF0) + BEAD - CT * 3.5465
def U(x, y): return U0 + SU * (y - YF0) + BU * max(abs(x) - XF, 0.0)
def T(x, y): return AT + CT * y + BU * max(abs(x) - XF, 0.0)
R = {'params': dict(XF=XF, U0=U0, SU=SU, YF0=YF0, BU=BU, CT=CT, BEAD=BEAD, AT=AT)}
O = bpy.data.objects
dg = bpy.context.evaluated_depsgraph_get()
# ---------------------------------------------------------------- glass BVH (world)
g = O['GLASS_Cockpit']; ge = g.evaluated_get(dg); gm = ge.to_mesh(); Mg = g.matrix_world
GV = [Mg @ v.co for v in gm.vertices]; GP = [list(p.vertices) for p in gm.polygons]
GB = BVHTree.FromPolygons(GV, GP); ge.to_mesh_clear()
def contact(x, y_start):
    """walk forward (-y) on the deck plane from y_start; first glass hit -> y"""
    side = BU if abs(x) > XF else 0.0
    o = Vector((x, y_start, T(x, y_start))); d = Vector((0.0, -1.0, -CT)).normalized()
    hit = GB.ray_cast(o, d, 1.20)
    return None if hit[0] is None else hit[0].y
# ---------------------------------------------------------------- helpers
def world_verts(o): M = o.matrix_world; return M, M.inverted(), [M @ v.co for v in o.data.vertices]
def vmats(o):
    me = o.data; S = [set() for _ in me.vertices]
    for p in me.polygons:
        nm = o.material_slots[p.material_index].material.name if o.material_slots else ''
        for v in p.vertices: S[v].add(nm)
    return S
def stations(W, tol):
    xs = sorted(set(round(w.x / tol) for w in W)); st = {}
    for i, w in enumerate(W): st.setdefault(round(w.x / tol), []).append(i)
    return st
moves = {}
def setw(o, Minv, i, P, W):
    d = (P - W[i]).length; moves.setdefault(o.name, []).append(d); o.data.vertices[i].co = Minv @ P
# ---------------------------------------------------------------- lip plan: smooth the notch at the centre / end join (|x| 0.44-0.54)
LP = {}
for nm, tol in (('CKPT_Glareshield', 1e-4), ('CKPT_GSEnd5_Slab_L', 6e-4)):
    o = O[nm]; M = o.matrix_world
    for v in o.data.vertices:
        p = M @ v.co
        if p.x < 0.239: continue
        k = round(p.x, 3) if nm == 'CKPT_Glareshield' else round(p.x, 4)
        LP[k] = max(LP.get(k, -9.0), p.y)
LX = np.array(sorted(LP)); LY = np.array([LP[k] for k in LX])
fm = (LX >= 0.30) & ~((LX > 0.443) & (LX < 0.53))
LPF = np.polyfit(LX[fm], LY[fm], 3)
def DYf(ax):
    if ax < 0.42 or ax > 0.56: return 0.0
    w = min(1.0, (ax - 0.42) / 0.02, (0.56 - ax) / 0.02)
    return w * float(np.polyval(LPF, ax) - np.interp(ax, LX, LY))
R['lip_dy_mm'] = {str(round(float(a), 3)): round(1000 * DYf(float(a)), 2) for a in (0.42, 0.44, 0.45, 0.47, 0.4775, 0.485, 0.5, 0.515, 0.53, 0.55)}
# ================================================================ 1. CKPT_Glareshield (base mesh, 11 verts per station)
gs = O['CKPT_Glareshield']; M, Mi, W = world_verts(gs); VM = vmats(gs)
st = stations(W, 1e-4); NEWG = {}; fwd_line = {}; I273 = set()
for k, ids in st.items():
    x = W[ids[0]].x
    fw = sorted(ids, key=lambda i: (W[i].y, W[i].z))[:2]; fbot_, ftop_ = None, None
    fw = sorted(fw, key=lambda i: W[i].z); i274, i273 = fw
    fc = [i for i in ids if 'M_CkGlare' in VM[i]]; fc = sorted(fc, key=lambda i: W[i].z); i264, i265 = fc[0], fc[-1]
    bead = [i for i in ids if i not in (i274, i273, i264, i265)]
    i266 = min(bead, key=lambda i: (W[i].z, W[i].y)); i272 = min(bead, key=lambda i: (-W[i].z, W[i].y))
    # lip-under start = lowest-z bead vert with the smallest y; bead top start = highest-z with smallest y
    lo = [i for i in bead if abs(W[i].z - W[i266].z) < 1e-4]; i266 = min(lo, key=lambda i: W[i].y)
    hi = [i for i in bead if abs(W[i].z - W[i272].z) < 1e-4]; i272 = min(hi, key=lambda i: W[i].y)
    dyb = DYf(abs(x))
    zU = U(x, W[i266].y + dyb); zT = T(x, W[i272].y + dyb); dU = zU - W[i266].z; dT = zT - W[i272].z
    new = {}
    for i in bead:
        f = (W[i].z - W[i266].z) / (W[i272].z - W[i266].z); new[i] = W[i] + Vector((0, dyb, (1 - f) * dU + f * dT))
    # face top: slide along the face line 264 -> 265 onto U
    a, b = W[i264], W[i265]; dy, dz = b.y - a.y, b.z - a.z; bu = BU * max(abs(x) - XF, 0)
    t = (U0 + SU * (a.y - YF0) + bu - a.z) / (dz - SU * dy); new[i265] = a + (b - a) * t
    zt273 = T(x, W[i273].y)
    if abs(x) < 0.059: zt273 = max(zt273, W[i273].z)            # centre post foot: deck edge stays on the post
    new[i273] = Vector((W[i273].x, W[i273].y, zt273))
    if new[i273].z - 0.006 < W[i274].z: new[i274] = Vector((W[i274].x, W[i274].y, new[i273].z - 0.006))
    for i, P in new.items(): setw(gs, Mi, i, P, W)
    for i in ids: NEWG[(round(W[i].x, 4), round(W[i].y, 4), round(W[i].z, 4))] = new.get(i, W[i].copy())
    fwd_line[round(x, 4)] = (W[i273].y, new[i273].z); I273.add(i273)
# fold edges at |x| = XF: sharp + bevel weight on the top / underside / face lines
me = gs.data
sh = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
bw = me.attributes.get('bevel_weight_edge') or me.attributes.new('bevel_weight_edge', 'FLOAT', 'EDGE')
nf = 0
for e in me.edges:
    p, q = W[e.vertices[0]], W[e.vertices[1]]
    if abs(abs(p.x) - XF) < 1e-4 and abs(abs(q.x) - XF) < 1e-4:
        sh.data[e.index].value = True; bw.data[e.index].value = 1.0; nf += 1
nd = 0
for e in me.edges:
    a, b = e.vertices
    if a in I273 and b in I273 and min(abs(W[a].x), abs(W[b].x)) >= 0.0575:   # deck edge now continued flush by GSCoaming
        sh.data[e.index].value = False; bw.data[e.index].value = 0.0; nd += 1
R['glareshield_fold_edges'] = nf; R['deck_edge_unbevelled'] = nd
me.update()
# ---------------------------------------------------------------- forward contact (deck x glass) as a function of x
XS = np.round(np.arange(-0.80, 0.8001, 0.005), 4); CY = {}
for x in XS:
    if abs(x) < 0.055: continue
    y = contact(float(x), 3.52)
    if y is not None and 2.70 < y < 3.55: CY[float(x)] = y
R['contact_n'] = len(CY)
def cy_new(x):
    ks = np.array(sorted(CY)); return float(np.interp(x, ks, [CY[k] for k in ks]))
# ================================================================ 2. GSCoaming: re-space in y between the new contact and the aft edge, z on T
co = O['CKPT_GSCoaming']; M, Mi, W = world_verts(co)
ax = np.array(sorted(fwd_line)); ay = np.array([fwd_line[k][0] for k in ax])
def y_aft(x): return float(np.interp(x, ax, ay))
cs = {}
for i, w in enumerate(W): cs.setdefault(round(w.x, 2), []).append(i)
yf_old = {k: min(W[i].y for i in ids) for k, ids in cs.items()}
kx = np.array(sorted(yf_old)); ky = np.array([yf_old[k] for k in kx])
kz = np.array([min((W[i] for i in cs[k]), key=lambda p: p.y).z for k in kx])
for i, w in enumerate(W):
    ya = y_aft(w.x); yfo = float(np.interp(w.x, kx, ky)); yfn = cy_new(w.x)
    if w.y >= ya - 1e-4: setw(co, Mi, i, Vector((w.x, ya, T(w.x, ya))), W); continue
    zfo = float(np.interp(w.x, kx, kz))
    if T(w.x, yfn) > zfo + 0.001:                                # strip: front row stays on the glass, rest on the deck plane
        if w.y < yfo + 0.004: setw(co, Mi, i, w.copy(), W); continue
        sp = (ya - yfo) / 6.0; y0 = yfo + sp; y0n = yfo + max(sp, yfn - yfo + 0.008)
        yn = ya - (ya - w.y) / max(ya - y0, 1e-4) * (ya - y0n)
    else:                                                        # deck reaches the glass lower / further forward: extend
        yn = ya - (ya - w.y) / max(ya - yfo, 1e-4) * (ya - yfn)
    setw(co, Mi, i, Vector((w.x, yn, T(w.x, yn))), W)
sh = co.data.attributes.get('sharp_edge') or co.data.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE')
for e in co.data.edges:
    p, q = W[e.vertices[0]], W[e.vertices[1]]
    if abs(abs(p.x) - XF) < 1.5e-3 and abs(abs(q.x) - XF) < 1.5e-3: sh.data[e.index].value = True
co.data.update()
# ================================================================ 3. end slabs
face_top_y = {}
for s in 'LR':
    sl = O['CKPT_GSEnd5_Slab_' + s]; M, Mi, W = world_verts(sl); VM = vmats(sl)
    st = {}
    for i, w in enumerate(W): st.setdefault(round(w.x / 6e-4), []).append(i)
    for k, ids in st.items():
        cap = [i for i in ids if (round(W[i].x, 4), round(W[i].y, 4), round(W[i].z, 4)) in NEWG]
        for i in cap: setw(sl, Mi, i, NEWG[(round(W[i].x, 4), round(W[i].y, 4), round(W[i].z, 4))], W)
        ids_p = [i for i in ids if i not in cap]
        if not ids_p: continue
        x = W[ids_p[0]].x; ya = max(W[i].y for i in ids_p); ylip = ya - 0.0075
        bead = [i for i in ids_p if W[i].y > ylip]
        if len(bead) < 3: R.setdefault('slab_skip', []).append(round(x, 4)); continue
        lo = [i for i in bead if 'M_GS_Under' in VM[i]]
        i_bot = min(lo, key=lambda i: W[i].y) if lo else min(bead, key=lambda i: W[i].z)
        i_top = max([i for i in bead if W[i].y <= W[i_bot].y + 1e-4] or bead, key=lambda i: W[i].z)
        dyb = DYf(abs(x))
        dU = U(x, W[i_bot].y + dyb) - W[i_bot].z; dT = T(x, W[i_top].y + dyb) - W[i_top].z
        rest = [i for i in ids_p if i not in bead]
        topc = sorted([i for i in rest if 'M_GS_Under' not in VM[i]], key=lambda i: W[i].y)
        ty = [W[i].y for i in topc] + [W[i_top].y]; tz = [W[i].z for i in topc] + [W[i_top].z]
        yfo = min(W[i].y for i in ids_p); zfo = max(W[i].z for i in ids_p if W[i].y < yfo + 1e-4)
        yfn = cy_new(x); strip = T(x, yfn) > zfo + 0.001
        y2o = min([W[i].y for i in topc if W[i].y > yfo + 0.004] or [yfo + 0.01])
        R.setdefault('slab_strip_' + s, {})[str(round(x, 3))] = round(1000 * (yfn - yfo), 1)
        for i in ids_p:
            w = W[i]
            if i in bead:
                f = (w.z - W[i_bot].z) / max(W[i_top].z - W[i_bot].z, 1e-5); f = min(max(f, 0), 1)
                setw(sl, Mi, i, w + Vector((0, dyb, (1 - f) * dU + f * dT)), W); continue
            if strip:
                if w.y < yfo + 0.004: setw(sl, Mi, i, w.copy(), W); continue        # front row stays on the glass
                y2n = yfo + max(y2o - yfo, yfn - yfo + 0.008)
                wgt = (ylip - w.y) / max(ylip - y2o, 1e-4); wgt = min(max(wgt, 0.0), 1.0); yn = ylip - wgt * (ylip - y2n)
            else:
                wgt = (ylip - w.y) / max(ylip - yfo, 1e-4); wgt = min(max(wgt, 0.0), 1.0); yn = ylip - wgt * (ylip - yfn)
            under = w.z < float(np.interp(w.y, ty, tz)) - 0.002
            if not under: z = T(x, yn)
            elif w.y < yfo + 0.004: z = T(x, yn) - (zfo - w.z)            # front closing (knife edge)
            else: z = min(U(x, yn), T(x, yn) - 0.004)
            Pn = Vector((w.x, yn, z)); setw(sl, Mi, i, Pn, W)

    sl.data.update()
# ================================================================ 4. end faces: slide the top edge in the face plane onto U
for s in 'LR':
    fo = O['CKPT_GSEnd5_Face_' + s]; M, Mi, W = world_verts(fo); sg = 1.0 if s == 'L' else -1.0
    P = np.array([[w.x, w.y, w.z] for w in W])
    u = np.array([sg * 1.0, -0.214, -0.0815]); u /= np.linalg.norm(u)
    # face plane normal from the flat middle band (PCA)
    c = P.mean(0); Q = P - c
    PN = np.array([list(M.to_3x3() @ p.normal) for p in fo.data.polygons]); PA = np.array([p.area for p in fo.data.polygons])
    n = np.array([sg * 0.2, 0.95, 0.28]); n /= np.linalg.norm(n)
    for _ in range(4):
        k = PN @ n > math.cos(math.radians(8)); n = (PN[k] * PA[k, None]).sum(0); n /= np.linalg.norm(n)
    R['face_normal_' + s] = [round(float(a), 4) for a in n]
    vdir = np.cross(n, u); vdir /= np.linalg.norm(vdir)
    if vdir[2] < 0: vdir = -vdir
    uu = Q @ u
    # shorten: tip 4.7 cm inboard (photos: navy face ends ~0.64), last 6 cm rigid (rounded nose kept), 2 cm at the join fixed
    L0, L1 = uu.min(), uu.max(); SH = 0.047 / abs(u[0]); a_ = L0 + 0.02; b_ = L1 - 0.06
    def remap(t):
        if t <= a_: return t
        if t >= b_: return t - SH
        return a_ + (t - a_) * (b_ - SH - a_) / (b_ - a_)
    du = np.array([remap(t) - t for t in uu]); P = P + du[:, None] * u[None, :]; Q = P - c
    for i, w in enumerate(W): W[i] = Vector(tuple(P[i]))
    R['face_shorten_m_' + s] = round(float(SH), 4)
    uu = Q @ u; vv = Q @ vdir
    ub = np.linspace(uu.min(), uu.max(), 60); vtop = []; vbot = []
    for a0 in ub:
        m = np.abs(uu - a0) < (ub[1] - ub[0]) * 0.75; vtop.append(vv[m].max()); vbot.append(vv[m].min())
    vtop = np.array(vtop); vbot = np.array(vbot)
    # smooth old top line: quadratic fit on the regular part (before the outboard diagonal cut), extrapolated over the cut
    reg = ub < uu.max() - 0.06
    tail = reg & (ub > uu.max() - 0.12)
    pf = np.polyfit(ub[tail], vtop[tail], 1); vline = np.where(reg, vtop, np.polyval(pf, ub))
    # new top line: v where c + a u + v vdir meets U
    vnew = []
    for a0 in ub:
        p0 = c + a0 * u; x0 = p0[0]
        bu = BU * max(abs(x0) - XF, 0)
        # z(p0 + v vdir) = U(...)  ->  p0z + v vz = U0 + SU (p0y + v vy - YF0) + BU (|p0x + v vx| - XF)
        A = vdir[2] - SU * vdir[1] - (BU * sg * vdir[0] if abs(x0) > XF else 0)
        B = U0 + SU * (p0[1] - YF0) + bu - p0[2]; vnew.append(B / A)
    vnew = np.array(vnew); dv = vnew - vline
    R['face_' + s] = dict(dv_mm=[round(float(v) * 1000, 1) for v in dv[::6]], u_len=float(uu.max() - uu.min()))
    for i, w in enumerate(W):
        d = float(np.interp(uu[i], ub, dv)); vt_ = float(np.interp(uu[i], ub, vline)); vb_ = float(np.interp(uu[i], ub, vbot))
        if uu[i] > uu.max() - 0.06: vb_ = float(np.interp(uu.max() - 0.06, ub, vbot))   # nose: scale from the face bottom line
        f = (vv[i] - vb_) / max(vt_ - 0.006 - vb_, 1e-4); f = min(max(f, 0.0), 1.0)
        setw(fo, Mi, i, w + Vector(tuple(vdir * d * f)), W)
    fo.data.update()
# ================================================================ 5. windshield seals: unchanged (the coaming strip keeps the old glass contact)
R['contact'] = {str(round(float(x), 3)): round(CY[x], 4) for x in sorted(CY) if abs(round(x / 0.05) * 0.05 - x) < 1e-6}
R['moves_mm'] = {k: dict(n=len(v), max=round(1000 * max(v), 1), mean=round(1000 * sum(v) / len(v), 1)) for k, v in moves.items()}
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
R['saved'] = OUT; R['sec'] = round(time.time() - t0, 1)
json.dump(R, open(REP, 'w'), indent=1); print('COAMING r1 ok', json.dumps(R['moves_mm']))
