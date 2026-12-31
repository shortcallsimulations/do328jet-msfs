# DO328JET ext5 - small exterior items, batch 1 (doors). Shared by the review build and the apply job.
#   sign    v0.84 #13: CAB_SignExitService stood 67 mm OUTSIDE the skin above the RH service door (the 'rain sill' seen from outside)
#           -> moved onto the cabin liner just above the service-door opening, face turned to the liner normal.
#   bagarm  v0.84 #15: baggage-door hold-open arm parts poked 13-15 mm out of the door / skin with the door shut -> arm, door bracket
#           and jamb fitting moved 19 mm inboard together (pivot + bracket shift by the same vector, so the swing is unchanged; sweep of
#           -12..-30 mm: 19 mm = >= 4 mm inside the skin shut, least extra contact with the aft jamb when wide open);
#           service-door fitting (1 mm out) 4 mm inboard the same way.
#   gutters v0.84 #13 / photos 'Service door and gutter', 'Right side door', OE-LJR 'Left Side': drip rails above the RH service door
#           and the LH cargo door (thin lip on a base strip, tapered ends).
#   handles v0.84 #14 / #15: flush external handles on the service + cargo doors = the main door's recess + lever (ADAC / TMJ), placed
#           by the photos and transferred onto each door's own surface (height above the skin preserved per vertex).
#   hatch1R photo '1R door': flush pull-handle recess near the bottom of the RH forward exit (HATCH_TypeIII_R).
#   R4: handle copies keep only the recess + lever (main door's lock disc dropped).
#   R5: RH emergency lights 2LD / 4LD moved to the photo positions (the 'port' R4 added ahead of the service door was 4LD).
import bpy, bmesh, math, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
TAG = 'EXT5_ITEMS_R5'
def _dg(): return bpy.context.evaluated_depsgraph_get()
def bvh(names):
    V = []; P = []
    for n in names:
        o = bpy.data.objects[n]; ev = o.evaluated_get(_dg()); me = ev.to_mesh(); M = o.matrix_world
        b = len(V); V += [M @ v.co for v in me.vertices]; P += [[b+i for i in p.vertices] for p in me.polygons]
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)
def surf(tree, y, z, side, x_out=2.0):
    """outer surface point + outward normal at (STA y, WL z) on the given side (+1 LH, -1 RH): ray from outside toward the centre"""
    loc, n, i, d = tree.ray_cast(Vector((side*x_out, y, z)), Vector((-side, 0, 0)), 4.0)
    if loc is None: return None, None
    if n.x*side < 0: n = -n
    return loc, n.normalized()
def coll(name):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c
def mat(name, rgba=(0.5, 0.5, 0.5, 1), metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None: m = bpy.data.materials.new(name); m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough
    return m
def new_obj(name, V, F, mats, mi, coll_name, parent=None, sharp_deg=35.0, detail=''):
    old = bpy.data.objects.get(name)
    if old is not None:
        me_old = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if me_old.users == 0: bpy.data.meshes.remove(me_old)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    for m in mats: me.materials.append(m)
    for p, k in zip(me.polygons, mi): p.material_index = k
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp_deg))
    ob = bpy.data.objects.new(name, me); coll(coll_name).objects.link(ob)
    if parent is not None:
        ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob['tag'] = TAG; ob['detail'] = detail
    return ob

