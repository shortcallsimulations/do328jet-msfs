# DO328JET v0.90e review patch (batch E, 2026-10-20).  Edits in place; ARGS {'do': [...]}.  Review build: run through
# tools/ck/gearpb/_gp_rend2.py (never saves).  Sections:
#   footwell 'the housing looks to be the wrong shape, too tall and they look too far away from the floor': the pads sit further
#            forward than the v0.90d toe board allowed, so the toe board moves forward STA 2.857 -> 2.730 (light liner colour like the
#            photos; notched over the NLG bay roof), NLG hump cut behind it, carpet patch STA 2.733-2.856 outboard of the bay,
#            footwell side walls run forward to it
#   pedals   photo match (airliners.net frontal 'p1' + blue cockpit 'p5', both cameras solved on the panel/FGP/pedestal; pad and housing
#            edges triangulated from the two views; the pad lean is not resolvable from them - all leans within +-4 px - so the
#            ergonomic one): pads 115 x ~200 mm concave scoops, top ~10 deg forward, toe-brake roll at STA 2.840 WL 2.250, top edge
#            STA ~2.81 WL ~2.43, outboard edges |BL| 0.365 / inboard of the outboard pad 0.595; brass hub into the housing slot; heel
#            ramps (photos: ribbed heel plate under each roll, smooth plate sloping ~15 deg down to the carpet at STA 3.43, bright
#            inboard lip, L brackets at the aft end) replace the flat channels; housing = navy box between the inboard pad and the
#            column (BL 0.368-0.505, aft face STA 3.000, top WL 2.425 sloping down to the toe board, rounded edges) + a lower slot
#            block behind the column for the outboard pad; PEDAL ADJ. placard + crank socket onto the new aft face; v0.90d cover
#            plates removed
#   boot     'it looks much shorter (not visible) in every photo': column boot -> 28 mm rubber collar round the column foot
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
DO = set(A_.get('do', ['footwell', 'pedals', 'boot']))
R_ = {'do': sorted(DO)}
D = bpy.data
G = A_.get('geo', {})
PY, PZ = G.get('pivot_y', 2.840), G.get('pivot_z', 2.250)            # toe-brake roll axis
RR = G.get('roll_r', 0.0175)
TOP = G.get('pad_top', (-0.028, 0.172))                                 # top edge rel. to the axis (aft +, up): ~10 deg forward lean
TH = G.get('pad_th', 0.008)
PAD_IN, PAD_OUT = G.get('pad_in', (0.250, 0.365)), G.get('pad_out', (0.595, 0.710))      # p1 + p5: inboard pad outboard edge |BL| ~0.365; p1: >= 105 mm wide (inboard edge behind the pedestal)
HUB_IN, HUB_OUT = G.get('hub_in', (0.359, 0.391)), G.get('hub_out', (0.565, 0.601))
TOE_Y = G.get('toe_y', 2.730)
HB = G.get('housing', dict(x0=0.368, x1=0.505, y0=TOE_Y + 0.005, y1=3.000, z1=2.425, ex1=0.575, ey1=2.955, ez1=2.360))
DECK_Z, RAMP_Y0, RAMP_Y1, RAMP_Z1 = G.get('deck_z', 2.218), G.get('deck_end', 2.822), G.get('ramp_end', 3.430), G.get('ramp_z_end', 2.060)
FLOOR = 2.048

def link_like(o_new, ref):
    for c in ref.users_collection: c.objects.link(o_new)
    for kk in ('reg_dz', 'cr_dz'):
        if kk in ref.keys(): o_new[kk] = ref[kk]
def box_uv(me):
    uv = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co[a] * 2.0, co[b] * 2.0)
def put_mesh(o, Vw, F, mats, fmat, smooth=None):
    """replace o's mesh: Vw world-space verts, F faces, fmat per-face material index"""
    mi = o.matrix_world.inverted(); old = o.data; nm = old.name
    me = D.meshes.new(nm + '__e'); me.from_pydata([mi @ Vector(v) for v in Vw], [], [tuple(f) for f in F])
    for m in mats: me.materials.append(D.materials[m])
    for p, k in zip(me.polygons, fmat): p.material_index = k
    if smooth:
        for p, s in zip(me.polygons, smooth): p.use_smooth = bool(s)
    me.validate(); me.update(); box_uv(me)
    o.data = me; old.name = nm + '_v090d'; me.name = nm
    if old.users == 0: D.meshes.remove(old)
    return me
