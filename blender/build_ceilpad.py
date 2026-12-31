# DO328JET - cockpit ceiling: padded headliner panels beside the overhead console + sun-visor rails (v0.61, 2026-10-13).
# the author (v0.60 sim test): "overhead panel will need the 'padding' looking material on the sides and the rails for the sun shade".
# Photos (refphotos_v060, reference only): ceiling_sunshade_visor (beige cockpit, F/O side) - a large soft ceiling panel beside the overhead
# console with a rounded, puffy edge and a dark piping round it, the reading light on it; below its edge, along the window header, a black
# rail the sun visor hangs from (the visor's pivot carriage rides in it, the visor covers the windshield or slides to the side window);
# ceiling_overhead_side (same rail along the windshield top, visor at the windshield / side-window corner); N328MM night photo (the ceiling
# panels beside the overhead, light grey).  Sizes ESTIMATED.
# Objects per side s = L / R (INT_Cockpit, airframe - never registered, final heights):
#   CKPT_CeilPad_<s>    padded headliner panel on the lining: plan outline from the overhead console's side (|BL| PAD_U0) to RAIL_GAP
#                       short of the windshield and side-window headers, STA up to PAD_Y1; cushion section (quarter-round edge PAD_R,
#                       PAD_T thick, slight crown), fabric material M_CkHeadliner; dark piping M_CkPiping round its edge
#   CKPT_VisorRail_<s>  black C-channel rail on the header just above the windshield and side-window reveals (RAIL_OFF up the wall from
#                       the reveal's top edge), from |BL| RAIL_U0 over the windshield, round the corner, aft to STA RAIL_Y1
# Pipeline: _fix61 step 4.57 (before build_ckptlights - the reading lights land on the padding).  Idempotent (kills its objects first).
import bpy, bmesh, math, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
T0 = time.time(); TAG = "ceilpad_v1.1"
PAD_U0 = float(globals().get('PAD_U0', 0.314))       # inboard edge |BL| (overhead console side 0.300)
PAD_Y1 = float(globals().get('PAD_Y1', 4.262))       # aft edge STA (overhead console aft end 4.277)
RAIL_GAP = float(globals().get('RAIL_GAP', 0.040))   # padding edge -> reveal top edge, in the ceiling plan (room for the rail)
PAD_T, PAD_R, PAD_CROWN = 0.016, 0.030, 0.004        # cushion thickness, edge radius, extra crown in the middle (m)
RAIL_OFF, RAIL_W, RAIL_D = 0.016, 0.016, 0.010       # rail centre up the wall from the reveal edge, width, depth (m)
RAIL_U0, RAIL_Y1 = 0.200, 4.200                      # rail inboard end over the windshield (|BL|), aft end over the side window (STA)
GRID, OSTEP = 0.014, 0.008
R = {'warn': []}
def M_(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough
    return m
M_PAD = M_("M_CkHeadliner", (0.70, 0.715, 0.73, 1), 0.0, 0.95)
M_PIPE = M_("M_CkPiping", (0.13, 0.13, 0.14, 1), 0.0, 0.7)
M_RAIL = M_("M_VisorRail", (0.035, 0.035, 0.04, 1), 0.3, 0.45)
C_CK = bpy.data.collections['INT_Cockpit']
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for s_ in 'LR':
    for n in ('CKPT_CeilPad_'+s_, 'CKPT_VisorRail_'+s_): kill(n)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
def world_tree(names):
    V = []; F = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None or o.type != 'MESH': continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); off = len(V)
        V += [oe.matrix_world @ v.co for v in me.vertices]; F += [tuple(i+off for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
LT = world_tree(['CKPT_Liner'])
def up_hit(x, y):
    """lining above (x, y): point + unit normal into the cockpit"""
    h = LT.ray_cast(Vector((x, y, 3.05)), Vector((0, 0, 1)), 1.0)
    if h[0] is None: return None, None
    n = h[1].normalized()
    if n.z > 0: n = -n
    return h[0], n
def reveal_top(name, zmin):
    """inner (cockpit-side) top edge of a window reveal, as (u, y, z) sorted along the edge, LH convention (u = |BL|)"""
    o = bpy.data.objects[name]; M = o.matrix_world; P = [M @ v.co for v in o.data.vertices]
    P = [p for p in P if p.z > zmin]
    return P
def poly_resample(poly, step, closed=True):
    out = []; n = len(poly)
    for k in range(n if closed else n-1):
        a, b = Vector(poly[k]), Vector(poly[(k+1) % n]); m = max(1, int((b-a).length/step))
        out += [tuple(a+(b-a)*(i/m)) for i in range(m)]
    if not closed: out.append(tuple(poly[-1]))
    return out
def in_poly(pt, poly):
    x, y = pt; c = False
    for k in range(len(poly)):
        (x1, y1), (x2, y2) = poly[k], poly[(k+1) % len(poly)]
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c = not c
    return c
def seg_dist(p, a, b):
    p, a, b = Vector(p), Vector(a), Vector(b); ab = b-a; t = max(0.0, min(1.0, (p-a).dot(ab)/max(ab.length_squared, 1e-12)))
    return (p-(a+ab*t)).length
# ---- header lines in plan from the LH reveals (inner top edges): the windshield's runs diagonally from the centre post to the corner,
#      the side window's from the corner aft (both z ~3.24-3.30)
# v1.1: the reveals' lining-side top edges (CKPT_Reveal_* inner rings, WL 3.24-3.30; a fit over all high vertices also caught the outer
# ring and the side window's aft edge): windshield from the centre post to the corner, side window from the corner aft
WS_A, WS_B = Vector(globals().get('WS_A', (0.055, 3.203))), Vector(globals().get('WS_B', (0.581, 3.745)))   # WL 3.17 -> 3.21
SW_A, SW_B = Vector(globals().get('SW_A', (0.630, 3.775))), Vector(globals().get('SW_B', (0.794, 4.272)))   # WL 3.23 -> 3.26
c_ws, d_ws = (WS_A+WS_B)/2, (WS_B-WS_A).normalized(); c_sw, d_sw = (SW_A+SW_B)/2, (SW_B-SW_A).normalized()
n_ws = Vector((-d_ws.y, d_ws.x))                                     # aft / inboard of the windshield header
if n_ws.y < 0: n_ws = -n_ws
n_sw = Vector((-d_sw.y, d_sw.x))                                     # inboard of the side-window header
if n_sw.x > 0: n_sw = -n_sw
R['ws_line'] = [[round(c_ws.x, 3), round(c_ws.y, 3)], [round(d_ws.x, 3), round(d_ws.y, 3)]]
R['sw_line'] = [[round(c_sw.x, 3), round(c_sw.y, 3)], [round(d_sw.x, 3), round(d_sw.y, 3)]]
def isect(c1, d1, c2, d2):
    den = d1.x*d2.y-d1.y*d2.x; t = ((c2.x-c1.x)*d2.y-(c2.y-c1.y)*d2.x)/den; return c1+d1*t
cw = c_ws+n_ws*RAIL_GAP; cs = c_sw+n_sw*RAIL_GAP                       # padding edge lines
K = isect(cw, d_ws, cs, d_sw)                                         # padding outboard-forward corner
def y_on(c, d, u): return c.y+d.y*(u-c.x)/d.x
def u_on(c, d, y): return c.x+d.x*(y-c.y)/d.y
P_IF = Vector((PAD_U0, y_on(cw, d_ws, PAD_U0)))                         # inboard-forward corner on the windshield edge line
P_OA = Vector((u_on(cs, d_sw, PAD_Y1), PAD_Y1))                         # outboard-aft corner on the side-window edge line
OUTL = [(P_IF.x, P_IF.y), (K.x, K.y), (P_OA.x, P_OA.y), (PAD_U0, PAD_Y1)]  # (u, y)
# rounded plan corners (fillet by cutting each corner with an arc of radius CR)
def fillet_poly(P, r, n=6):
    out = []; m = len(P)
    for k in range(m):
        a, b, c = Vector(P[k-1]), Vector(P[k]), Vector(P[(k+1) % m])
        u1 = (a-b).normalized(); u2 = (c-b).normalized(); ang = math.acos(max(-1.0, min(1.0, u1.dot(u2))))
        t = r/math.tan(ang/2); p1 = b+u1*t; p2 = b+u2*t
        bis = (u1+u2).normalized(); cc = b+bis*(r/math.sin(ang/2))
        a1 = math.atan2(p1.y-cc.y, p1.x-cc.x); a2 = math.atan2(p2.y-cc.y, p2.x-cc.x)
        da = (a2-a1+math.pi) % (2*math.pi)-math.pi
        out += [(cc.x+r*math.cos(a1+da*i/n), cc.y+r*math.sin(a1+da*i/n)) for i in range(n+1)]
    return out
OUTL = fillet_poly(OUTL, 0.040)
R['outline'] = [[round(a, 3), round(b, 3)] for a, b in OUTL[::7]]
OUT = poly_resample(OUTL, OSTEP)
def edge_d(pt): return min(seg_dist(pt, OUT[k], OUT[(k+1) % len(OUT)]) for k in range(len(OUT)))
u_lo = min(p[0] for p in OUTL); u_hi = max(p[0] for p in OUTL); y_lo = min(p[1] for p in OUTL); y_hi = max(p[1] for p in OUTL)
grid = [(u_lo+i*GRID, y_lo+j*GRID) for i in range(int((u_hi-u_lo)/GRID)+1) for j in range(int((y_hi-y_lo)/GRID)+1)]
grid = [g for g in grid if in_poly(g, OUTL) and edge_d(g) > 0.004]
# extra rings near the edge so the quarter-round reads (inset copies of the outline)
def inset(poly, d):
    out = []
    for k in range(len(poly)):
        a, b, c = Vector(poly[k-1]), Vector(poly[k]), Vector(poly[(k+1) % len(poly)])
        t1 = (b-a).normalized(); t2 = (c-b).normalized(); n1 = Vector((-t1.y, t1.x)); n2 = Vector((-t2.y, t2.x))
        nn = (n1+n2).normalized(); out.append(tuple(b+nn*d/max(0.3, nn.dot(n1))))
    return out
area = sum(OUTL[k][0]*OUTL[(k+1) % len(OUTL)][1]-OUTL[(k+1) % len(OUTL)][0]*OUTL[k][1] for k in range(len(OUTL)))
sgn_in = 1.0 if area > 0 else -1.0                                   # left normal points inside for a CCW outline
RINGS = [inset(OUT, sgn_in*d) for d in (0.004, 0.010, 0.018, 0.026)]
grid = [g for g in grid if edge_d(g) > 0.031]
pts = OUT+[p for r_ in RINGS for p in r_]+grid
ed = [(k, (k+1) % len(OUT)) for k in range(len(OUT))]
res = delaunay_2d_cdt([Vector(p) for p in pts], ed, [], 0, 1e-7); vco = [(v.x, v.y) for v in res[0]]
def cen(f): return (sum(vco[i][0] for i in f)/3, sum(vco[i][1] for i in f)/3)
tris = [f for f in res[2] if len(f) == 3 and in_poly(cen(f), OUTL)]
umid = (u_lo+u_hi)/2; ymid = (y_lo+y_hi)/2
def h_of(pt):
    d = edge_d(pt); q = min(d, PAD_R)/PAD_R; h = 0.0015+PAD_T*math.sqrt(max(0.0, 1.0-(1.0-q)**2))
    cu = 1.0-((pt[0]-umid)/(u_hi-u_lo+1e-9)*2)**2; cy = 1.0-((pt[1]-ymid)/(y_hi-y_lo+1e-9)*2)**2
    return h+PAD_CROWN*max(0.0, cu)*max(0.0, cy)
HITS = {}
for s, tag in ((1, 'L'), (-1, 'R')):
    V = []; NN = []; miss = 0
    for (u, y) in vco:
        L, n = up_hit(s*u, y)
        if L is None: miss += 1; L, n = Vector((s*u, y, 3.55)), Vector((0, 0, -1))
        V.append(L+n*h_of((u, y))); NN.append(n)
    if miss: R['warn'].append('%s: %d grid points missed the lining' % (tag, miss))
    F = []
    for f in tris:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]; nrm = (b-a).cross(c-a)
        F.append(tuple(f) if nrm.dot(NN[f[0]]+NN[f[1]]+NN[f[2]]) > 0 else tuple(reversed(f)))   # face the cockpit (lining normal side)
    # piping: round tube along the outline, on the lining under the padding edge
    nO = len(OUT); NP = 8; PR = 0.0045; base = len(V)
    ring_c = []
    for k in range(nO):
        L, n = up_hit(s*OUT[k][0], OUT[k][1])
        if L is None: L, n = Vector((s*OUT[k][0], OUT[k][1], 3.55)), Vector((0, 0, -1))
        ring_c.append((L+n*(PR*0.6), n))
    for k in range(nO):
        c, n = ring_c[k]; tng = (ring_c[(k+1) % nO][0]-ring_c[k-1][0]).normalized(); b2 = tng.cross(n).normalized(); n2 = b2.cross(tng).normalized()
        for j in range(NP):
            a_ = 2*math.pi*j/NP; V.append(c+(n2*math.cos(a_)+b2*math.sin(a_))*PR)
    FP = []
    for k in range(nO):
        for j in range(NP):
            i0 = base+k*NP+j; i1 = base+k*NP+(j+1) % NP; i2 = base+((k+1) % nO)*NP+(j+1) % NP; i3 = base+((k+1) % nO)*NP+j
            FP.append((i0, i1, i2, i3))
    me = bpy.data.meshes.new('CKPT_CeilPad_'+tag); me.from_pydata([tuple(p) for p in V], [], F+FP); me.update()
    me.materials.append(M_PAD); me.materials.append(M_PIPE)
    mi = [0]*len(F)+[1]*len(FP); me.polygons.foreach_set('material_index', mi)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index == 1])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(60))
    ob = bpy.data.objects.new('CKPT_CeilPad_'+tag, me); C_CK.objects.link(ob); ob['tag'] = TAG
    ob['detail'] = ("Padded ceiling (headliner) panel beside the overhead console, %s side (v0.61, the author: 'the padding looking material on the "
                    "sides'; photo ceiling_sunshade_visor): soft cushion %.0f mm, %.0f mm rounded edge, dark piping, from |BL| %.3f to %.0f mm "
                    "short of the window headers (room for the sun-visor rail), aft to STA %.3f - shape / sizes ESTIMATED"
                    % (tag, PAD_T*1000, PAD_R*1000, PAD_U0, RAIL_GAP*1000, PAD_Y1))
    HITS[tag] = len(V)
