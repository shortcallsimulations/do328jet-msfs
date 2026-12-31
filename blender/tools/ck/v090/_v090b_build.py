# DO328JET v0.90b review patch (batch B, 2026-10-20) - the author in the sim: "left and right PFD should be the same size as the mfd and eicas. Not
# clipped in the top corner", "The turn coordinator ball above the pfds may need to be resized and moved down closer to the displays bezel",
# "coaming on glareshield isn't consistent size", "top of the panel should be smooth".  Edits in place; ARGS {'do': [...], 'ep': json path}.
#   pfdcorner  PFD_L/R bezel top-outboard corners back to the pre-v0.81 square shape (pre_cr mesh; tools/ck/cr/jn_clip.py had pulled them in
#              up to 27 mm because they stood outside the nose skin), the nose skin FUS_Fuselage pushed out locally (ARGS bump: A, R, z of
#              the centre; r1 7 mm / 70 mm / 2.810) under the windshield's lower outer corners so the restored front corner stays >= 1 mm
#              inside it; deeper (hidden) corner vertices are restored only as far as they stay 1.5 mm inside the skin.  r2 (the author chose B1,
#              "shrink and smooth the bump"): the bump fades out towards the window retainer / screws / wiper (ARGS fade: objects, d0, w)
#              so the skin no longer rises over the retainer line (the r1 notch)
#   trim       r2: vertices of ARGS trim objects (CKPT_Panel's top-outboard corners = the navy patch seen through the nose skin) that stand
#              outside / within 1 mm of the nose skin (|BL| > 0.40, WL 2.72 .. zmax, within 30 mm of the skin) moved straight inboard until
#              1 mm inside it (stays in the panel plane).  The slip indicators' 'outside' readings were false (nearest skin 28 mm away, in
#              the windshield opening) - not trimmed
#   slip       slip indicators x0.92, bottom 0.6 mm above the PFD bezel top (was 5.6 mm), along the panel plane
#   ep6        end pieces CKPT_GSCloseout_L/R from ep_L6.json (VARIANT: lower edge raised near the PFD, so the PFD's top band is not hidden
#              from the sim eye; ep v5 elsewhere)
#   coaming    glareshield brow (rings |BL| 0.40 .. 0.632): the centre section's 13 mm rounded nose profile, anchored at the brow top line
#              (was 15.8 mm at 0.5, 25 mm tall / 6 mm deep at 0.56 - 0.62)
#   deck       glareshield top smooth: the 12 deg fold at |BL| 0.22 rounded over 0.16 .. 0.28 in the brow / deck line (<= 3.2 mm), the
#              Weighted Normal modifier limited to a vertex group without the deck verts (the deck shades as one smooth surface)
import bpy, bmesh, math, os, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
DO = set(A_.get('do', ['pfdcorner', 'slip', 'coaming', 'deck']))
R_ = {'do': sorted(DO)}
D = bpy.data
def own(o):
    if o.data.users > 1: o.data = o.data.copy()
    return o.data
