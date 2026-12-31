# DO328JET - RM-855 radio management units + CD-850 clearance-delivery head detail pass v1 (2026-10-17).  REVIEW tool like
# sidewall_v1.py: builds the new units as copies (prefix PFX, collection CKREV_Radio, hidden after the build) - the model is not changed;
# APPLY=True swaps the new meshes into the model objects (old meshes kept as <mesh>_pre_r855 with a fake user) and moves the keys /
# knobs / screens to their new places.  Node names, props, clips and gauge materials are unchanged (no XML / cfg change).
# the author: "I believe we should switch our RM850 on the pedestal to the RM855. Almost every do328 I've seen in our references has it and
# the newer radio supports the new euro 3 digit spacing requirement" (bench + installed RM-855 photos, his 328 pedestal photo);
# bezel dark like the 328 photo; "Here's a closeup of the CD850 so you can do a detail pass on that as well" (three CD-850 photos);
# "You can use the reference photos to find how the 855 sits on the panel. I believe there should be space on either side of it".
# Sources / measurements (reference photos stay local, never in the package or the repo):
#   RM-855 outline 102 x 132 mm: Honeywell spec 4.06 x 5.06 in (seaerospace listing); aspect 1.29 from the pilot's guide fig. 3-1 and the
#     bench photo rectified by its own vanishing points (1.294); height and centre from the UHQ and blue cockpit photos through their
#     solved cameras (the v3 unit was 113 mm wide - the photos show navy / panel on both sides of it, as the author says).
#   Face layout as fractions of the bezel from the rectified bench photo: 13 mm 45 deg chamfers on all four corners; window 74.8 x 89.8 mm
#     (r 4.6) sloping 1.6 mm down to the 66.0 x 83.2 mm glass; 6 line keys a side on raised housings 8.6 x 6.3 mm (caps 7.8 x 5.2), the
#     top pair with the swap symbol; SQ DIM 1/2 STO / ID PGE TST DME on 10.9 x 9.6 mm housings (caps 9.2 x 7.9); concentric knurled
#     TUNE knob (outer 19.2 mm, inner 13.2 mm) centred between the two key rows (r2, the author: 'the knob on the RM 855 should be a tiny bit
#     higher, the center is in between the two rows of buttons' - was 5 mm lower, overhanging the bottom edge); TUNE / Honeywell lettering;
#     photocell.
#   CD-850 61.1 x 64.8 mm (aspect 1.061 from the author's face-on photo, width and bottom edge from the UHQ photo): stepped bezel edge;
#     window 50.1 x 25.4 mm sloping to the 47 x 22.6 mm glass; transfer / EMRG / NAV AUDIO on a row with two holes outboard, SQ below
#     EMRG, tall concentric knurled TUNE knob (outer 12 mm, inner 8.6 mm, 24 mm long) with the TUNE leader line, Honeywell lettering.
# exec() with optional PFX, APPLY, DO_RMU, DO_CDH, DO_ACP.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
PFX = globals().get('PFX', 'SW1_'); APPLY = globals().get('APPLY', False)
DO_RMU = globals().get('DO_RMU', True); DO_CDH = globals().get('DO_CDH', True)
MM = 0.001
sc = bpy.context.scene
coll = bpy.data.collections.get('CKREV_Radio') or bpy.data.collections.new('CKREV_Radio')
if coll.name not in [c.name for c in sc.collection.children]: sc.collection.children.link(coll)
RV = {'made': [], 'notes': []}
if APPLY and bpy.data.objects['CKPT_PED_RMU_L'].get('r855_applied'):
    raise RuntimeError('radio pass already applied (%s) - re-run build_pedestal / build_mainpanel first' % bpy.data.objects['CKPT_PED_RMU_L']['r855_applied'])

# ------------------------------------------------------------------ 2-D shapes (mm, CCW)
def arc(cx, cy, r, a0, a1, n):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
def rr(w, h, r, n=6, cx=0.0, cy=0.0):
    r = max(0.05, min(r, w / 2 - 0.01, h / 2 - 0.01)); x, y = w / 2 - r, h / 2 - r; p = []
    for (sx, sy, a) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        p += arc(cx + sx * x, cy + sy * y, r, math.radians(a), math.radians(a + 90), n)
    return p
def octo(w, h, c, r=1.2, n=4, cx=0.0, cy=0.0):
    """chamfered rectangle (45 deg corners of leg c), every vertex rounded with r"""
    x, y = w / 2, h / 2
    V = [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]
    out = []
    for i, (px, py) in enumerate(V):
        ax, ay = V[i - 1]; bx, by = V[(i + 1) % 8]
        d0 = Vector((ax - px, ay - py)).normalized(); d1 = Vector((bx - px, by - py)).normalized()
        ang = math.acos(max(-1.0, min(1.0, d0.dot(d1)))); t = r / math.tan(ang / 2)
        p0 = Vector((px, py)) + d0 * t; p1 = Vector((px, py)) + d1 * t
        bis = (d0 + d1).normalized(); ctr = Vector((px, py)) + bis * (r / math.sin(ang / 2))
        a0 = math.atan2(p0.y - ctr.y, p0.x - ctr.x); a1 = math.atan2(p1.y - ctr.y, p1.x - ctr.x)
        while a1 < a0: a1 += 2 * math.pi
        if a1 - a0 > math.pi: a1 -= 2 * math.pi
        out += arc(ctr.x, ctr.y, r, a0, a1, n)
    return [(px + cx, py + cy) for px, py in out]
def circ(r, n=40, cx=0.0, cy=0.0): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def knurl(r, n, depth, cx=0.0, cy=0.0, res=4):
    m = n * res
    return [(cx + (r - depth * (0.5 + 0.5 * math.cos(2 * math.pi * i * n / m))) * math.cos(2 * math.pi * i / m),
             cy + (r - depth * (0.5 + 0.5 * math.cos(2 * math.pi * i * n / m))) * math.sin(2 * math.pi * i / m)) for i in range(m)]
