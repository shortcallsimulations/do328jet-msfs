# DO328JET v0.73 - engine / nacelle detail pass (pipeline step 16a).
# the author: "start the engines with as much detail as possible.  Use all references" (+ 4 photos: Advanced Air front / hangar, Delta
# Connection in flight, ACA Delta Connection).  Other references used (reference only - nothing from them goes into the package):
# AirlineGeeks Advanced Air close-up ('cowling and engine.webp'), museum fan photo ('n1 fan.jpg'), BA in-flight / cabin views
# ('cowling in flight.jpg', 'rh engine wing view.jpg').
# The PW306B / nacelle geometry itself (v11.x) already matches the photos (lip, 22-blade fan, probes, 12-lobe mixer); this pass:
# A  PBR material values (viewport diffuse / metallic / roughness = what msfs_export writes; every material was metallic 0 / rough 0.4):
#      M_LipMetal  mirror-polished inlet lip (every in-service photo)      M_FanBlade  near-black titanium blades (the author: black)
#      M_Spinner   grey satin paint (the author: grey; AirlineGeeks)            M_Ti        dark hub metal
#      M_DuctLiner grey matte acoustic liner                               M_Abradable tan / cream rub strip around the blade tips
#      M_HotMetal  heat-tinted exhaust metal                               new M_LipFast (fastener heads), M_DuctStrap (splice strap)
# B  ENG_FanStatic_<s>: M_Abradable sat on the fan case's OUTER skin (never visible) - moved to the inner gas-path faces over the blade
#    tips (y 7.728-7.866) -> the tan ring round the fan seen in the museum / AirlineGeeks / Advanced Air photos.
# C  NAC_InletFast_<s> (child of NAC_InletCowl_<s>):
#    C1 rivet row on the polished lip 15 mm ahead of its aft edge (AirlineGeeks, BA in-flight): 128, pitch ~30 mm (BA view, ESTIMATED)
#    C2 rivet row on the inner lip / inner-barrel joint (museum photo): 112, pitch ~21 mm (measured from the photo, ESTIMATED)
#    C3 inner-barrel splice strap at 12 o'clock, 55 mm wide, two fastener rows (museum photo).  No photo shows the 6 o'clock area
#       clearly, so no second strap is modelled.
# D  spinner nose bolt: the rounded-square block becomes a round bolt head on a bright washer (AirlineGeeks close-up), in ENG_Fan_<s>
#    so it turns with the fan.
# E  inlet louvres (3 rows of 5 separate slots at -69 / -60 / -51 deg = lower outboard on L, lower inboard on R - the R nacelle is a
#    translated copy, matching the BA cabin photos of both sides): each row becomes one stadium-shaped recess with 4 louvre slats
#    (= 5 openings), as in the AirlineGeeks close-up; NAC_InletLouvre_<s> (child of NAC_InletCowl_<s>).  Row angles unchanged; the
#    grilles are longer and further aft than the old slot rows (BA cabin photo, see LOUV).
# F  inlet / fan-cowl joint: the outer 35 mm of the primer end faces seen through the gap -> M_Dark (photos: dark seam line).
# Re-runnable: rebuilt objects are killed first, the bolt zone / louvre zone / abradable faces are re-derived from geometry.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ZC = 2.90
SIDES = {'L': 3.556, 'R': -3.556}
MATS = {'M_LipMetal': ((0.91, 0.92, 0.93, 1.0), 1.0, 0.07),
        'M_FanBlade': ((0.075, 0.078, 0.082, 1.0), 0.60, 0.35),
        'M_Spinner': ((0.24, 0.245, 0.25, 1.0), 0.0, 0.42),
        'M_Ti': ((0.16, 0.165, 0.17, 1.0), 0.75, 0.40),
        'M_DuctLiner': ((0.20, 0.205, 0.21, 1.0), 0.0, 0.75),
        'M_Abradable': ((0.43, 0.38, 0.17, 1.0), 0.0, 0.85),
        'M_HotMetal': ((0.24, 0.22, 0.20, 1.0), 0.65, 0.50),
        'M_LipFast': ((0.62, 0.63, 0.65, 1.0), 1.0, 0.30),
        'M_DuctStrap': ((0.13, 0.135, 0.14, 1.0), 0.20, 0.60)}