# ------------------------------------------------------------------------------------------------ sign
def fix_sign(r):
    o = bpy.data.objects['CAB_SignExitService']; me = o.data; M = o.matrix_world; Mi = M.inverted()
    W = [M @ v.co for v in me.vertices]
    xb = min(p.x for p in W); y0, y1 = min(p.y for p in W), max(p.y for p in W); z0, z1 = min(p.z for p in W), max(p.z for p in W)
    yc = 0.5*(y0+y1); hz = 0.5*(z1-z0); B0 = Vector((xb, yc, 0.5*(z0+z1)))
    tree = bvh(['CAB_Liner'])
    z = 3.06; E = N = None
    while z < 3.40:
        loc, n, i, d = tree.ray_cast(Vector((-0.30, yc, z)), Vector((-1, 0, 0)), 1.0)
        if loc is not None and loc.x > -0.95: E, N = loc, (n if n.x > 0 else -n); break
        z += 0.001
    if E is None: r['sign'] = 'liner edge not found'; return
    z_edge = z
    E, N = tree.ray_cast(Vector((-0.30, yc, z_edge+0.004)), Vector((-1, 0, 0)), 1.0)[:2]
    N = (N if N.x > 0 else -N).normalized(); T = Vector((-N.z, 0.0, N.x))
    if T.z < 0: T = -T
    gap = 0.012
    B1 = E + T*(gap+hz) + N*0.0006
    ey = Vector((0, 1, 0))
    for v, p in zip(me.vertices, W):
        d = p - B0
        v.co = Mi @ (B1 + N*d.x + ey*d.y + T*d.z)
    me.update()
    W2 = [M @ v.co for v in me.vertices]
    r['sign'] = {'liner_edge_wl': round(z_edge, 4), 'normal': [round(c, 3) for c in N], 'tilt_deg': round(math.degrees(math.atan2(N.z, N.x)), 1),
                 'bbox_new': [[round(min(p[i] for p in W2), 4) for i in range(3)], [round(max(p[i] for p in W2), 4) for i in range(3)]]}

# ------------------------------------------------------------------------------------------------ hold-open arms
def _shift_loc_x(o, dx):
    ad = o.animation_data; done = False
    if ad and ad.action:
        fcs = []
        try: fcs = list(ad.action.fcurves)
        except Exception:
            for layer in getattr(ad.action, 'layers', []):
                for strip in layer.strips:
                    for cb in strip.channelbags: fcs += list(cb.fcurves)
        for fc in fcs:
            if fc.data_path == 'location' and fc.array_index == 0:
                for k in fc.keyframe_points:
                    k.co[1] += dx; k.handle_left[1] += dx; k.handle_right[1] += dx
                fc.update(); done = True
    o.location.x += dx
    return done
def tuck_arms(r, dx_bag=-0.019, dx_svc=0.004):
    out = {}
    for names, dx in ((('DOOR_BaggageArm_L', 'DOOR_BaggageArmFitting_L', 'DOOR_BaggageArmBracket_L'), dx_bag),
                      (('DOOR_ServiceArm_R', 'DOOR_ServiceArmFitting_R', 'DOOR_ServiceArmBracket_R'), dx_svc)):
        for n in names:
            o = bpy.data.objects[n]
            # world-x shift: the bracket is a child of its door (door has no rotation) -> local x == world x
            out[n] = {'dx': dx, 'animated': _shift_loc_x(o, dx)}
    r['arms'] = out

# ------------------------------------------------------------------------------------------------ gutters
# cross-section (a = along the skin, + up, b = out of the skin), metres: base strip 11 mm on the skin, drip lip at the LOWER edge
GUT_PROF = [(0.006, -0.0005), (0.006, 0.0008), (-0.003, 0.0008), (-0.0045, 0.0045), (-0.0055, 0.0045), (-0.005, -0.0005)]
def gutter(name, side, y0, y1, wl, step=0.01, taper=0.018, detail=''):
    skin = bvh(['FUS_Fuselage'])
    n = max(2, int(round((y1-y0)/step)))
    rings = []; V = []
    for k in range(n+1):
        y = y0+(y1-y0)*k/n
        P, N = surf(skin, y, wl, side)
        if P is None: raise RuntimeError('gutter %s: no skin at %.3f' % (name, y))
        T = Vector((0.0, 0.0, 1.0)); T = (T - N*T.dot(N)).normalized()          # up along the skin
        e = min(1.0, (y-y0)/taper, (y1-y)/taper)                               # tapered ends (lip + strip height)
        rings.append(len(V))
        for a, b in GUT_PROF:
            bb = b if b < 0 else b*max(e, 0.12)
            V.append(P + T*a + N*bb)
    m = len(GUT_PROF); F = []
    for k in range(n):
        a0, a1 = rings[k], rings[k+1]
        for j in range(m):
            j2 = (j+1) % m; f = (a0+j, a0+j2, a1+j2, a1+j)
            F.append(f if side > 0 else f[::-1])
    F.append(tuple(range(rings[0], rings[0]+m))[::-1] if side > 0 else tuple(range(rings[0], rings[0]+m)))
    F.append(tuple(range(rings[-1], rings[-1]+m)) if side > 0 else tuple(range(rings[-1], rings[-1]+m))[::-1])
    mp = bpy.data.materials.get('M_Blockout')
    ob = new_obj(name, V, F, [mp], [0]*len(F), 'EXT_Details', None, 40.0, detail)
    # outward check (signed volume) -> flip if inside-out
    bm = bmesh.new(); bm.from_mesh(ob.data); vol = bm.calc_volume(signed=True)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces); bm.to_mesh(ob.data)
    bm.free(); ob.data.update()
    return {'verts': len(V), 'faces': len(F), 'len': round(y1-y0, 3), 'wl': wl}
