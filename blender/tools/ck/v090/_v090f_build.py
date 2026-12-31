# DO328JET v0.90f review patch (batch F, 2026-10-20) - rudder pedal redo.  Edits in place; ARGS {'do': [...]}.  Review build: run through
# tools/ck/gearpb/_gp_rend2.py (never saves).  the author on batch E: "The pedals themselves look better however the housing and height is
# incorrect. Those heel 'ramps' have no slope, they should be flat on the floor, in one of the reference images they're removed on the
# first officers side" + floor kept where it is (Nose.png station drawing: one cockpit floor level, WL ~2.04, step ~0.30 m).
# Sections:
#   pedals  pads = the batch E scoops (115 x ~200 mm, top ~10 deg forward, chrome roll, brass hub), pivot back at the v0.90d station
#           (STA 2.975, clear of the toe board at full forward travel) and DOWN so the roll rides just above the skid plate (axis WL 2.10);
#           skid plates = flat channels on the carpet (27 mm: they also cover the NLG actuator's gear-up top, WL 2.072) with lips,
#           ribbed heel section under the roll, bolted L brackets at the aft end; housing ('highest quality but missing parts', FO side):
#           navy box between the pads (r2: symmetric, one body - the author), top 1-2 cm under the pad tops at the front, curving down aft to
#           a short aft face by the column foot with the adjust crank above the PEDAL ADJ. placard (centred); smooth custom normals;
#           v0.90d cover plates removed
#   toe     toe board (STA 2.857, unchanged position) in the liner colour as in the grey-cockpit photos
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = globals().get('ARGS', {}) or {}
DO = set(A_.get('do', ['pedals', 'toe']))
R_ = {'do': sorted(DO)}
D = bpy.data
G = A_.get('geo', {})
FLOOR = 2.048
PLATE_T = G.get('plate_t', 0.027)                                      # skid plate top WL 2.075 (NLG actuator top 2.0721 with the gear up)
PZT = FLOOR + PLATE_T
RR = G.get('roll_r', 0.0175)
PY = G.get('pivot_y', 2.975)
PZ = G.get('pivot_z', round(PZT + 0.003 + 0.006 + RR, 4))               # ribs 3 mm + 6 mm clear under the roll
TOP = G.get('pad_top', (-0.028, 0.172)); TH = G.get('pad_th', 0.008)
PAD_IN, PAD_OUT = G.get('pad_in', (0.250, 0.365)), G.get('pad_out', (0.595, 0.710))
HUB_IN, HUB_OUT = G.get('hub_in', (0.359, 0.391)), G.get('hub_out', (0.565, 0.601))
PAD_TOP_Z = PZ + TOP[1] + 0.009
# r2 (the author on the F sheets: "Only thing to change is smoothing of the housing and it should be symmetrical"): one symmetric body between the
# two pads (3 mm clear of each), no separate slot block; finer arc + bevels; area-weighted custom normals (smooth curves, flat faces flat)
HB = G.get('housing', dict(x0=0.368, x1=0.592, y0=2.858, yt=3.000, y1=3.195, zt=round(PAD_TOP_Z - 0.02, 4), za=2.160))
PLY0, PLY1, RIB0, RIB1 = G.get('plate_y0', 2.864), G.get('plate_y1', 3.430), G.get('rib_y0', 2.930), G.get('rib_y1', 3.070)

def box_uv(me):
    uv = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); a, b = [i for i in range(3) if i != ax]
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co[a] * 2.0, co[b] * 2.0)
def put_mesh(o, Vw, F, mats, fmat, smooth=None):
    """replace o's mesh: Vw world-space verts, F faces, fmat per-face material index"""
    mi = o.matrix_world.inverted(); old = o.data; nm = old.name
    me = D.meshes.new(nm + '__f'); me.from_pydata([mi @ Vector(v) for v in Vw], [], [tuple(f) for f in F])
    for m in mats: me.materials.append(D.materials[m])
    for p, k in zip(me.polygons, fmat): p.material_index = k
    if smooth:
        for p, s in zip(me.polygons, smooth): p.use_smooth = bool(s)
    me.validate(); me.update(); box_uv(me)
    o.data = me; old.name = nm + '_pre_v090f'; me.name = nm
    if old.users == 0: D.meshes.remove(old)
    return me
