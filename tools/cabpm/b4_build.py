# Cabin batch B4 r3 candidate (small items) - S7 lavatory toilet + S6 galley ATLAS containers + S5 PSU photo layout: background Blender on the main, never saved over it.
#   blender -b <main> --python b4_build.py -- <out blend> <log json>
# Photos (S7): a flat deck round a LONG D-shaped lid (straight edge at the hinge / outboard wall, round front toward the door), push-to-
# flush plate; ours = a near-round lid filling the shroud top.  The shroud (deck at z 2.158) and the hinge block stay; the lid and the
# seat islands of CAB_LavInterior are replaced by a long-D lid (0.366 x 0.30, rounded top edge) on a matching seat slab 4 mm larger, so
# ~8 cm of flat deck shows either side.  Interior only; no click / lit object involved.  Sizes ESTIMATED.
import bpy, bmesh, sys, os, json, math
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath}
o = bpy.data.objects['CAB_LavInterior']; me = o.data
assert np.allclose(np.array(o.matrix_world), np.eye(4)), 'CAB_LavInterior is expected at the identity'
mats = [m.name if m else None for m in me.materials]; mi_white = mats.index('M_LavWhite')
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
seen = set(); isl = []
for v in bm.verts:
    if v.index in seen: continue
    st = [v]; seen.add(v.index); comp = []
    while st:
        x = st.pop(); comp.append(x)
        for e in x.link_edges:
            w = e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    P = np.array([q.co[:] for q in comp]); isl.append((comp, P.min(0), P.max(0)))
def find(n, mn, mx, tol=0.004):
    hits = [c for c, a_, b_ in isl if len(c) == n and np.all(np.abs(a_ - mn) < tol) and np.all(np.abs(b_ - mx) < tol)]
    assert len(hits) == 1, 'island %d not unique: %d' % (n, len(hits)); return hits[0]
lid = find(320, np.array([-0.984, 14.673, 2.179]), np.array([-0.596, 15.017, 2.195]))
seat = find(200, np.array([-0.98, 14.677, 2.158]), np.array([-0.6, 15.013, 2.178]))
log['removed'] = {'lid_verts': len(lid), 'seat_verts': len(seat)}
bmesh.ops.delete(bm, geom=list(lid) + list(seat), context='VERTS')

XB, YC, W, L = -0.976, 14.845, 0.30, 0.366          # hinge edge x, centre y, width, length (toward +x = inboard / the door)
def d_outline(grow=0.0, rb=0.03, n_arc=24, n_cor=6):
    """long D (CCW seen from above): straight back edge at XB with r rb corners, straight sides, semicircular front"""
    r = W / 2 + grow; xb = XB - grow; xc = XB + L - W / 2; pts = []
    for k in range(n_arc + 1):                                                       # front arc, -90 -> +90 deg about (xc, YC)
        t = math.radians(-90 + 180 * k / n_arc); pts.append((xc + r * math.cos(t), YC + r * math.sin(t)))
    for (cx, cy, a0) in ((xb + rb, YC + r - rb, 90), (xb + rb, YC - r + rb, 180)):  # back corners
        for k in range(n_cor + 1):
            t = math.radians(a0 + 90 * k / n_cor); pts.append((cx + rb * math.cos(t), cy + rb * math.sin(t)))
    return pts
def inset(P, d):
    P = np.asarray(P); c = P.mean(0); t = np.roll(P, -1, 0) - np.roll(P, 1, 0); n = np.c_[t[:, 1], -t[:, 0]]
    n /= np.linalg.norm(n, axis=1)[:, None]; n *= np.sign(((P - c) * n).sum(1))[:, None]; return P - d * n
def loft(rings, cap_bottom=True, cap_top=True, smooth_rows=()):
    """rings: list of (pts2d, z) with equal counts; quads between rings, n-gon caps"""
    vs = [[bm.verts.new((x, y, z)) for x, y in pts] for pts, z in rings]; fs = []
    n = len(vs[0])
    for j in range(len(vs) - 1):
        for i in range(n):
            f = bm.faces.new([vs[j][i], vs[j][(i + 1) % n], vs[j + 1][(i + 1) % n], vs[j + 1][i]]); f.smooth = j in smooth_rows; fs.append(f)
    if cap_bottom: f = bm.faces.new(vs[0][::-1]); fs.append(f)
    if cap_top: f = bm.faces.new(vs[-1]); fs.append(f)
    for f in fs: f.material_index = mi_white
    bmesh.ops.recalc_face_normals(bm, faces=fs); return fs
