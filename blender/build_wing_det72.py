# DO328JET v0.72 - wing details (pipeline step 15f, after the wing / spoiler builders and build_tail_det71.py).
# the author: "go for the wings. As high detail as possible again, use the TMJ documents for pictures of the ground and roll spoilers
# deployed. Model the wingtip lights and lenses."  References: TMJ Flight Controls 8.2-8.4 (ground spoiler panels "hinge mounted
# on five brackets attached to the wing rear spar", 69.6 deg; Fig. 49 roll spoiler deployed; Fig. 57 ground spoiler actuator +
# section B: actuator from the rear-spar bottom up to a connection point on the panel, extend line = deploy), TMJ Structures
# 5.2.3/5.2.4 (gooseneck hinges on the rear spar; "the upper parts of the trailing edge sections 1, 2 and 3 have cut outs for the
# bearing arms of the ground and roll spoilers"; special profiles reduce the gaps to the flaps; Fig. 22 roll spoiler deployed),
# TMJ Lights (dual nav light + strobe in one wingtip housing); photos: Graeme Molineux wingtip set, HNA B-3961 tip,
# 'wingtip light static wick.png'.  Reference photos are reference only (never packaged).
#   Spoilers (WING_SpoilerGndIn / GndOut / Roll _<s>):
#     - A1 re-pivot: hinge axis moved from the top LE corner to mid-thickness of the LE, 6 mm aft of the LE face (gooseneck
#       axis inside the panel nose).  Geometry unchanged, object origin moved (export hinge_clip rotates about it).  Idempotent:
#       o['pivot72'] holds the applied offset and is undone before a re-run.  At full deflection the nose tucks under the fixed
#       skin (top LE corner ~1 cm forward of the recess wall) - hidden, as on the aircraft.
#     - A2 gooseneck hinges: WING_SplHingeFix_<s> (fixed, primer) = bearing arms rising through cut-outs in the recess floor
#       (CUTW_SplPockets_<s> boolean 'SplPockets' on WING_Main, primer walls) to a boss on the axis; WING_SplHinge_<p>_<s> (child)
#       = fork lugs + bolt + hex heads in a notch in the panel nose (CUT_SplSlot_<p>_<s>, boolean 'HingeSlot' on the panel).
#       5 / 5 / 4 per panel (TMJ: five brackets per ground spoiler; roll 4 - ESTIMATED), even spacing ESTIMATED.
#     - A3 seals: WING_SplSeal_<p>_<s> (child) rubber 'special profile' strip under the panel TE.
#     - A4 ground spoiler actuators (one per panel, TMJ Fig. 57 at ~rib 5-6 / ~rib 11-12 -> BL 1.90 / 4.10 ESTIMATED):
#       WING_SplHorn_<p>_<s> (child: connection fitting below the axis), WING_SplActBarrel_<p>_<s> + WING_SplActRod_<p>_<s>
#       keyframed (actions 'spoilers_gnd_<s>_<obj>', frames 0-100 = 0-69.6 deg, same law as the export hinge_clip; actuator
#       extends to deploy).  Barrel inside the wing box; horn + rod show in a pocket in the recess floor when deployed.
#   B wingtip lights: LIGHT_WingTip_<s> rebuilt - black housing at the tip's trailing corner, red (LH) / green (RH) nav dome with
#     chrome bezel facing forward-outboard, clear strobe capsule (flash tube + reflector) pointing outboard-aft, screws.
#     Sizes ESTIMATED from the photos (static wick for scale) +-5 mm.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
vl = bpy.context.view_layer; sc = bpy.context.scene
PANELS = {'GndIn': dict(n=5, act_bl=1.90, clip='spoilers_gnd_', deg=69.6),
          'GndOut': dict(n=5, act_bl=4.10, clip='spoilers_gnd_', deg=69.6),
          'Roll': dict(n=4, act_bl=None, clip='spoiler_roll_', deg=68.0)}