LIP = dict(n=128, dy=-0.015, r=0.0030, h=0.0009)                 # C1
JNT = dict(n=112, dy=0.008, r=0.0028, h=0.0008)                  # C2
STRAP = dict(a=90.0, w=0.055, t=0.0015, y_end=7.672, row_v=0.018, pitch=0.025, r=0.0024, h=0.0007)
# grille: 33 % -> 80 % of the painted inlet cowl between the lip edge (7.345) and the joint (7.68) as in the BA cabin photo of the RH
# engine (the v11 slots sat at 25 -> 70 %), length / width ~4.25 (AirlineGeeks); 4 slats -> 5 equal openings
LOUV = dict(rows=(-69.0, -60.0, -51.0), yc=7.535, L=0.157, w=0.037, chord=0.006)
_o = (LOUV['L']-4*LOUV['chord'])/5.0
LOUV['slats'] = tuple(-0.5*LOUV['L']+(k+1)*_o+(k+0.5)*LOUV['chord'] for k in range(4))
R = {'warn': []}

def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def obvh(o):
    mw = o.matrix_world; me = o.data
    V = [mw @ v.co for v in me.vertices]
    T = BVHTree.FromPolygons(V, [tuple(p.vertices) for p in me.polygons])
    M = [(o.material_slots[p.material_index].material.name if o.material_slots[p.material_index].material else '') for p in me.polygons]
    return T, M
def rdir(a): return Vector((math.cos(a), 0.0, math.sin(a)))
def hit_out(T, xc, y, a):
    d = rdir(a); return T.ray_cast(Vector((xc, y, ZC))+d*1.3, -d, 1.2)
def hit_in(T, xc, y, a):
    d = rdir(a); return T.ray_cast(Vector((xc, y, ZC))+d*0.05, d, 0.6)
def surf(T, xc, y, a, outer):
    h = (hit_out if outer else hit_in)(T, xc, y, a)
    if h[0] is None: return None, None
    d = rdir(a); n = Vector(h[1]).normalized()
    if (n.dot(d) > 0) != outer: n = -n
    return Vector(h[0]), n
def edge_y(T, M, xc, a, outer, y0, y1, matA):
    fn = hit_out if outer else hit_in
    ha = fn(T, xc, y0, a); hb = fn(T, xc, y1, a)
    if ha[0] is None or hb[0] is None or M[ha[2]] != matA or M[hb[2]] == matA: return None
    lo, hi = y0, y1
    for _ in range(24):
        m = 0.5*(lo+hi); h = fn(T, xc, m, a)
        if h[0] is not None and M[h[2]] == matA: lo = m
        else: hi = m
    return 0.5*(lo+hi)
def newell(P):
    n = Vector((0, 0, 0))
    for i in range(len(P)):
        a = P[i]; b = P[(i+1) % len(P)]
        n.x += (a.y-b.y)*(a.z+b.z); n.y += (a.z-b.z)*(a.x+b.x); n.z += (a.x-b.x)*(a.y+b.y)
    return n
class Acc:
    def __init__(s): s.V = []; s.F = []; s.MI = []; s.closed = []
    def v(s, p): s.V.append(tuple(p)); return len(s.V)-1
    def f(s, idx, mi, ref=None, closed=False):
        idx = tuple(idx)
        if ref is not None and newell([Vector(s.V[i]) for i in idx]).dot(ref) < 0: idx = tuple(reversed(idx))
        s.F.append(idx); s.MI.append(mi)
        if closed: s.closed.append(len(s.F)-1)
    def rivet(s, c, up, r, h, mi, n=8, sink=0.0004):
        up = up.normalized(); a = up.orthogonal().normalized(); b = up.cross(a); base = c-up*sink
        ring = [s.v(base+(a*math.cos(2*math.pi*k/n)+b*math.sin(2*math.pi*k/n))*r) for k in range(n)]
        ap = s.v(c+up*h)
        for k in range(n): s.f((ring[k], ring[(k+1) % n], ap), mi)        # CCW about up -> faces point out / up
    def loft_closed(s, rings, mi):
        """rings: list of equal-length closed point loops -> tube with end caps (closed solid, normals by recalc)"""
        n = len(rings[0]); ids = [[s.v(p) for p in r] for r in rings]
        for i in range(len(ids)-1):
            for k in range(n): s.f((ids[i][k], ids[i][(k+1) % n], ids[i+1][(k+1) % n], ids[i+1][k]), mi, closed=True)
        s.f(ids[0], mi, closed=True); s.f(ids[-1], mi, closed=True)