S = d_outline(0.004)
fs_seat = loft([(S, 2.1585), (S, 2.1775)])
D = d_outline(0.0)
fs_lid = loft([(D, 2.1790), (D, 2.1905), (list(map(tuple, inset(D, 0.003))), 2.1940), (list(map(tuple, inset(D, 0.007))), 2.1950)], smooth_rows=(1, 2))
log['added'] = {'seat_faces': len(fs_seat), 'lid_faces': len(fs_lid), 'lid_len': L, 'lid_w': W, 'deck_margin_y': round((15.075 - 14.615 - W) / 2, 3)}
bm.to_mesh(me); bm.free(); me.validate(); me.update()
o['b4'] = 'cab_b4 r1 2026-11-20: toilet lid -> long D (0.366 x 0.30) on a matching seat; flat deck shows round it'

# ---------------------------------------------------------------- S6 galley (r2, the author 2026-11-20: 'The "ovens" are atlas storage bins')
# The two dark-grey "oven" boxes (8 v each + knob / window / handle / placard islands) in CAB_GalleyFittings become ATLAS standard
# containers (~0.28 x 0.40 x 0.27, our own simple geometry): satin-aluminium body (M_TrolleyFrame, as the trolleys) with rounded front edges, hinge strip with rivets on
# the +x edge (viewer's left), round latch (flange + recess + D-handle) upper right, carry handle on a plate lower centre, data placard
# lower right.  Red frame latches unchanged.  Sizes ESTIMATED.
from mathutils import Matrix
g = bpy.data.objects['CAB_GalleyFittings']; gm = g.data
assert np.allclose(np.array(g.matrix_world), np.eye(4))
if 'M_TrolleyFrame' not in [m.name for m in gm.materials if m]: gm.materials.append(bpy.data.materials['M_TrolleyFrame'])   # satin aluminium, as the trolleys
gmats = [m.name if m else None for m in gm.materials]; GI = {k: gmats.index(k) for k in ('M_TrolleyFrame', 'M_Chrome', 'M_GalleyGrey', 'M_PlacardWhite')}
gb = bmesh.new(); gb.from_mesh(gm); gb.verts.ensure_lookup_table()
seen = set(); gisl = []
for v in gb.verts:
    if v.index in seen: continue
    st = [v]; seen.add(v.index); comp = []
    while st:
        x = st.pop(); comp.append(x)
        for e in x.link_edges:
            w = e.other_vert(x)
            if w.index not in seen: seen.add(w.index); st.append(w)
    P = np.array([q.co[:] for q in comp]); gisl.append((comp, P.min(0), P.max(0)))
BOX = [(-0.341, -0.061), (-0.671, -0.391)]; Z0, Z1, YB, YF = 2.875, 3.145, 13.441, 13.841
kill = []; nk = [0, 0]
for comp, mn, mx in gisl:
    for i, (a0, a1) in enumerate(BOX):
        if mn[1] > YB - 0.002 and mn[0] >= a0 - 0.002 and mx[0] <= a1 + 0.002 and mn[2] >= Z0 - 0.002 and mx[2] <= Z1 + 0.002:
            kill += comp; nk[i] += 1
