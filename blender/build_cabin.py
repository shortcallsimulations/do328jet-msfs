# DO328JET  -  BASIC CABIN FRAMING (v1, 2026-10-05).  Pipeline step 12 (after build_wingdet.py).  A dimension-check shell:
# floor (top of carpet WL 1760, aisle trough), under-floor beams, frames (FR12 -> FR45), sidewall/ceiling liner with window
# reveals and door openings, RH (large) and LH (small) overhead-bin envelopes, forward / aft partitions, aft pressure bulkhead (FR45).
# All data + sources in cabin_geom.py; the fuselage section at each station is sliced from FUS_Body (base mesh + mirror).
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
TGd = {}; exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), TGd)
SOLVER = 'MANIFOLD'
scn = bpy.context.scene; vl = bpy.context.view_layer
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
C_INT = coll("INT_Cabin", scn.collection)
C_CUT = coll("CUT_Cabin", coll("CUTTERS", scn.collection))          # liner openings (collection boolean)
C_CUTP = coll("CUT_CabinPart", coll("CUTTERS", scn.collection))     # partition doorways (object booleans)
for c in (C_INT, C_CUT, C_CUTP):
    for o in list(c.objects):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def mat(name, rgba, metal=0.0, rough=0.6):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
M_LINER = mat("M_CabLiner", (0.86, 0.85, 0.80, 1)); M_FLOOR = mat("M_CabFloor", (0.30, 0.31, 0.34, 1))
M_FRAME = mat("M_CabFrame", (0.55, 0.60, 0.62, 1), 0.6, 0.4); M_BIN = mat("M_CabBin", (0.78, 0.78, 0.76, 1))
M_PART = mat("M_CabPartition", (0.70, 0.70, 0.72, 1)); M_BULK = mat("M_CabBulkhead", (0.85, 0.75, 0.30, 1))
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))
def mk(name, V, F, colls, material, smooth=False, cutter=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(material)
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35))
    o = bpy.data.objects.new(name, me)
    for c in colls: c.objects.link(o)
    if cutter: o.display_type = 'WIRE'; o.hide_render = True
    return o
def close_loft(rings, cap=True):
    V = []; F = []; L = len(rings[0]); idx = []
    for r in rings: idx.append(len(V)); V += [tuple(p) for p in r]
    for a, b in zip(idx[:-1], idx[1:]):
        for k in range(L): F.append((a+k, a+(k+1) % L, b+(k+1) % L, b+k))
    if cap: F.append(tuple(idx[0]+k for k in reversed(range(L)))); F.append(tuple(idx[-1]+k for k in range(L)))
    return V, F
def prism_y(poly, y0, y1):
    """closed prism of a (x, z) polygon between STA y0 and y1"""
    return close_loft([[(x, y0, z) for (x, z) in poly], [(x, y1, z) for (x, z) in poly]])
# ------------------------------------------------------------------ fuselage outer section, sliced from FUS_Body
fb = bpy.data.objects['FUS_Body']
_me = fb.data.copy(); _tmp = bpy.data.objects.new("_tmpF", _me); scn.collection.objects.link(_tmp)
_m = _tmp.modifiers.new("M", 'MIRROR'); _m.use_axis[0] = True; _m.use_mirror_merge = True
vl.update(); FMESH = bpy.data.meshes.new_from_object(_tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(_tmp, do_unlink=True); bpy.data.meshes.remove(_me)
_SEC = {}
def section(y):
    """outer section at STA y -> (zc, function r(phi)); phi = atan2(x, z-zc): 0 top, +90 LH, 180 bottom"""
    key = round(y, 4)
    if key in _SEC: return _SEC[key]
    bm = bmesh.new(); bm.from_mesh(FMESH)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(0, y, 0), plane_no=(0, 1, 0))
    P = [v.co.copy() for v in r['geom_cut'] if isinstance(v, bmesh.types.BMVert)]; bm.free()
    zt = max(p.z for p in P); zb = min(p.z for p in P); zc = 0.5*(zt+zb)
    A = sorted((math.atan2(p.x, p.z-zc), math.hypot(p.x, p.z-zc)) for p in P)
    A = [(a-2*math.pi, r_) for a, r_ in A[-3:]]+A+[(a+2*math.pi, r_) for a, r_ in A[:3]]
    xs = [a for a, _ in A]; rs = [r_ for _, r_ in A]
    def rf(phi):
        for i in range(1, len(xs)):
            if phi <= xs[i]:
                t = (phi-xs[i-1])/max(xs[i]-xs[i-1], 1e-9); return rs[i-1]+t*(rs[i]-rs[i-1])
        return rs[-1]
    _SEC[key] = (zc, rf); return _SEC[key]
