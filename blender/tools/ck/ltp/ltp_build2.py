# DO328JET console-light POCKET (ltp r2, 2026-10-22) - background builder.
# r2 (the author: "The shape of the light is correct now just verify the position with the TMJ sidewall, it shouldn't clip into the cup holders"):
#   the pocket + lamp + dimmer set move to the TMJ Fig. 5 position (ltp_geo2.NEW, 34-42 mm forward of r1, 28 mm clear of the cup
#   opening); the panel face is re-meshed over the old r7c scoop / old fin area and round the new mouth.
# the author's sketch (section through the light housing): sharp square lip on top with the lamp tucked under it, a straight back wall,
# a short flat floor, then a gentle slope back out into the wall face; "That sounds perfect" to the pocket reading.
#   CKPT_SidePanel_L/R : the r7c scoop (13 mm, curved) is cut out of the panel and replaced by the pocket: mouth = the r7c outline (TMJ p25
#                        camera) minus the cup-holder opening where they overlap; depth D = 25 mm along the wall normal; back wall over the
#                        top TB = 54 % of the mouth height, floor step to FF = 55 % of D, slope FF*D*(1-u)^2 out to the face (tangent).
#                        Walls (lip / end walls) square to the face.  Shared ring vertices -> watertight with the panel.
#   CKPT_ConsLt_L/R    : the old wedge fin is replaced by the lamp under the lip: a 40 x 16 mm housing on the pocket ceiling with a
#                        frosted lens (M_GS_FloodLens); CKPT_ConsLt_<s>_Lit = the lens 0.25 mm below (M_OH_LitW, L:DO328_LTS_CONS_<s>).
#   Objects, props, materials of the panel, animations untouched.  Nothing else changes.
# usage: blender -b <main.blend> --python ltp_build.py -- <out.blend>        -> out.blend + out.blend.json  (out next to main for apply)
import bpy, bmesh, sys, os, json, math, hashlib, traceback
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
T = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(T, 'ltp_geo.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(T, 'ltp_cut.py'), encoding='utf-8').read(), globals())
exec(open(os.path.join(T, 'ltp_geo2.py'), encoding='utf-8').read(), globals())
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]
GRID = os.path.join(os.path.dirname(T), 'swd', 'swd_grid.json')
D = bpy.data; R = {'prm': PRM, 'sides': {}, 'warn': []}
F = Face(GRID)
DEP, TB, FF = PRM['D'], PRM['TB'], PRM['FF']
EPS_D = 0.0002                                   # twins shallower than this collapse onto the ring vertex

def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def area2(poly): return 0.5 * sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly)))
role_of = role_of2
depth, zstep = depth2, zstep2
def faceP(y, z, d):                               # LH coords: face point + d into the wall
    n = F.N(y, z); return np.array([F.FX(y, z), y, z]) + n * d