def weighted_normals(me, max_deg=G.get('smooth_deg', 40.0)):
    """smooth shading with area-weighted custom normals: per corner, the area-weighted mean of the faces round the vertex within max_deg
    of the corner's face -> rounded edges / arcs shade smoothly, the large flat faces stay flat"""
    me.update(); fn = [p.normal.copy() for p in me.polygons]; fa = [p.area for p in me.polygons]; vf = {}
    for p in me.polygons:
        for v in p.vertices: vf.setdefault(v, []).append(p.index)
    c = math.cos(math.radians(max_deg)); L = []
    for p in me.polygons:
        n0 = fn[p.index]
        for li in p.loop_indices:
            acc = Vector((0, 0, 0))
            for f in vf[me.loops[li].vertex_index]:
                if fn[f].dot(n0) >= c: acc += fn[f] * fa[f]
            L.append(acc.normalized() if acc.length > 1e-12 else n0)
    L2 = [None] * len(me.loops); k = 0
    for p in me.polygons:
        for li in p.loop_indices: L2[li] = L[k]; k += 1
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set([tuple(n) for n in L2])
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
# ------------------------------------------------------------------------------------------------------------------- toe board
if 'toe' in DO:
    tb = D.objects['CKPT_FootwellFwd']
    if tb.data.users > 1: tb.data = tb.data.copy()
    tb.data.materials[0] = D.materials['M_CkLiner']
    tb['detail'] = 'Toe board / forward footwell wall (v0.90d, liner colour v0.90f as in the grey-cockpit photos p1 / p2 / N821MW): STA 2.852-2.862 between the footwell walls, hides the NLG bay hump under the panel'
    R_['toe'] = 'M_CkLiner'