PIV_DY = 0.006
HG = dict(r=0.0075, strut_hw=0.0042, boss_hw=0.0046, strut_bot=-0.066, strut_y=(-0.012, 0.008),
          lug_u=(0.0052, 0.0092), lug_top=0.012, bolt_r=0.003, bolt_hw=0.0112, head_r=0.0055, head_u=(0.0092, 0.0112),
          notch_hw=0.0118, notch_y=(-0.016, 0.0145), notch_z=(-0.035, 0.0095),
          cut_hw=0.0078, cut_y1=0.011, cut_z=(-0.060, -0.014))
ACT = dict(R0=(0.010, -0.042), B=(-0.189, -0.160), barrel_r=0.020, barrel_len=0.10, rod_r=0.0065, rod_len=0.20, eye_r=0.0085,
           horn_u=(0.0095, 0.0135), horn_y=(0.0, 0.034), pin_hw=0.016,
           pocket_hw=0.024, pocket_y=(-0.004, 0.062), pocket_bot=-0.058, pocket_top=-0.014)
SEAL = dict(w=0.016, t=0.0028)
TIP = dict(y0=11.012, y1=11.165, x_in=10.468, x_out=10.506, zc=3.801, h0=0.050, h1=0.034,
           nav_c=(10.499, 11.048, 3.801), nav_dir=(0.55, -0.83, 0.0), nav_r=0.026,
           stb_c=(10.501, 11.124, 3.800), stb_dir=(0.92, 0.39, 0.0), stb_r=0.020, stb_len=0.040,
           screws=((11.086, -0.011), (11.086, 0.011), (11.150, -0.008), (11.150, 0.008)))
R = {}
# ---------------------------------------------------------------------------------------------------------------- helpers
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; ad = o.animation_data
        act = ad.action if ad else None
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
        if act and act.users == 0: bpy.data.actions.remove(act)
def circ(c, r, n, a0=0.0):
    return [(c[0]+r*math.cos(a0+2*math.pi*i/n), c[1]+r*math.sin(a0+2*math.pi*i/n)) for i in range(n)]
def hull(P):
    P = sorted(set((round(p[0], 7), round(p[1], 7)) for p in P))
    def cr(o, a, b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo = []; up = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1]+up[:-1]
def prism(M, prof, u0, u1):
    """profile (y, z) in a local frame, extruded along local x from u0 to u1, mapped by matrix M"""
    n = len(prof); V = []
    for u in (u0, u1):
        for y, z in prof: V.append(tuple(M @ Vector((u, y, z))))
    return V, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
def box(M, x0, x1, y0, y1, z0, z1):
    return prism(M, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1)
def tube(p0, p1, r, n=12):
    p0 = Vector(p0); p1 = Vector(p1); ax = (p1-p0).normalized(); a = ax.orthogonal().normalized(); b = ax.cross(a)
    M = Matrix((a, b, ax)).transposed().to_4x4(); M.translation = p0
    V = []
    for t in (0.0, (p1-p0).length):
        for k in range(n):
            th = 2*math.pi*k/n; V.append(tuple(M @ Vector((r*math.cos(th), r*math.sin(th), t))))
    return V, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
def dome(c, d, r, n=16, rings=6, base=0.0, squash=1.0):
    """hemisphere of radius r on axis d from centre c (closed with a base disc); squash scales along the axis"""
    c = Vector(c); d = Vector(d).normalized(); a = d.orthogonal().normalized(); b = d.cross(a)
    V = []; F = []
    for i in range(rings+1):
        ph = 0.5*math.pi*i/rings; rr = r*math.cos(ph); h = r*math.sin(ph)*squash+base
        if i == rings:
            V.append(tuple(c+d*h)); break
        for k in range(n):
            th = 2*math.pi*k/n; V.append(tuple(c+a*rr*math.cos(th)+b*rr*math.sin(th)+d*h))
    for i in range(rings-1):
        for k in range(n):
            F.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
    top = len(V)-1
    for k in range(n): F.append(((rings-1)*n+k, (rings-1)*n+(k+1) % n, top))
    F.append(tuple(reversed(range(n))))
    return V, F
