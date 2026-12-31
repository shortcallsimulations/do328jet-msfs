# Cabin batch B1 candidate build (background Blender, never the main):
#   blender -b <main> --python b1_build.py -- <out blend> <log json>
# Rebuilds CAB_SidewallPanels_L / _R (flat bay panels, rounded top corners, thin joints) and reshapes the CAB_WinBezels frames (egg outline,
# slim raised bead, smooth funnel) - geometry from b1_geom.py.  Everything else untouched.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b1_geom as G
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath}
def wv(o):
    mw = o.matrix_world; co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(mw); return co @ M[:3, :3].T + M[:3, 3]
pL, pR, bz, ln = (bpy.data.objects[n] for n in ('CAB_SidewallPanels_L', 'CAB_SidewallPanels_R', 'CAB_WinBezels', 'CAB_Liner'))
VL, VR, VB, VLn = wv(pL), wv(pR), wv(bz), wv(ln)
FB = [list(p.vertices) for p in bz.data.polygons]
comps, _ = G.components(len(VB), FB)
cents = [VB[c].mean(0) for c in comps if len(c) == 672]
log['bezels'] = len(cents)
def far(V, side):
    ys = np.array([c[1] for c in cents if (c[0] > 0) == (side > 0)]); return np.min(np.abs(V[:, 1][:, None] - ys[None, :]), 1) > 0.34
WL = G.wall_from_verts(VL, +1, far(VL, 1)); WR = G.wall_from_verts(VR, -1, far(VR, -1))
log['wall_fit_mm'] = dict(L=round(WL.fit_resid * 1000, 2), R=round(WR.fit_resid * 1000, 2))
# LH exit zone (no panels): bezels 11.218 / 12.861 sit on the liner -> per-window liner profile sampled by ray casts (evaluated liner)
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get(); bvh = BVHTree.FromObject(ln, dg)
Mln = ln.matrix_world; Mli = Mln.inverted(); dx = (Mli.to_3x3() @ Vector((1, 0, 0))).normalized()
EXW = {}; EXR = {}
for yc in (11.218, 12.861):
    P = []
    for dy in (-0.27, -0.23, 0.23, 0.27):
        for z in np.arange(2.30, 3.21, 0.015):
            hit, nrm, idx, dist = bvh.ray_cast(Mli @ Vector((0.5, yc + dy, float(z))), dx, 1.0)
            if hit is not None: hw = Mln @ hit; P.append((abs(hw.x), hw.y, hw.z))
    P = np.array(P); EXW[yc] = G.wall_from_verts(P, +1, None, zbin=0.015, deg=4)
    zb = np.round(P[:, 2] / 0.015).astype(int); mn = {}
    for k, x in zip(zb, P[:, 0]): mn[k] = min(mn.get(k, 9.0), x)
    EXR[yc] = G.Wall(+1, [k * 0.015 for k in sorted(mn)], [mn[k] for k in sorted(mn)])      # raw (faceted) liner profile for the patch
    log['exit_liner_%.3f' % yc] = dict(n=len(P), fit_mm=round(EXW[yc].fit_resid * 1000, 2), x_at_2755=round(float(EXW[yc].f(2.755)), 4))
def wall_for(c):
    if c[0] > 0 and 10.80 < c[1] < 13.40: return EXW[min(EXW, key=lambda y: abs(y - c[1]))]
    return WL if c[0] > 0 else WR
# r3: lining / outer-glass depth along the bezel normal by ray casts (evaluated lining with its window cut-outs; GLASS_Cabin)
gl = bpy.data.objects['GLASS_Cabin']; bvg = BVHTree.FromObject(gl, dg); Mg = gl.matrix_world; Mgi = Mg.inverted()
def _cast(bv, M, Mi, p, d):
    o = Mi @ Vector(p); dd = (Mi.to_3x3() @ Vector(d)).normalized()
    hit, nrm, idx, dist = bv.ray_cast(o, dd, 0.5)
    return None if hit is None else (M @ hit)
def _frame(cen):
    side = 1 if cen[0] > 0 else -1; n = np.array([-side * 0.9725, 0.0, -0.2328]); n /= np.linalg.norm(n)
    return n