class MB:
    def __init__(s): s.V = []; s.F = []; s.M = []; s.S = []
    def v(s, p): s.V.append(tuple(p)); return len(s.V) - 1
    def f(s, idx, m, sm=0): s.F.append(list(idx)); s.M.append(m); s.S.append(sm)
    def box(s, x0, x1, y0, y1, z0, z1, m):
        b = [s.v((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): s.f([b[i] for i in q], m)
    def cyl_x(s, x0, x1, cy, cz, r, n, m, caps=True):
        a = [s.v((x0, cy + r * math.cos(2 * math.pi * k / n), cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        b = [s.v((x1, cy + r * math.cos(2 * math.pi * k / n), cz + r * math.sin(2 * math.pi * k / n))) for k in range(n)]
        for k in range(n): s.f([a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]], m, 1)
        if caps: s.f(a[::-1], m); s.f(b, m)
def bez(p0, p1, p2, t): return tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for a, b, c in zip(p0, p1, p2))
# ------------------------------------------------------------------------------------------------------------------- footwell
if 'footwell' in DO:
    r = {}
    tb = D.objects['CKPT_FootwellFwd']; mb = MB(); Y0, Y1 = TOE_Y - 0.005, TOE_Y + 0.005
    mb.box(-0.80, 0.80, Y0, Y1, 2.195, 2.62, 0)                 # over the NLG bay roof (WL <= 2.17 here)
    for sx in (1, -1): mb.box(*sorted((sx * 0.36, sx * 0.80)), Y0, Y1, 2.035, 2.197, 0)
    put_mesh(tb, mb.V, mb.F, ['M_CkLiner'], mb.M)
    tb['detail'] = 'Toe board / forward footwell wall (v0.90e): STA %.3f, liner colour as in the photos (p1, p2, N821MW: light wall above the pedal housings); notched over the NLG bay roof, which the pedal decks cover' % TOE_Y
    r['toe_board_y'] = [Y0, Y1]
    h = D.objects['CKPT_NLGHump']; me = h.data
    if me.users > 1: h.data = me = me.copy()
    mw = h.matrix_world; mi = mw.inverted(); bm = bmesh.new(); bm.from_mesh(me)
    pco = mi @ Vector((0, Y0 - 0.003, 0)); pno = (mi.to_3x3() @ Vector((0, 1, 0))).normalized()
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), dist=1e-6, plane_co=pco, plane_no=pno, clear_outer=True)
    bm.to_mesh(me); bm.free(); me.update(); r['hump_sta_max'] = round(max((mw @ v.co).y for v in me.vertices), 4)
    fl = D.objects['CKPT_Floor']; fp = D.objects.get('CKPT_FootwellFloorFwd')
    if fp is None:
        fp = D.objects.new('CKPT_FootwellFloorFwd', D.meshes.new('CKPT_FootwellFloorFwd')); link_like(fp, fl)
    mb = MB()
    for sx in (1, -1): mb.box(*sorted((sx * 0.355, sx * 0.80)), Y1 - 0.002, 2.856, 2.023, FLOOR, 0)
    put_mesh(fp, mb.V, mb.F, ['M_CkCarpet'], mb.M)
    fp['detail'] = 'Carpet between the moved toe board and the cockpit floor slab, outboard of the NLG bay (v0.90e)'
    for nm in ('CKPT_FootwellWall_L', 'CKPT_FootwellWall_R', 'CKPT_FootwellFill_L', 'CKPT_FootwellFill_R'):
        o = D.objects.get(nm)
        if not o: continue
        me = o.data
        if me.users > 1: o.data = me = me.copy()
        mw = o.matrix_world; mi = mw.inverted(); n = 0
        for v in me.vertices:
            p = mw @ v.co
            if p.y < 2.866: v.co = mi @ Vector((p.x, Y1 - 0.003, p.z)); n += 1
        me.update(); r[nm] = n
    R_['footwell'] = r
# ------------------------------------------------------------------------------------------------------------------- pedals
if 'pedals' in DO:
    r = {}
    def pad_mesh(x0, x1):
        """world-relative-to-pivot geometry of one pad: concave plate + roll"""
        mb = MB(); N = 16
        p0, p1, p2 = (0.006, RR), G.get('pad_ctrl', (-0.040, 0.095)), TOP     # concave scoop: heel cup at the roll, lip curling aft
        C = [bez(p0, p1, p2, k / N) for k in range(N + 1)] + [(TOP[0] + 0.004, TOP[1] + 0.006), (TOP[0] + 0.009, TOP[1] + 0.009)]
        S = []
        for i, c in enumerate(C):
            a = C[max(0, i - 1)]; b = C[min(len(C) - 1, i + 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
            nf = Vector((-t.y, t.x))                     # rotate tangent +90: points forward (-y) for an upward tangent
            if nf.x > 0: nf = -nf
            S.append((Vector(c), Vector(c) + nf * TH))
        A = [[mb.v((x, s[0].x, s[0].y)) for s in S] for x in (x0, x1)]; B = [[mb.v((x, s[1].x, s[1].y)) for s in S] for x in (x0, x1)]
        for i in range(len(S) - 1):
            mb.f([A[0][i], A[0][i + 1], A[1][i + 1], A[1][i]], 0, 1)       # pilot face (normal aft), smooth
            mb.f([B[0][i], B[1][i], B[1][i + 1], B[0][i + 1]], 0, 1)       # forward face
            mb.f([A[0][i], B[0][i], B[0][i + 1], A[0][i + 1]], 0)          # side x0 (-x)
            mb.f([A[1][i], A[1][i + 1], B[1][i + 1], B[1][i]], 0)          # side x1 (+x)
        j = len(S) - 1; mb.f([A[0][j], B[0][j], B[1][j], A[1][j]], 0); mb.f([A[0][0], A[1][0], B[1][0], B[0][0]], 0)
        mb.cyl_x(x0, x1, 0.0, 0.0, RR, 20, 1)
        return mb
    for s_, sx in (('L', 1.0), ('R', -1.0)):
        rr = {}
        for n, pad_x, hub_x in ((1, PAD_OUT, HUB_OUT), (2, PAD_IN, HUB_IN)):
            arm = D.objects['CKPT_PedalArm_%s%d' % (s_, n)]; pad = D.objects['CKPT_Pedal_%s%d' % (s_, n)]
            xc = sx * (pad_x[0] + pad_x[1]) / 2; piv = Vector((xc, PY, PZ))
            old = arm.matrix_world.translation.copy()
            arm.matrix_world = Matrix.Translation(piv) @ Matrix(arm.matrix_world.to_3x3()).to_4x4()
            bpy.context.view_layer.update()
            pad.matrix_world = Matrix.Translation(piv) @ Matrix(pad.matrix_world.to_3x3()).to_4x4()
            bpy.context.view_layer.update()
            hw = (pad_x[1] - pad_x[0]) / 2; mb = pad_mesh(-hw, hw)             # symmetric about its centre: same for L and R
            Vw = [(piv.x + v[0], piv.y + v[1], piv.z + v[2]) for v in mb.V]
            put_mesh(pad, Vw, mb.F, ['M_PedalPad', 'M_CkMetal'], mb.M, mb.S)
            hb = MB(); hb.cyl_x(*sorted((sx * hub_x[0], sx * hub_x[1])), PY, PZ, 0.012, 16, 0)
            put_mesh(arm, hb.V, hb.F, ['M_PedalBrass'], hb.M, hb.S)
            pad['detail'] = ('Rudder / brake pedal v0.90e (%s, %s): black concave pad %d x %d mm, top ~10 deg forward (top edge STA %.3f WL %.3f) on a %d mm '
                             'toe-brake roll, origin on the roll axis STA %.3f WL %.3f (photo match p1 + p5, triangulated); rotate about X (brakes), '
                             'slides fore-aft with the rudder - photo-matched shape, travel ESTIMATED') % (
                'outboard' if n == 1 else 'inboard', s_, round((pad_x[1] - pad_x[0]) * 1000), round((TOP[1] + 0.009 + RR) * 1000), PY + TOP[0], PZ + TOP[1], round(2 * RR * 1000), PY, PZ)
            arm['detail'] = 'Rudder pedal %s%d brass hub (v0.90e) on the roll axis, running in the housing side slot: clip %s slides it 90 mm fore / aft with the rudder - ESTIMATED' % (s_, n, arm.get('anim_clip', ''))
            rr['pad%d' % n] = dict(pivot=[round(c, 4) for c in piv], moved=[round(c, 4) for c in (piv - old)])
        # ---- heel ramps (the v0.90d floor channels)
        def ramp(xa_f, xb_f, xa_r, xb_r, zbot_bay, rib=True):
            mb = MB(); L, W = 0.005, 0.005
            ys = [TOE_Y + 0.007, RAMP_Y0, 2.840, 2.945, 3.000, RAMP_Y1]
            def zt(y): return DECK_Z if y <= RAMP_Y0 else DECK_Z + (y - RAMP_Y0) * (RAMP_Z1 - DECK_Z) / (RAMP_Y1 - RAMP_Y0)
            def xab(y):
                if y <= 3.0: return xa_f, xb_f
                t = (y - 3.0) / (RAMP_Y1 - 3.0); return xa_f + (xa_r - xa_f) * t, xb_f + (xb_r - xb_f) * t
            def zb(y, side): return zbot_bay[side] if y < 2.839 else FLOOR
            P = []
            for y in ys:
                xa, xb = xab(y); z = zt(y)
                P.append([(xa, zb(y, 0)), (xa, z + L), (xa + W, z + L), (xa + W, z), (xb - W, z), (xb - W, z + L), (xb, z + L), (xb, zb(y, 1))])
            I = [[mb.v((p[0], y, p[1])) for p in prof] for y, prof in zip(ys, P)]
            mats = [2, 2, 2, 0, 2, 2, 2]                          # wall, lip top, lip in, plate, lip in, lip top, wall
            for i in range(len(ys) - 1):
                for k in range(7): mb.f([I[i][k], I[i][k + 1], I[i + 1][k + 1], I[i + 1][k]], mats[k] if k != 0 and k != 6 else 0)
            for i, sgn in ((0, -1), (len(ys) - 1, 1)):              # end caps (simple concave 8-gons)
                cap = list(I[i])
                mb.f(cap if sgn > 0 else cap[::-1], 0)
            if rib:                                                  # ribbed heel section STA 2.828-2.915 (p1: image rows 440-466)
                y = 2.828
                while y < G.get('rib_end', 2.915):
                    xa, xb = xab(y); z0 = zt(y + 0.002)
                    mb.box(xa + W + 0.004, xb - W - 0.004, y, y + 0.004, z0 - 0.002, z0 + 0.003, 1); y += 0.0125
            # aft-end L brackets (photo p1: bolted tabs at both aft corners)
            xa, xb = xab(RAMP_Y1)
            for xx in (xa - 0.012, xb - 0.006):
                mb.box(xx, xx + 0.018, RAMP_Y1 - 0.010, RAMP_Y1 + 0.012, FLOOR, FLOOR + 0.0025, 2)
                mb.box(xx + 0.0055, xx + 0.0125, RAMP_Y1 + 0.0015, RAMP_Y1 + 0.0085, FLOOR + 0.0025, FLOOR + 0.006, 2)
            return mb
        for n, (xa_f, xb_f, xa_r, xb_r, zbb) in ((2, (0.2205, 0.372, 0.2205, 0.322, (2.200, FLOOR))), (1, (0.588, 0.717, 0.591, 0.714, (FLOOR, FLOOR)))):
            ch = D.objects['CKPT_PedalChannel_%s%d' % (s_, n)]
            mb = ramp(xa_f, xb_f, xa_r, xb_r, zbb)
            Vw = [(sx * v[0], v[1], v[2]) for v in mb.V]
            F = mb.F if sx > 0 else [f[::-1] for f in mb.F]
            put_mesh(ch, Vw, F, ['M_PedalTread', 'M_PedalTreadIns', 'M_CkMetal'], mb.M)
            ch['detail'] = ('Heel ramp under the %s %s pedal (v0.90e, photos p1/p2/p5): ribbed heel plate under the toe-brake roll (deck WL %.3f, STA %.3f-%.3f), '
                            'smooth plate sloping ~15 deg down to the carpet at STA %.3f, raised lips, bolted L brackets at the aft end') % ('outboard' if n == 1 else 'inboard', s_, DECK_Z, TOE_Y, RAMP_Y0, RAMP_Y1)
        # ---- housing
        hbx = D.objects['CKPT_PedalBox_%s' % s_]
        bm = bmesh.new()
        def rbox(x0, x1, y0, y1, z0, z1, rv, rt, slope):
            # top slopes down towards the toe board (photos p1 / N821MW never show the top surface; p5 from higher up shows a thin band)
            g = bmesh.ops.create_cube(bm, size=1.0)['verts']
            for v in g:
                y = y0 if v.co.y < 0 else y1; z = z0 if v.co.z < 0 else (z1 - (y1 - y) * math.tan(math.radians(slope)))
                v.co = Vector((x0 if v.co.x < 0 else x1, y, z))
            vs = set(g)
            ev = [e for e in bm.edges if set(e.verts) <= vs and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6 and abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6 and abs(e.verts[0].co.y - y1) < 1e-6]
            bmesh.ops.bevel(bm, geom=ev, offset=rv, segments=4, profile=0.5, affect='EDGES', clamp_overlap=True)
            bm.normal_update(); vs = set(v for v in bm.verts if v not in done)
            et = set()
            for f in bm.faces:
                if set(f.verts) <= vs and f.normal.z > 0.5: et.update(f.edges)
            bmesh.ops.bevel(bm, geom=list(et), offset=rt, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
            done.update(bm.verts)
        done = set()
        H = HB
        SL = G.get('housing_top_slope', 15.0)
        rbox(H['x0'], H['x1'], H['y0'], H['y1'], FLOOR - 0.002, H['z1'], 0.020, 0.012, SL)
        rbox(H['x1'] - 0.010, H['ex1'], H['y0'], H['ey1'], FLOOR - 0.002, H['ez1'], 0.015, 0.010, SL)
        Vw = [(sx * v.co.x, v.co.y, v.co.z) for v in bm.verts]; vid = {v: i for i, v in enumerate(bm.verts)}
        F = [[vid[v] for v in f.verts] for f in bm.faces]; bm.free()
        mb = MB(); mb.V = Vw; mb.F = F; mb.M = [0] * len(F)
        for xf, x_in in ((H['x0'] - 0.0006, True), (H['ex1'] + 0.0006, False)):    # slots for the hubs (travel +-90 mm)
            ya, yb, za, zb_ = PY - 0.102, PY + 0.102, PZ - 0.014, PZ + 0.014
            q = [mb.v((xf, ya, za)), mb.v((xf, yb, za)), mb.v((xf, yb, zb_)), mb.v((xf, ya, zb_))]
            mb.f(q if not x_in else q[::-1], 1)
        mb.V = [(sx * v[0], v[1], v[2]) if i >= len(Vw) else v for i, v in enumerate(mb.V)]
        F = mb.F if sx > 0 else [f[::-1] for f in mb.F]
        put_mesh(hbx, mb.V, F, ['M_PedalBox', 'M_PedalSocket'], mb.M)
        hbx['detail'] = ('Rudder-pedal housing v0.90e (navy): box between the inboard pad and the column BL %.3f-%.3f, aft face STA %.3f, top WL %.3f, '
                         'rounded vertical and top edges, top sloping down ~15 deg to the toe board (photos p1/p2/p5/N821MW, triangulated); lower slot block behind the column for the outboard pad '
                         '(to BL %.3f, top WL %.3f); hub slots both sides') % (H['x0'], H['x1'], H['y1'], H['z1'], H['ex1'], H['ez1'])
        # placard + crank socket onto the new aft face
        pl = D.objects.get('CKPT_PedalPlacard_%s' % s_); ck = D.objects.get('CKPT_PedalCrank_%s' % s_)
        if pl:
            m3 = pl.matrix_world.to_3x3(); sc = G.get('placard_scale', 1.42)
            pl.matrix_world = Matrix.Translation(Vector((sx * 0.445, H['y1'] + 0.0006, 2.225))) @ (m3 @ Matrix.Scale(sc, 3)).to_4x4()
            pl['detail'] = 'PEDAL ADJ. label on the housing aft face (v0.90e: moved with the face to STA %.3f, centre WL 2.225 as in photo p5, enlarged x%.2f)' % (H['y1'], sc)
        if ck:
            t = ck.matrix_world.translation; dy = H['y1'] - 3.17
            ck.matrix_world = Matrix.Translation(Vector((0, dy, 0))) @ ck.matrix_world
            rr['crank_y'] = round(ck.matrix_world.translation.y, 4)
        co = D.objects.get('CKPT_PedalCover_%s' % s_)
        if co: D.objects.remove(co, do_unlink=True); rr['cover_removed'] = True
        r[s_] = rr
    R_['pedals'] = r
# ------------------------------------------------------------------------------------------------------------------- boot
if 'boot' in DO:
    r = {}
    def rrect(cx, cy, hx, hy, rc, n=6):
        P = []
        for (ux, uy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            ccx, ccy = cx + ux * (hx - rc), cy + uy * (hy - rc)
            for k in range(n + 1):
                a = math.radians(a0 + 90 * k / n); P.append((ccx + rc * math.cos(a), ccy + rc * math.sin(a)))
        return P
    for s_, sx in (('L', 1.0), ('R', -1.0)):
        col = D.objects['CKPT_Column_%s' % s_]; Pc = [col.matrix_world @ v.co for v in col.data.vertices if (col.matrix_world @ v.co).z < 2.11]
        x0, x1 = min(p.x for p in Pc), max(p.x for p in Pc); y0, y1 = min(p.y for p in Pc), max(p.y for p in Pc)
        cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        GI, GO, ZI, ZO = G.get('boot_gap', 0.006), G.get('boot_w', 0.024), G.get('boot_h', 0.028), 0.003
        inn = rrect(cx, cy, hx + GI, hy + GI, 0.010); out = rrect(cx, cy, hx + GI + GO, hy + GI + GO, 0.010 + GO)
        mb = MB(); n = len(inn)
        it = [mb.v((p[0], p[1], FLOOR + ZI)) for p in inn]; ib = [mb.v((p[0], p[1], FLOOR - 0.002)) for p in inn]
        ot = [mb.v((p[0], p[1], FLOOR + ZO)) for p in out]; ob = [mb.v((p[0], p[1], FLOOR - 0.002)) for p in out]
        mid = [mb.v(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, FLOOR + ZI * 0.55)) for a, b in zip(inn, out)]
        for k in range(n):
            k1 = (k + 1) % n
            mb.f([it[k], it[k1], mid[k1], mid[k]][::-1], 0, 1); mb.f([mid[k], mid[k1], ot[k1], ot[k]][::-1], 0, 1)
            mb.f([ot[k], ot[k1], ob[k1], ob[k]][::-1], 0); mb.f([ib[k], ib[k1], it[k1], it[k]][::-1], 0)
        bo = D.objects['CKPT_ColumnBoot_%s' % s_]
        put_mesh(bo, mb.V, mb.F, ['M_CkBoot'], mb.M, mb.S)
        bo['detail'] = ('Rubber collar round the %s control column foot (v0.90e: photos show no tall boot - %d mm high, %d mm wide lip, %d mm clear of the column); '
                        'click spot that hides / shows the column + yoke (L:XMLVAR_YokeHidden%d, make_cfg yoke_components)') % (
            'captain' if s_ == 'L' else 'first officer', round(ZI * 1000), round(GO * 1000), round(GI * 1000), 1 if s_ == 'L' else 2)
        r[s_] = dict(column_foot=[round(x0, 4), round(x1, 4), round(y0, 4), round(y1, 4)])
    R_['boot'] = r
# ------------------------------------------------------------------------------------------------------------------- checks
if A_.get('check', True):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); hits = {}
    skip = ('CKPT_Seat', 'CKPT_Yoke', 'CKPT_Column', 'CKPT_YK', 'CKPT_EFB', 'CKPT_Observer', 'CKPT_CrewSeat', 'CKPT_Pilot', 'CKPT_HandMic', 'CKPT_Mic')
    for eye in ((0.466, 4.15, 3.163), (0.40, 4.25, 2.90), (0.25, 4.10, 2.80), (-0.466, 4.15, 3.163), (-0.25, 4.10, 2.80), (0.0, 4.6, 2.9)):
        E = Vector(eye)
        for xi in range(-14, 15):
            for y in (2.6, 2.70, 2.75, 2.80, 2.88, 2.95, 3.05, 3.2):
                for z in (2.05, 2.10, 2.18, 2.22, 2.30):
                    d = (Vector((xi * 0.055, y, z)) - E).normalized(); p = E.copy(); nm = None
                    for _ in range(12):
                        ok, loc, nor, idx, ob, mx = sc.ray_cast(dg, p, d)
                        if not ok: break
                        if ob.name.startswith(skip) or ob.name.endswith('_Click') or ob.hide_render: p = loc + d * 1e-4; continue
                        nm = ob.name; break
                    if nm and (nm.startswith(('NLG', 'FUS_')) or 'NLGHump' in nm): hits.setdefault(nm, []).append([eye, round(xi * 0.055, 3), y, z])
    R_['visible_from_seats'] = {k: (len(v), v[:5]) for k, v in hits.items()}
    # pad / ramp / housing clearances at rest, full fore / aft travel and full brake
    def wpts(o): return [o.matrix_world @ v.co for v in o.data.vertices]
    cl = {}
    for s_ in ('L', 'R'):
        for n in (1, 2):
            pad = D.objects['CKPT_Pedal_%s%d' % (s_, n)]; ch = D.objects['CKPT_PedalChannel_%s%d' % (s_, n)]
            Pc = wpts(ch); Fc = [list(p.vertices) for p in ch.data.polygons]; bv = BVHTree.FromPolygons(Pc, Fc)
            mins = []
            for dy in (-0.09, 0.0, 0.09):
                for br in (0.0, 15.0):
                    M = Matrix.Translation(Vector((0, dy, 0))) @ Matrix.Translation(pad.matrix_world.translation) @ Matrix.Rotation(math.radians(br), 4, 'X') @ Matrix.Translation(-pad.matrix_world.translation)
                    dmin = 9
                    for v in pad.data.vertices:
                        q = M @ (pad.matrix_world @ v.co); hh = bv.find_nearest(q)
                        if hh[0] is not None: dmin = min(dmin, hh[3])
                    mins.append([dy, br, round(dmin * 1000, 1)])
            cl['%s%d' % (s_, n)] = mins
    R_['pad_ramp_clear_mm'] = cl
if A_.get('check_gear', True):
    g = {'__name__': '__nlg__'}; pth = r"C:\dev\do328jet\blender\nlg_pose.py"; exec(compile(open(pth, encoding='utf-8').read(), pth, 'exec'), g)
    g['nlg_pose'](98.0, 0.0, 0.0); dg = bpy.context.evaluated_depsgraph_get(); above = {}
    for o in D.objects:
        if 'nlg_part' not in o.keys() or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world
        for v in m.vertices:
            q = mw @ v.co
            if q.y > TOE_Y - 0.005 and q.z > 2.023: above[o.name] = max(above.get(o.name, 0), round(q.z, 4))
        oe.to_mesh_clear()
    R_['gear_up_above_slab_aft_of_toe'] = above
    g['nlg_pose'](98.0, 0.0, 0.0) if A_.get('leave_gear_up') else g['nlg_pose'](0.0, 1.0, 0.0)
R_['ok'] = True
RESULT = R_