R['pad_verts'] = HITS
# ---- sun-visor rails: along the reveal top edges, RAIL_OFF up the wall, from |BL| RAIL_U0 over the windshield to STA RAIL_Y1
def rail_path(s):
    P = []
    # windshield part: points along the windshield edge line from RAIL_U0 to the corner, side-window part from the corner aft
    kc = isect(c_ws, d_ws, c_sw, d_sw)                                # header corner (reveal edges)
    n1 = max(2, int((kc.x-RAIL_U0)/0.02))
    for i in range(n1+1):
        u = RAIL_U0+(kc.x-0.030-RAIL_U0)*i/n1; P.append(Vector((u, y_on(c_ws, d_ws, u))))
    for i in range(1, 6):                                              # rounded corner
        t = i/6; a_ = Vector((kc.x-0.030, y_on(c_ws, d_ws, kc.x-0.030))); b_ = Vector((u_on(c_sw, d_sw, kc.y+0.040), kc.y+0.040))
        P.append(a_*(1-t)**2+kc*2*t*(1-t)+b_*t*t)
    n2 = max(2, int((RAIL_Y1-kc.y-0.040)/0.02))
    for i in range(n2+1):
        y = kc.y+0.040+(RAIL_Y1-kc.y-0.040)*i/n2; P.append(Vector((u_on(c_sw, d_sw, y), y)))
    out = []
    for p in P:
        # the reveal edge point is at the lining; walk RAIL_OFF up the wall: start from the edge line point, move inward in plan until the
        # lining hit is RAIL_OFF (3D) away from the edge point
        inw = n_ws if p.y < kc.y-0.01 else n_sw
        e0 = None
        for k0 in range(1, 12):                                        # first lining hit just inboard of the edge line
            e0, ne = up_hit(s*(p+inw*(0.002*k0)).x, (p+inw*(0.002*k0)).y)
            if e0 is not None: p = p+inw*(0.002*k0); break
        if e0 is None: continue
        best = None
        for k in range(1, 40):
            q = p+inw*(0.0015*k); L, n = up_hit(s*q.x, q.y)
            if L is None: continue
            if (L-e0).length >= RAIL_OFF: best = (L, n); break
        if best: out.append(best)
    return out