def resample(p, n):
    """closed polyline -> n points evenly by arc length (to loft loops of different shapes)"""
    P = [Vector(q) for q in p] + [Vector(p[0])]; L = [0.0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    out = []; j = 0
    for i in range(n):
        s = L[-1] * i / n
        while L[j + 1] < s: j += 1
        t = (s - L[j]) / max(1e-9, L[j + 1] - L[j]); q = P[j].lerp(P[j + 1], t); out.append((q.x, q.y))
    return out

# ------------------------------------------------------------------ mesh builder (mm)
class MB:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.sm = []
    def vert(s, p): s.v.append(tuple(p)); return len(s.v) - 1
    def face(s, idx, mat, smooth=False): s.f.append(list(idx)); s.m.append(mat); s.sm.append(smooth)
    def poly(s, loops, z, mat, up=True):
        tris = tessellate_polygon([[Vector((x, y, 0.0)) for x, y in L] for L in loops])
        flat = [q for L in loops for q in L]; base = len(s.v)
        for x, y in flat: s.v.append((x, y, z))
        for t in tris:
            a, b, c = [flat[i] for i in t]
            cr = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); idx = [base + i for i in t]
            if (cr > 0) != up: idx = idx[::-1]
            s.face(idx, mat)
    def loft(s, loops, mat, outward=True, smooth=False):
        rings = [[s.vert((x, y, z)) for x, y in pts] for pts, z in loops]; n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                q = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
                s.face(q if outward else q[::-1], mat, smooth)
    def prism(s, pts, z0, z1, mat, inner=None, top=True, bot=False, side=None, smooth=False):
        """vertical walls z0..z1 (z1 - bevel when inner given, then a bevel loft to inner at z1); flat top"""
        if inner is not None:
            zb = z1 - 0.4 * (z1 - z0) if (z1 - z0) < 1.0 else z1 - 0.35
            s.loft([(pts, z0), (pts, zb)], side or mat, True, smooth); s.loft([(pts, zb), (inner, z1)], side or mat, True, smooth)
            if top: s.poly([inner], z1, mat, True)
        else:
            s.loft([(pts, z0), (pts, z1)], side or mat, True, smooth)
            if top: s.poly([pts], z1, mat, True)
        if bot: s.poly([pts], z0, mat, False)
    def add(s, other, dx=0.0, dy=0.0, dz=0.0):
        b = len(s.v); s.v += [(x + dx, y + dy, z + dz) for x, y, z in other.v]
        s.f += [[i + b for i in f] for f in other.f]; s.m += other.m; s.sm += other.sm
    def mesh(s, name, mats):
        me = bpy.data.meshes.new(name); me.from_pydata([(x * MM, y * MM, z * MM) for x, y, z in s.v], [], s.f)
        for mn in mats: me.materials.append(bpy.data.materials.get(mn))
        names = list(mats)
        for i, p in enumerate(me.polygons): p.material_index = names.index(s.m[i]); p.use_smooth = s.sm[i]
        me.validate(clean_customdata=False); me.update(); return me

_TXC = bpy.app.driver_namespace.setdefault('_r855_txt', {})          # session cache: (string, font) -> raw glyph mesh
def _raw_text(s, font_name):
    key = (s, font_name)
    if key in _TXC: return _TXC[key]
    fnt = bpy.data.fonts.get(font_name) or bpy.data.fonts[0]
    cu = bpy.data.curves.new('_r855tx', 'FONT'); cu.body = s; cu.font = fnt; cu.size = 10.0; cu.resolution_u = 3
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('_r855tx', cu); sc.collection.objects.link(ob)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    V = [v.co.copy() for v in me.vertices]; F = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True); bpy.data.curves.remove(cu)
    _TXC[key] = (V, F); return V, F