def sstep(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def py_panel(z): return 3.167 - 0.140535 * (z - 2.703)
SKB = {}
def skin_bvh():
    sk = D.objects['FUS_Fuselage']; oe = sk.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_ = oe.to_mesh()
    SKB['t'] = BVHTree.FromPolygons([tuple(sk.matrix_world @ v.co) for v in me_.vertices], [list(p.vertices) for p in me_.polygons], all_triangles=False); oe.to_mesh_clear()
def skin_near(p, r=0.08):
    loc, n, fi, dist = SKB['t'].find_nearest(p, r)
    if loc is None: return None, None, None
    c0 = Vector((0.0, p.y, 2.55)); n = n if n.dot(loc - c0) > 0 else -n
    return loc, n, (p - loc).dot(n)
def outside(p):
    loc, n, d = skin_near(p)
    return -1.0 if loc is None else d
# ------------------------------------------------------------------------------------------------ pfdcorner
if 'pfdcorner' in DO:
    with D.libraries.load(r"C:\dev\do328jet_model\DO328JET_Exterior_pre_cr.blend", link=False) as (s, d):
        d.meshes = [D.objects['CKPT_DU_PFD_L_Bezel'].data.name, D.objects['CKPT_DU_PFD_R_Bezel'].data.name]
    PRE = {'L': d.meshes[0], 'R': d.meshes[1]}
    sk = D.objects['FUS_Fuselage']; skm = own(sk); smw = sk.matrix_world; smi = smw.inverted()
    BA = A_.get('bump', {}); A, RAD, CZ = BA.get('A', 0.007), BA.get('R', 0.070), BA.get('z', 2.810)
    FA = A_.get('fade', {}); FD0, FW = FA.get('d0', 0.003), FA.get('w', 0.012); FT = []
    for fn in FA.get('objects', []):
        fo = D.objects.get(fn)
        if fo is None: continue
        oe = fo.evaluated_get(bpy.context.evaluated_depsgraph_get()); fm = oe.to_mesh()
        FT.append(BVHTree.FromPolygons([tuple(fo.matrix_world @ v.co) for v in fm.vertices], [list(p.vertices) for p in fm.polygons], all_triangles=False)); oe.to_mesh_clear()
    def fade(p):
        w = 1.0
        for t in FT:
            loc, n_, i_, d = t.find_nearest(p, FD0 + FW + 0.01)
            if loc is not None: w = min(w, sstep((d - FD0) / FW))
        return w
    nb = 0; dmax = 0.0
    for sx in (1.0, -1.0):
        C = Vector((sx * 0.549, 3.150, CZ))
        for v in skm.vertices:
            p = smw @ v.co; r = (p - C).length
            if r >= RAD: continue
            n = (smw.to_3x3() @ v.normal).normalized(); c0 = Vector((0.0, p.y, 2.55))
            if n.dot(p - c0) < 0: n = -n
            dd = A * sstep(1.0 - r / RAD) * fade(p)
            if dd > 1e-6: v.co = smi @ (p + n * dd); nb += 1; dmax = max(dmax, dd)
    skm.update()
    R_['pfdcorner'] = {'skin_verts_moved': nb, 'bump_max_mm': round(dmax * 1000, 2), 'bump': [A, RAD, CZ], 'fade_objects': len(FT)}
    skin_bvh()
    for s in 'LR':
        b = D.objects['CKPT_DU_PFD_%s_Bezel' % s]; me = own(b); mw = b.matrix_world; mi = mw.inverted(); pm = PRE[s]
        full = part = 0; worst = -1.0
        for v, q in zip(me.vertices, pm.vertices):
            if (v.co - q.co).length < 1e-5: continue
            pc, pp = mw @ v.co, mw @ q.co; marg = 0.001 if pp.y > 3.14 else 0.0015
            if outside(pp) <= -marg: t = 1.0; full += 1
            else:
                lo, hi = 0.0, 1.0
                for _ in range(24):
                    mid = (lo + hi) / 2
                    if outside(pc.lerp(pp, mid)) <= -marg: lo = mid
                    else: hi = mid
                t = lo; part += 1
            v.co = mi @ pc.lerp(pp, t); worst = max(worst, outside(mw @ v.co))
        me.update()
        R_['pfdcorner'][s] = dict(full=full, partial=part, worst_outside_mm=round(worst * 1000, 2))
    for m_ in PRE.values(): D.meshes.remove(m_)
# ------------------------------------------------------------------------------------------------ slip
if 'slip' in DO:
    R_['slip'] = {}
    for s in 'LR':
        o = D.objects['CKPT_SlipInd_' + s]
        def wbb():
            cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
            return Vector((sum(c.x for c in cs) / 8, sum(c.y for c in cs) / 8, min(c.z for c in cs))), max(c.z for c in cs)
        c0, top0 = wbb()
        o.scale = o.scale * 0.92; bpy.context.view_layer.update()
        c1, top1 = wbb()
        zb = 2.8166 + 0.0006; dz = zb - c1.z
        o.location = o.location + Vector((c0.x - c1.x, (c0.y - c1.y) - 0.140535 * dz, dz)); bpy.context.view_layer.update()
        c2, top2 = wbb()
        R_['slip'][s] = dict(bottom=(round(c0.z, 4), round(c2.z, 4)), top=(round(top0, 4), round(top2, 4)))
# ------------------------------------------------------------------------------------------------ trim (r2)
if 'trim' in DO:
    skin_bvh(); TA = A_.get('trim', {}); ZMX = TA.get('zmax', 2.87); MG = TA.get('margin', 0.001); RN = TA.get('near', 0.03); R_['trim'] = {}
    for nm in TA.get('objects', ['CKPT_Panel']):
        o = D.objects.get(nm)
        if o is None: R_['trim'][nm] = 'missing'; continue
        me = own(o); mw = o.matrix_world; mi = mw.inverted(); n_ = 0; mx = 0.0; pts = []
        for v in me.vertices:
            p = mw @ v.co
            if abs(p.x) <= 0.40 or not (2.72 < p.z < ZMX) or p.y > 3.30: continue
            loc, n, d = skin_near(p, RN)
            if loc is None or d <= -MG: continue
            # move straight inboard (-x towards the centre line): stays in the panel plane, faces keep their planes
            sx = 1.0 if p.x > 0 else -1.0; lo, hi = 0.0, 0.06
            for _ in range(30):
                mid = (lo + hi) / 2; q = p - Vector((sx * mid, 0.0, 0.0)); l2, n2, d2 = skin_near(q, 0.08)
                if l2 is not None and d2 <= -MG: hi = mid
                else: lo = mid
            q = p - Vector((sx * hi, 0.0, 0.0)); mx = max(mx, hi); v.co = mi @ q; n_ += 1
            if len(pts) < 6: pts.append([[round(c, 4) for c in p], round(d * 1000, 1), round(hi * 1000, 1)])
        me.update(); R_['trim'][nm] = dict(verts=n_, max_move_mm=round(mx * 1000, 2), sample=pts)
# ------------------------------------------------------------------------------------------------ ep6
if 'ep6' in DO:
    Dj = json.load(open(A_.get('ep', r"C:\dev\do328jet\blender\tools\ck\v090\ep_L6.json"), encoding='utf-8'))
    co_ = {}
    for nm, sx in (('CKPT_GSCloseout_L', 1.0), ('CKPT_GSCloseout_R', -1.0)):
        o = D.objects.get(nm); omi = o.matrix_world.inverted()
        Vw = [Vector((sx * p[0], p[1], p[2])) for p in Dj['verts']]
        Fs = [list(f) if sx > 0 else list(reversed(f)) for f in Dj['faces']]
        mn = D.meshes.new(nm + '_ep6'); mn.from_pydata([tuple(omi @ p) for p in Vw], [], Fs)
        for m in Dj['matnames']: mn.materials.append(D.materials.get(m))
        for pl, mi_ in zip(mn.polygons, Dj['mats']): pl.material_index = mi_; pl.use_smooth = True
        mn.validate(); mn.update(); old = o.data; o.data = mn; co_[nm] = (len(mn.vertices), old.name)
        if old.users == 0: D.meshes.remove(old)
    R_['ep6'] = co_
# ------------------------------------------------------------------------------------------------ glareshield rings (coaming / deck)
if 'coaming' in DO or 'deck' in DO:
    g = D.objects['CKPT_Glareshield']; me = own(g); mw = g.matrix_world; mi = mw.inverted()
    W = [mw @ v.co for v in me.vertices]
    rings = {}
    for i, p in enumerate(W): rings.setdefault(round(p.x, 4), []).append(i)
    rings = {x: sorted(ix) for x, ix in rings.items() if len(ix) == 11}
    ref = [W[i].copy() for i in rings[0.0]]
    DL = {k: ref[k] - ref[8] for k in range(2, 8)}
    R_['rings'] = len(rings)
    if 'coaming' in DO:
        n = 0; th = {}
        for x, ix in rings.items():
            u = abs(x)
            if not (0.40 < u <= 0.6325): continue
            w = sstep((u - 0.40) / 0.06)
            P8 = W[ix[8]]
            for k in range(2, 8):
                tgt = Vector((W[ix[k]].x, P8.y + DL[k].y, P8.z + DL[k].z)); W[ix[k]] = W[ix[k]].lerp(tgt, w); n += 1
            th[round(x, 3)] = round((max(W[i].z for i in ix[2:9]) - min(W[i].z for i in ix[2:9])) * 1000, 1)
        R_['coaming'] = dict(verts=n, thickness_mm={k: v for k, v in sorted(th.items()) if k > 0})
    if 'deck' in DO:
        t12 = math.tan(math.radians(12.0)); n = 0
        def f(u): return 0.0 if u < 0.16 else ((u - 0.16) ** 2 / 0.24 if u < 0.28 else u - 0.22)
        for x, ix in rings.items():
            u = abs(x)
            if not (0.16 < u < 0.28): continue
            dy = -t12 * (f(u) - max(0.0, u - 0.22))
            for k in range(2, 9): W[ix[k]] = W[ix[k]] + Vector((0.0, dy, 0.0)); n += 1
        vg = g.vertex_groups.get('GS_WN') or g.vertex_groups.new(name='GS_WN')
        deck = {ix[k] for ix in rings.values() for k in (8, 9)}
        pairs = {frozenset((ix[8], ix[9])) for ix in rings.values()}       # deck strip side edges (between neighbouring deck faces)
        vg.add([i for i in range(len(me.vertices)) if i not in deck], 1.0, 'REPLACE')
        for m in g.modifiers:
            if m.type == 'WEIGHTED_NORMAL': m.vertex_group = 'GS_WN'
        sh = me.attributes.get('sharp_edge'); ncl = 0
        if sh:
            ef = {}
            for p in me.polygons:
                for k_ in p.edge_keys: ef.setdefault(k_, []).append(p)
            for e in me.edges:
                fs = ef.get(tuple(sorted(e.vertices)), [])
                if sh.data[e.index].value and len(fs) == 2 and frozenset(e.vertices) in pairs:
                    sh.data[e.index].value = False; ncl += 1
        R_['deck'] = dict(fold_verts=n, wn_group=len(me.vertices) - len(deck), sharp_cleared=ncl)
    for i, p in enumerate(W): me.vertices[i].co = mi @ p
    me.update()
R_['ok'] = True
RESULT = R_