def capsule(c, d, r, L, n=16, rings=5):
    """cylinder of length L from c along d, closed by a hemisphere"""
    c = Vector(c); d = Vector(d).normalized(); a = d.orthogonal().normalized(); b = d.cross(a)
    V = []; F = []
    rows = [(r, 0.0), (r, L)]+[(r*math.cos(0.5*math.pi*i/rings), L+r*math.sin(0.5*math.pi*i/rings)) for i in range(1, rings)]
    for rr, h in rows:
        for k in range(n):
            th = 2*math.pi*k/n; V.append(tuple(c+a*rr*math.cos(th)+b*rr*math.sin(th)+d*h))
    m = len(rows)
    for i in range(m-1):
        for k in range(n): F.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
    V.append(tuple(c+d*(L+r))); top = len(V)-1
    for k in range(n): F.append(((m-1)*n+k, (m-1)*n+(k+1) % n, top))
    F.append(tuple(reversed(range(n))))
    return V, F
def build(name, parts, mats, coll, parent=None, sharp=40, cutter=False):
    kill(name)
    V = []; F = []; MI = []
    for pv, pf, mi in parts:
        o = len(V); V += [tuple(v) for v in pv]; F += [tuple(i+o for i in f) for f in pf]; MI += [mi]*len(pf)
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    for f, mi in zip(bm.faces, MI): f.material_index = mi
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    big = [f for f in bm.faces if len(f.verts) > 4]
    if big: bmesh.ops.triangulate(bm, faces=big, quad_method='BEAUTY', ngon_method='EAR_CLIP')
    bm.to_mesh(me); bm.free()
    if cutter:
        me.shade_flat()
    else:
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    for m in mats: me.materials.append(bpy.data.materials[m])
    ob = bpy.data.objects.new(name, me); bpy.data.collections[coll].objects.link(ob)
    if parent:
        P = bpy.data.objects[parent]; ob.parent = P; ob.matrix_parent_inverse = P.matrix_world.inverted()
    if cutter:
        ob.hide_render = True; ob.display_type = 'WIRE'
    return ob
def boolmod(target, name, cutter, mode):
    m = target.modifiers.get(name) or target.modifiers.new(name, 'BOOLEAN')
    m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cutter; m.material_mode = mode
    return m
def rot3(M):
    Q = M.to_3x3(); return Matrix((Q.col[0].normalized(), Q.col[1].normalized(), Q.col[2].normalized())).transposed()
if 'CUT_WingDet' not in bpy.data.collections:
    bpy.data.collections['CUTTERS'].children.link(bpy.data.collections.new('CUT_WingDet'))