for s, tag in ((1, 'L'), (-1, 'R')):
    path = rail_path(s)
    if len(path) < 4: R['warn'].append('rail %s: path too short' % tag); continue
    # C-channel section in the local (w = across, d = out of the wall) frame: base plate + two lips
    SEC = [(-RAIL_W/2, 0.0), (RAIL_W/2, 0.0), (RAIL_W/2, RAIL_D), (RAIL_W/2-0.003, RAIL_D), (RAIL_W/2-0.003, 0.0025),
           (-RAIL_W/2+0.003, 0.0025), (-RAIL_W/2+0.003, RAIL_D), (-RAIL_W/2, RAIL_D)]
    V = []; F = []; m = len(SEC)
    for k, (L, n) in enumerate(path):
        tng = (path[min(k+1, len(path)-1)][0]-path[max(k-1, 0)][0]).normalized()
        w = tng.cross(n).normalized(); dd = n
        for (a_, b_) in SEC: V.append(L-dd*0.002+w*a_+dd*b_)
    for k in range(len(path)-1):
        for j in range(m): F.append((k*m+j, k*m+(j+1) % m, (k+1)*m+(j+1) % m, (k+1)*m+j))
    F.append(tuple(range(m))[::-1]); F.append(tuple(range((len(path)-1)*m, len(path)*m)))
    me = bpy.data.meshes.new('CKPT_VisorRail_'+tag); me.from_pydata([tuple(p) for p in V], [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(M_RAIL); me.set_sharp_from_angle(angle=math.radians(35))
    ob = bpy.data.objects.new('CKPT_VisorRail_'+tag, me); C_CK.objects.link(ob); ob['tag'] = TAG
    ob['detail'] = ("Sun-visor rail, %s side (v0.61, the author: 'the rails for the sun shade'; photos ceiling_sunshade_visor / ceiling_overhead_side): "
                    "black C-channel %.0f x %.0f mm on the header %.0f mm above the windshield reveal from |BL| %.3f, round the corner and "
                    "aft over the side window to STA %.3f - visor itself not modelled - ESTIMATED" % (tag, RAIL_W*1000, RAIL_D*1000,
                                                                                                       RAIL_OFF*1000, RAIL_U0, RAIL_Y1))
    R['rail_%s' % tag] = {'n': len(path), 'z': [round(min(p[0].z for p in path), 3), round(max(p[0].z for p in path), 3)]}
bpy.context.view_layer.update()
# ---- checks: overlaps with the overhead console, reveals, reading lights, compass
def tree(o):
    oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh()
    T_ = BVHTree.FromPolygons([oe.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return T_
X = {}
for tag in 'LR':
    for a in ('CKPT_CeilPad_'+tag, 'CKPT_VisorRail_'+tag):
        oa = bpy.data.objects.get(a)
        if oa is None: continue
        ta = tree(oa)
        for b in ('OH_Console', 'CKPT_Reveal_Windshield_'+tag, 'CKPT_Reveal_SideWin_'+tag, 'CKPT_Seal_Windshield_'+tag, 'CKPT_Seal_SideWin_'+tag,
                  'CKPT_ReadLt_'+tag, 'CKPT_StbyCompass', 'CKPT_Liner', 'CKPT_GSEar_'+tag):
            ob_ = bpy.data.objects.get(b)
            if ob_ is None or ob_.type != 'MESH': continue
            k = len(ta.overlap(tree(ob_)))
            if k: X[a.replace('CKPT_', '')+'|'+b.replace('CKPT_', '')] = k
R['overlaps'] = X; R['t'] = round(time.time()-T0, 1)
CEILPAD = R
result = R