def make_obj(name, A, mats, parent):
    kill(name)
    P = bpy.data.objects[parent]
    me = bpy.data.meshes.new(name); me.from_pydata(A.V, [], A.F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    for f, mi in zip(bm.faces, A.MI): f.material_index = mi
    if A.closed: bmesh.ops.recalc_face_normals(bm, faces=[bm.faces[i] for i in A.closed])
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big: bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(50))
    for m in mats: me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me); P.users_collection[0].objects.link(ob)
    ob.parent = P; ob.matrix_parent_inverse = P.matrix_world.inverted()
    return ob

# ------------------------------------------------------------------------------------------------ A materials
R['old'] = {}
for mn, (dc, met, rough) in MATS.items():
    m = bpy.data.materials.get(mn)
    if m is None:
        m = bpy.data.materials.new(mn); m.use_nodes = True
    else:
        R['old'][mn] = [[round(x, 3) for x in m.diffuse_color], round(m.metallic, 3), round(m.roughness, 3)]
    m.diffuse_color = dc; m.metallic = met; m.roughness = rough
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None
    if b:                                       # keep the node preview in step (the exporter reads the viewport values)
        if not b.inputs['Base Color'].is_linked: b.inputs['Base Color'].default_value = dc
        if not b.inputs['Metallic'].is_linked: b.inputs['Metallic'].default_value = met
        if not b.inputs['Roughness'].is_linked: b.inputs['Roughness'].default_value = rough