def build_side(s, sd):
    o = D.objects['CKPT_SidePanel_' + sd]; me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    dl = bm.verts.layers.float.new('ltp_dep')                 # layers first: adding one later invalidates element references
    uvl = bm.loops.layers.uv.get('UVMap')
    rs = {}
    dele, sv, be = cut_scoop(bm, s, F); rs['faces_cut'] = len(dele)
    for v in bm.verts: v[dl] = 0.0
    # r2: also clear the panel face over the old scoop / old fin area and round the new mouth (not the faces on the cup ring)
    def in_u(v):
        p = (v.co.y, v.co.z)
        if not (3.74 < p[0] < 3.95 and 2.60 < p[1] < 2.74): return False
        return inpoly(p, OLD) or dpoly(p, OLD) < 0.001 or inpoly(p, NEW) or dpoly(p, NEW) < 0.010
    def keep_v(v):                                     # vertices that pin a face: off the face (strips / ledges), on the cup or alcove ring
        p = (v.co.y, v.co.z)
        return abs(s * v.co.x - F.FX(p[0], p[1])) > 0.001 or dpoly(p, CUP) < 0.0003 or dpoly(p, ALC) < 0.0005
    dele2 = [f for f in bm.faces if any(in_u(v) for v in f.verts) and not any(keep_v(v) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dele2, context='FACES'); rs['faces_cut_face'] = len(dele2)
    loose = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    def region_v(v): return 3.70 < v.co.y < 4.20 and 2.45 < v.co.z < 2.75
    bnd = [e for e in bm.edges if len(e.link_faces) == 1 and all(region_v(v) for v in e.verts)]
    jv = {v for e in bnd for v in e.verts if dpoly((v.co.y, v.co.z), OLD) < 0.00005 and dpoly((v.co.y, v.co.z), CUP) < 0.00005}
    if len(jv) != 2: raise RuntimeError('%s: %d junctions' % (sd, len(jv)))
    J1v = min(jv, key=lambda v: v.co.y); J2v = max(jv, key=lambda v: v.co.y)
    loop, closed, adj = loop_from(bm, [e for e in bnd if J1v in e.verts], region_v)
    if not closed or J2v not in loop: raise RuntimeError('%s: hole loop not closed / J2 missing (%d)' % (sd, len(loop)))
    n = len(loop); rs['loop'] = n
    j1, j2 = loop.index(J1v), loop.index(J2v)
    arcA = [loop[(j1 + k) % n] for k in range((j2 - j1) % n + 1)]; arcB = [loop[(j1 - k) % n] for k in range((j1 - j2) % n + 1)]
    def cupfrac(ch): return sum(1 for v in ch[1:-1] if dpoly((v.co.y, v.co.z), CUP) < 0.0004) / max(1, len(ch) - 2)
    CV = arcA if cupfrac(arcA) < cupfrac(arcB) else arcB; rs['chain'] = len(CV); rs['chain_cupfrac'] = round(min(cupfrac(arcA), cupfrac(arcB)), 3)
    yA, yB = J2v.co.y, J1v.co.y; na = max(2, int(abs(yA - yB) / 0.004))
    arc = [(yA + (yB - yA) * k / na, cup_arc_z(yA + (yB - yA) * k / na) - 0.0008) for k in range(1, na)]
    OUTER = [('r', v) for v in CV] + [('a', p) for p in arc]
    O2 = [(e[1].co.y, e[1].co.z) if e[0] == 'r' else e[1] for e in OUTER]
    if area2(O2) < 0: OUTER = OUTER[::-1]; O2 = O2[::-1]
    # new mouth ring on the face
    MOUTH = resample(NEW, 0.004)
    if area2(MOUTH) < 0: MOUTH = MOUTH[::-1]
    def W(p): return Vector((s * p[0], p[1], p[2]))
    newv = []
    def nv(p3, dep):
        v = bm.verts.new(W(p3)); v[dl] = dep; newv.append(v); return v
    mouth_v = [nv(faceP(y, z, 0.0), 0.0) for (y, z) in MOUTH]
    # face patch: OUTER minus the mouth (CDT), interior points every 6 mm
    pts = list(O2) + list(MOUTH); nb_o = len(O2)
    ys_ = [p[0] for p in O2]; zs_ = [p[1] for p in O2]
    for y in np.arange(min(ys_) + 0.003, max(ys_), 0.006):
        for z in np.arange(min(zs_) + 0.003, max(zs_), 0.006):
            q = (float(y), float(z))
            if inpoly(q, O2) and not inpoly(q, MOUTH) and dpoly(q, O2) > 0.0028 and dpoly(q, MOUTH) > 0.0028: pts.append(q)
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in pts], [], [list(range(nb_o)), list(range(nb_o, nb_o + len(MOUTH)))], 1, 1e-7, True)
    if len(vo) != len(pts): raise RuntimeError('%s: patch CDT added vertices (%d vs %d)' % (sd, len(vo), len(pts)))
    omap = [ov[i][0] for i in range(len(vo))]
    pv = []
    for k, (y, z) in enumerate(pts):
        if k < nb_o: pv.append(OUTER[k][1] if OUTER[k][0] == 'r' else nv(faceP(y, z, 0.0), 0.0))
        elif k < nb_o + len(MOUTH): pv.append(mouth_v[k - nb_o])
        else: pv.append(nv(faceP(y, z, 0.0), 0.0))
    PATCH = []
    for f in fo:
        c = (sum(pts[omap[i]][0] for i in f) / 3, sum(pts[omap[i]][1] for i in f) / 3)
        if inpoly(c, MOUTH): continue
        vs = [pv[omap[i]] for i in f]
        if len(set(vs)) == 3: PATCH.append((vs, -F.N(c[0], c[1]), 'patch'))
    rs['patch_tris'] = len(PATCH)
    # pocket polygon = the mouth ring
    poly = [('r', v) for v in mouth_v]
    P2 = [(v.co.y, v.co.z) for v in mouth_v]
    m = len(poly)
    roles = [role_of(P2[k]) for k in range(m)]
    # step crossings on FWD and AFT: the ring vertex nearest the floor line
    def snap(rl):
        ks = [k for k in range(m) if roles[k] == rl]
        return min(ks, key=lambda k: abs(P2[k][1] - zstep(P2[k][0])))
    kF, kA = snap('FWD'), snap('AFT')
    # the two paths kF -> kA in polygon order: the one through TOP is the upper boundary
    def path(a_, b_):
        out = [a_]; k = a_
        while k != b_: k = (k + 1) % m; out.append(k)
        return out
    p1 = path(kF, kA); p2 = path(kA, kF)
    up_path, lo_path = (p1, p2) if any(roles[k] == 'TOP' for k in p1) else (p2, p1)
    upper_set = set(up_path)
    yF, zF = P2[kF]; yAf, zAf = P2[kA]; dF = zF - zstep(yF); dA = zAf - zstep(yAf)
    if not yF < yAf: raise RuntimeError('%s: step ends out of order' % sd)
    ns = max(2, int(abs(yAf - yF) / 0.003))
    st_inc = []                                                   # interior floor-line points, increasing y (kF side -> kA side)
    for k in range(1, ns):
        y = yF + (yAf - yF) * k / ns; z = zstep(y) + dF + (dA - dF) * (y - yF) / (yAf - yF); st_inc.append((y, z))
    def closing(bpath): return st_inc[::-1] if bpath[-1] == kA else st_inc     # closes a region path back to its start
    twin_up, twin_lo = {}, {}
    def ring_twin(k, upper):
        v = poly[k][1]; y, z = v.co.y, v.co.z
        if roles[k] == 'BOT': return v
        d = DEP if upper else (FF * DEP if k in (kF, kA) else depth(y, z, False))
        if d < EPS_D: return v
        cache = twin_up if upper else twin_lo
        if k not in cache:
            nrm = F.N(y, z); p = np.array([s * v.co.x, y, z]) + nrm * d; cache[k] = nv(p, d)
        return cache[k]
    # ---------------------------------------------------------------- faces
    FACES = list(PATCH)                                          # (verts, want(LH), tag)
    def region(bpath, step_pts, upper, grid):
        """triangulate a region bounded by polygon entries bpath (indices into poly) + interior step points; returns new faces"""
        pts2 = [P2[k] for k in bpath] + step_pts
        if area2(pts2) < 0: raise RuntimeError('%s: region %s not CCW' % (sd, 'up' if upper else 'lo'))
        nb = len(pts2)
        ys = [p[0] for p in pts2]; zs = [p[1] for p in pts2]
        inner = []
        for y in np.arange(min(ys) + grid / 2, max(ys), grid):
            for z in np.arange(min(zs) + grid / 2, max(zs), grid):
                if inpoly((y, z), pts2) and dpoly((y, z), pts2) > 0.45 * grid: inner.append((float(y), float(z)))
        allp = pts2 + inner
        vo, eo, fo, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in allp], [], [list(range(nb))], 1, 1e-7, True)
        if len(vo) != len(allp): raise RuntimeError('%s: CDT added vertices (%d vs %d)' % (sd, len(vo), len(allp)))
        omap = [ov[i][0] if ov[i] else None for i in range(len(vo))]
        bv = []
        for k in range(len(allp)):
            y, z = allp[k]
            if k < len(bpath):
                kk = bpath[k]
                if poly[kk][0] == 'r': bv.append(ring_twin(kk, upper))
                else: bv.append(nv(faceP(y, z, 0.0), 0.0))      # arc point on the face
            elif k < nb:                                          # step interior point
                key = ('st', round(y, 6))
                cache = twin_up if upper else twin_lo
                if key not in cache: cache[key] = nv(faceP(y, z, DEP if upper else FF * DEP), DEP if upper else FF * DEP)
                bv.append(cache[key])
            else:
                d = DEP if upper else depth(y, z, False); bv.append(nv(faceP(y, z, d), d))
        nmap = {}
        for i_out in range(len(vo)): nmap[i_out] = bv[omap[i_out]]
        out = []
        for f in fo:
            vs = [nmap[i] for i in f]
            if len(set(vs)) < 3: continue
            y, z = sum(allp[omap[i]][0] for i in f) / 3, sum(allp[omap[i]][1] for i in f) / 3
            out.append((vs, -F.N(y, z), 'up' if upper else 'lo'))
        return out
    # upper region: up_path (kF .. TOP .. kA) closed along the floor line; lower region: lo_path (kA .. J2 .. arc .. J1 .. BOT .. tip .. kF)
    FACES += region(up_path, closing(up_path), True, 0.005)
    FACES += region(lo_path, closing(lo_path), False, 0.0025)
    # floor strip along the floor line: kF, interior..., kA  (upper copy at D vs lower copy at FF*D)
    chain_up = [ring_twin(kF, True)] + [twin_up[('st', round(p[0], 6))] for p in st_inc] + [ring_twin(kA, True)]
    chain_lo = [ring_twin(kF, False)] + [twin_lo[('st', round(p[0], 6))] for p in st_inc] + [ring_twin(kA, False)]
    for k in range(len(chain_up) - 1):
        FACES.append(([chain_up[k], chain_up[k + 1], chain_lo[k + 1], chain_lo[k]], Vector((0, 0, 1)), 'floor'))
    # walls: polygon edges between ring vertices on TOP / FWD / AFT
    sharp_pairs = []
    for k in range(m):
        k2 = (k + 1) % m
        if poly[k][0] != 'r' or poly[k2][0] != 'r': continue
        if roles[k] == 'BOT' and roles[k2] == 'BOT': continue
        upper = (k in upper_set and k2 in upper_set)
        a_, b_ = poly[k][1], poly[k2][1]; at, bt = ring_twin(k, upper), ring_twin(k2, upper)
        (ya, za), (yb, zb) = P2[k], P2[k2]; want = Vector((0, -(zb - za), (yb - ya)))      # left normal of a CCW edge = interior side
        vs = [a_, b_] + ([bt] if bt is not b_ else []) + ([at] if at is not a_ else [])
        if upper and k2 in (kF, kA): vs.insert(2, ring_twin(k2, False))      # the floor's end: lower twin sits on this wall's edge
        if upper and k in (kF, kA): vs.append(ring_twin(k, False))
        if len(vs) >= 3: FACES.append((vs, want, 'wall'))
        sharp_pairs.append((a_, b_))
        if at is not a_ and bt is not b_: sharp_pairs.append((at, bt))
    for k in range(len(chain_up) - 1): sharp_pairs += [(chain_up[k], chain_up[k + 1]), (chain_lo[k], chain_lo[k + 1])]
    sharp_pairs += [(chain_up[0], chain_lo[0]), (chain_up[-1], chain_lo[-1])]
    # ---------------------------------------------------------------- create faces, orient by want (want is in LH coords -> mirror x)
    made = {'up': 0, 'lo': 0, 'floor': 0, 'wall': 0, 'patch': 0}; newf = []
    for vs, want, tag in FACES:
        try: f = bm.faces.new(vs)
        except ValueError: R['warn'].append('%s: duplicate face (%s)' % (sd, tag)); continue
        f.normal_update(); wv = Vector((s * want[0], want[1], want[2]))
        if f.normal.dot(wv) < 0: f.normal_flip()
        f.smooth = True; f.material_index = 0; newf.append(f); made[tag] += 1
    rs['faces'] = made
    bm.edges.ensure_lookup_table()
    nsharp = 0
    for a_, b_ in sharp_pairs:
        e = bm.edges.get((a_, b_))
        if e: e.smooth = False; nsharp += 1
    rs['sharp'] = nsharp
    # UVs: affine (y, z) -> uv fit on the panel loops round the mouth, applied to the new faces (depth smeared in so walls are not degenerate)
    if uvl:
        A, B = [], []
        for f in bm.faces:
            if f in newf: continue
            c = f.calc_center_median()
            if 3.70 < c.y < 3.98 and 2.60 < c.z < 2.76:
                for l in f.loops: A.append([l.vert.co.y, l.vert.co.z, 1.0]); B.append(list(l[uvl].uv))
        if len(A) > 6:
            M_, *_ = np.linalg.lstsq(np.array(A), np.array(B), rcond=None)
            for f in newf:
                for l in f.loops:
                    d = l.vert[dl]; q = np.array([l.vert.co.y + 0.6 * d, l.vert.co.z - 0.4 * d, 1.0]) @ M_; l[uvl].uv = (float(q[0]), float(q[1]))
    # checks: open edges left near the pocket (expected: none except along the arc, where the cup holder's rim continues)
    bm.edges.ensure_lookup_table()
    op = [e for e in bm.edges if len(e.link_faces) == 1 and all(3.76 < v.co.y < 3.93 and 2.62 < v.co.z < 2.725 for v in e.verts)]
    rs['open_edges_near'] = len(op)
    rs['open_off_arc'] = sum(1 for e in op if not all(abs(v.co.z - cup_arc_z(v.co.y) + 0.0008) < 0.0006 or dpoly((v.co.y, v.co.z), CUP) < 0.0004 for v in e.verts))
    rs['nonmanifold'] = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    rs['new_verts'] = len(newv)
    rs['max_dep_mm'] = round(max(v[dl] for v in newv) * 1000, 2)
    rs['kF'] = [round(c, 4) for c in P2[kF]]; rs['kA'] = [round(c, 4) for c in P2[kA]]
    rs['roles'] = {r_: roles.count(r_) for r_ in set(roles)}
    kb = D.objects['CKPT_ConsKnob_' + sd + '_Base']; mpoly = list(P2)
    rs['knob_plate_verts_over_mouth'] = sum(1 for v in kb.data.vertices if inpoly(((kb.matrix_world @ v.co).y, (kb.matrix_world @ v.co).z), mpoly))
    bm.to_mesh(me); bm.free(); me.update()
    if 'ltp_dep' in me.attributes: me.attributes.remove(me.attributes['ltp_dep'])
    o['ltp_r2'] = True
    rs['mouth_y'] = [round(min(p[0] for p in P2), 4), round(max(p[0] for p in P2), 4)]
    rs['mouth_cup_min_mm'] = round(min(dpoly(p, CUP) for p in P2) * 1000, 1)
    R['sides'][sd] = rs