WM = bpy.data.objects['WING_Main']
TW0 = BVHTree.FromPolygons([WM.matrix_world @ v.co for v in WM.data.vertices], [tuple(p.vertices) for p in WM.data.polygons])
prefs = bpy.context.preferences.edit; interp0 = prefs.keyframe_new_interpolation_type
# =====================================================================  A. spoilers
try:
    prefs.keyframe_new_interpolation_type = 'LINEAR'
    for s, sg in (('L', 1.0), ('R', -1.0)):
        fix = []; pockets = []; RS = {}
        for pn, P in PANELS.items():
            o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]; me = o.data
            # ---- A1. re-pivot (undo a previous run first)
            if 'pivot72' in o:
                od = Vector(o['pivot72']); me.transform(Matrix.Translation(od)); o.matrix_world = o.matrix_world @ Matrix.Translation(-od)
                del o['pivot72']
            xs = [v.co.x for v in me.vertices]; x0, x1 = min(xs), max(xs); nb = 10; mids = []
            for b in range(nb):
                lo = x0+(x1-x0)*b/nb; hi = x0+(x1-x0)*(b+1)/nb
                zz = [v.co.z for v in me.vertices if v.co.y < 0.004 and lo <= v.co.x <= hi]
                if zz: mids.append(0.5*(min(zz)+max(zz)))
            d = Vector((0.0, PIV_DY, round(sum(mids)/len(mids), 6)))
            me.transform(Matrix.Translation(-d)); o.matrix_world = o.matrix_world @ Matrix.Translation(d)
            o['pivot72'] = [d.x, d.y, d.z]
            vl.update()
            Mw = o.matrix_world.copy(); Mr = rot3(Mw); Minv = Mw.inverted(); dn = (Mr @ Vector((0, 0, -1))).normalized()
            TL = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
            def ztop(u, y):
                h = TL.ray_cast(Vector((u, y, 0.3)), Vector((0, 0, -1)), 0.6); return h[0].z if h[0] is not None else None
            def zbot(u, y):
                h = TL.ray_cast(Vector((u, y, -0.3)), Vector((0, 0, 1)), 0.6); return h[0].z if h[0] is not None else None
            def whits(u, y, z0=0.08):
                p = Mw @ Vector((u, y, z0)); out = []
                for _ in range(6):
                    h = TW0.ray_cast(p, dn, 0.6)
                    if h[0] is None: break
                    out.append((Minv @ h[0]).z); p = h[0]+dn*1e-4
                return out
            def wall_y(u):
                for k in range(0, 41):
                    y = -0.030+0.001*k; h = whits(u, y)
                    if h and h[0] < -0.010: return y-0.0005
                return -0.009
            ua = (Minv @ Vector((sg*P['act_bl'], Mw.translation.y, Mw.translation.z))).x if P['act_bl'] is not None else None
            # ---- A2. gooseneck hinges
            lugs = []; notch = []; hinfo = []
            for i in range(P['n']):
                u = x0+(i+0.5)/P['n']*(x1-x0)
                if ua is not None and abs(u-ua) < 0.07: u = ua+math.copysign(0.07, u-ua)
                yw = wall_y(u); tp = ztop(u, 0.0) or 0.017; lt = min(HG['lug_top'], tp-0.003)
                # fixed bearing arm (gooseneck end) rising from the recess floor to the boss on the axis
                prof = hull(circ((0, 0), HG['r'], 16)+[(HG['strut_y'][0], HG['strut_bot']), (HG['strut_y'][1], HG['strut_bot'])])
                fix.append(prism(Mw, prof, u-HG['strut_hw'], u+HG['strut_hw']))
                fix.append(prism(Mw, circ((0, 0), HG['r'], 16), u-HG['boss_hw'], u+HG['boss_hw']))
                # cut-out in the recess floor (TMJ: upper TE panels have cut outs for the bearing arms)
                pockets.append(box(Mw, u-HG['cut_hw'], u+HG['cut_hw'], yw-0.004, HG['cut_y1'], HG['cut_z'][0], HG['cut_z'][1]))
                # panel fork lugs + bolt + hex heads, in a notch in the panel nose
                lp = hull(circ((0, 0), HG['r'], 16)+[(-0.005, lt), (0.013, lt)])
                for a, b in (HG['lug_u'], (-HG['lug_u'][1], -HG['lug_u'][0])):
                    lugs.append((*prism(Mw, lp, u+a, u+b), 0))
                lugs.append((*prism(Mw, circ((0, 0), HG['bolt_r'], 10), u-HG['bolt_hw'], u+HG['bolt_hw']), 1))
                for a, b in (HG['head_u'], (-HG['head_u'][1], -HG['head_u'][0])):
                    lugs.append((*prism(Mw, circ((0, 0), HG['head_r'], 6, math.pi/6), u+a, u+b), 1))
                nt = min(HG['notch_z'][1], tp-0.005)
                notch.append((*box(Mw, u-HG['notch_hw'], u+HG['notch_hw'], HG['notch_y'][0], HG['notch_y'][1], HG['notch_z'][0], nt), 0))
                hinfo.append(dict(bl=round((Mw @ Vector((u, 0, 0))).x, 3), wall=round(yw, 4), top=round(tp, 4), bot=round(zbot(u, 0.0) or 0, 4),
                                  floor=round((whits(u, 0.0) or [0])[0], 4)))
            ob = build('WING_SplHinge_%s_%s' % (pn, s), lugs, ['M_BayPrimer', 'M_Chrome'], 'EXT_WingDetails', parent=o.name)
            ob['detail'] = ("Spoiler gooseneck hinge: panel fork lugs + bolt in a notch in the panel nose (TMJ Structures 5.2.4.2/3 goose neck "
                            "hinges on the rear spar; FC 8.4 five brackets per ground spoiler), %d per panel - spacing ESTIMATED; moves with the panel" % P['n'])
            cut = build('CUT_SplSlot_%s_%s' % (pn, s), notch, ['M_Cutter'], 'CUT_WingDet', parent=o.name, cutter=True)
            boolmod(o, 'HingeSlot', cut, 'INDEX')
            # ---- A3. TE seal ('special profiles')
            seal = []; ns = 14; ymax = max(v.co.y for v in me.vertices)
            def te_y(uu):                                   # TE station at uu: last y (2 mm steps) where the underside is hit
                y = ymax
                while y > 0.05 and zbot(uu, y) is None: y -= 0.002
                return y
            for k in range(ns):
                ua_ = x0+0.006+(x1-x0-0.012)*k/ns; ub_ = x0+0.006+(x1-x0-0.012)*(k+1)/ns
                pts = []
                for uu in (ua_, ub_):
                    ytt = te_y(uu)
                    yA = ytt-SEAL['w']-0.004; yB = ytt-0.004
                    zA = zbot(uu, yA) or -0.03; zB = zbot(uu, yB) or -0.03
                    pts.append([(uu, yA, zA+0.0008), (uu, yB, zB+0.0008), (uu, yB, zB-SEAL['t']), (uu, yA, zA-SEAL['t'])])
                V = [tuple(Mw @ Vector(p)) for p in pts[0]+pts[1]]
                seal.append((V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 0))
            ob = build('WING_SplSeal_%s_%s' % (pn, s), seal, ['M_SealRubber'], 'EXT_WingDetails', parent=o.name)
            ob['detail'] = "Rubber seal ('special profile', TMJ Structures 5.2.4.3) along the spoiler TE underside, 16 x 3 mm - ESTIMATED; moves with the panel"
            # ---- A4. ground spoiler actuator (horn on the panel, barrel + rod keyframed, pocket in the recess floor)
            if ua is not None:
                R0 = Vector((ua, *ACT['R0'])); B = Vector((ua, *ACT['B']))
                hy0, hy1 = ACT['horn_y']
                hp = hull(circ(ACT['R0'], ACT['eye_r']+0.003, 16)+[(hy0, (zbot(ua, hy0) or -0.0175)+0.003), (hy1, (zbot(ua, hy1) or -0.022)+0.003)])
                horn = []
                for a, b in (ACT['horn_u'], (-ACT['horn_u'][1], -ACT['horn_u'][0])):
                    horn.append((*prism(Mw, hp, ua+a, ua+b), 0))
                horn.append((*prism(Mw, circ(ACT['R0'], 0.0032, 10), ua-ACT['pin_hw'], ua+ACT['pin_hw']), 1))
                ob = build('WING_SplHorn_%s_%s' % (pn, s), horn, ['M_BayPrimer', 'M_Chrome'], 'EXT_WingDetails', parent=o.name)
                ob['detail'] = "Ground spoiler actuator connection fitting (TMJ FC Fig. 57 item 7) below the hinge axis - ESTIMATED; moves with the panel"
                py0, py1 = ACT['pocket_y']; h1 = whits(ua, py1)
                zb1 = max(ACT['pocket_bot'], h1[1]+0.004) if len(h1) >= 2 else ACT['pocket_bot']
                pockets.append(prism(Mw, [(py0, ACT['pocket_bot']), (py1, zb1), (py1, ACT['pocket_top']), (py0, ACT['pocket_top'])],
                                     ua-ACT['pocket_hw'], ua+ACT['pocket_hw']))
                d0 = (R0-B); d0n = d0.normalized(); Q0 = Mr.to_4x4()
                bl = [(*tube(Vector((0, 0, 0)), d0n*ACT['barrel_len'], ACT['barrel_r'], 16), 0),
                      (*tube(Vector((-0.014, 0, 0)), Vector((0.014, 0, 0)), 0.011, 12), 0),
                      (*tube(d0n*ACT['barrel_len'], d0n*(ACT['barrel_len']+0.008), ACT['barrel_r']*0.7, 16), 0)]
                rd = [(*tube(Vector((0, 0, 0)), -d0n*ACT['rod_len'], ACT['rod_r'], 12), 1),
                      (*tube(Vector((-0.0085, 0, 0)), Vector((0.0085, 0, 0)), ACT['eye_r'], 14), 0)]
                obB = build('WING_SplActBarrel_%s_%s' % (pn, s), bl, ['M_BayPrimer', 'M_Chrome'], 'EXT_WingDetails')
                obR = build('WING_SplActRod_%s_%s' % (pn, s), rd, ['M_BayPrimer', 'M_Chrome'], 'EXT_WingDetails')
                obB['detail'] = "Ground spoiler hydraulic actuator barrel (TMJ FC Fig. 57, extends to deploy) - geometry ESTIMATED; keyframed with the spoiler (export clip spoilers_gnd)"
                obR['detail'] = "Ground spoiler actuator piston rod + rod-end eye - ESTIMATED; keyframed with the spoiler"
                a0 = math.atan2(d0n.z, d0n.y)
                def pose(th):
                    Rth = Matrix.Rotation(math.radians(th), 4, 'X') @ R0
                    dd = (Rth-B).normalized(); dl = math.atan2(dd.z, dd.y)-a0
                    MB = Matrix.Translation(Mw @ B) @ Q0 @ Matrix.Rotation(dl, 4, 'X')
                    MR = Matrix.Translation(Mw @ Rth) @ Q0 @ Matrix.Rotation(dl, 4, 'X')
                    return MB, MR, (Rth-B).length
                strokes = []; prev = {}
                for ob_ in (obB, obR):
                    ob_.rotation_mode = 'XYZ'
                    if ob_.animation_data and ob_.animation_data.action: ob_.animation_data.action = None
                for f in range(0, 101, 2):
                    MB, MR, Ls = pose(P['deg']*f/100.0); strokes.append(Ls)
                    for ob_, M in ((obB, MB), (obR, MR)):
                        loc, q, _ = M.decompose()
                        e = q.to_euler('XYZ', prev[ob_.name]) if ob_.name in prev else q.to_euler('XYZ')
                        prev[ob_.name] = e; ob_.location = loc; ob_.rotation_euler = e
                        ob_.keyframe_insert('location', frame=f); ob_.keyframe_insert('rotation_euler', frame=f)
                for ob_ in (obB, obR):
                    ob_.animation_data.action.name = P['clip']+s.lower()+'_'+ob_.name
                mono = all(strokes[k+1] >= strokes[k]-1e-9 for k in range(len(strokes)-1))
                RS[pn+'_act'] = dict(bl=P['act_bl'], L=[round(strokes[0], 4), round(max(strokes), 4)], stroke=round(max(strokes)-strokes[0], 4),
                                     monotonic=mono, overlap_min=round(ACT['barrel_len']+ACT['rod_len']-max(strokes), 4),
                                     pocket_bot=[ACT['pocket_bot'], round(zb1, 4)], floor_hits_y1=[round(v, 4) for v in h1])
            RS[pn] = dict(pivot=[round(v, 5) for v in o['pivot72']], x=[round(x0, 3), round(x1, 3)], hinges=hinfo)
        ob = build('WING_SplHingeFix_'+s, [(v, f, 0) for v, f in fix], ['M_BayPrimer'], 'EXT_WingDetails')
        ob['detail'] = ("Spoiler gooseneck bearing arms (TMJ Structures 5.2.4: goose neck hinges on the rear spar), visible part rising through "
                        "cut-outs in the recess floor to the boss on each panel's hinge axis - ESTIMATED")
        cut = build('CUTW_SplPockets_'+s, [(v, f, 0) for v, f in pockets], ['M_BayPrimer'], 'CUT_WingDet', cutter=True)
        cut['detail'] = "Cut-outs in the upper TE panels for the spoiler bearing arms + ground spoiler actuator pockets (boolean on WING_Main, primer walls)"
        boolmod(WM, 'SplPockets_'+s, cut, 'TRANSFER')
        R['spoilers_'+s] = RS