assert nk == [5, 5], 'oven parts found: %s' % nk
bmesh.ops.delete(gb, geom=kill, context='VERTS')
def box(x0, x1, y0, y1, z0, z1, mat, bevel_front=0.0):
    r = bmesh.ops.create_cube(gb, size=1.0)
    vs = r['verts']
    for v in vs:
        v.co.x = x0 + (v.co.x + 0.5) * (x1 - x0); v.co.y = y0 + (v.co.y + 0.5) * (y1 - y0); v.co.z = z0 + (v.co.z + 0.5) * (z1 - z0)
    fs = list({f for v in vs for f in v.link_faces})
    for f in fs: f.material_index = GI[mat]; f.smooth = False
    if bevel_front:
        fr = [f for f in fs if f.calc_center_median().y > y1 - 1e-6][0]
        res = bmesh.ops.bevel(gb, geom=list(fr.edges), offset=bevel_front, offset_type='OFFSET', segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
        for f in res['faces']: f.material_index = GI[mat]; f.smooth = True
    return fs
def cyl(cx, cz, y0, depth, r, mat, seg=16):
    res = bmesh.ops.create_cone(gb, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=depth,
                                matrix=Matrix.Translation((cx, y0 + depth / 2, cz)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    fs = list({f for v in res['verts'] for f in v.link_faces})
    for f in fs: f.material_index = GI[mat]; f.smooth = len(f.verts) == 4
    return fs
nf0 = len(gb.faces)
for x0, x1 in BOX:
    xm = 0.5 * (x0 + x1)
    box(x0, x1, YB, YF, Z0, Z1, 'M_TrolleyFrame', bevel_front=0.006)                     # body, rounded front edges
    box(x1 - 0.017, x1 - 0.005, YF, YF + 0.0025, Z0 + 0.012, Z1 - 0.012, 'M_Chrome')       # hinge strip (viewer's left)
    for k in range(5):
        cyl(x1 - 0.011, Z0 + 0.03 + k * (Z1 - Z0 - 0.06) / 4, YF + 0.0025, 0.0015, 0.0032, 'M_Chrome', 8)
    lx, lz = x0 + 0.064, Z0 + 0.165                                                      # round latch, upper right
    cyl(lx, lz, YF, 0.002, 0.044, 'M_TrolleyFrame', 32)
    cyl(lx, lz, YF + 0.002, 0.0004, 0.034, 'M_GalleyGrey', 32)
    for k in range(8):
        t = 2 * math.pi * (k + 0.5) / 8; cyl(lx + 0.039 * math.cos(t), lz + 0.039 * math.sin(t), YF + 0.002, 0.0012, 0.0024, 'M_Chrome', 8)
    box(lx - 0.022, lx + 0.022, YF + 0.0024, YF + 0.0075, lz - 0.0045, lz + 0.0045, 'M_Chrome')     # D-handle bar
    hx, hz = xm + 0.022, Z0 + 0.085                                                      # carry handle on a plate, lower centre
    box(hx - 0.052, hx + 0.052, YF, YF + 0.002, hz - 0.016, hz + 0.016, 'M_TrolleyFrame')
    box(hx - 0.044, hx + 0.044, YF + 0.012, YF + 0.019, hz - 0.004, hz + 0.004, 'M_Chrome')
    for sx in (-0.040, 0.040): box(hx + sx - 0.004, hx + sx + 0.004, YF + 0.002, YF + 0.012, hz - 0.004, hz + 0.004, 'M_Chrome')
    box(x0 + 0.030, x0 + 0.075, YF, YF + 0.0005, Z0 + 0.022, Z0 + 0.075, 'M_PlacardWhite')            # data placard, lower right
new_f = list(gb.faces)[nf0:]; bmesh.ops.recalc_face_normals(gb, faces=new_f); n_new = len(new_f)
gb.to_mesh(gm); gb.free(); gm.validate(); gm.update()
g['b4'] = 'cab_b4 r2 2026-11-20: the two dark "oven" boxes -> ATLAS standard containers (the author: they are atlas storage bins)'
log['galley'] = {'removed_islands': nk, 'faces_added': n_new, 'faces_total': len(gm.polygons)}


def G3_rr(u0, u1, v0, v1, r, seg=6):
    pts = []
    for (cu, cv, a0) in ((u1 - r, v0 + r, -90), (u1 - r, v1 - r, 0), (u0 + r, v1 - r, 90), (u0 + r, v0 + r, 180)):
        for k in range(seg + 1):
            t = math.radians(a0 + 90 * k / seg); pts.append((cu + r * math.cos(t), cv + r * math.sin(t)))
    return pts
# ---------------------------------------------------------------- S5 PSU (r3, the author 2026-11-20: "let's make it like the picture")
# Every unit (one frosted lens each; CAB_PSU + the layout variants CAB_LayA-D) keeps its order (O2 door, sign strip, lens, keys, vents,
# grille) and gets the photo's proportions: lens + key block widened to the plate (call lamp stays at the lens' aft centre), keys x1.35,
# the small round vent housings replaced by big raised SQUARE pods side by side across the plate (one per seat), nozzles (same size) sitting in
# their dish on the pod top, the lens divider dropped (one wide lens).  Click / lit objects (CAB_PSU_*) keep their names and follow the lens / keys.  Sizes ESTIMATED.
def islands_of(bmx, M):
    seen = set(); out = []
    for v in bmx.verts:
        if v.index in seen: continue
        st = [v]; seen.add(v.index); comp = []
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        P = np.array([q.co[:] for q in comp]) @ M[:3, :3].T + M[:3, 3]
        out.append(dict(v=comp, P=P, mn=P.min(0), mx=P.max(0), c=P.mean(0), n=len(comp)))
    return out
clicklit = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('CAB_PSU_RdgClick', 'CAB_PSU_RdgLit', 'CAB_PSU_CallClick', 'CAB_PSU_CallLit'))]
def wverts(o):
    me_ = o.data; co = np.empty(len(me_.vertices) * 3); me_.vertices.foreach_get('co', co); Mo = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ Mo[:3, :3].T + Mo[:3, 3]
def set_wverts(o, Pw):
    Mi = np.array(o.matrix_world.inverted()); o.data.vertices.foreach_set('co', (Pw @ Mi[:3, :3].T + Mi[:3, 3]).ravel()); o.data.update()
CL = {o.name: wverts(o) for o in clicklit}; cl_done = set()
log['psu'] = {}
SU_KEY, S_NOZ, H_POD, R_POD, INS_POD = 1.35, 1.0, 0.010, 0.012, 0.006
for oname in ('CAB_PSU', 'CAB_LayA', 'CAB_LayB', 'CAB_LayC', 'CAB_LayD'):
    po = bpy.data.objects[oname]; pm = po.data; M = np.array(po.matrix_world); Mi = np.linalg.inv(M)
    pmats = [m.name if m else None for m in pm.materials]; MI = {k: pmats.index(k) for k in ('M_PSU',)}
    pb = bmesh.new(); pb.from_mesh(pm); pb.verts.ensure_lookup_table()
    I = islands_of(pb, M)
    def mat_of(it): return {pmats[f.material_index] for q in it['v'] for f in q.link_faces}
    lenses = [it for it in I if it['n'] == 96 and mat_of(it) == {'M_PSUFrost'}]
    kill = []; npods = 0; nunits = 0
    for L in lenses:
        lc = L['c']
        plates = [it for it in I if it['n'] == 96 and mat_of(it) == {'M_PSU'} and it['mn'][1] < L['mn'][1] and it['mx'][1] > L['mx'][1] + 0.08
                  and it['mn'][0] < L['mn'][0] and it['mx'][0] > L['mx'][0]]
        plates = [it for it in plates if it['mx'][1] - it['mn'][1] < 0.30]               # not the long strip rail
        assert len(plates) >= 1, '%s lens %.3f: no plate' % (oname, lc[1])
        PL = min(plates, key=lambda it: (it['mx'][1] - it['mn'][1]) * (it['mx'][0] - it['mn'][0])); Q = PL['P'] - PL['c']; w_, V_ = np.linalg.eigh(Q.T @ Q); n = V_[:, 0]
        if n[2] > 0: n = -n                                                         # toward the cabin (down)
        v = np.array([0, 1.0, 0]); v = v - (v @ n) * n; v /= np.linalg.norm(v); u = np.cross(n, v)
        o0 = PL['c'] + n * float(((PL['P'] - PL['c']) @ n).max())                   # cabin-side surface of the plate
        loc = lambda P: np.c_[(P - o0) @ u, (P - o0) @ v, (P - o0) @ n]
        glob = lambda Lc: o0 + np.outer(Lc[:, 0], u) + np.outer(Lc[:, 1], v) + np.outer(Lc[:, 2], n)
        pl = loc(PL['P']); pu0, pu1, pv1 = pl[:, 0].min(), pl[:, 0].max(), pl[:, 1].max()
        lv0, lv1 = loc(L['P'])[:, 1].min(), loc(L['P'])[:, 1].max()
        inside = [it for it in I if it is not PL and np.all(loc(it['P'])[:, 0] > pu0 - 0.002) and np.all(loc(it['P'])[:, 0] < pu1 + 0.002)
                  and loc(it['P'])[:, 1].min() > lv0 - 0.012 and loc(it['P'])[:, 1].max() < pv1 + 0.002]
        kb = lv1 + 0.0365                                                           # end of the key row
        block = [it for it in inside if loc(it['P'])[:, 1].max() <= kb]
        divs = [it for it in block if it['n'] == 96 and mat_of(it) == {'M_PSU'} and np.ptp(loc(it['P'])[:, 0]) < 0.006
                and loc(it['P'])[:, 1].min() >= lv0 - 0.001 and loc(it['P'])[:, 1].max() <= lv1 + 0.001]      # lens divider -> one wide lens (photo)
        for it in divs: kill += it['v']; block.remove(it)
        ndiv = len(divs)
        vents = [it for it in inside if loc(it['P'])[:, 1].min() > kb - 0.004]
        # lens + key block: widen to the plate (keep 7 mm margins)
        bl = np.vstack([loc(it['P']) for it in block]); bu0, bu1 = bl[:, 0].min(), bl[:, 0].max(); bc = 0.5 * (bu0 + bu1)
        su = min(1.6, (pu1 - pu0 - 0.014) / (bu1 - bu0))
        def tblock(Lc): Lc = Lc.copy(); Lc[:, 0] = bc + (Lc[:, 0] - bc) * su; return Lc
        keys = [it for it in block if loc(it['P'])[:, 1].min() > lv1 + 0.002]
        kc = sorted(keys, key=lambda it: loc(it['P'])[:, 0].mean()); clusters = []
        for it in kc:
            cu = loc(it['P'])[:, 0].mean()
            if clusters and cu - clusters[-1][-1][0] < 0.008: clusters[-1].append((cu, it))
            else: clusters.append([(cu, it)])
        kcent = []
        for cl in clusters:
            A = tblock(np.vstack([loc(it['P']) for _, it in cl])); kcent.append((A[:, 0].mean(), A[:, 1].mean(), A[:, 0].min(), A[:, 0].max(), A[:, 1].min(), A[:, 1].max()))
        def tkey(Lc):
            Lc = tblock(Lc)
            for (cu, cv, a0, a1, b0, b1) in kcent:
                m = (Lc[:, 0] > a0 - 0.002) & (Lc[:, 0] < a1 + 0.002) & (Lc[:, 1] > b0 - 0.002) & (Lc[:, 1] < b1 + 0.002)
                Lc[m, 0] = cu + (Lc[m, 0] - cu) * SU_KEY; Lc[m, 1] = cv + (Lc[m, 1] - cv) * SU_KEY
            return Lc
        for it in block:
            Lc = loc(it['P']); Lc = tkey(Lc) if it in keys else tblock(Lc)
            for q, p_ in zip(it['v'], glob(Lc) @ Mi[:3, :3].T + Mi[:3, 3]): q.co = p_
        kv1 = max(c[5] for c in kcent) if kcent else lv1
        kv1 = kv1 + (SU_KEY - 1) * max((c[5] - c[4]) / 2 for c in kcent) if kcent else kv1
        # click / lit objects of this unit
        for nm, Pw in CL.items():
            if nm in cl_done: continue
            Lc = loc(Pw); cu, cv = Lc[:, 0].mean(), Lc[:, 1].mean()
            if not (pu0 - 0.005 < cu < pu1 + 0.005 and lv0 - 0.01 < cv < kb + 0.005 and np.abs(Lc[:, 2]).max() < 0.03): continue
            Lc2 = tkey(Lc) if ('CallClick' in nm) else tblock(Lc)
            set_wverts(bpy.data.objects[nm], glob(Lc2)); cl_done.add(nm)
        # vents: drop the small housings (wide M_PSU islands), keep nozzle + dish ring, square pods across the plate
        hous = [it for it in vents if mat_of(it) == {'M_PSU'} and np.ptp(loc(it['P'])[:, 0]) > 0.05]
        rest = [it for it in vents if it not in hous]
        noz = sorted([it for it in rest if it['n'] == 120 and mat_of(it) == {'M_PSUDark'}], key=lambda it: loc(it['P'])[:, 0].mean())
        if not noz: continue
        groups = [[] for _ in noz]
        for it in rest:
            cu = loc(it['P'])[:, 0].mean(); k = int(np.argmin([abs(cu - loc(nz['P'])[:, 0].mean()) for nz in noz])); groups[k].append(it)
        for it in hous: kill += it['v']
        nv = len(noz); gap = 0.006; v0 = kv1 + 0.005; v1 = pv1 - 0.004
        w = min((pu1 - pu0 - 0.008 - (nv - 1) * gap) / nv, 0.095); u_start = 0.5 * (pu0 + pu1) - 0.5 * (nv * w + (nv - 1) * gap)
        for k, grp in enumerate(groups):
            a0 = u_start + k * (w + gap); a1 = a0 + w; cu, cv = 0.5 * (a0 + a1), 0.5 * (v0 + v1)
            G = np.vstack([loc(it['P']) for it in grp]); gu, gv = 0.5 * (G[:, 0].min() + G[:, 0].max()), 0.5 * (G[:, 1].min() + G[:, 1].max())
            for it in grp:
                Lc = loc(it['P']); Lc[:, 0] = cu + (Lc[:, 0] - gu) * S_NOZ; Lc[:, 1] = cv + (Lc[:, 1] - gv) * S_NOZ; Lc[:, 2] = Lc[:, 2] + H_POD
                for q, p_ in zip(it['v'], glob(Lc) @ Mi[:3, :3].T + Mi[:3, 3]): q.co = p_
            base = np.array(G3_rr(a0, a1, v0, v1, R_POD)); top = np.array(G3_rr(a0 + INS_POD, a1 - INS_POD, v0 + INS_POD, v1 - INS_POD, max(0.003, R_POD - INS_POD)))
            B3 = glob(np.c_[base, np.full(len(base), 0.0004)]) @ Mi[:3, :3].T + Mi[:3, 3]; T3 = glob(np.c_[top, np.full(len(top), H_POD)]) @ Mi[:3, :3].T + Mi[:3, 3]
            bv = [pb.verts.new(tuple(p_)) for p_ in B3]; tv = [pb.verts.new(tuple(p_)) for p_ in T3]; m_ = len(bv); fs = []
            for i in range(m_):
                j = (i + 1) % m_; fs.append(pb.faces.new([bv[i], bv[j], tv[j], tv[i]]))
            fs.append(pb.faces.new(tv))
            for f in fs: f.material_index = MI['M_PSU']; f.smooth = False
            nl = Mi[:3, :3] @ n; ax = glob(np.array([[cu, cv, 0.5 * H_POD]]))[0] @ Mi[:3, :3].T + Mi[:3, 3]
            for f in fs:                                                                # top -> cabin, sides -> away from the pod axis
                f.normal_update(); fc = np.array(f.calc_center_median()); fn = np.array(f.normal)
                want = nl if f is fs[-1] else (fc - ax) - ((fc - ax) @ nl) / (nl @ nl) * nl
                if fn @ want < 0: f.normal_flip()
            npods += 1
        nunits += 1; ndivs_tot = locals().get('ndivs_tot', 0) + ndiv
    bmesh.ops.delete(pb, geom=list({q for q in kill}), context='VERTS')
    pb.to_mesh(pm); pb.free(); pm.validate(); pm.update()
    po['b4'] = 'cab_b4 r3 2026-11-20: PSU units to the photo layout (wide lens + keys, square vent pods)'
    log['psu'][oname] = dict(units=nunits, lenses=len(lenses), pods=npods, removed_verts=len(set(kill)), dividers=locals().get('ndivs_tot', 0)); ndivs_tot = 0
log['psu_clicklit_moved'] = len(cl_done); log['psu_clicklit_total'] = len(CL)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT; json.dump(log, open(LOG, 'w'), indent=1, default=str); print('B4_BUILD_DONE')