# ---------------------------------------------------------------- the lamp under the lip (housing + frosted lens) and its lit twin
LY0, LY1, LD0, LD1, LR = 3.822, 3.862, 0.0045, 0.0205, 0.003          # r2: under the moved lip (3.818-3.864)
def lamp_meshes(s, sd):
    def rr(inset):
        pts = []
        y0, y1, d0, d1, r = LY0 + inset, LY1 - inset, LD0 + inset, LD1 - inset, max(LR - inset, 0.0008)
        for (cy, cd, a0) in ((y1 - r, d0 + r, -90), (y1 - r, d1 - r, 0), (y0 + r, d1 - r, 90), (y0 + r, d0 + r, 180)):
            for k in range(5): a = math.radians(a0 + 22.5 * k); pts.append((cy + r * math.cos(a), cd + r * math.sin(a)))
        return pts
    def C3(y, d, h):                                 # ceiling frame: along y, d into the wall, h below the ceiling
        n = F.N(y, SC_ZT); base = np.array([F.FX(y, SC_ZT), y, SC_ZT]) + n * d
        dn = np.array([n[2], 0.0, -n[0]]); dn /= np.linalg.norm(dn)          # perpendicular to the wall normal, pointing down
        p = base + dn * h; return Vector((s * p[0], p[1], p[2]))
    down = None
    def mk(name, mats, parts):
        me = D.meshes.new(name); bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
        for ring_pairs, kind, mi, want in parts:
            if kind == 'band':                       # quads between two rings (same count)
                ra, rb = ring_pairs
                va = [bm.verts.new(p) for p in ra]; vb = [bm.verts.new(p) for p in rb]
                for k in range(len(va)):
                    k2 = (k + 1) % len(va); f = bm.faces.new([va[k], va[k2], vb[k2], vb[k]]); f.material_index = mi; f.smooth = False
                    f.normal_update()
                    w = want(f.calc_center_median())
                    if f.normal.dot(w) < 0: f.normal_flip()
            else:                                    # fan cap
                ra = ring_pairs; va = [bm.verts.new(p) for p in ra]; f = bm.faces.new(va); f.material_index = mi; f.smooth = False; f.normal_update()
                w = want(f.calc_center_median())
                if f.normal.dot(w) < 0: f.normal_flip()
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        for f in bm.faces:
            for l in f.loops: l[uv].uv = (l.vert.co.y * 20.0, l.vert.co.z * 20.0)
        bm.to_mesh(me); bm.free()
        for mt in mats: me.materials.append(D.materials[mt])
        return me
    cy = 0.5 * (LY0 + LY1); cd = 0.5 * (LD0 + LD1)
    def down_w(c): n = F.N(cy, SC_ZT); return Vector((s * n[2], 0.0, -n[0]))
    def out_w(c):
        cc = C3(cy, cd, 0.0008); v = c - cc; return v
    outer = rr(0.0); innr = rr(0.002)
    top = [C3(y, d, -0.0003) for y, d in outer]; bot = [C3(y, d, 0.0016) for y, d in outer]
    rim_in = [C3(y, d, 0.0016) for y, d in innr]; lens_r = [C3(y, d, 0.0012) for y, d in innr]
    me_h = mk('LTP_ConsLt_' + sd, ['M_CkLtHousing', 'M_GS_FloodLens'],
              [((top, bot), 'band', 0, out_w), ((bot, rim_in), 'band', 0, down_w), ((rim_in, lens_r), 'band', 0, lambda c: -out_w(c)),
               (lens_r, 'cap', 1, down_w)])
    lit = [C3(y, d, 0.00145) for y, d in innr]
    me_l = mk('LTP_ConsLt_' + sd + '_Lit', ['M_OH_LitW'], [(lit, 'cap', 0, down_w)])
    return me_h, me_l