finally:
    prefs.keyframe_new_interpolation_type = interp0
sc.frame_set(0)
# =====================================================================  B. wingtip nav / strobe lights
T = TIP
XM = 0.5*(T['x_in']+T['x_out']); XR = 0.5*(T['x_out']-T['x_in'])
def h_ex(t): return 1.0-0.85*max(0.0, abs(2*t-1)-0.75)/0.25          # rounded ends in plan
def house_x(y, dz):
    t = (y-T['y0'])/(T['y1']-T['y0']); ex = h_ex(t); hh = 0.5*(T['h0']+(T['h1']-T['h0'])*t)*(0.6+0.4*ex)
    pz = min(0.999, abs(dz)/hh); return XM+XR*(1.0-pz**(1/0.45))**0.45*ex
def tip_light(sg, s):
    parts = []
    ns = 12; nr = 16; secs = []
    for i in range(ns+1):
        t = i/ns; y = T['y0']+(T['y1']-T['y0'])*t; h = T['h0']+(T['h1']-T['h0'])*t; ex = h_ex(t)
        ring = []
        for k in range(nr):
            th = 2*math.pi*k/nr; cx = math.cos(th); sz = math.sin(th)
            px = math.copysign(abs(cx)**0.45, cx); pz = math.copysign(abs(sz)**0.45, sz)
            ring.append((sg*(XM+XR*px*ex), y, T['zc']+0.5*h*pz*(0.6+0.4*ex)))
        secs.append(ring)
    V = [p for r_ in secs for p in r_]; F = []
    for i in range(ns):
        for k in range(nr): F.append((i*nr+k, i*nr+(k+1) % nr, (i+1)*nr+(k+1) % nr, (i+1)*nr+k))
    F.append(tuple(reversed(range(nr)))); F.append(tuple(range(ns*nr, (ns+1)*nr)))
    parts.append((V, F, 0))
    def mx(p): return Vector((p[0]*sg, p[1], p[2]))
    nc = mx(T['nav_c']); nd = mx(T['nav_dir']).normalized()
    parts.append((*dome(nc, nd, T['nav_r'], 18, 7, base=0.004, squash=0.95), 1))
    parts.append((*tube(nc-nd*0.002, nc+nd*0.0045, T['nav_r']+0.003, 18), 3))
    parts.append((*dome(nc+nd*0.004, nd, 0.008, 10, 4), 4))                                 # bulb
    sc_ = mx(T['stb_c']); sd = mx(T['stb_dir']).normalized()
    parts.append((*capsule(sc_+sd*0.004, sd, T['stb_r'], T['stb_len'], 18, 6), 2))
    parts.append((*tube(sc_-sd*0.002, sc_+sd*0.0055, T['stb_r']+0.0028, 18), 3))
    up = Vector((0, 0, 1)); side = sd.cross(up).normalized()
    parts.append((*tube(sc_+sd*0.010, sc_+sd*0.050, 0.0042, 10), 4))                         # flash tube
    rv = []; rf = []
    for j in range(2):
        for k in range(9):
            th = math.pi*(0.15+0.7*k/8); r_ = T['stb_r']*0.85*0.9
            rv.append(tuple(sc_+sd*(0.008+0.040*j)+up*math.cos(th)*r_-side*math.sin(th)*r_))
    for k in range(8): rf.append((k, k+1, 9+k+1, 9+k))
    parts.append((rv, rf, 3))                                                                # reflector trough behind the tube
    for yy, dz in T['screws']:
        c0 = Vector((sg*(house_x(yy, dz)-0.0010), yy, T['zc']+dz))
        parts.append((*dome(c0, Vector((sg, 0, 0)), 0.0032, 8, 2, base=0.0, squash=0.6), 3))
    mats = ['M_LightBase', 'M_LensRed' if sg > 0 else 'M_LensGreen', 'M_LensClear', 'M_Chrome', 'M_LightReflector']
    ob = build('LIGHT_WingTip_'+s, parts, mats, 'EXT_Misc', sharp=50)
    ob['detail'] = ("Wingtip nav + strobe light (TMJ Lights: dual NAV light and strobe in a common housing; photos G. Molineux set / HNA / "
                    "'wingtip light static wick'): black housing STA %.3f-%.3f on the tip's trailing corner, %s nav dome r %.0f mm with chrome bezel "
                    "facing forward-outboard, clear strobe capsule r %.0f mm x %.0f mm pointing outboard-aft with flash tube + reflector; sizes "
                    "ESTIMATED +-5 mm" % (T['y0'], T['y1'], 'red' if sg > 0 else 'green', T['nav_r']*1000, T['stb_r']*1000, (T['stb_len']+T['stb_r'])*1000))
    return ob