for s, xc in SIDES.items():
    RS = R[s] = {}
    # -------------------------------------------------------------------------------------------- B abradable on the gas-path side
    o = bpy.data.objects['ENG_FanStatic_'+s]; me = o.data; mw = o.matrix_world
    names = [sl.material.name for sl in o.material_slots]; iA = names.index('M_Abradable'); iD = names.index('M_DuctLiner')
    nin = nout = 0
    for p in me.polygons:
        if p.material_index not in (iA, iD): continue
        c = mw @ p.center; dx, dz = c.x-xc, c.z-ZC; r = math.hypot(dx, dz)
        nr = (mw.to_3x3() @ p.normal).normalized().dot(Vector((dx, 0, dz)).normalized())
        if 7.727 < c.y < 7.866 and abs(r-0.396) < 0.004 and nr < -0.8:
            if p.material_index != iA: p.material_index = iA; nin += 1
        elif p.material_index == iA and nr > 0.8:
            p.material_index = iD; nout += 1
    RS['abradable_in'] = nin; RS['abradable_out'] = nout
    # -------------------------------------------------------------------------------------------- C fasteners + strap
    ic = bpy.data.objects['NAC_InletCowl_'+s]; T, M = obvh(ic)
    A = Acc(); mLF, mST = 0, 1
    ys = []
    for k in range(LIP['n']):
        a = 2*math.pi*(k+0.5)/LIP['n']
        ye = edge_y(T, M, xc, a, True, 7.25, 7.46, 'M_LipMetal')
        if ye is None: R['warn'].append('%s lip edge miss %d' % (s, k)); continue
        p, n = surf(T, xc, ye+LIP['dy'], a, True)
        if p is None: continue
        ys.append(ye); A.rivet(p, n, LIP['r'], LIP['h'], mLF)
    RS['lip_edge_y'] = [round(min(ys), 4), round(max(ys), 4), len(ys)] if ys else None
    yj = []
    for k in range(JNT['n']):
        a = 2*math.pi*(k+0.5)/JNT['n']
        ye = edge_y(T, M, xc, a, False, 7.19, 7.28, 'M_LipMetal')
        if ye is None: R['warn'].append('%s joint edge miss %d' % (s, k)); continue
        p, n = surf(T, xc, ye+JNT['dy'], a, False)
        if p is None: continue
        yj.append(ye); A.rivet(p, n, JNT['r'], JNT['h'], mLF)
    RS['joint_y'] = [round(min(yj), 4), round(max(yj), 4), len(yj)] if yj else None
    # C3 splice strap at 12 o'clock (inner barrel): closed loft of a chamfered flat profile along y
    a0 = math.radians(STRAP['a']); y_s = edge_y(T, M, xc, a0, False, 7.19, 7.28, 'M_LipMetal') + 0.004; y_e = STRAP['y_end']
    p0, _ = surf(T, xc, 0.5*(y_s+y_e), a0, False); r_in = (p0-Vector((xc, p0.y, ZC))).length
    hw = 0.5*STRAP['w']; t = STRAP['t']
    prof = [(-hw, -0.0005), (hw, -0.0005), (hw, 0.0003), (hw-0.003, t), (-hw+0.003, t), (-hw, 0.0003)]   # (arc v, height inward)
    rings = []
    NY = 14
    for i in range(NY+1):
        y = y_s+(y_e-y_s)*i/NY; ring = []
        for v, hgt in prof:
            p, n = surf(T, xc, y, a0+v/r_in, False); ring.append(p+n*hgt)
        rings.append(ring)
    A.loft_closed(rings, mST)
    nsr = 0; y = y_s+0.012
    while y <= y_e-0.010:
        for v in (-STRAP['row_v'], STRAP['row_v']):
            p, n = surf(T, xc, y, a0+v/r_in, False); A.rivet(p+n*t, n, STRAP['r'], STRAP['h'], mLF); nsr += 1
        y += STRAP['pitch']
    RS['strap'] = dict(y=[round(y_s, 4), y_e], r_in=round(r_in, 4), rivets=nsr)
    ob = make_obj('NAC_InletFast_'+s, A, ['M_LipFast', 'M_DuctStrap'], 'NAC_InletCowl_'+s)
    RS['fast_tris'] = sum(len(p.vertices)-2 for p in ob.data.polygons)
    # -------------------------------------------------------------------------------------------- E louvres
    det = bpy.data.objects['NAC_InletDetails_'+s]; dmw = det.matrix_world
    bm = bmesh.new(); bm.from_mesh(det.data); bm.faces.ensure_lookup_table()
    dn = [sl.material.name for sl in det.material_slots]
    seen = set(); kill_f = []; nisl = 0
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); comp = []
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for hh in e.link_faces:
                    if hh.index not in seen: seen.add(hh.index); st.append(hh)
        P = [dmw @ v.co for v in {v for g in comp for v in g.verts}]
        an = [math.degrees(math.atan2(q.z-ZC, q.x-xc)) for q in P]
        mats = {dn[g.material_index] for g in comp}
        if (min(an) > -71.5 and max(an) < -48.5 and min(q.y for q in P) > 7.41 and max(q.y for q in P) < 7.59
                and mats <= {'M_NacPaint', 'M_Dark'} and len(comp) in (384, 10)):
            kill_f += comp; nisl += 1
    if kill_f: bmesh.ops.delete(bm, geom=kill_f, context='FACES')
    bm.to_mesh(det.data); bm.free(); det.data.update()
    RS['louvre_islands_removed'] = nisl
    A = Acc(); mP, mDk = 0, 1
    L, w = LOUV['L'], LOUV['w']; rr = 0.5*w; uc = 0.5*L-rr
    def vmax(u):
        e = abs(u)-uc
        return rr if e <= 0 else math.sqrt(max(rr*rr-e*e, 0.0))
    for adeg in LOUV['rows']:
        a = math.radians(adeg); yc = LOUV['yc']
        pc, ncen = surf(T, xc, yc, a, True); rc = (pc-Vector((xc, pc.y, ZC))).length
        def S(u, v, hgt):
            p, n = surf(T, xc, yc+u, a+v/rc, True); return p+n*hgt
        # boundary (CCW in u,v): aft end then fwd end; outward uv normals
        B = []
        for i in range(17):
            ph = -0.5*math.pi+math.pi*i/16; B.append(((uc+rr*math.cos(ph), rr*math.sin(ph)), (math.cos(ph), math.sin(ph))))
        for i in range(17):
            ph = 0.5*math.pi+math.pi*i/16; B.append(((-uc+rr*math.cos(ph), rr*math.sin(ph)), (math.cos(ph), math.sin(ph))))
        nb = len(B)
        rim_top = [A.v(S(u, v, 0.0010)) for (u, v), _ in B]
        rim_low = [A.v(S(u, v, 0.00015)) for (u, v), _ in B]
        rim_out = [A.v(S(u+nu*0.003, v+nv*0.003, -0.0003)) for (u, v), (nu, nv) in B]
        for i in range(nb):
            j = (i+1) % nb
            A.f((rim_top[i], rim_top[j], rim_out[j], rim_out[i]), mP, ref=ncen)
            fc = (Vector(A.V[rim_top[i]])+Vector(A.V[rim_low[j]]))*0.5
            A.f((rim_top[i], rim_low[i], rim_low[j], rim_top[j]), mDk, ref=pc-fc)
        # recess floor (dark), slightly under the rim's inner edge
        NU = 24; rows = []
        for i in range(NU+1):
            u = -0.5*L+0.0004+(L-0.0008)*i/NU; vm = vmax(u)+0.0004
            rows.append([A.v(S(u, vm*c, 0.00035)) for c in (-1.0, -0.5, 0.0, 0.5, 1.0)])
        for i in range(NU):
            for c in range(4):
                A.f((rows[i][c], rows[i][c+1], rows[i+1][c+1], rows[i+1][c]), mDk, ref=ncen)
        # slats: inclined boxes across the width (front edge low, aft edge raised - open aft)
        hc = 0.5*LOUV['chord']
        for us in LOUV['slats']:
            vm = vmax(us)-0.0002; rings = []
            for k in range(6):
                v = -vm+2*vm*k/5
                rings.append([S(us-hc, v, 0.00020), S(us+hc, v, 0.00070), S(us+hc, v, 0.00150), S(us-hc, v, 0.00090)])
            A.loft_closed(rings, mP)
    ob = make_obj('NAC_InletLouvre_'+s, A, ['M_NacPaint', 'M_Dark'], 'NAC_InletCowl_'+s)
    RS['louvre_tris'] = sum(len(p.vertices)-2 for p in ob.data.polygons)
    # -------------------------------------------------------------------------------------------- D spinner nose bolt
    fo = bpy.data.objects['ENG_Fan_'+s]; fme = fo.data
    if 'M_LipFast' not in [sl.material.name for sl in fo.material_slots]: fme.materials.append(bpy.data.materials['M_LipFast'])
    fn = [sl.material.name for sl in fo.material_slots]; iDk = fn.index('M_Dark'); iLF = fn.index('M_LipFast')
    bm = bmesh.new(); bm.from_mesh(fme); bm.faces.ensure_lookup_table()
    dead = [f for f in bm.faces if f.material_index in (iDk, iLF) and all(v.co.y < -0.185 and math.hypot(v.co.x, v.co.z) < 0.02 for v in f.verts)]
    RS['bolt_faces_removed'] = len(dead)
    if dead: bmesh.ops.delete(bm, geom=dead, context='FACES')
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    FT = BVHTree.FromBMesh(bm)
    def ysp(r, t):
        h = FT.ray_cast(Vector((r*math.cos(t), -0.40, r*math.sin(t))), Vector((0, 1, 0)), 0.5)
        return h[0].y if h[0] is not None else None
    y0 = ysp(0.0005, 0.0)
    if y0 is None or abs(y0+0.201) > 0.004: R['warn'].append('%s spinner tip y %s' % (s, y0))
    newf = []
    def ring_loft(profile, n, mi):
        # profile: [(r, y)] closed loop in the (r, y) half-plane, revolved n times -> closed solid
        ids = [[bm.verts.new((r*math.cos(2*math.pi*k/n), y, r*math.sin(2*math.pi*k/n))) for k in range(n)] for r, y in profile]
        m = len(ids)
        for i in range(m):
            j = (i+1) % m
            for k in range(n):
                q = [ids[i][k], ids[i][(k+1) % n], ids[j][(k+1) % n], ids[j][k]]
                if q[0] is q[3] or len({id(x) for x in q}) < 3: continue
                f = bm.faces.new(q); f.material_index = mi; newf.append(f)
    yw_o = ysp(0.0150, 0.0); yw_i = ysp(0.0078, 0.0)
    ring_loft([(0.0150, yw_o+0.0003), (0.0144, yw_o-0.0012), (0.0082, yw_i-0.0015), (0.0078, yw_i+0.0003)], 32, iLF)   # washer
    # bolt head: closed revolved profile with a centre cap (top / bottom fans)
    nb_ = 20; yb = y0+0.0010; prof = [(0.0070, yb), (0.0070, y0-0.0040), (0.0058, y0-0.0052), (0.0030, y0-0.0058)]
    rings_ = [[bm.verts.new((r*math.cos(2*math.pi*k/nb_), y, r*math.sin(2*math.pi*k/nb_))) for k in range(nb_)] for r, y in prof]
    for i in range(len(rings_)-1):
        for k in range(nb_):
            f = bm.faces.new((rings_[i][k], rings_[i][(k+1) % nb_], rings_[i+1][(k+1) % nb_], rings_[i+1][k])); f.material_index = iDk; newf.append(f)
    ct = bm.verts.new((0.0, y0-0.0060, 0.0)); cb = bm.verts.new((0.0, yb, 0.0))
    for k in range(nb_):
        f = bm.faces.new((rings_[-1][k], rings_[-1][(k+1) % nb_], ct)); f.material_index = iDk; newf.append(f)
        f = bm.faces.new((rings_[0][(k+1) % nb_], rings_[0][k], cb)); f.material_index = iDk; newf.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=newf)
    for f in newf: f.smooth = True
    for e in {e for f in newf for e in f.edges}:                  # crisp washer / bolt-head corners (smooth across them looked lumpy)
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(35): e.smooth = False
    bm.to_mesh(fme); bm.free(); fme.update()
    RS['bolt'] = dict(tip_y_local=round(y0, 4) if y0 else None, new_faces=len(newf))
    # -------------------------------------------------------------------------------------------- F inlet / fan-cowl seam
    # The inlet cowl's slanted aft end face and the cowl doors' / apron's front faces are primer (green); through the few-mm joint
    # gap they showed as a light green line round the nacelle, where every photo shows a dark seam.  Their outer 35 mm -> M_Dark
    # (the inner flange stays primer for the open-cowl view).
    nF = {}
    for on, ysk in (('NAC_InletCowl_', 7.660), ('NAC_CowlDoorL_', 7.700), ('NAC_CowlDoorR_', 7.700), ('NAC_Apron_', 7.700)):
        o = bpy.data.objects[on+s]; me = o.data; mw = o.matrix_world; q = mw.to_3x3()
        if 'M_Dark' not in [sl.material.name for sl in o.material_slots]: me.materials.append(bpy.data.materials['M_Dark'])
        sn = [sl.material.name for sl in o.material_slots]; iP = sn.index('M_Primer'); iK = sn.index('M_Dark')
        TT, _ = obvh(o); cnt = 0
        for p in me.polygons:
            if p.material_index != iP: continue
            c = mw @ p.center
            if not (7.655 < c.y < 7.690): continue
            a = math.atan2(c.z-ZC, c.x-xc); r = math.hypot(c.x-xc, c.z-ZC)
            h = hit_out(TT, xc, ysk, a)
            if h[0] is None: continue
            rs = math.hypot(h[0].x-xc, h[0].z-ZC)
            if r > rs-0.035: p.material_index = iK; cnt += 1
        nF[on] = cnt
    RS['seam_dark'] = nF
# ------------------------------------------------------------------------------------------------ checks
for s in SIDES:
    for n in ('NAC_InletFast_', 'NAC_InletLouvre_'):
        o = bpy.data.objects[n+s]
        R[s][n+'parent'] = o.parent.name; R[s][n+'coll'] = [c.name for c in o.users_collection]
R['warn'] = R['warn'][:20]
result = R