SEC_Y = (3.810, 3.825, 3.845, 3.862, 3.872)
SEC_OBJ = ('CKPT_SidePanel_L', 'CKPT_ConsLt_L', 'CKPT_ConsLt_L_Lit', 'CKPT_CupHolder_L', 'CKPT_ConsKnob_L_Base')
def sec_dump():
    out = {}
    for nm in SEC_OBJ:
        o = D.objects[nm]; Mw = o.matrix_world; Wv = [Mw @ v.co for v in o.data.vertices]
        for Y in SEC_Y:
            segs = []
            for f in o.data.polygons:
                vs = [Wv[i] for i in f.vertices]
                if min(v.y for v in vs) > Y or max(v.y for v in vs) < Y: continue
                if min(v.z for v in vs) > 2.76 or max(v.z for v in vs) < 2.60: continue
                pts = []
                for k in range(len(vs)):
                    a_, b_ = vs[k], vs[(k + 1) % len(vs)]
                    if (a_.y - Y) * (b_.y - Y) < 0:
                        t = (Y - a_.y) / (b_.y - a_.y); q = a_.lerp(b_, t); pts.append((round(q.x, 5), round(q.z, 5)))
                if len(pts) >= 2: segs.append([pts[0][0], pts[0][1], pts[1][0], pts[1][1], f.material_index])
            out['%s@%.3f' % (nm, Y)] = segs
    return out