def text_geo(s, cap, font_name, wmax=None, aspect=1.0):
    """flat lettering (mm, centred on its bbox, cap height = cap) from a temporary text object"""
    V, F = _raw_text(s, font_name)
    if not V: return [], []
    HV, _ = _raw_text('H', font_name); hcap = (max(v.y for v in HV) - min(v.y for v in HV)) if HV else 7.0
    k = cap / hcap
    x0 = min(v.x for v in V); x1 = max(v.x for v in V); y0 = min(v.y for v in V); y1 = max(v.y for v in V)
    kx = k * aspect
    if wmax and (x1 - x0) * kx > wmax: kx = wmax / (x1 - x0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return [((v.x - cx) * kx, (v.y - cy) * k) for v in V], F
def add_text(mb, s, cap, x, y, z, mat, font, wmax=None, aspect=1.0):
    P, F = text_geo(s, cap, font, wmax, aspect); b = len(mb.v)
    for px, py in P: mb.v.append((px + x, py + y, z))
    for f in F:
        idx = [i + b for i in f]
        a, bb, c = [mb.v[i] for i in idx[:3]]
        if (bb[0] - a[0]) * (c[1] - a[1]) - (bb[1] - a[1]) * (c[0] - a[0]) < 0: idx = idx[::-1]
        mb.face(idx, mat)
def bar(mb, x0, x1, y0, y1, z, mat): mb.poly([[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]], z, mat, True)
def swap_sym(mb, z, mat, w=4.4, t=0.7):
    """transfer symbol on the top line keys / the CDH transfer key (photos): bar, short up-tick at the right end, down-tick at the left"""
    bar(mb, -w / 2, w / 2, -t / 2, t / 2, z, mat); bar(mb, w / 2 - t, w / 2, t / 2, t / 2 + 1.0, z, mat); bar(mb, -w / 2, -w / 2 + t, -t / 2 - 0.8, -t / 2, z, mat)

# ------------------------------------------------------------------ object helpers
def fresh(nm):
    o = bpy.data.objects.get(nm)
    if o is not None:
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me is not None and me.users == 0: bpy.data.meshes.remove(me)
def mkobj(orig_name, mb, mats, parent=None, ml=None):
    orig = bpy.data.objects[orig_name]; nm = PFX + orig_name; fresh(nm)
    ob = bpy.data.objects.new(nm, mb.mesh(nm, mats)); coll.objects.link(ob)
    for k in orig.keys(): ob[k] = orig[k]
    ob['review_of'] = orig_name
    if parent is None: ob.matrix_world = orig.matrix_world.copy()
    else: ob.parent = parent; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = ml
    RV['made'].append(nm); return ob
def T(x, y, z): return Matrix.Translation((x * MM, y * MM, z * MM))

# ================================================================== RM-855
RW, RH, RCH = 102.0, 132.0, 13.0                    # bezel, 45 deg chamfer leg
PZ = 2.0                                            # face proud of the pedestal (as v3)
WIN_C = (0.0, 12.58); WIN = (74.8, 89.8, 4.6); GLS = (66.0, 83.2, 2.0); WIN_D = 1.6
LSK_X = 43.85; LSK_Y = [40.18, 29.62, 14.03, 3.27, -12.05, -22.55]; LSK_PAD = (8.6, 6.3); LSK_CAP = (7.8, 5.2)
BK_X = [-27.44, -14.69, -2.04, 10.81]; BK_Y = [-45.01, -58.08]; BK_PAD = (10.9, 9.6); BK_CAP = (9.2, 7.9)
BK_T = [['SQ', 'DIM', '1/2', 'STO'], ['ID', 'PGE', 'TST', 'DME']]
TUNE_C = (30.09, (BK_Y[0] + BK_Y[1]) / 2); TUNE_RO = 9.6; TUNE_RI = 6.6       # r2: centre between the key rows (was y -56.5)
FONT_KEY = 'LEG_D-DINCondensed-Bold'; FONT_LOGO = 'LEG_ArialBold'

def rmu_body():
    b = MB(); n = 5
    o0 = octo(RW, RH, RCH, 1.4, n); o1 = octo(RW - 1.0, RH - 1.0, RCH - 0.2, 1.2, n)
    b.loft([(o0, -0.3), (o0, PZ - 0.5)], 'M_PedUnit'); b.loft([(o0, PZ - 0.5), (o1, PZ)], 'M_PedUnit')
    wo = rr(WIN[0], WIN[1], WIN[2], 8, *WIN_C); wi = rr(GLS[0], GLS[1], GLS[2], 8, *WIN_C)
    b.poly([o1, wo[::-1]], PZ, 'M_PedUnit', True)                                  # front face with the window opening
    b.loft([(wi, PZ - WIN_D), (wo, PZ)], 'M_PedUnitFace', outward=False)             # sloped window sides
    b.poly([wi], PZ - WIN_D, 'M_PedScreen', True)                                     # black backing under the screen
    for xs in (-LSK_X, LSK_X):                                                        # line-key housings
        for y in LSK_Y:
            b.prism(rr(*LSK_PAD, 1.3, 5, xs, y), PZ - 0.3, PZ + 0.6, 'M_PedUnitFace', inner=rr(LSK_PAD[0] - 0.5, LSK_PAD[1] - 0.5, 1.05, 5, xs, y))
    for y in BK_Y:                                                                    # function-key housings
        for x in BK_X:
            b.prism(rr(*BK_PAD, 1.5, 5, x, y), PZ - 0.3, PZ + 0.6, 'M_PedUnitFace', inner=rr(BK_PAD[0] - 0.5, BK_PAD[1] - 0.5, 1.25, 5, x, y))
    b.prism(circ(TUNE_RO + 0.9, 64, *TUNE_C), PZ - 0.3, PZ + 0.5, 'M_PedUnitFace', inner=circ(TUNE_RO + 0.5, 64, *TUNE_C))   # knob seat
    pc = (36.1, 60.1)                                                                 # photocell: dark ring + green lens
    b.prism(circ(3.0, 32, *pc), PZ - 0.3, PZ + 0.5, 'M_PedUnitFace', inner=circ(2.7, 32, *pc))
    b.loft([(circ(2.2, 32, *pc), PZ + 0.5), (circ(1.6, 32, *pc), PZ + 0.85)], 'M_PedGreenLamp', smooth=True); b.poly([circ(1.6, 32, *pc)], PZ + 0.85, 'M_PedGreenLamp')
    add_text(b, 'Honeywell', 2.6, -26.1, 60.06, PZ + 0.05, 'M_PedLabel', FONT_LOGO, wmax=16.5)
    add_text(b, 'TUNE', 3.1, 28.87, -38.6, PZ + 0.05, 'M_PedLabel', 'Bfont Regular', wmax=10.8)    # r2: 1.4 mm up, clear of the knob seat
    return b

def key_mesh(cap, legend=None, sym=None, size=3.0):
    k = MB(); w, h = cap
    k.prism(rr(w, h, 1.0, 5), 0.6, 3.6, 'M_PedKey', inner=rr(w - 0.8, h - 0.8, 0.7, 5), side='M_PedKey')
    if sym == 'swap': swap_sym(k, 3.62, 'M_PedKeyLeg', 4.2, 0.65)
    elif sym == 'dash': bar(k, -2.2, 2.2, -0.5, 0.5, 3.62, 'M_PedKeyLeg')
    if legend: add_text(k, legend, size, 0.0, 0.0, 3.62, 'M_PedKeyLeg', FONT_KEY, wmax=w - 1.6)
    return k

def knob_o():
    k = MB(); kp = knurl(TUNE_RO, 40, 0.45, res=3)
    k.loft([(kp, -0.6), (kp, 8.0)], 'M_PedKnob', smooth=False)
    top = resample(circ(TUNE_RO - 0.7, 120), len(kp))
    k.loft([(kp, 8.0), (top, 8.6)], 'M_PedKnob')
    k.poly([circ(TUNE_RO - 0.7, 120), circ(TUNE_RI + 0.4, 120)[::-1]], 8.6, 'M_PedKnob', True)
    return k
def knob_i():
    k = MB(); kp = knurl(TUNE_RI, 30, 0.35, res=3)
    k.loft([(kp, 7.8), (kp, 15.8)], 'M_PedKnob')
    top = resample(circ(TUNE_RI - 0.6, 90), len(kp)); k.loft([(kp, 15.8), (top, 16.6)], 'M_PedKnob')
    k.poly([circ(TUNE_RI - 0.6, 90)], 16.6, 'M_PedKnob', True)
    k.poly([circ(0.55, 16, 0.0, TUNE_RI - 1.8)], 16.63, 'M_PedKeyLeg', True)       # index dot (bench photo)
    return k

def screen_mesh(w, h, z, mat):
    s = MB(); s.v = [(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)]; s.f = [[0, 1, 2, 3]]; s.m = [mat]; s.sm = [False]
    return s
def uv01(me):
    uv = me.uv_layers.new(name='UVMap')
    for i, l in enumerate(me.loops):
        x, y, _ = me.vertices[l.vertex_index].co; uv.data[i].uv = (1.0 if x > 0 else 0.0, 1.0 if y > 0 else 0.0)

if DO_RMU:
    for S, rn in (('L', 1), ('R', 2)):
        base = 'CKPT_PED_RMU_' + S
        body = mkobj(base, rmu_body(), ['M_PedUnit', 'M_PedScreen', 'M_PedUnitFace', 'M_PedLabel', 'M_PedGreenLamp'])
        body['detail'] = ("Honeywell RM-855 radio management unit (%s) v4 (radio855_v1.py): 102 x 132 mm bezel with 13 mm chamfers (spec 4.06 x 5.06 in, "
                          "fig. 3-1 / bench-photo aspect 1.29, UHQ + blue photo fit), window 74.8 x 89.8 mm sloping to the 66 x 83.2 mm glass, line keys "
                          "and function keys on raised housings, concentric knurled TUNE knob, photocell, TUNE / Honeywell lettering" % S)
        sm = screen_mesh(GLS[0], GLS[1], PZ - 1.05, 'M_RMU%d_Screen' % rn)
        so = mkobj(base + '_Screen', sm, ['M_RMU%d_Screen' % rn], body, T(WIN_C[0], WIN_C[1], 0.0)); uv01(so.data)
        for i, side in enumerate('LR'):
            for j, y in enumerate(LSK_Y):
                nm = '%s_LSK_%s%d' % (base, side, j + 1)
                mkobj(nm, key_mesh(LSK_CAP, sym='swap' if j == 0 else 'dash'), ['M_PedKey', 'M_PedKeyLeg'], body, T(-LSK_X if side == 'L' else LSK_X, y, PZ))
        for j, y in enumerate(BK_Y):
            for i, x in enumerate(BK_X):
                t = BK_T[j][i]
                mkobj('%s_%s' % (base, t.replace('/', '')), key_mesh(BK_CAP, legend=t, size=3.2 if len(t) <= 2 else 2.9), ['M_PedKey', 'M_PedKeyLeg'], body, T(x, y, PZ))
        ko = mkobj(base + '_TUNE_O', knob_o(), ['M_PedKnob'], body, T(TUNE_C[0], TUNE_C[1], PZ + 1.0))
        mkobj(base + '_TUNE_I', knob_i(), ['M_PedKnob', 'M_PedKeyLeg'], ko, Matrix.Identity(4))
        RV['notes'].append('%s rebuilt' % base)

# ================================================================== CD-850
CW_, CH_, CYC = 61.1, 64.8, -1.7                     # unit, centre offset (bottom edge kept)
ZF = 1.5
C_WIN_C = (0.0, 13.22); C_WIN = (50.1, 25.4, 1.6); C_GLS = (46.95, 22.6, 0.8); C_D = 1.4; C_LCD = (44.0, 22.3)
C_BTN_Y = -8.04; C_BTN_X = [-15.16, 0.0, 15.16]; C_SQ = (0.0, -19.95); C_PAD = (9.67, 7.11); C_CAP = (7.7, 5.6)
C_HOLE = (25.1, -7.81); C_KNOB = (13.53, -22.27); C_RO, C_RI = 6.0, 4.3

def cdh_body():
    b = MB(); n = 6
    r0 = rr(CW_, CH_, 1.5, n, 0, CYC); r1 = rr(CW_ - 0.6, CH_ - 0.6, 1.2, n, 0, CYC); r2 = rr(CW_ - 2.6, CH_ - 2.6, 1.0, n, 0, CYC)
    b.loft([(r0, -2.0), (r0, ZF - 0.55)], 'M_CDH_Body'); b.loft([(r0, ZF - 0.55), (r1, ZF - 0.25)], 'M_CDH_Body')
    b.poly([r1, r2[::-1]], ZF - 0.25, 'M_CDH_Body', True)                             # outer step (the photos' edge line)
    b.loft([(r2, ZF - 0.25), (r2, ZF)], 'M_CDH_Body')
    wo = rr(C_WIN[0], C_WIN[1], C_WIN[2], 8, *C_WIN_C); wi = rr(C_GLS[0], C_GLS[1], C_GLS[2], 8, *C_WIN_C)
    b.poly([r2, wo[::-1], circ(1.45, 24, -C_HOLE[0], C_HOLE[1]), circ(1.45, 24, C_HOLE[0], C_HOLE[1])], ZF, 'M_CDH_Body', True)
    b.loft([(wi, ZF - C_D), (wo, ZF)], 'M_CDH_Frame', outward=False)
    b.poly([wi], ZF - C_D, 'M_PedScreen', True)
    gw = C_GLS[0] + 2.2; gh = C_GLS[1] + 2.0                                         # cover glass inside the recess
    b.poly([rr(gw, gh, 1.2, 6, *C_WIN_C)], ZF - 0.3, 'M_CkGlass', True)
    for (x, y) in [(x, C_BTN_Y) for x in C_BTN_X] + [C_SQ]:
        b.prism(rr(*C_PAD, 1.4, 5, x, y), ZF - 0.3, ZF + 0.5, 'M_CDH_Frame', inner=rr(C_PAD[0] - 0.5, C_PAD[1] - 0.5, 1.15, 5, x, y))
    for sx in (-1, 1):                                                                # the two holes outboard of the key row
        b.loft([(circ(1.45, 24, sx * C_HOLE[0], C_HOLE[1]), ZF - 1.0), (circ(1.45, 24, sx * C_HOLE[0], C_HOLE[1]), ZF)], 'M_CDH_Body', outward=False)
        b.poly([circ(1.45, 24, sx * C_HOLE[0], C_HOLE[1])], ZF - 1.0, 'M_PedScreen', True)
    add_text(b, 'TUNE', 1.75, 1.6, -26.84, ZF + 0.04, 'M_CDH_Leg', 'Bfont Regular', wmax=6.2)
    lx0, ly0, lx1, ly1 = 4.5, -26.6, C_KNOB[0] - C_RO - 0.2, -24.9                   # leader line to the knob
    d = Vector((lx1 - lx0, ly1 - ly0)); nrm = Vector((-d.y, d.x)).normalized() * 0.12
    b.poly([[(lx0 - nrm.x, ly0 - nrm.y), (lx1 - nrm.x, ly1 - nrm.y), (lx1 + nrm.x, ly1 + nrm.y), (lx0 + nrm.x, ly0 + nrm.y)]], ZF + 0.04, 'M_CDH_Leg', True)
    add_text(b, 'Honeywell', 1.3, 20.6, -29.6, ZF + 0.04, 'M_CDH_Leg', FONT_LOGO, wmax=9.6)
    return b

def cdh_key(legend=None, sym=None):
    k = MB(); w, h = C_CAP
    k.prism(rr(w, h, 0.9, 5), 0.5, 2.9, 'M_CDH_Btn', inner=rr(w - 0.7, h - 0.7, 0.65, 5))
    if sym == 'swap': swap_sym(k, 2.92, 'M_CDH_Leg', 4.4, 0.6)
    elif legend and '\n' in legend:
        a, bb = legend.split('\n'); add_text(k, a, 1.25, 0.0, 0.95, 2.92, 'M_CDH_Leg', FONT_KEY, wmax=w - 1.4); add_text(k, bb, 1.25, 0.0, -0.95, 2.92, 'M_CDH_Leg', FONT_KEY, wmax=w - 1.4)
    elif legend: add_text(k, legend, 2.6 if len(legend) <= 2 else 2.0, 0.0, 0.0, 2.92, 'M_CDH_Leg', FONT_KEY, wmax=w - 1.4)
    return k
def cdh_knob_o():
    k = MB(); kp = knurl(C_RO, 32, 0.35, res=3)
    k.loft([(kp, -0.3), (kp, 8.6)], 'M_OH_Knob'); top = resample(circ(C_RO - 0.5, 96), len(kp)); k.loft([(kp, 8.6), (top, 9.1)], 'M_OH_Knob')
    k.poly([circ(C_RO - 0.5, 96), circ(C_RI + 0.3, 96)[::-1]], 9.1, 'M_OH_Knob', True)
    return k
def cdh_knob_i():
    k = MB(); kp = knurl(C_RI, 28, 0.3, res=3)
    k.loft([(kp, 8.4), (kp, 23.2)], 'M_OH_Knob'); top = resample(circ(C_RI - 0.4, 84), len(kp)); k.loft([(kp, 23.2), (top, 23.8)], 'M_OH_Knob')
    k.poly([circ(C_RI - 0.4, 84)], 23.8, 'M_OH_Knob', True)
    return k

if DO_CDH:
    base = 'CKPT_CDH'
    body = mkobj(base, cdh_body(), ['M_CDH_Body', 'M_CDH_Frame', 'M_CkGlass', 'M_PedScreen', 'M_CDH_Leg'])
    body['detail'] = ("Honeywell CD-850 clearance-delivery control display head, 8.33/25 kHz version, v2 (radio855_v1.py, the author's close-ups): "
                      "61.1 x 64.8 mm stepped bezel, window 50.1 x 25.4 mm sloping to the 47 x 22.6 mm glass (cover glass), transfer / EMRG / "
                      "NAV AUDIO + SQ on raised housings, two holes, tall concentric knurled TUNE knob with the TUNE leader line, Honeywell lettering")
    lo = mkobj(base + '_LCD', screen_mesh(C_LCD[0], C_LCD[1], 0.0, 'M_CDH_LCD'), ['M_CDH_LCD'], body, T(C_WIN_C[0], C_WIN_C[1], ZF - C_D + 0.55)); uv01(lo.data)
    for nm, x, y, leg, sym in (('XFER', C_BTN_X[0], C_BTN_Y, None, 'swap'), ('EMRG', C_BTN_X[1], C_BTN_Y, 'EMRG', None),
                               ('NAVAUD', C_BTN_X[2], C_BTN_Y, 'NAV\nAUDIO', None), ('SQ', C_SQ[0], C_SQ[1], 'SQ', None)):
        mkobj(base + '_' + nm, cdh_key(leg, sym), ['M_CDH_Btn', 'M_CDH_Leg'], body, T(x, y, ZF))
    ko = mkobj(base + '_TUNE_O', cdh_knob_o(), ['M_OH_Knob'], body, T(C_KNOB[0], C_KNOB[1], ZF))
    mkobj(base + '_TUNE_I', cdh_knob_i(), ['M_OH_Knob'], ko, Matrix.Identity(4))
    RV['notes'].append('CKPT_CDH rebuilt')

# ================================================================== AV-850A audio panels (the author's AV-850A photos: "ignore the number of audio
# channels (ours correctly has more) but here you can see the text and how the audio panel screws in. These screws aren't sunken they're
# flush with the panel"): layout unchanged (handout / v3); Dzus fasteners = flat black slotted heads flush with the face (were domed
# chrome heads 1.5 mm proud); lettering in the photos' condensed bold (D-DIN Condensed Bold), a space before the channel number ('VHF 1',
# 'NAV 2'), caps 2.0 -> 2.5 mm, thinner bracket lines; EMER only on its bracket (the photos); Honeywell white; every knob pointer
# triangle faces out (VHF / NAV1 / DME / MLS / MUTE / MKR / BOTH / MIC-MASK pointers were wound inwards - culled, invisible in the sim).
HPX = 2411.0
AU = {'L': (340, 692, 258, 447), 'R': (1045, 1390, 258, 447)}; APZ = 1.5
def ahl(r, dx, dy):
    x0, x1, y0, y1 = r; return ((x0 + dx) - (x0 + x1) / 2) / HPX * 1000, ((y0 + y1) / 2 - (y0 + dy)) / HPX * 1000
A_PB = [(52.3, 'VHF 1'), (94.7, 'VHF 2'), (135.7, 'AUX'), (177.0, 'HF'), (218.0, 'INT'), (259.7, 'PA')]
A_VOL2 = [(51.3, 'NAV 1'), (93.0, 'NAV 2'), (133.0, 'ADF 1'), (174.7, 'ADF 2'), (216.3, 'DME'), (258.0, 'MLS'), (299.7, 'BOTH')]
A_SCREWS = [(11.3, 38.7, -35.0), (11.3, 152.0, 20.0), (338.0, 38.7, 70.0), (338.0, 152.0, -60.0)]   # handout dy, slot angle (dx -> A_DZ)
# r2 (the author: 'the audio panel should have the u shaped cutouts for the screws'; his AV-850A photos): the faceplate edge is notched with a
# U round each Dzus fastener (open to the side, round end on the stud); the black stud head (collar 10 mm, slotted face 7.3 mm) sits in it,
# its top flush with the face, the dark rail floor showing in the gap.  Photos: head centre ~3.3 mm in from the edge, U ~1 mm wider than
# the collar.  Here 4.4 mm in (handout 4.4 / 5.5) so the collar stays 0.6 mm inside the 1 mm gap to the CDU bezel.
A_E = (72.7, 38.9, 2.0)                             # faceplate half width / half height / corner radius (the v3 body)
A_DZ_X = A_E[0] - 4.4; A_DZ_RC = 5.0; A_DZ_RF = 3.65; A_DZ_RU = 5.5; A_DZ_F = 0.6
FONT_ACP = 'LEG_D-DINCondensed-Bold'
def text_w(sx, cap):
    P, _ = text_geo(sx, cap, FONT_ACP); return (max(q[0] for q in P) - min(q[0] for q in P)) if P else 0.0
def wl(mb, x0, y0, x1, y1, z, w=0.55, mat='M_PedLabel'):
    d = Vector((x1 - x0, y1 - y0)); n = Vector((-d.y, d.x)).normalized() * (w / 2)
    mb.poly([[(x0 - n.x, y0 - n.y), (x1 - n.x, y1 - n.y), (x1 + n.x, y1 + n.y), (x0 + n.x, y0 + n.y)]], z, mat, True)
def a_outline():
    """faceplate outline (CCW, mm): the v3 rounded rectangle with a U notch at each Dzus stud (fillet A_DZ_F at the mouths)"""
    E, Hh, rc = A_E; f = A_DZ_F; ru = A_DZ_RU; cx = A_DZ_X
    ys = sorted({round(ahl(AU['L'], 11.3, dy)[1], 3) for _, dy, _ in A_SCREWS})          # stud heights, bottom first
    right = [(0.0, -Hh)] + arc(E - rc, -Hh + rc, rc, -math.pi / 2, 0.0, 3)
    for cy in ys:
        right += arc(E - f, cy - ru - f, f, 0.0, math.pi / 2, 3)                       # mouth fillet (convex)
        right += arc(cx, cy, ru, -math.pi / 2, -3 * math.pi / 2, 24)[0:]               # round end, clockwise (concave)
        right += arc(E - f, cy + ru + f, f, -math.pi / 2, 0.0, 3)
    right += arc(E - rc, Hh - rc, rc, 0.0, math.pi / 2, 3) + [(0.0, Hh)]
    left = [(-x, y) for x, y in reversed(right[1:-1])]
    out = []
    for q in right + left:
        if not out or (abs(out[-1][0] - q[0]) > 1e-4 or abs(out[-1][1] - q[1]) > 1e-4): out.append(q)
    return out
def inset(poly, d):
    """inward offset of a CCW polygon (mitred at each vertex)"""
    n = len(poly); out = []
    for i in range(n):
        p = Vector(poly[i]); a = Vector(poly[i - 1]); c = Vector(poly[(i + 1) % n])
        e0 = (p - a).normalized(); e1 = (c - p).normalized(); n0 = Vector((-e0.y, e0.x)); n1 = Vector((-e1.y, e1.x))
        m = n0 + n1; m = m.normalized() if m.length > 1e-6 else n0
        out.append(tuple(p + m * (d / max(0.3, m.dot(n0)))))
    return out
def acp_body():
    """the faceplate box rebuilt on the notched outline (v3 profile: sides z -3..0.9, two bevel rings to the face at APZ)"""
    b = MB(); P0 = a_outline(); P1 = inset(P0, 0.18); P2 = inset(P0, 0.42)
    b.loft([(P0, -3.0), (P0, 0.9)], 'M_PedUnit'); b.loft([(P0, 0.9), (P1, 1.32)], 'M_PedUnit'); b.loft([(P1, 1.32), (P2, APZ)], 'M_PedUnit')
    b.poly([P2], APZ, 'M_PedUnit', True); b.poly([P0], -3.0, 'M_PedUnit', False)
    return b
def acp_dzus(r):
    b = MB(); E = A_E[0]
    for dx, dy, ang in A_SCREWS:
        x, y = ahl(r, dx, dy); x = A_DZ_X if x > 0 else -A_DZ_X; s = 1 if x > 0 else -1
        ru = A_DZ_RU + 0.2; xe = s * (E + 0.2)                                   # rail floor under the notch (dark), closing the mouth
        fl = ([(xe, y - ru), (xe, y + ru)] + arc(x, y, ru, math.pi / 2, 3 * math.pi / 2, 24)) if s > 0 else \
             ([(xe, y + ru), (xe, y - ru)] + arc(x, y, ru, -math.pi / 2, math.pi / 2, 24))
        b.poly([fl], 0.25, 'M_PedScreen', True)
        rc = A_DZ_RC; ring = circ(rc, 48, x, y)                                    # black stud collar, top flush with the face
        b.loft([(ring, 0.25), (ring, APZ - 0.35)], 'M_PedKnob'); b.loft([(ring, APZ - 0.35), (circ(rc - 0.3, 48, x, y), APZ + 0.03)], 'M_PedKnob', smooth=True)
        b.poly([circ(rc - 0.3, 48, x, y), circ(A_DZ_RF + 0.25, 48, x, y)[::-1]], APZ + 0.03, 'M_PedKnob', True)
        b.poly([circ(A_DZ_RF + 0.25, 48, x, y), circ(A_DZ_RF, 48, x, y)[::-1]], APZ + 0.03, 'M_PedSlot', True)   # face edge line (photos)
        b.poly([circ(A_DZ_RF, 48, x, y)], APZ + 0.03, 'M_PedKnob', True)
        c, sn = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        sl = [(-3.0, -0.45), (3.0, -0.45), (3.0, 0.45), (-3.0, 0.45)]
        b.poly([[(x + px * c - py * sn, y + px * sn + py * c) for px, py in sl]], APZ + 0.05, 'M_PedSlot', True)
    return b
def acp_new(r):
    b = MB(); zl = APZ + 0.05
    b.add(acp_body()); b.add(acp_dzus(r))
    (xa, yb), (xb, yt) = ahl(r, 19.0, 10.3), ahl(r, 277.0, 23.7)                      # MICROPHONE bracket (above the keys - handout)
    tw = text_w('MICROPHONE', 2.4) + 3.0; xm = (xa + xb) / 2
    wl(b, xa, yb, xm - tw / 2, yb, zl); wl(b, xm + tw / 2, yb, xb, yb, zl); wl(b, xa, yb + 0.27, xa, yt, zl); wl(b, xb, yb + 0.27, xb, yt, zl)
    add_text(b, 'MICROPHONE', 2.4, xm, yb, zl, 'M_PedLabel', FONT_ACP)
    (ea, _), (eb, _) = ahl(r, 285.0, 10.3), ahl(r, 323.0, 10.3); twe = text_w('EMER', 2.4) + 2.4; em = (ea + eb) / 2
    wl(b, ea, yb, em - twe / 2, yb, zl); wl(b, em + twe / 2, yb, eb, yb, zl); wl(b, ea, yb + 0.27, ea, yt, zl); wl(b, eb, yb + 0.27, eb, yt, zl)
    add_text(b, 'EMER', 2.4, em, yb, zl, 'M_PedLabel', FONT_ACP)
    for dx, t in A_PB:
        x, y = ahl(r, dx, 47.0); add_text(b, t, 2.5, x, y, zl, 'M_PedLabel', FONT_ACP)
    x, y = ahl(r, 300.0, 63.7); add_text(b, 'MIC', 1.6, x - 7.2, y + 5.0, zl, 'M_PedLabel', FONT_ACP); add_text(b, 'MASK', 1.6, x + 7.6, y + 5.0, zl, 'M_PedLabel', FONT_ACP)
    for dx, t in A_VOL2:
        x, y = ahl(r, dx, 88.7); add_text(b, t, 2.5, x, y, zl, 'M_PedLabel', FONT_ACP)
    x, y = ahl(r, 333.0, 100.0); add_text(b, 'VOICE', 2.0, x, y, zl, 'M_PedLabel', FONT_ACP)
    for dx, t in ((73.0, 'SPEAKER'), (278.7, 'HEADPHONE')):
        x, y = ahl(r, dx, 173.7); add_text(b, t, 2.5, x, y, zl, 'M_PedLabel', FONT_ACP)
    for dx, t, ly in ((113.0, 'ST', 130.3), (156.3, 'MKR', 132.0), (197.0, 'MUTE', 132.0)):
        x, y = ahl(r, dx, ly); add_text(b, t, 2.4, x, y, zl, 'M_PedLabel', FONT_ACP)
    (ma, mb_), (mc, md) = ahl(r, 140.0, 132.0), ahl(r, 228.0, 145.0)               # MKR - MUTE bracket broken by the labels
    xk = ahl(r, 156.3, 0)[0]; xu = ahl(r, 197.0, 0)[0]; wk = text_w('MKR', 2.4) / 2 + 1.2; wu = text_w('MUTE', 2.4) / 2 + 1.2
    for a_, b_ in ((ma, xk - wk), (xk + wk, xu - wu), (xu + wu, mc)): wl(b, a_, mb_, b_, mb_, zl)
    wl(b, ma, mb_ + 0.27, ma, md, zl); wl(b, mc, mb_ + 0.27, mc, md, zl)
    x, y = ahl(r, 30.0, 128.0); add_text(b, 'Honeywell', 1.6, x, y, zl, 'M_PedLabel', FONT_LOGO, wmax=12.5)
    return b

def append_mb(me, mb):
    """append MB geometry (mm) to an existing mesh (m), adding missing materials"""
    names = [m.name for m in me.materials]
    for mn in mb.m:
        if mn not in names: me.materials.append(bpy.data.materials.get(mn)); names.append(mn)
    bm = bmesh.new(); bm.from_mesh(me); V = [bm.verts.new((x * MM, y * MM, z * MM)) for x, y, z in mb.v]
    for f, mn, smo in zip(mb.f, mb.m, mb.sm):
        try: fc = bm.faces.new([V[i] for i in f])
        except ValueError: continue
        fc.material_index = names.index(mn); fc.smooth = smo
    bm.to_mesh(me); bm.free(); me.update()

def copy_tree(root):
    """review copies of a body and all its descendants (meshes shared; the caller replaces the ones it changes)"""
    src = bpy.data.objects[root]; mp = {}
    tree = [src] + [o for o in src.children_recursive if not o.name.startswith(PFX)]   # copies inherit the original parent - list once
    for o in tree:
        nm = PFX + o.name; fresh(nm); c = o.copy(); c.name = nm; coll.objects.link(c); c['review_of'] = o.name; mp[o.name] = c; RV['made'].append(nm)
    for o in tree:
        c = mp[o.name]
        if o.parent is not None and o.parent.name in mp:
            c.parent = mp[o.parent.name]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy(); c.matrix_basis = o.matrix_basis.copy()
    return mp

DO_ACP = globals().get('DO_ACP', True)
if DO_ACP:
    for S in ('L', 'R'):
        base = 'CKPT_PED_AUDIO_' + S; r = AU[S]; mp = copy_tree(base)
        bc = mp[base]; me = bc.data.copy(); me.name = bc.name; bc.data = me
        mats = [m.name for m in me.materials]; lx, ly = ahl(r, 30.0, 128.0)
        bm = bmesh.new(); bm.from_mesh(me)
        kill = [f for f in bm.faces if mats[f.material_index] in ('M_PedScrew', 'M_PedSlot', 'M_PedLabel', 'M_PedUnit') or   # r2: + the body box
                (mats[f.material_index] == 'M_PedGrey' and abs(f.calc_center_median().x * 1000 - lx) < 9.0 and abs(f.calc_center_median().y * 1000 - ly) < 2.2)]
        nk = len(kill); bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
        append_mb(me, acp_new(r))
        bc['detail'] = ("Honeywell AV-850A audio control panel v4 (radio855_v1.py, the author's AV-850A photos): faceplate with U notches at the Dzus "
                        "fasteners, black slotted stud heads flush with the face in the notches, condensed bold "
                        "lettering ('VHF 1' ... 'NAV 2'), MICROPHONE / EMER / MKR-MUTE brackets, hooded latching MIC selectors with lamp bars, receiver knobs "
                        "with pointer triangles, SPEAKER / HEADPHONE knobs - layout from the colour handout")
        nflip = 0
        for on, c in mp.items():                                                     # knob pointers wound outwards
            if c is bc or c.type != 'MESH': continue
            mn = [m.name for m in c.data.materials]
            if 'M_PedKnobLine' not in mn: continue
            ki = mn.index('M_PedKnobLine')
            if not any(p.material_index == ki and p.normal.z < 0 for p in c.data.polygons): continue
            m2 = c.data.copy(); m2.name = c.name; c.data = m2
            bm = bmesh.new(); bm.from_mesh(m2)
            fl = [f for f in bm.faces if f.material_index == ki and f.normal.z < 0]; bmesh.ops.reverse_faces(bm, faces=fl); nflip += len(fl)
            bm.to_mesh(m2); bm.free(); m2.update()
        RV['notes'].append('%s: %d old screw / label faces replaced, %d knob pointers turned out' % (base, nk, nflip))

# ------------------------------------------------------------------ apply / park
if APPLY:
    made = [bpy.data.objects[n] for n in RV['made']]
    for c in made:                                     # mesh swap + new local placement
        o = bpy.data.objects[c['review_of']]
        if c.data is o.data: continue                  # unchanged copy (audio-panel keys / carriers)
        old = o.data; keep = old.name; old.name = keep + '_pre_r855'; old.use_fake_user = True
        o.data = c.data; o.data.name = keep
        if c.parent is not None: o.matrix_parent_inverse = c.matrix_parent_inverse.copy(); o.matrix_basis = c.matrix_basis.copy()
        for k in ('detail',):
            if k in c.keys(): o[k] = c[k]
    for c in made: bpy.data.objects.remove(c, do_unlink=True)
    if not coll.objects: bpy.data.collections.remove(coll)
    bpy.data.objects['CKPT_PED_RMU_L']['r855_applied'] = 'v1 RMU 102 x 132, CDH 61.1 x 64.8'
    RV['applied'] = True
else:
    for n in RV['made']:
        o = bpy.data.objects[n]; o.hide_render = True; o.hide_viewport = True
result = RV