def gutters(r):
    r['gutters'] = {
        'DET_RainGutter_SvcR': gutter('DET_RainGutter_SvcR', -1, 13.66, 14.41, 3.28, detail='Drip rail above the RH service door (photos N100UJ / OY-NCW: thin strip ~6 cm above the door top, from the aft edge to ~0.14 m past the forward edge). Section: 11 mm base strip + 4.5 mm drip lip at the lower edge, tapered ends - ESTIMATED'),
        'DET_RainGutter_BagL': gutter('DET_RainGutter_BagL', 1, 15.20, 16.45, 3.54, detail='Drip rail above the LH cargo door (OE-LJR Left Side: ~7 cm above the door top, ~0.13 m past the forward and ~0.18 m past the aft edge). Same section as the service-door rail - ESTIMATED')}

# ------------------------------------------------------------------------------------------------ handles (surface transfer)
def _frame(tree, y, z, side):
    S, N = surf(tree, y, z, side)
    ey = Vector((0, 1, 0)); ey = (ey - N*ey.dot(N)).normalized()
    ev = N.cross(ey)
    if ev.z < 0: ev = -ev
    return S, N, ey, ev
H_EXTRA = 0.0006      # lift the copied recess / lever 0.6 mm: the target door is curved differently, the skin showed through the dish
KEEP_R = 0.12        # R4/R5: copy only the islands whose centre is within 0.12 m of the recess centre HEIGHT (|w|; R4 used the radius and
                     # also dropped the recess end caps at u +-0.146) - the main door's 15 mm dark lock disc 0.24 m above its handle is NOT
                     # on the service / cargo doors (photos N100UJ, OY-NCW, D-BADC, OE-LJR: nothing above those handles)