# ------------------------------------------------------------------------------------------------------------------- pedals
if 'pedals' in DO:
    r = {'pivot': [PY, PZ], 'pad_top': round(PAD_TOP_Z, 4), 'plate_top': PZT}
    def pad_mesh(x0, x1):
        mb = MB(); N = 16
        p0, p1, p2 = (0.006, RR), G.get('pad_ctrl', (-0.040, 0.095)), TOP
        C = [bez(p0, p1, p2, k / N) for k in range(N + 1)] + [(TOP[0] + 0.004, TOP[1] + 0.006), (TOP[0] + 0.009, TOP[1] + 0.009)]
        S = []
        for i, c in enumerate(C):
            a = C[max(0, i - 1)]; b = C[min(len(C) - 1, i + 1)]; t = Vector((b[0] - a[0], b[1] - a[1])).normalized()
            nf = Vector((-t.y, t.x))
            if nf.x > 0: nf = -nf
            S.append((Vector(c), Vector(c) + nf * TH))
        A = [[mb.v((x, s[0].x, s[0].y)) for s in S] for x in (x0, x1)]; B = [[mb.v((x, s[1].x, s[1].y)) for s in S] for x in (x0, x1)]
        for i in range(len(S) - 1):
            mb.f([A[0][i], A[0][i + 1], A[1][i + 1], A[1][i]], 0, 1)
            mb.f([B[0][i], B[1][i], B[1][i + 1], B[0][i + 1]], 0, 1)
            mb.f([A[0][i], B[0][i], B[0][i + 1], A[0][i + 1]], 0)
            mb.f([A[1][i], A[1][i + 1], B[1][i + 1], B[1][i]], 0)
        j = len(S) - 1; mb.f([A[0][j], B[0][j], B[1][j], A[1][j]], 0); mb.f([A[0][0], A[1][0], B[1][0], B[0][0]], 0)
        mb.cyl_x(x0, x1, 0.0, 0.0, RR, 20, 1)
        return mb
    def plate(xa_f, xb_f, xa_r, xb_r, y_taper):
        """flat skid plate / channel on the carpet: lips both sides, ribbed heel section, bolted L brackets at the aft end"""
        mb = MB(); L, W = 0.005, 0.006
        ys = [PLY0, RIB0, RIB1, y_taper, PLY1]
        def xab(y):
            if y <= y_taper: return xa_f, xb_f
            t = (y - y_taper) / (PLY1 - y_taper); return xa_f + (xa_r - xa_f) * t, xb_f + (xb_r - xb_f) * t
        P = []
        for y in ys:
            xa, xb = xab(y); z = PZT
            P.append([(xa, FLOOR - 0.002), (xa, z + L), (xa + W, z + L), (xa + W, z), (xb - W, z), (xb - W, z + L), (xb, z + L), (xb, FLOOR - 0.002)])
        I = [[mb.v((p[0], y, p[1])) for p in prof] for y, prof in zip(ys, P)]
        mats = [0, 2, 2, 0, 2, 2, 0]
        for i in range(len(ys) - 1):
            for k in range(7): mb.f([I[i][k], I[i][k + 1], I[i + 1][k + 1], I[i + 1][k]], mats[k])
        mb.f(list(I[0])[::-1], 0); mb.f(list(I[-1]), 0)
        y = RIB0
        while y < RIB1 - 0.004:
            xa, xb = xab(y); mb.box(xa + W + 0.004, xb - W - 0.004, y, y + 0.004, PZT - 0.001, PZT + 0.003, 1); y += 0.0125
        xa, xb = xab(PLY1)
        for xx in (xa - 0.012, xb - 0.006):
            mb.box(xx, xx + 0.018, PLY1 - 0.010, PLY1 + 0.012, FLOOR, FLOOR + 0.0025, 2)
            mb.box(xx + 0.0055, xx + 0.0125, PLY1 + 0.0015, PLY1 + 0.0085, FLOOR + 0.0025, FLOOR + 0.006, 2)
        return mb
    def housing_mesh():
        """navy housing: side profile (flat top, quarter-ellipse down to a short aft face) extruded across BL, side outline rounded"""
        H = HB; bm = bmesh.new()
        def prism(x0, x1, y0, yt, y1, zt, za, rr, n=G.get('arc_n', 16)):
            prof = [(y0, FLOOR - 0.002), (y0, zt), (yt, zt)]
            for k in range(1, n):
                a = math.pi / 2 * k / n; prof.append((yt + (y1 - yt) * math.sin(a), za + (zt - za) * math.cos(a)))
            prof += [(y1, za), (y1, FLOOR - 0.002)]
            vs = [bm.verts.new((x0, y, z)) for y, z in prof]
            f = bm.faces.new(vs)
            ext = bmesh.ops.extrude_face_region(bm, geom=[f])
            nv = [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]
            for v in nv: v.co.x = x1
            if not any(set(g.verts) == set(vs) for g in bm.faces): bm.faces.new(vs)     # keep the x0 side closed
            bm.normal_update()
            mine = set(vs) | set(nv)
            ed = [e for e in bm.edges if set(e.verts) <= mine and abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6
                  and not (abs(e.verts[0].co.z - (FLOOR - 0.002)) < 1e-6 and abs(e.verts[1].co.z - (FLOOR - 0.002)) < 1e-6)
                  and not (abs(e.verts[0].co.y - y0) < 1e-6 and abs(e.verts[1].co.y - y0) < 1e-6)]
            bmesh.ops.bevel(bm, geom=ed, offset=rr, segments=G.get('bevel_seg', 6), profile=0.5, affect='EDGES', clamp_overlap=True)
        prism(H['x0'], H['x1'], H['y0'], H['yt'], H['y1'], H['zt'], H['za'], G.get('bevel_r', 0.016))
        if 'ex0' in H: prism(H['ex0'], H['ex1'], H['y0'], H['eyt'], H['ey1'], H['ezt'], H['eza'], 0.010)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        V = [tuple(v.co) for v in bm.verts]; vid = {v: i for i, v in enumerate(bm.verts)}
        F = [[vid[v] for v in f.verts] for f in bm.faces]; bm.free()
        mb = MB(); mb.V = V; mb.F = F; mb.M = [0] * len(F); mb.S = [0] * len(F)
        for xf, x_in in ((H['x0'] - 0.0006, True), (H.get('ex1', H['x1']) + 0.0006, False)):    # hub slots both sides, travel +-90 mm
            ya, yb, za, zb_ = PY - 0.102, PY + 0.102, PZ - 0.014, PZ + 0.014
            q = [mb.v((xf, ya, za)), mb.v((xf, yb, za)), mb.v((xf, yb, zb_)), mb.v((xf, ya, zb_))]
            mb.f(q if not x_in else q[::-1], 1)
        return mb
    for s_, sx in (('L', 1.0), ('R', -1.0)):
        rr = {}
        for n, pad_x, hub_x in ((1, PAD_OUT, HUB_OUT), (2, PAD_IN, HUB_IN)):
            arm = D.objects['CKPT_PedalArm_%s%d' % (s_, n)]; pad = D.objects['CKPT_Pedal_%s%d' % (s_, n)]
            xc = sx * (pad_x[0] + pad_x[1]) / 2; piv = Vector((xc, PY, PZ)); old = arm.matrix_world.translation.copy()
            arm.matrix_world = Matrix.Translation(piv) @ Matrix(arm.matrix_world.to_3x3()).to_4x4(); bpy.context.view_layer.update()
            pad.matrix_world = Matrix.Translation(piv) @ Matrix(pad.matrix_world.to_3x3()).to_4x4(); bpy.context.view_layer.update()
            hw = (pad_x[1] - pad_x[0]) / 2; mb = pad_mesh(-hw, hw)
            put_mesh(pad, [(piv.x + v[0], piv.y + v[1], piv.z + v[2]) for v in mb.V], mb.F, ['M_PedalPad', 'M_CkMetal'], mb.M, mb.S)
            hb = MB(); hb.cyl_x(*sorted((sx * hub_x[0], sx * hub_x[1])), PY, PZ, 0.012, 16, 0)
            put_mesh(arm, hb.V, hb.F, ['M_PedalBrass'], hb.M, hb.S)
            pad['detail'] = ('Rudder / brake pedal v0.90f (%s, %s): black concave pad %d x %d mm, top ~10 deg forward (top edge STA %.3f WL %.3f) on a '
                             '%d mm chrome toe-brake roll riding just above the skid plate; origin on the roll axis STA %.3f WL %.3f; rotate about X '
                             '(brakes), slides fore-aft with the rudder - shape photo-matched, travel ESTIMATED') % (
                'outboard' if n == 1 else 'inboard', s_, round((pad_x[1] - pad_x[0]) * 1000), round((TOP[1] + 0.009 + RR) * 1000),
                PY + TOP[0], PZ + TOP[1], round(2 * RR * 1000), PY, PZ)
            arm['detail'] = 'Rudder pedal %s%d brass hub (v0.90f) on the roll axis, running in the housing side slot: clip %s slides it 90 mm fore / aft with the rudder - ESTIMATED' % (s_, n, arm.get('anim_clip', ''))
            rr['pad%d' % n] = dict(pivot=[round(c, 4) for c in piv], moved=[round(c, 4) for c in (piv - old)])
        for n, (xa_f, xb_f, xa_r, xb_r, yt) in ((2, (0.2205, 0.372, 0.2205, 0.322, HB['y1'])), (1, (0.588, 0.717, 0.591, 0.714, HB['y1']))):
            ch = D.objects['CKPT_PedalChannel_%s%d' % (s_, n)]; mb = plate(xa_f, xb_f, xa_r, xb_r, yt)
            Vw = [(sx * v[0], v[1], v[2]) for v in mb.V]; F = mb.F if sx > 0 else [f[::-1] for f in mb.F]
            put_mesh(ch, Vw, F, ['M_PedalTread', 'M_PedalTreadIns', 'M_CkMetal'], mb.M)
            ch['detail'] = ('Skid plate / channel under the %s %s pedal (v0.90f, flat on the carpet - the author; FO plates removed in "highest quality but missing '
                            'parts"): %d mm, lips, ribbed heel section STA %.3f-%.3f under the roll, STA %.3f-%.3f, bolted L brackets at the aft end') % (
                'outboard' if n == 1 else 'inboard', s_, round(PLATE_T * 1000), RIB0, RIB1, PLY0, PLY1)
        hbx = D.objects['CKPT_PedalBox_%s' % s_]; mb = housing_mesh()
        Vw = [(sx * v[0], v[1], v[2]) for v in mb.V]; F = mb.F if sx > 0 else [f[::-1] for f in mb.F]
        me = put_mesh(hbx, Vw, F, ['M_PedalBox', 'M_PedalSocket'], mb.M); weighted_normals(me)
        H = HB
        hbx['detail'] = ('Rudder-pedal housing v0.90f (navy, "highest quality but missing parts" FO side; symmetric between the pads - the author): BL %.3f-%.3f '
                         'from the toe board, top WL %.3f (just under the pad tops) to STA %.3f, curving down to a %d mm aft face at STA %.3f by the column '
                         'foot (adjust crank above the PEDAL ADJ. placard, centred); rounded side edges, smooth custom normals; hub slots both sides') % (
            H['x0'], H['x1'], H['zt'], H['yt'], round((H['za'] - FLOOR) * 1000), H['y1'])
        XC = sx * (H['x0'] + H['x1']) / 2
        ck = D.objects.get('CKPT_PedalCrank_%s' % s_); pl = D.objects.get('CKPT_PedalPlacard_%s' % s_)
        if ck:
            t = ck.matrix_world.translation
            ck.matrix_world = Matrix.Translation(Vector((XC - t.x, H['y1'] - t.y, G.get('crank_z', 2.125) - t.z))) @ ck.matrix_world
            rr['crank'] = [round(c, 4) for c in ck.matrix_world.translation]
        if pl:
            t = pl.matrix_world.translation
            pl.matrix_world = Matrix.Translation(Vector((XC - t.x, H['y1'] + 0.0006 - t.y, G.get('placard_z', 2.075) - t.z))) @ pl.matrix_world
            pl['detail'] = 'PEDAL ADJ. label on the housing aft face below the adjust crank (v0.90f, as in "highest quality but missing parts")'
            rr['placard'] = [round(c, 4) for c in pl.matrix_world.translation]
        co = D.objects.get('CKPT_PedalCover_%s' % s_)
        if co: D.objects.remove(co, do_unlink=True); rr['cover_removed'] = True
        r[s_] = rr
    R_['pedals'] = r