def skin_pt(y, phi, inset=0.0):
    zc, rf = section(y); r = rf(phi)-inset
    return (r*math.sin(phi), zc+r*math.cos(phi))
def liner_pt(y, phi):
    zc, rf = section(y); r0 = rf(phi); z0 = zc+r0*math.cos(phi)
    return skin_pt(y, phi, CG['liner_inset'](z0))
def phi_at_z(y, z, side, fn, lo_deg=60.0):
    """angle (side +1 LH / -1 RH) where fn(y, phi) reaches height z on the lower half (lo_deg = 3: whole side, v1.3)"""
    lo, hi = math.radians(lo_deg), math.radians(178)
    for _ in range(60):
        mid = 0.5*(lo+hi)
        if fn(y, side*mid)[1] > z: lo = mid
        else: hi = mid
    return side*0.5*(lo+hi)
FL = CG['FLOOR_WL']
made = []; checks = {}
# ------------------------------------------------------------------ liner (sidewalls + ceiling), floor edge to floor edge
Y0, Y1 = CG['FWD_PARTITION'], CG['AFT_PARTITION']
ys = sorted(set([Y0, Y1]+[round(Y0+0.1*k, 3) for k in range(1, int((Y1-Y0)/0.1)+1) if Y0+0.1*k < Y1-0.02]))
N = 120
rings = []
for y in ys:
    pr = phi_at_z(y, FL, -1, liner_pt); pl = phi_at_z(y, FL, 1, liner_pt)
    ins = [liner_pt(y, pr+(pl-pr)*k/N) for k in range(N+1)]
    zc, rf = section(y)
    out = []
    for (x, z) in ins:                                   # outer face of the lining, LINER_T toward the skin (thinner where the
        dx, dz = x, z-zc; d = math.hypot(dx, dz) or 1.0   # lining comes within LINER_T of the 20 mm skin, i.e. at the floor)
        t = min(CG['LINER_T'], max(CG['liner_inset'](z)-CG['SKIN_T']-0.002, 0.002))
        out.append((x+dx/d*t, z+dz/d*t))
    poly = ins+out[::-1]
    rings.append([(x, y, z) for (x, z) in poly])
V, F = close_loft(rings)
liner = mk("CAB_Liner", V, F, [C_INT], M_LINER, smooth=True)
# reveals / door openings (prisms along X)
def rrect(cy, cz, w, h, r, n=8):
    P = []
    for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccy = cy+sx*(w/2-r); ccz = cz+sz*(h/2-r)
        for k in range(n+1):
            a = math.radians(a0+90*k/n); P.append((ccy+r*math.cos(a), ccz+r*math.sin(a)))
    return P
def cut_x(name, poly_yz, x0, x1):
    V, F = close_loft([[(x0, y, z) for (y, z) in poly_yz], [(x1, y, z) for (y, z) in poly_yz]])
    return mk(name, V, F, [C_CUT], M_CUT, cutter=True)
cutters = []
W = CG['LINER_WIN']
for s, lst in (('L', CG['WIN_L']), ('R', CG['WIN_R'])):
    x0, x1 = (0.6, 1.4) if s == 'L' else (-1.4, -0.6)
    for i, y in enumerate(lst):
        cutters.append(cut_x(f"CUTC_Win_{s}{i+1:02d}", rrect(y, CG['WIN_WL'], W['w'], W['h'], 0.10), x0, x1))
for s, lst in CG['LINER_DOORS'].items():
    x0, x1 = (0.4, 1.4) if s == 'L' else (-1.4, -0.4)
    for i, (cy, cz, w, h, r) in enumerate(lst):
        cutters.append(cut_x(f"CUTC_Door_{s}{i+1}", rrect(cy, cz, w, h, r), x0, x1))