def _islands(me):
    par = list(range(len(me.vertices)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for e in me.edges:
        a, b = f(e.vertices[0]), f(e.vertices[1])
        if a != b: par[a] = b
    return [f(i) for i in range(len(me.vertices))]
def transfer(src_objs, src_door, c0, side0, dst_door, c1, side1, suffix, detail, keep_r=KEEP_R):
    t0 = bvh([src_door]); t1 = bvh([dst_door])
    S0, N0, Y0, V0 = _frame(t0, c0[0], c0[1], side0); S1, N1, Y1, V1 = _frame(t1, c1[0], c1[1], side1)
    mirror = (side0 != side1)
    out = {}
    for sn in src_objs:
        so = bpy.data.objects[sn]; ev = so.evaluated_get(_dg()); me = ev.to_mesh(); M = so.matrix_world
        Vw = []; hmax = -1.0; hmin = 1.0
        for v in me.vertices:
            p = M @ v.co; d = p - S0; u = d.dot(Y0); w = d.dot(V0)
            q0 = S0 + Y0*u + V0*w
            loc, n, i, dd = t0.ray_cast(q0 + N0*0.05, -N0, 0.2)
            h = (p - loc).dot(N0) if loc is not None else d.dot(N0)
            q1 = S1 + Y1*u + V1*w
            loc1, n1, i1, dd1 = t1.ray_cast(q1 + N1*0.05, -N1, 0.2)
            base = loc1 if loc1 is not None else q1
            Vw.append(base + N1*(h + H_EXTRA)); hmax = max(hmax, h); hmin = min(hmin, h)
        # drop islands whose centre lies farther than keep_r from the recess centre (surface frame u / w)
        isl = _islands(me); acc = {}
        for i, v in enumerate(me.vertices):
            d = M @ v.co - S0; a = acc.setdefault(isl[i], [0.0, 0.0, 0]); a[0] += d.dot(Y0); a[1] += d.dot(V0); a[2] += 1
        keep = {k for k, (su, sw, n) in acc.items() if abs(sw/n) <= keep_r and abs(su/n) <= 0.30}
        dropped = sum(1 for i in range(len(isl)) if isl[i] not in keep)
        polys = [p for p in me.polygons if isl[p.vertices[0]] in keep]
        used = sorted({i for p in polys for i in p.vertices}); remap = {o: n for n, o in enumerate(used)}
        Vw = [Vw[i] for i in used]
        F = [[remap[i] for i in (list(p.vertices)[::-1] if mirror else list(p.vertices))] for p in polys]
        mi = [p.material_index for p in polys]
        mats = [bpy.data.materials.get(s.material.name) if s.material else None for s in so.material_slots]   # object slots (not the temp mesh)
        ev.to_mesh_clear()
        nm = sn.replace('DOOR_Main', 'DOOR_'+suffix).replace('_L', '') + ('_R' if side1 < 0 else '_L')
        nm = nm.replace('Handle', 'Handle').replace('__', '_')
        ob = new_obj(nm, Vw, F, mats, mi, 'EXT_Doors', bpy.data.objects[dst_door], 35.0, detail)
        out[nm] = {'verts': len(Vw), 'h_range_mm': [round(hmin*1000, 1), round(hmax*1000, 1)], 'dropped_verts': dropped}
    return out
def handles(r):
    src = ['DOOR_MainHandle_L', 'DOOR_MainHandleLever_L']
    c0 = (5.485, 2.170)              # main-door recess centre (STA, WL)
    r['handles'] = {}
    r['handles'].update(transfer(src, 'DOOR_Main_L', c0, 1, 'DOOR_Service_R', (14.170, 2.290), -1, 'Service',
        'External handle of the RH service door: recess + lever as the main door (lever with the pivot disc at the FORWARD end). Photos '
        'OY-NCW / N100UJ: lever 0.14-0.66 of the door width from the aft edge (~0.33 m), 2/3 of the height down (WL ~2.29). Rotation arrow / '
        'placards = decal. Static (no handle animation) - ESTIMATED'))
    r['handles'].update(transfer(src, 'DOOR_Main_L', c0, 1, 'DOOR_Baggage_L', (15.820, 2.290), 1, 'Baggage',
        'External handle of the LH cargo door: recess + lever as the main door (ring / pivot at the forward end). Photo D-BADC (ADAC, '
        'airliners.net 7134611): lever ~0.27 m, centre 0.52 of the width from the forward edge, 0.75 of the height down (WL ~2.29), red '
        'rotation arrow above it (decal); OE-LJR and N100UJ (door open) show the same handle. Static - ESTIMATED'))

# ------------------------------------------------------------------------------------------------ RH forward exit (1R) pull handle
def _rrect(w, h, rad, n=6):
    pts = []
    for cx, cy, a0 in ((w/2-rad, h/2-rad, 0), (-w/2+rad, h/2-rad, 90), (-w/2+rad, -h/2+rad, 180), (w/2-rad, -h/2+rad, 270)):
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((cx+rad*math.cos(a), cy+rad*math.sin(a)))
    return pts
def _plate(tree, S, N, Y, Vv, outline, h0, h1, mirror):
    """prism between heights h0..h1 above the surface over a 2-D outline (u along STA, w up); returns V, F (outward)"""
    V = []; F = []
    for hh in (h0, h1):
        for (u, w) in outline:
            q = S + Y*u + Vv*w
            loc, n, i, d = tree.ray_cast(q + N*0.05, -N, 0.2)
            V.append((loc if loc is not None else q) + N*hh)
    m = len(outline)
    top = list(range(m, 2*m)); bot = list(range(m))[::-1]
    F.append(top); F.append(bot)
    for j in range(m):
        j2 = (j+1) % m; F.append((j, j2, m+j2, m+j))
    if mirror: F = [f[::-1] for f in F]
    return V, F
def hatch_handle(r, name='HATCH_TypeIII_R', side=-1, c=(5.510, 2.410), w=0.200, h=0.075, key='hatch1R', detail=None):
    tree = bvh([name]); S, N, Y, Vv = _frame(tree, c[0], c[1], side)
    # u along +STA, w up; the frame's handedness flips on the RH side -> outlines are drawn the same, faces reversed
    mirror = side < 0
    md = mat('M_Recess'); mp = bpy.data.materials.get('M_Door'); mk = mat('M_Dark')
    V = []; F = []; MI = []
    def add(v, f, k):
        b = len(V); V.extend(v); F.extend([[b+i for i in ff] for ff in f]); MI.extend([k]*len(f))
    v, f = _plate(tree, S, N, Y, Vv, _rrect(w, h, 0.012), -0.0004, 0.0004, mirror); add(v, f, 0)          # dark recess outline
    v, f = _plate(tree, S, N, Y, Vv, _rrect(w-0.012, h-0.012, 0.007), -0.0003, 0.0008, mirror); add(v, f, 1)  # flush flap (door paint)
    slot = _rrect(0.55*w, 0.014*min(1.0, h/0.075), 0.006*min(1.0, h/0.075))
    v, f = _plate(tree, S, N, Y, Vv, [(u, ww-0.16*h) for (u, ww) in slot], 0.0002, 0.0011, mirror); add(v, f, 2)  # grip slot
    nm = name+'_ExtHandle'
    new_obj(nm, V, F, [md, mp, mk], MI, 'EXT_Doors', bpy.data.objects[name], 35.0, detail or
            'Flush external pull handle of the RH forward exit (photo "1R door": rounded recess ~0.20 x 0.08 m near the bottom, '
            '0.21-0.57 of the width from the aft edge, ~0.79 of the height down; OPEN arrow = decal). Outline / flap / grip slot - ESTIMATED')
    r[key] = {'name': nm, 'verts': len(V), 'centre': [round(x, 4) for x in S]}
def hatch3L_handle(r):
    hatch_handle(r, 'HATCH_TypeIII_L', 1, (11.884, 2.400), 0.100, 0.045, 'hatch3L',
                 'Flush external handle of the LH overwing exit (photo D-BADC: small recess near the bottom, 0.36 of the width from the '
                 'forward edge, ~0.80 of the height down, red OPEN arrow below it = decal). Size ~0.10 x 0.045 m - ESTIMATED')

# ------------------------------------------------------------------------------------------------ RH emergency lights 2LD / 4LD
EMERG = [  # (old centre STA, WL) -> (new centre STA, WL), RH side; LIGHT_Emergency islands (bezel 55 mm + lens 35 mm) within 0.05 m
    ((4.950, 2.320), (4.880, 2.480)),   # 2LD fwd of the RH exit: photos "1R door" 4.89/2.51, OY-NCW 4.82/2.44, N100UJ 4.92/2.48
    ((13.530, 2.320), (13.670, 2.310)), # 4LD fwd of the service door: OY-NCW 13.65/2.31, N100UJ 13.685/2.31
]
def move_emerg(r, name='LIGHT_Emergency'):
    """R5: the round light-ring / dark-centre fittings ahead of the RH exit and the RH service door ARE the external emergency lights
    2LD / 4LD (TMJ Lights Fig. 48; the model had them at 'plan order, LH height - INFERRED'). Moved to the photo positions on the RH
    skin, height above the skin kept per vertex. (R4's extra 'port' is dropped - it was 4LD.)"""
    o = bpy.data.objects[name]; me = o.data; M = o.matrix_world; Mi = M.inverted(); t = bvh(['FUS_Fuselage'])
    isl = _islands(me); cen = {}
    for v in me.vertices:
        p = M @ v.co; a = cen.setdefault(isl[v.index], [Vector((0, 0, 0)), 0]); a[0] += p; a[1] += 1
    cen = {k: a[0]/a[1] for k, a in cen.items()}
    out = []
    for (c0, c1) in EMERG:
        keys = {k for k, c in cen.items() if c.x < 0 and math.hypot(c.y-c0[0], c.z-c0[1]) < 0.05}
        S0, N0, Y0, V0 = _frame(t, c0[0], c0[1], -1); S1, N1, Y1, V1 = _frame(t, c1[0], c1[1], -1)
        n = 0
        for v in me.vertices:
            if isl[v.index] not in keys: continue
            p = M @ v.co; d = p - S0; u = d.dot(Y0); w = d.dot(V0)
            loc = t.ray_cast(S0 + Y0*u + V0*w + N0*0.05, -N0, 0.2)[0]
            h = (p - loc).dot(N0) if loc is not None else d.dot(N0)
            q1 = S1 + Y1*u + V1*w; loc1 = t.ray_cast(q1 + N1*0.05, -N1, 0.2)[0]
            v.co = Mi @ ((loc1 if loc1 is not None else q1) + N1*h); n += 1
        out.append({'from': list(c0), 'to': list(c1), 'islands': len(keys), 'verts': n})
    me.update()
    o['detail'] = str(o.get('detail', '')) + ' | ext5 R5: RH 2LD moved to STA 4.88 / WL 2.48 and 4LD to 13.67 / 2.31 from the RH photos (1R door, OY-NCW, N100UJ)'
    r['emerg'] = out

ITEMS = {'sign': fix_sign, 'arms': tuck_arms, 'gutters': gutters, 'handles': handles, 'hatch1R': hatch_handle, 'hatch3L': hatch3L_handle,
         'emerg': move_emerg}
def run(args=None):
    args = args or {}; r = {'tag': TAG, 'frame': bpy.context.scene.frame_current}
    if bpy.context.scene.frame_current != 0: bpy.context.scene.frame_set(0)
    for k in args.get('items', list(ITEMS)):
        ITEMS[k](r)
    return r

# ------------------------------------------------------------------------------------------------ checks (review + apply)
def _outside_count(names, shell, side):
    t = bvh(shell); out = {}
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None: continue
        ev = o.evaluated_get(_dg()); me = ev.to_mesh(); M = o.matrix_world; k = 0; worst = 0.0
        for v in me.vertices:
            p = M @ v.co; d = Vector((side, 0, 0))
            loc, nn, i, dist = t.ray_cast(p + d*0.0001, d, 1.0)
            if loc is None:
                k += 1
                b = t.ray_cast(p, -d, 0.3)[0]
                if b is not None: worst = max(worst, (p-b).length)
        nv = len(me.vertices); ev.to_mesh_clear(); out[n] = {'outside': k, 'n': nv, 'max_mm': round(worst*1000, 1)}
    return out
def _overlaps(parts, env, frames):
    sc = bpy.context.scene; f0 = sc.frame_current; res = {}
    for f in frames:
        sc.frame_set(f); te = bvh(env); row = {}
        for n in parts:
            if bpy.data.objects.get(n) is None: continue
            row[n] = len(bvh([n]).overlap(te))
        res[f] = row
    sc.frame_set(f0); return res
def check(args=None):
    args = args or {}; c = {}
    bpy.context.scene.frame_set(0)
    c['sign_outside'] = _outside_count(['CAB_SignExitService'], ['FUS_Fuselage', 'DOOR_Service_R'], -1)
    c['bag_outside'] = _outside_count(['DOOR_BaggageArm_L', 'DOOR_BaggageArmFitting_L', 'DOOR_BaggageArmBracket_L'], ['FUS_Fuselage', 'DOOR_Baggage_L'], 1)
    c['svc_outside'] = _outside_count(['DOOR_ServiceArm_R', 'DOOR_ServiceArmFitting_R', 'DOOR_ServiceArmBracket_R'], ['FUS_Fuselage', 'DOOR_Service_R'], -1)
    fr = args.get('frames', [0, 6, 12, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    c['bag_overlap'] = _overlaps(['DOOR_BaggageArm_L', 'DOOR_BaggageArmFitting_L', 'DOOR_BaggageArmBracket_L'],
                                 ['FUS_Fuselage', 'DOOR_Baggage_L', 'DOOR_BaggageLiner_L', 'BAG_Jamb', 'BAG_Walls', 'BAG_Lining'], fr)
    c['svc_overlap'] = _overlaps(['DOOR_ServiceArm_R', 'DOOR_ServiceArmFitting_R', 'DOOR_ServiceArmBracket_R'],
                                 ['FUS_Fuselage', 'DOOR_Service_R', 'DOOR_Service_R_Lining', 'CAB_Galley', 'CAB_GalleyFittings', 'CAB_Liner'], fr)
    for n in ('DOOR_ServiceHandle_R', 'DOOR_ServiceHandleLever_R', 'DOOR_BaggageHandle_L', 'DOOR_BaggageHandleLever_L', 'HATCH_TypeIII_R_ExtHandle', 'HATCH_TypeIII_L_ExtHandle'):
        o = bpy.data.objects.get(n)
        if o: c.setdefault('new_parts', {})[n] = {'parent': o.parent.name if o.parent else None, 'verts': len(o.data.vertices)}
    return c
def run_and_check(args=None):
    r = run(args); r['check'] = check(args); return r