for s, sg in (('L', 1.0), ('R', -1.0)):
    tip_light(sg, s)
R['lamps'] = dict(nav=[round(v, 3) for v in Vector(TIP['nav_c'])+Vector(TIP['nav_dir']).normalized()*0.02],
                  strobe=[round(v, 3) for v in Vector(TIP['stb_c'])+Vector(TIP['stb_dir']).normalized()*0.03])
# =====================================================================  C. checks
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def obvh(n, D=None):
    o = bpy.data.objects[n]; oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world if D is None else D @ o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
chk = {}
TW = obvh('WING_Main')
for s in ('L', 'R'):
    TF = obvh('WING_Flap_'+s); TS = obvh('WING_SplHingeFix_'+s)
    for pn, P in PANELS.items():
        o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]
        for th in (0.0, 10.0, 25.0, 45.0, P['deg']):
            D = o.matrix_world @ Matrix.Rotation(math.radians(th), 4, 'X') @ o.matrix_world.inverted()
            tp = obvh(o.name, D); k = '%s_%s_%02.0f' % (pn, s, th)
            chk[k+'_vs_wing'] = len(tp.overlap(TW)); chk[k+'_vs_flap'] = len(tp.overlap(TF)); chk[k+'_vs_arms'] = len(tp.overlap(TS))
            if P['act_bl'] is not None:
                chk[k+'_horn_vs_wing'] = len(obvh('WING_SplHorn_%s_%s' % (pn, s), D).overlap(TW))
            chk[k+'_seal_vs_flap'] = len(obvh('WING_SplSeal_%s_%s' % (pn, s), D).overlap(TF))
    for f in (0, 50, 100):
        sc.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
        for pn in ('GndIn', 'GndOut'):
            chk['act_%s_%s_f%03d_rod_vs_wing' % (pn, s, f)] = len(obvh('WING_SplActRod_%s_%s' % (pn, s)).overlap(TW))
            chk['act_%s_%s_f%03d_barrel_vs_wing' % (pn, s, f)] = len(obvh('WING_SplActBarrel_%s_%s' % (pn, s)).overlap(TW))
    sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
chk['light_vs_wing_L'] = len(obvh('LIGHT_WingTip_L').overlap(TW))
chk['light_vs_wing_R'] = len(obvh('LIGHT_WingTip_R').overlap(TW))
R['checks'] = chk
R['actions'] = sorted(a.name for a in bpy.data.actions if a.name.startswith(('spoilers_gnd_', 'spoiler_roll_')))
R['verts'] = {n: len(bpy.data.objects[n].data.vertices) for n in bpy.data.objects.keys() if n.startswith(('WING_Spl', 'LIGHT_WingTip', 'CUT_SplSlot', 'CUTW_SplPock'))}
result = R