# ------------------------------------------------------------------------------------------------------------------- checks
if A_.get('check', True):
    def wpts(o): return [o.matrix_world @ v.co for v in o.data.vertices]
    cl = {}
    for s_ in ('L', 'R'):
        for n in (1, 2):
            pad = D.objects['CKPT_Pedal_%s%d' % (s_, n)]; ch = D.objects['CKPT_PedalChannel_%s%d' % (s_, n)]
            hb = D.objects['CKPT_PedalBox_%s' % s_]
            bvs = [(nm, BVHTree.FromPolygons(wpts(o), [list(p.vertices) for p in o.data.polygons])) for nm, o in (('plate', ch), ('housing', hb))]
            mins = []
            for dy in (-0.09, 0.0, 0.09):
                for br in (0.0, 15.0):
                    piv = pad.matrix_world.translation
                    M = Matrix.Translation(Vector((0, dy, 0))) @ Matrix.Translation(piv) @ Matrix.Rotation(math.radians(br), 4, 'X') @ Matrix.Translation(-piv)
                    dm = {}
                    for v in pad.data.vertices:
                        q = M @ (pad.matrix_world @ v.co)
                        for nm, bv in bvs:
                            hh = bv.find_nearest(q)
                            if hh[0] is not None: dm[nm] = min(dm.get(nm, 9), hh[3])
                    mins.append([dy, br] + [round(dm.get(k, 9) * 1000, 1) for k in ('plate', 'housing')])
            cl['%s%d' % (s_, n)] = mins
    R_['pad_clear_mm_plate_housing'] = cl
if A_.get('check_gear', True):
    g = {'__name__': '__nlg__'}; pth = r"C:\dev\do328jet\blender\nlg_pose.py"; exec(compile(open(pth, encoding='utf-8').read(), pth, 'exec'), g)
    g['nlg_pose'](98.0, 0.0, 0.0); dg = bpy.context.evaluated_depsgraph_get(); above = {}
    for o in D.objects:
        if 'nlg_part' not in o.keys() or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); m = oe.to_mesh(); mw = o.matrix_world
        for v in m.vertices:
            q = mw @ v.co
            if q.y > 2.856 and q.z > 2.023:
                a = above.setdefault(o.name, [0, 9, -9, 9, -9]); a[0] = max(a[0], round(q.z, 4))
                a[1] = min(a[1], round(q.x, 3)); a[2] = max(a[2], round(q.x, 3)); a[3] = min(a[3], round(q.y, 3)); a[4] = max(a[4], round(q.y, 3))
        oe.to_mesh_clear()
    R_['gear_up_above_slab'] = above
    g['nlg_pose'](98.0, 0.0, 0.0) if A_.get('leave_gear_up') else g['nlg_pose'](0.0, 1.0, 0.0)
R_['ok'] = True
RESULT = R_