b = liner.modifiers.new("Openings", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = SOLVER; b.operand_type = 'COLLECTION'; b.collection = C_CUT
liner["detail"] = ("Sidewall + ceiling lining (dimension shell): half-width 0.9125 at the floor, 1.0255 at the 249 mm line, 1.09 max, "
                   "ceiling WL 3.59 = aisle floor + 1888 (CabinFuse); window reveals 0.29 x 0.44 on the exterior windows; door "
                   "openings = TCDS clear sizes (entrance, service) / skin cut-out (Type III)")
made.append(liner.name)
# ------------------------------------------------------------------ floor with the aisle trough
A = CG['AISLE']; ft = CG['FLOOR_T']; ac = A['cbl']
rings = []
for y in ys:
    xl = liner_pt(y, phi_at_z(y, FL, 1, liner_pt))[0]+0.002; xr = liner_pt(y, phi_at_z(y, FL, -1, liner_pt))[0]-0.002
    zt = FL; za = FL-A['depth']
    top = [(xr, zt), (ac-A['top'], zt), (ac-A['bot'], za), (ac+A['bot'], za), (ac+A['top'], zt), (xl, zt)]
    bot = [(xl, zt-ft), (ac+A['top'], zt-ft), (ac+A['bot'], za-ft), (ac-A['bot'], za-ft), (ac-A['top'], zt-ft), (xr, zt-ft)]
    rings.append([(x, y, z) for (x, z) in top+bot])
V, F = close_loft(rings)
o = mk("CAB_Floor", V, F, [C_INT], M_FLOOR); made.append(o.name)
o["detail"] = ("Cabin floor, top of carpet WL 1.760 (CabinFuse). Aisle trough 53 mm deep on the AISLE centreline BL 0.255 LH "
               "(2+1 seating: single seats LH), top +-275, bottom +-230 = 0.46 aisle (Intro p17); 25 mm panel (ESTIMATED)")
# ------------------------------------------------------------------ frames and floor beams
FRS = dict(CG['FR']); FRS.update({k: v for k, v in TGd['FRAMES'].items() if v < CG['FR45']-0.05}); FRS['45'] = CG['FR45']
frames = sorted((v, k) for k, v in FRS.items() if CG['FWD_PARTITION']-1e-6 <= v <= CG['FR45']+1e-6)
fV = []; fF = []; bV = []; bF = []
def add(V, F, VV, FF):
    o = len(V); V += VV; F += [tuple(i+o for i in f) for f in FF]
for (y, name) in frames:
    if abs(y-CG['FR45']) < 1e-6: continue                        # the pressure bulkhead takes FR45
    zc, rf = section(y)
    skin_in = lambda yy, phi: skin_pt(yy, phi, CG['SKIN_T'])
    pr = phi_at_z(y, FL-0.02, -1, skin_in); pl = phi_at_z(y, FL-0.02, 1, skin_in)
    # door interruptions on this frame (angle ranges)
    gaps = []
    for (sd, (cy, cz, w, h)) in CG['DOOR_CUTS']:
        if abs(y-cy) < w/2+0.03:
            sg = 1 if sd == 'L' else -1
            a0 = phi_at_z(y, cz+h/2+0.03, sg, skin_in, 3.0) if cz+h/2+0.03 < zc+rf(0)*0.999 else 0.0   # v1.3: was capped at 60 deg
            a1 = phi_at_z(y, cz-h/2-0.03, sg, skin_in) if cz-h/2-0.03 > FL-0.02 else (pl if sg > 0 else pr)
            gaps.append(tuple(sorted((a0, a1))))
    segs = [[pr, pl]]
    for g0, g1 in gaps:
        new = []
        for s0, s1 in segs:
            if g1 <= s0 or g0 >= s1: new.append([s0, s1]); continue
            if g0 > s0: new.append([s0, g0])
            if g1 < s1: new.append([g1, s1])
        segs = new
    for s0, s1 in segs:
        n = max(int((s1-s0)/math.radians(3)), 2)
        outer = []; inner = []
        for k in range(n+1):
            phi = s0+(s1-s0)*k/n
            xo, zo = skin_pt(y, phi, CG['SKIN_T'])
            z0 = zc+rf(phi)*math.cos(phi)
            dmax = CG['FRAME_DEPTH']
            if y <= CG['AFT_PARTITION']+1e-6:                   # stay behind the lining
                dmax = min(dmax, CG['liner_inset'](z0)-CG['SKIN_T']-0.004)
            xi, zi = skin_pt(y, phi, CG['SKIN_T']+max(dmax, 0.010))
            outer.append((xo, zo)); inner.append((xi, zi))
        poly = outer+inner[::-1]
        add(fV, fF, *prism_y(poly, y-CG['FRAME_W']/2, y+CG['FRAME_W']/2))
    if CG['FWD_PARTITION'] <= y <= CG['AFT_PARTITION']:           # floor beam under the floor
        zt = FL-ft; zb = zt-CG['BEAM_DEPTH']
        hw = min(abs(skin_pt(y, phi_at_z(y, zb, 1, skin_in), CG['SKIN_T'])[0]), abs(skin_pt(y, phi_at_z(y, zt, 1, skin_in), CG['SKIN_T'])[0]))-0.005
        A = CG['AISLE']; zn = zt-A['depth']                        # v1.2: notched under the aisle trough (was 28 mm proud of it)
        add(bV, bF, *prism_y([(-hw, zb), (hw, zb), (hw, zt), (A['cbl']+A['top'], zt), (A['cbl']+A['bot'], zn), (A['cbl']-A['bot'], zn),
                              (A['cbl']-A['top'], zt), (-hw, zt)], y-CG['BEAM_W']/2, y+CG['BEAM_W']/2))
o = mk("CAB_Frames", fV, fF, [C_INT], M_FRAME); made.append(o.name)
o["detail"] = "Frames FR12 -> FR44 above the floor (Nose.png FR12-14A, SRM FR15-44), interrupted at the door cut-outs; 65 mm deep (ESTIMATED), kept behind the lining"
o = mk("CAB_FloorBeams", bV, bF, [C_INT], M_FRAME); made.append(o.name)
o["detail"] = "Under-floor cross beams at the frames, 120 mm deep (ESTIMATED), notched under the aisle trough (v1.2)"
# ------------------------------------------------------------------ overhead stowage envelopes
def phi_upper(y, z, side, fn=None):
    """angle on the upper half (0 = top) where the lining reaches height z"""
    fn = fn or liner_pt
    lo, hi = 0.0, math.radians(120)
    for _ in range(60):
        mid = 0.5*(lo+hi)
        if fn(y, side*mid)[1] > z: lo = mid
        else: hi = mid
    return side*0.5*(lo+hi)
def phi_upper_x(y, xt, side):
    lo, hi = 0.0, math.radians(120)
    for _ in range(60):
        mid = 0.5*(lo+hi)
        if abs(liner_pt(y, side*mid)[0]) < xt: lo = mid
        else: hi = mid
    return side*0.5*(lo+hi)
def bin_section(y, prof, side, n_arc=16):
    """closed (x, z) polygon: traced face/bottom profile + the local lining arc back to the top"""
    zc, rf = section(y)
    pin = lambda p: (zc+(p[1]-zc)*0.996, p[0]*0.996)       # pull 4 mm inside the lining (no coplanar faces)
    a_top = phi_upper_x(y, abs(prof[0][0]), side); xt, zt = liner_pt(y, a_top)
    P = [(prof[0][0], zt-0.005)]
    for (x, h) in prof[1:-1]:
        z = FL+h
        a = phi_upper(y, z, side)
        if abs(x) < abs(liner_pt(y, a)[0])-0.01: P.append((x, z))
    zl = FL+prof[-1][1]; a_low = phi_upper(y, zl, side)
    for k in range(n_arc+1):
        x, z = liner_pt(y, a_low+(a_top-a_low)*k/n_arc); z2, x2 = pin((x, z)); P.append((x2, z2))
    return P
def loft_bin(name, prof, side, y0, y1, detail):
    yy = [y0]+[round(y0+0.25*k, 3) for k in range(1, int((y1-y0)/0.25)+1) if y0+0.25*k < y1-0.05]+[y1]
    secs = [bin_section(y, prof, side) for y in yy]
    L = min(len(p) for p in secs)
    if any(len(p) != L for p in secs):                    # keep one ring topology: resample each ring to L points
        def rs(P, n):
            import itertools
            d = [0.0]+list(itertools.accumulate(math.dist(a, b) for a, b in zip(P[:-1], P[1:])))
            out = []
            for k in range(n):
                t = d[-1]*k/(n-1); i = max(j for j in range(len(d)) if d[j] <= t+1e-12); i = min(i, len(P)-2)
                u = (t-d[i])/max(d[i+1]-d[i], 1e-9); out.append((P[i][0]+u*(P[i+1][0]-P[i][0]), P[i][1]+u*(P[i+1][1]-P[i][1])))
            return out
        L = max(len(p) for p in secs); secs = [rs(p, L) for p in secs]
    V, F = close_loft([[(x, y, z) for (x, z) in p] for p, y in zip(secs, yy)])
    o = mk(name, V, F, [C_INT], M_BIN); o["detail"] = detail; made.append(o.name); return o
BR = CG['BIN_R']; BL_ = CG['BIN_L']
loft_bin("CAB_Bin_R", CG['BIN_R_PROF'], -1, BR['y0'], BR['y1'],
         "RH overhead bin envelope, profile traced from CabinFuse (inboard face ~BL 0.04 RH, lower edge 1.40 above the carpet at "
         "the wall = the 1403 dim, rising to 1.50 inboard). STA extent = RH seat rows - ESTIMATED")
loft_bin("CAB_Bin_L", CG['BIN_L_PROF'], 1, BL_['y0'], BL_['y1'],
         "LH (small) overhead bin envelope, profile traced from CabinFuse (inboard face BL 0.56 LH, lower edge 1.38-1.41 above "
         "the carpet). STA extent = LH seat rows - ESTIMATED")
# ------------------------------------------------------------------ partitions and the aft pressure bulkhead
def section_poly(y, fn, n=90, z_floor=FL):
    pr = phi_at_z(y, z_floor, -1, fn); pl = phi_at_z(y, z_floor, 1, fn)
    return [fn(y, pr+(pl-pr)*k/n) for k in range(n+1)]
def panel(name, y, poly, door, t, material, detail):
    V, F = prism_y(poly, y-t/2, y+t/2)
    o = mk(name, V, F, [C_INT], material)
    if door:
        cy_bl, w, h = door
        z0 = FL-CG['AISLE']['depth']-0.01
        dpoly = [(cy_bl-w/2, z0), (cy_bl+w/2, z0), (cy_bl+w/2, FL+h), (cy_bl-w/2, FL+h)]
        cV, cF = prism_y(dpoly, y-t, y+t)
        c = mk(name+"_cut", cV, cF, [C_CUTP], M_CUT, cutter=True)
        m = o.modifiers.new("Door", 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = SOLVER; m.object = c
    o["detail"] = detail; made.append(o.name); return o
DOOR_BL = CG['AISLE']['cbl']
PT = CG['PARTITION_T']; yf = CG['FWD_PARTITION']-PT/2; ya = CG['AFT_PARTITION']+PT/2
FD = CG['FWD_DOOR']
panel("CAB_PartitionFwd", yf, section_poly(yf, liner_pt), (FD['cbl'], FD['w'], FD['h']), PT, M_PART,
      "Forward partition / flight-compartment wall (FCOM: FA seat on it, door to the flight compartment). Aft face at STA 4.9865 = "
      "rear bulkhead (FR45) - 2.661 - 10.329 (Intro p17 cabin plan dims). Doorway BL %+.3f..%+.3f = the entrance passage between "
      "the avionic racks (TMJ Furnishing Fig. 2); height %.2f INFERRED" % (FD['cbl']-FD['w']/2, FD['cbl']+FD['w']/2, FD['h']))
panel("CAB_PartitionAft", ya, section_poly(ya, liner_pt), (DOOR_BL, 0.60, 1.75), PT, M_PART,
      "Rear partition to the baggage compartment. Forward face at STA 15.3155 = FR45 - 2.661 (Intro p17 baggage-compartment length); "
      "doorway on the aisle line - INFERRED")
yb = CG['FR45']
zc, rf = section(yb)
bpoly = [skin_pt(yb, 2*math.pi*k/96, CG['SKIN_T']) for k in range(96)]
panel("CAB_BulkheadAft", yb, bpoly, None, 0.020, M_BULK,
      "Aft pressure bulkhead at FR45 STA 17.9765 (TMJ Structures 2.2.5, AFRP). Drawn flat - its real shape (dome?) is not documented")
# hide the cabin cutters
lc_root = vl.layer_collection
def find_lc(name, root=lc_root):
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
for nm in ("CUT_Cabin", "CUT_CabinPart"):
    lc = find_lc(nm)
    if lc: lc.hide_viewport = True
# ------------------------------------------------------------------ dimension checks
y = 9.0; zc, rf = section(y)
lp = lambda z, s: liner_pt(y, phi_at_z(y, z, s, liner_pt))
checks['liner_width_floor'] = round(lp(FL+0.001, 1)[0]-lp(FL+0.001, -1)[0], 3)
checks['liner_width_2009'] = round(lp(2.009, 1)[0]-lp(2.009, -1)[0], 3)
checks['liner_width_max'] = round(2*max(abs(liner_pt(y, math.radians(a))[0]) for a in range(40, 140)), 3)
checks['ceiling_wl'] = round(liner_pt(y, 0.0)[1], 3)
checks['aisle_floor_to_ceiling'] = round(liner_pt(y, 0.0)[1]-(FL-CG['AISLE']['depth']), 3)
checks['window_centre_above_carpet'] = round(CG['WIN_WL']-FL, 3)
checks['aisle_cl_standing_height'] = round(liner_pt(y, phi_upper_x(y, ac, 1))[1]-(FL-CG['AISLE']['depth']), 3)
checks['lh_floor_aisle_edge_to_liner'] = round(lp(FL+0.001, 1)[0]-(ac+A['top']), 3)
checks['rh_floor_aisle_edge_to_liner'] = round((ac-A['top'])-lp(FL+0.001, -1)[0], 3)
checks['lh_width_aisle_edge_to_liner_at_0.45'] = round(lp(FL+0.45, 1)[0]-(ac+A['top']), 3)
checks['rh_width_aisle_edge_to_liner_at_0.45'] = round((ac-A['top'])-lp(FL+0.45, -1)[0], 3)
checks['main_door_sill_vs_carpet'] = round(2.590-1.720/2-FL, 3)
checks['service_door_sill_vs_carpet'] = round(2.515-1.410/2-FL, 3)
checks['typeIII_cutout_sill_above_carpet'] = round(2.694-0.970/2-FL, 3)
checks['typeIII_clear_sill_above_carpet'] = round(2.694-0.916/2-FL, 3)
checks['beam_bottom_vs_mlg_roof'] = round(FL-ft-CG['BEAM_DEPTH']-1.575, 3)
def _area(P):
    return 0.5*abs(sum(x0*z1-x1*z0 for (x0, z0), (x1, z1) in zip(P, P[1:]+P[:1])))
def _vol(fn, y0, y1, dy=0.05):
    n = max(int((y1-y0)/dy), 2); yy = [y0+(y1-y0)*k/n for k in range(n+1)]; A = [fn(v) for v in yy]
    return sum(0.5*(a+b)*(yy[k+1]-yy[k]) for k, (a, b) in enumerate(zip(A[:-1], A[1:])))
_cab = lambda v: _area(section_poly(v, liner_pt, n=120))
checks['cabin_length'] = round(CG['AFT_PARTITION']-CG['FWD_PARTITION'], 3)
checks['cabin_vol_gross_m3'] = round(_vol(_cab, CG['FWD_PARTITION'], CG['AFT_PARTITION'])+A['depth']*(A['top']+A['bot'])*(CG['AFT_PARTITION']-CG['FWD_PARTITION']), 2)
checks['bins_vol_m3'] = round(_vol(lambda v: _area(bin_section(v, CG['BIN_R_PROF'], -1)), BR['y0'], BR['y1'])+_vol(lambda v: _area(bin_section(v, CG['BIN_L_PROF'], 1)), BL_['y0'], BL_['y1']), 2)
checks['cabin_vol_net_m3'] = round(checks['cabin_vol_gross_m3']-checks['bins_vol_m3'], 2)
bpy.data.meshes.remove(FMESH)
bpy.ops.wm.save_mainfile()
result = {"made": made, "faces": {n: len(bpy.data.objects[n].data.polygons) for n in made}, "frames": len(frames), "checks": checks}