def liner_for(cen):
    W = wall_for(cen)
    def f(u, v, cen=cen):
        n = G_frame[round(float(cen[1]), 3), 1 if cen[0] > 0 else -1]
        c0, nn, ey, ez = n
        p = c0 + u * ey + v * ez; ww = W.hit(p, nn)
        h = _cast(bvh, Mln, Mli, p + 0.15 * nn, -nn)
        if h is None: return None
        w = float((np.array(h) - c0) @ nn)
        return None if w < ww - 0.045 else w
    return f
def glass_for(cen):
    def f(u, v, cen=cen):
        c0, nn, ey, ez = G_frame[round(float(cen[1]), 3), 1 if cen[0] > 0 else -1]
        p = c0 + u * ey + v * ez; h = _cast(bvg, Mg, Mgi, p + 0.15 * nn, -nn)
        return None if h is None else float((np.array(h) - c0) @ nn)
    return f
# bezel frames (same as bezel_rework computes) for the ray casts
G_frame = {}
for c in comps:
    if len(c) != 672: continue
    P = VB[c]; cen = P.mean(0); U, S, Wt = np.linalg.svd(P - cen); n = Wt[2]; side = 1 if cen[0] > 0 else -1
    if n[0] * side > 0: n = -n
    ey = np.array([0, 1.0, 0]); ey -= n * ey.dot(n); ey /= np.linalg.norm(ey); ez = np.cross(n, ey)
    if ez[2] < 0: ez = -ez
    G_frame[round(float(cen[1]), 3), side] = (cen, n, ey, ez)
VBn, rep, FR = G.bezel_rework(VB, FB, wall_for, liner_for, glass_for, clamp_for=lambda c: c[0] > 0 and 10.80 < c[1] < 13.40)
moved = np.where(np.abs(VBn - VB).sum(1) > 1e-9)[0]; log['bezel_moved_verts'] = int(len(moved))
Minv = np.array(bz.matrix_world.inverted())
loc = VBn @ Minv[:3, :3].T + Minv[:3, 3]
bz.data.vertices.foreach_set('co', loc.reshape(-1)); bz.data.update()
bz['detail'] = ('Window reveals B1 r3 (cabin photo pass 2026-11-19; the author: the bezel is the depth between the sidewall and the pane): no raised '
                'frame - mouth 0.30 x 0.46 flush with the panel (rounded edge, 1.5 mm rim tucked into the panel), sill just in front of the lining '
                'to its window cut-out, then the deep reveal wall to a small seal ~1 cm in front of the outer glass (~8 cm deep); pane opening '
                '0.22 x 0.38 (D-CIRJ same-camera match); the shade hangs inside the reveal.  Rings / vertex count kept; 192-vert tunnel kept.  Sizes ESTIMATED')