KNOB_UP = 0.0073                                  # dimmer plate up the wall so it clears the lip (TMJ p25: ~1 cm of wall between them)
KNOB_FROM, KNOB_TO = (3.838, 2.722), (3.805, 2.722 + KNOB_UP)    # r2: plate centre to the TMJ Fig. 5 position (back-projected 3.805, 2.722)
def move_knob_set(s, sd):
    names = ['CKPT_ConsKnob_' + sd, 'CKPT_ConsKnob_' + sd + '_Base', 'CKPT_ConsKnob_' + sd + '_Click']
    (y0, z0), (y1, z1) = KNOB_FROM, KNOB_TO
    dv = Vector((s * (F.FX(y1, z1) - F.FX(y0, z0)), y1 - y0, z1 - z0))
    out = {}
    for n in names:
        o = D.objects[n]
        if o.animation_data and o.animation_data.action: raise RuntimeError(n + ' has an action')
        if o.parent: raise RuntimeError(n + ' is parented')
        o.location = o.location + dv; out[n] = [round(c, 4) for c in o.location]
    return {'moved_mm': [round(c * 1000, 2) for c in dv], 'new_loc': out}

def swap_mesh(oname, me_new):
    o = D.objects[oname]; old = o.data; o.data = me_new
    if old.users == 0: D.meshes.remove(old)