bz['b1'] = 'cab_b1 r3 2026-11-19'
log['bezel_sizes'] = rep[:2] + rep[-2:]
# ---- panels
for side, W, obj in ((1, WL, pL), (-1, WR, pR)):
    fr = {k[1]: v for k, v in FR.items() if k[0] == side}
    Vp, Fp, kind = G.build_side_panels(G.mkdomains(side), W, fr)
    Fp, nfl = G.orient_front(Vp, Fp, kind, W)
    Vm, Fm, kept = G.merge_verts(Vp, Fp, 1e-6); kind = [kind[i] for i in kept]
    if side > 0:
        for yc, Wx in EXW.items():
            cen, n, ey, ez, hole_uv, Oo = fr[round(yc, 3)]; Wr = EXR[yc]
            # patch hole 8 mm outside the reveal mouth (its 1.5 mm rim sits on the bare lining, then tucks under the patch)
            tg = np.roll(Oo, -1, 0) - np.roll(Oo, 1, 0); nr = np.c_[tg[:, 1], -tg[:, 0]]; nr /= np.linalg.norm(nr, axis=1)[:, None]
            nr *= np.sign(((Oo - Oo.mean(0)) * nr).sum(1))[:, None]; hole_uv = Oo + 0.008 * nr
            Wf = G.Wall(+1, Wr.z, Wr.x - 0.001)
            H3 = []
            for u, v in hole_uv:
                b = cen + u * ey + v * ez; H3.append(b + Wf.hit(b, n) * n)
            H3 = np.array(H3); c = np.array([yc, float(np.mean(H3[:, 2]))]); hf = G.polar_fn(H3[:, 1:3], c)
            B = G.rounded_rect(yc - 0.185, yc + 0.185, float(cen[2]) - 0.25, float(cen[2]) + 0.255, True, True, r=0.06)
            vs, fs, (h0, hn), _ = G.ring_mesh(B, hf, c); K = len(vs) // hn - 1
            # flush liner patch over the liner window cut-out: 1 mm proud at the reveal rim (under its 1.5 mm rim), tapering to 0.5 mm
            P3 = np.array([[Wr.f(z) - (0.001 - 0.0005 * ((i // hn) / K)), y, z] for i, (y, z) in enumerate(vs)])
            fk = ['X'] * len(fs)
            fs, _ = G.orient_front(P3, fs, ['F'] * len(fs), Wf)
            base = len(Vm); Vm = np.vstack([Vm, P3]); Fm += [tuple(base + i for i in f) for f in fs]; kind += fk
        log['filler_faces'] = kind.count('X')
    Mi = np.array(obj.matrix_world.inverted()); Vloc = Vm @ Mi[:3, :3].T + Mi[:3, 3]
    old = obj.data; nm = old.name
    me = bpy.data.meshes.new(nm + '_b1'); me.from_pydata([tuple(v) for v in Vloc], [], [tuple(f) for f in Fm]); me.update()
    for mat in old.materials: me.materials.append(mat)
    if 'X' in kind:
        me.materials.append(bpy.data.materials['M_CabLiner']); me.polygons.foreach_set('material_index', [len(old.materials) if k == 'X' else 0 for k in kind])
    sm = [k in ('F', 'X') for k in kind]; me.polygons.foreach_set('use_smooth', sm)
    # sharp edges between front and return faces
    ef = {}
    for pi, p in enumerate(me.polygons):
        for ek in p.edge_keys: ef.setdefault(ek, []).append(pi)
    sharp = [False] * len(me.edges); nsh = 0
    for ei, e in enumerate(me.edges):
        fs = ef.get(tuple(sorted(e.vertices)), [])
        if len(fs) == 2 and sm[fs[0]] != sm[fs[1]]: sharp[ei] = True; nsh += 1
    att = me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge', 'BOOLEAN', 'EDGE'); att.data.foreach_set('value', sharp)
    me.validate(); me.update()
    obj.data = me; old.name = nm + '_preB1'; me.name = nm
    obj['detail'] = ('Sidewall panels B1 (cabin photo pass 2026-11-19; D-CIRJ 360 + Taos / Denver photos): one flat panel per bay (no recessed '
                     'window bay), thin joints at the old joint lines with 6 mm returns, top corners r 0.06, hole 12 mm inside the egg bezel; '
                     'two close windows share one panel; RH forward notch kept; hole edge where the bezel is 2 mm proud.  Previous version (Sun-Air bays) = mesh %s_preB1 in the backup main.  Sizes ESTIMATED' % nm)
    obj['b1'] = 'cab_b1 2026-11-19'
    # placards / neighbours must stay in front of the new face
    chk = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o is obj or not o.name.startswith(('CAB_RowPlac', 'CAB_PSU', 'CAB_Shade', 'CAB_ExitTrim', 'CAB_MainDoor', 'CAB_BulkheadEntr')): continue
        V = wv(o)
        if side > 0: V = V[V[:, 0] > 0.5]
        else: V = V[V[:, 0] < -0.5]
        if not len(V): continue
        inside = (np.abs(V[:, 0]) - W.f(V[:, 2]))           # > 0 = outboard of the new panel front (buried if inside the panel's y-z extent)
        ext = (V[:, 2] > 2.06) & (V[:, 2] < (3.184 if side > 0 else 3.152))
        if ext.any(): chk[o.name] = round(float(inside[ext].max() * 1000), 1)
    log['side%+d' % side] = dict(verts=len(Vm), faces=len(Fm), front=kind.count('F'), ret=kind.count('R'), flipped=nfl, sharp=nsh, old_faces=len(old.polygons), max_outboard_mm=chk)
for mname in [m.name for m in bpy.data.meshes if m.name.endswith('_preB1')]:
    pass                                                                           # orphan old meshes are dropped on save (0 users)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT
json.dump(log, open(LOG, 'w'), indent=1, default=str)
print('B1_BUILD_DONE')