try:
    R['base_md5'] = md5(D.filepath)
    R['sec_before'] = sec_dump()
    for s, sd in ((1, 'L'), (-1, 'R')):
        R.setdefault('knobs', {})[sd] = move_knob_set(s, sd)
        bpy.context.view_layer.update()
        build_side(s, sd)
        mh, ml = lamp_meshes(s, sd)
        swap_mesh('CKPT_ConsLt_' + sd, mh); swap_mesh('CKPT_ConsLt_' + sd + '_Lit', ml)
        D.objects['CKPT_ConsLt_' + sd]['detail'] = ('console light %s (TMJ Lights Fig. 7 %s): lamp housing + frosted lens under the lip of the wall pocket '
                                                     '(the author sketch 2026-10-22) - size ESTIMATED' % (sd, '7LR' if s > 0 else '8LR'))
        D.objects['CKPT_ConsLt_' + sd]['ltp_r2'] = True; D.objects['CKPT_ConsLt_' + sd + '_Lit']['ltp_r2'] = True
        R['sides'][sd]['lamp_tris'] = [len(mh.polygons), len(ml.polygons)]
    R['sec_after'] = sec_dump()
    if os.path.normcase(os.path.dirname(OUT)) == os.path.normcase(os.path.dirname(D.filepath)) or 'review' in OUT.lower():
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=False); R['new_md5'] = md5(OUT); R['ok'] = True
    else:
        raise RuntimeError('out must sit next to the main file or under a review folder')
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('LTP_DONE', R.get('ok'), R.get('err', '')[-400:])
