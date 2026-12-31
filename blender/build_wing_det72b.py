# DO328JET v0.72b - wing details (pipeline step 15f; replaces build_wing_det72.py).
# the author (after v0.72): "Here's the roll spoiler fully deployed from TMJ" (TMJ FC Fig. 49 / Fig. 50).  Reading of the TMJ figures:
#   - Fig. 57 section B: the spoiler panel is a deep wedge - its underside IS the flap shroud (the cove over the flap nose), its
#     leading-edge face runs from the upper skin down to the cove wall, and a hook-shaped gooseneck reaches FORWARD from the LE face
#     into the trailing-edge bay to a hinge point under the fixed upper skin, ahead of the panel.
#   - Fig. 49 (roll spoiler fully up): the whole panel is lifted clear of the fixed skin (its LE well above it), the trailing-edge bay
#     behind the fixed skin's aft edge is open (dark), and at each hinge a dark rubber-sealed cut-out runs fore-aft across the fixed
#     skin and down its aft face (TMJ Structures 5.2.3: 'cut outs for the bearing arms of the ground and roll spoilers'); 4 on the
#     roll spoiler.
#   - Fig. 50 (bay from below): crescent-shaped bearing arms.
# Model (v0.72 had the hinge axis inside the panel nose, a thin panel on a fixed shroud lip):
#   A1 WING_SpoilerGndIn / GndOut / Roll _<s>: hinge axis moved FORWARD of the panel to the gooseneck hinge line PIV_DY ahead of the
#      LE face, PIV_DZ under the fixed skin (INFERRED / ESTIMATED from section B + Fig. 49).  Only the origin moves; export hinge_clip
#      (69.6 / 68 deg about local X) turns about it.  o['pivot72'] = applied offset (undone before a re-run).
#   A2 WING_SplNose_<p>_<s> (child, M_Control): the deep part of the panel = the old fixed shroud lip under it, so the panel is the
#      full wedge down to the cove; the lip is cut out of WING_Main (CUTW_SplLip_<s>, boolean 'SplLip_<s>', TRANSFER: primer walls,
#      dark seal-slot walls).  Deployed, the bay / cove behind the fixed skin opens as in Fig. 49.
#   A3 gooseneck hinges: WING_SplArm_<p>_<s> (child) crescent arms from the panel nose face forward-up to a boss on the hinge line;
#      WING_SplArmFix_<s> (fixed) fork lugs + bolts under the skin; the arms swing out through slots in the fixed skin + its aft
#      face (in the same cutter) covered by black rubber seal strips WING_SplSlotSeal_<s> (centre split for the arm).
#      5 / 5 / 4 per panel (TMJ FC 8.4 'five brackets'; roll 4 = Fig. 49), even spacing ESTIMATED.
#   A4 ground spoiler actuators (TMJ Fig. 57; one per panel, BL 1.90 / 4.10 ESTIMATED): from low in the bay up-aft at ~35 deg to a
#      connection fitting on the panel nose face (WING_SplHorn, child); WING_SplActBarrel / WING_SplActRod keyframed (actions
#      'spoilers_gnd_<s>_<obj>', LINEAR) - extends to deploy; a pocket in the fixed aft face lets it through.
#   A5 WING_SplSeal_<p>_<s> (child): rubber 'special profile' strip under the panel TE (unchanged from v0.72).
#   B  wingtip nav / strobe lights (unchanged from v0.72).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
vl = bpy.context.view_layer; sc = bpy.context.scene
PANELS = {'GndIn': dict(n=5, act_bl=1.90, clip='spoilers_gnd_', deg=69.6),
          'GndOut': dict(n=5, act_bl=4.10, clip='spoilers_gnd_', deg=69.6),
          'Roll': dict(n=4, act_bl=None, clip='spoiler_roll_', deg=68.0)}
PIV_DY = globals().get('PIV_DY', 0.060)      # hinge line ahead of the panel LE face (old panel frame: origin at the LE top corner)
PIV_DZ = globals().get('PIV_DZ', 0.0095)     # hinge line below the fixed upper skin at the hinges (boss r 6.5 mm stays under it)
ARM = dict(hw=0.0055, w0=0.018, w1=0.013, boss_r=0.0065, boss_hw=0.0060, A=(0.010, -0.050), C_dy=0.012, C_z=-0.058,
           lug_u=(0.0068, 0.0110), lug_len=0.034, bolt_r=0.0028, bolt_hw=0.0135, head_r=0.0050, head_u=(0.0110, 0.0128))
SLOT = dict(hw=0.0105, fwd=0.014, z0=-0.078, seal_gap=0.0022, seal_t=0.0018)
ACT = dict(R0=(-0.008, -0.085), ang=35.0, L0=0.24, barrel_r=0.020, barrel_len=0.14, rod_r=0.0065, rod_len=0.24, eye_r=0.0085,
           horn_u=(0.0095, 0.0135), pin_hw=0.016, pocket_hw=0.026, pocket_fwd=0.100, pocket_z=(-0.150, -0.012))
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
    n = len(prof); V = []
    for u in (u0, u1):
        for y, z in prof: V.append(tuple(M @ Vector((u, y, z))))
    return V, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
def box(M, x0, x1, y0, y1, z0, z1):
    return prism(M, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1)
def loft(M, secs):
    """secs: [(u, [(y, z), ...])] with equal point counts (closed polygons) -> closed solid with end caps"""
    n = len(secs[0][1]); V = []; F = []
    for u, pr in secs:
        for y, z in pr: V.append(tuple(M @ Vector((u, y, z))))
    for i in range(len(secs)-1):
        for k in range(n): F.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
    F.append(tuple(range(n-1, -1, -1))); F.append(tuple(range((len(secs)-1)*n, len(secs)*n)))
    return V, F
def tube(p0, p1, r, n=12):
    p0 = Vector(p0); p1 = Vector(p1); ax = (p1-p0).normalized(); a = ax.orthogonal().normalized(); b = ax.cross(a)
    M = Matrix((a, b, ax)).transposed().to_4x4(); M.translation = p0
    V = []
    for t in (0.0, (p1-p0).length):
        for k in range(n):
            th = 2*math.pi*k/n; V.append(tuple(M @ Vector((r*math.cos(th), r*math.sin(th), t))))
    return V, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
def dome(c, d, r, n=16, rings=6, base=0.0, squash=1.0):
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
def boolmod(target, name, cutter, mode, self_=False):
    m = target.modifiers.get(name) or target.modifiers.new(name, 'BOOLEAN')
    m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cutter; m.material_mode = mode
    m.use_self = self_            # the lip cutter's parts overlap (lip loft / slots / pockets) - without it EXACT returns garbage
    return m
def rot3(M):
    Q = M.to_3x3(); return Matrix((Q.col[0].normalized(), Q.col[1].normalized(), Q.col[2].normalized())).transposed()
def bez(a, c, b, t):
    return Vector(a)*(1-t)**2+Vector(c)*2*(1-t)*t+Vector(b)*t*t
if 'CUT_WingDet' not in bpy.data.collections:
    bpy.data.collections['CUTTERS'].children.link(bpy.data.collections.new('CUT_WingDet'))
# ---- remove the v0.72 hinge / actuator / pocket design
for s in ('L', 'R'):
    for n in ('WING_SplHingeFix_', 'CUTW_SplPockets_'): kill(n+s)
    m = bpy.data.objects['WING_Main'].modifiers.get('SplPockets_'+s)
    if m: bpy.data.objects['WING_Main'].modifiers.remove(m)
    for pn in PANELS:
        for n in ('WING_SplHinge_', 'CUT_SplSlot_', 'WING_SplHorn_', 'WING_SplActBarrel_', 'WING_SplActRod_'): kill('%s%s_%s' % (n, pn, s))
        o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]; m = o.modifiers.get('HingeSlot')
        if m: o.modifiers.remove(m)
WM = bpy.data.objects['WING_Main']
TW0 = BVHTree.FromPolygons([WM.matrix_world @ v.co for v in WM.data.vertices], [tuple(p.vertices) for p in WM.data.polygons])
prefs = bpy.context.preferences.edit; interp0 = prefs.keyframe_new_interpolation_type
NP = 8
# =====================================================================  A. spoilers
try:
    prefs.keyframe_new_interpolation_type = 'LINEAR'
    for s, sg in (('L', 1.0), ('R', -1.0)):
        fix = []; cuts = []; slotseal = []; RS = {}
        FO = bpy.data.objects['WING_Flap_'+s]; FE = FO.evaluated_get(bpy.context.evaluated_depsgraph_get()); fme = FE.to_mesh()
        TF0 = BVHTree.FromPolygons([FO.matrix_world @ v.co for v in fme.vertices], [tuple(q.vertices) for q in fme.polygons]); FE.to_mesh_clear()
        for pn, P in PANELS.items():
            o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]; me = o.data
            # ---- undo a previous pivot -> old frame (origin = panel LE top corner)
            if 'pivot72' in o:
                od = Vector(o['pivot72']); me.transform(Matrix.Translation(od)); o.matrix_world = o.matrix_world @ Matrix.Translation(-od)
                del o['pivot72']
            vl.update()
            Mw = o.matrix_world.copy(); Mr = rot3(Mw); Minv = Mw.inverted(); dn = (Mr @ Vector((0, 0, -1))).normalized()
            TL = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
            def zbot(u, y):
                h = TL.ray_cast(Vector((u, y, -0.4)), Vector((0, 0, 1)), 0.8); return h[0].z if h[0] is not None else None
            def ztop(u, y):
                h = TL.ray_cast(Vector((u, y, 0.4)), Vector((0, 0, -1)), 0.8); return h[0].z if h[0] is not None else None
            def whits(u, y, z0=0.10):
                p = Mw @ Vector((u, y, z0)); out = []
                for _ in range(6):
                    h = TW0.ray_cast(p, dn, 0.7)
                    if h[0] is None: break
                    out.append((Minv @ h[0]).z); p = h[0]+dn*1e-4
                return out
            def wall_y(u):
                for k in range(0, 61):
                    y = -0.040+0.001*k; h = whits(u, y)
                    if h and h[0] < (ztop(u, 0.001) or 0.0)-0.012: return y-0.0005
                return -0.0065
            xs = [v.co.x for v in me.vertices]; x0, x1 = min(xs), max(xs)
            # ---- lip (old fixed shroud under the panel) per station
            def lip(u):
                yw = wall_y(u); ys = []; tops = []; bots = []
                y = yw+0.003
                while y < 0.25:
                    h = whits(u, y); zb = zbot(u, max(y, 0.002))
                    if zb is None or len(h) < 2 or h[0] < zb-0.015 or h[0]-h[1] < 0.0015: break
                    ys.append(y); tops.append(h[0]); bots.append(h[1]); y += 0.002
                return yw, ys, tops, bots
            # ---- hinge line: PIV_DY ahead of the LE face, PIV_DZ under the lowest fixed skin at the hinges
            hu = []
            ua = (Minv @ Vector((sg*P['act_bl'], Mw.translation.y, Mw.translation.z))).x if P['act_bl'] is not None else None
            for i in range(P['n']):
                u = x0+(i+0.5)/P['n']*(x1-x0)
                if ua is not None and abs(u-ua) < 0.07: u = ua+math.copysign(0.07, u-ua)
                hu.append(u)
            skin = [whits(u, -PIV_DY)[0] for u in hu]
            yP = -PIV_DY; zP = min(skin)-PIV_DZ
            # ---- flap (retracted) swept into the panel frame over the deflection -> upper envelope the nose / arms / fitting keep clear of
            def fhit(u, y):
                h = TF0.ray_cast(Mw @ Vector((u, y, 0.10)), dn, 0.7)
                return (Minv @ h[0]).z if h[0] is not None else None
            def envelope(u):
                pts = [(y, fhit(u, y)) for y in [-0.03+0.002*k for k in range(126)]]
                pts = [(y, z) for y, z in pts if z is not None]; E = {}
                for th in range(0, int(P['deg'])+2, 2):
                    c = math.cos(math.radians(min(th, P['deg']))); sn = math.sin(math.radians(min(th, P['deg'])))
                    for y, z in pts:
                        ry, rz = y-yP, z-zP; y2 = yP+ry*c+rz*sn; z2 = zP-ry*sn+rz*c; b_ = int(round(y2/0.002))
                        if b_ not in E or z2 > E[b_]: E[b_] = z2
                def env(y):
                    b_ = int(round(y/0.002)); v = [E[k] for k in (b_-1, b_, b_+1) if k in E]
                    return max(v) if v else None
                return env
            nst = max(6, int((x1-x0)/0.10)+1)
            us = [x0+0.003+(x1-x0-0.006)*i/(nst-1) for i in range(nst)]
            nose = []; lipcut = []; lipinfo = []; NB = {}
            def station(u):
                yw, ys, tops, bots = lip(u)
                if len(ys) < 3: ys = [yw+0.003, yw+0.013, yw+0.023]; tops = [whits(u, y)[0] for y in ys]; bots = [t-0.004 for t in tops]
                ye = ys[-1]; fl = tops[0]; env = envelope(u)
                def interp(arr, y):
                    if y <= ys[0]: return arr[0]
                    for i in range(len(ys)-1):
                        if ys[i] <= y <= ys[i+1]: t = (y-ys[i])/(ys[i+1]-ys[i]); return arr[i]*(1-t)+arr[i+1]*t
                    return arr[-1]
                def bot(y): return min(max(interp(bots, y), fl-0.085), interp(tops, y)-0.003)
                def ptop(y): return (zbot(u, max(y, 0.0015)) or interp(tops, y)+0.006)
                def nbot(y):
                    z = bot(max(y, ys[0])); e = env(y)
                    if e is not None: z = max(z, e+0.004)
                    return min(z, ptop(y)-0.004)
                return dict(yw=yw, ys=ys, ye=ye, fl=fl, env=env, bot=bot, ptop=ptop, nbot=nbot, under0=bots[0])
            for u in us:
                S = station(u); yw, ye, ys = S['yw'], S['ye'], S['ys']
                yf = 0.0
                top_pts = [(yf+(ye-yf)*k/(NP-1), S['ptop'](yf+(ye-yf)*k/(NP-1))+0.003) for k in range(NP)]
                bot_pts = [(yf+(ye-yf)*k/(NP-1), S['nbot'](yf+(ye-yf)*k/(NP-1))) for k in range(NP-1, -1, -1)]
                nose.append((u, top_pts+bot_pts))
                yc0 = yw+0.0008; yc1 = ye+0.004
                ct = [(yc0+(yc1-yc0)*k/(NP-1), S['ptop'](yc0+(yc1-yc0)*k/(NP-1))-0.0015) for k in range(NP)]
                cb = [(yc0+(yc1-yc0)*k/(NP-1), S['bot'](min(max(yc0+(yc1-yc0)*k/(NP-1), ys[0]), ye))-0.003) for k in range(NP-1, -1, -1)]
                lipcut.append((u, ct+cb))
                lipinfo.append(dict(u=round(u, 3), wall=round(yw, 4), lip=[round(ys[0], 4), round(ye, 4)], floor=round(S['fl'], 4),
                                    under0=round(S['under0'], 4), nose_front=[round(S['nbot'](0.0), 4), round(S['ptop'](0.0), 4)]))
            # cutter sections extended 6 mm past the panel ends
            lipcut = [(lipcut[0][0]-0.006, lipcut[0][1])]+lipcut+[(lipcut[-1][0]+0.006, lipcut[-1][1])]
            ob = build('WING_SplNose_%s_%s' % (pn, s), [(*loft(Mw, nose), 0)], ['M_Control'], 'EXT_WingDetails', parent=None)
            d = Vector((0.0, yP, zP))
            # re-pivot the panel (+ the nose block, which is parented after the move)
            me.transform(Matrix.Translation(-d)); o.matrix_world = o.matrix_world @ Matrix.Translation(d); o['pivot72'] = [d.x, d.y, d.z]
            vl.update()
            ob.parent = o; ob.matrix_parent_inverse = o.matrix_world.inverted()
            ob['detail'] = ("Spoiler nose (TMJ FC Fig. 57 sect. B: the panel is a wedge whose underside is the flap shroud) - the former fixed "
                            "shroud lip under the panel, moves with it; cut from WING_Main by CUTW_SplLip_%s" % s)
            # from here on: old-frame coordinates mapped with Mw (unchanged world placement), children parented to the panel
            # ---- A3. gooseneck arms (child) + fixed lugs + slots + seals
            arms = []; ainfo = []
            for u in hu:
                yw = wall_y(u); sk = whits(u, yP)[0]
                S = station(u); ya = ARM['A'][0]; ea = S['env'](ya)
                az = 0.5*(S['nbot'](ya)+S['fl'])
                if ea is not None: az = max(az, ea+0.013)
                az = min(az, S['ptop'](ya)-0.004)
                A = Vector((ya, az)); C = Vector((yP+ARM['C_dy'], max(az-0.010, SLOT['z0']+0.012))); B_ = Vector((yP, zP))
                N = 14; cl = [bez(A, C, B_, t/N) for t in range(N+1)]
                left = []; right = []
                for k, p in enumerate(cl):
                    tg = (cl[min(k+1, N)]-cl[max(k-1, 0)]).normalized(); nm = Vector((-tg.y, tg.x))
                    w = 0.5*(ARM['w0']+(ARM['w1']-ARM['w0'])*k/N)
                    left.append(p+nm*w); right.append(p-nm*w)
                prof = [tuple(p) for p in left]+[tuple(p) for p in reversed(right)]
                arms.append((*prism(Mw, prof, u-ARM['hw'], u+ARM['hw']), 0))
                arms.append((*prism(Mw, circ((yP, zP), ARM['boss_r'], 16), u-ARM['boss_hw'], u+ARM['boss_hw']), 0))
                # fixed fork lugs on the hinge line (bracket from the rear spar - visible part only) + bolt + heads
                lp = hull(circ((yP, zP), ARM['boss_r'], 16)+[(yP-ARM['lug_len'], zP-0.014), (yP-ARM['lug_len'], min(zP+0.004, sk-0.003))])
                for a, b in (ARM['lug_u'], (-ARM['lug_u'][1], -ARM['lug_u'][0])):
                    fix.append((*prism(Mw, lp, u+a, u+b), 0))
                fix.append((*prism(Mw, circ((yP, zP), ARM['bolt_r'], 10), u-ARM['bolt_hw'], u+ARM['bolt_hw']), 1))
                for a, b in (ARM['head_u'], (-ARM['head_u'][1], -ARM['head_u'][0])):
                    fix.append((*prism(Mw, circ((yP, zP), ARM['head_r'], 6, math.pi/6), u+a, u+b), 1))
                # slot through the fixed skin + its aft face (dark walls) and the rubber seal strips over it
                y0s = yP-SLOT['fwd']; y1s = yw+0.0012
                cuts.append((*box(Mw, u-SLOT['hw'], u+SLOT['hw'], y0s, y1s, SLOT['z0'], sk+0.012), 1))
                for a, b in ((SLOT['seal_gap'], SLOT['hw']+0.0015), (-SLOT['hw']-0.0015, -SLOT['seal_gap'])):
                    ny = 6; pr = []
                    for k in range(ny+1):
                        yy = y0s-0.0015+(y1s-0.0005-(y0s-0.0015))*k/ny; zz = whits(u+0.5*(a+b), yy)[0]
                        pr.append((yy, zz+0.0004))
                    top = pr; bot_ = [(yy, zz-SLOT['seal_t']) for yy, zz in reversed(pr)]
                    slotseal.append((*prism(Mw, top+bot_, u+a, u+b), 0))
                ainfo.append(dict(bl=round((Mw @ Vector((u, 0, 0))).x, 3), skin=round(sk, 4), wall=round(yw, 4)))
            ob = build('WING_SplArm_%s_%s' % (pn, s), arms, ['M_BayPrimer'], 'EXT_WingDetails', parent=o.name)
            ob['detail'] = ("Spoiler gooseneck bearing arms (TMJ Structures 5.2.4 goose neck hinges; crescent arms TMJ FC Fig. 50; hook in Fig. 57 "
                            "sect. B) from the panel nose forward-up to the hinge line %.0f mm ahead of the LE - geometry INFERRED, %d per panel; moves with the panel" % (PIV_DY*1000, P['n']))
            # ---- A5. TE seal
            seal = []; ns = 14; ymax = max(v.co.y for v in me.vertices)+yP          # back in the old frame
            def te_y(uu):
                y = ymax
                while y > 0.05 and zbot(uu, y) is None: y -= 0.002
                return y
            for k in range(ns):
                ua_ = x0+0.006+(x1-x0-0.012)*k/ns; ub_ = x0+0.006+(x1-x0-0.012)*(k+1)/ns
                pts = []
                for uu in (ua_, ub_):
                    ytt = te_y(uu); yA = ytt-SEAL['w']-0.004; yB = ytt-0.004
                    zA = zbot(uu, yA) or -0.03; zB = zbot(uu, yB) or -0.03
                    pts.append([(uu, yA, zA+0.0008), (uu, yB, zB+0.0008), (uu, yB, zB-SEAL['t']), (uu, yA, zA-SEAL['t'])])
                V = [tuple(Mw @ Vector(p)) for p in pts[0]+pts[1]]
                seal.append((V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 0))
            ob = build('WING_SplSeal_%s_%s' % (pn, s), seal, ['M_SealRubber'], 'EXT_WingDetails', parent=o.name)
            ob['detail'] = "Rubber seal ('special profile', TMJ Structures 5.2.4.3) along the spoiler TE underside, 16 x 3 mm - ESTIMATED; moves with the panel"
            # ---- A4. ground spoiler actuator
            if ua is not None:
                S = station(ua); ev = [S['env'](y) for y in [-0.022+0.002*k for k in range(19)]]; ev = [e for e in ev if e is not None]
                r0z = max(ACT['R0'][1], (max(ev)+0.016) if ev else -9.0, S['nbot'](0.004)+0.013)
                r0z = min(r0z, S['ptop'](0.004)-0.012)
                R0 = Vector((ua, ACT['R0'][0], r0z)); a_ = math.radians(ACT['ang'])
                B = R0-Vector((0.0, ACT['L0']*math.cos(a_), ACT['L0']*math.sin(a_)))
                Pv = Vector((ua, yP, zP))
                hp = hull(circ((R0.y, R0.z), ACT['eye_r']+0.003, 16)+[(0.012, R0.z-0.016), (0.012, R0.z+0.016)])
                horn = []
                for a, b in (ACT['horn_u'], (-ACT['horn_u'][1], -ACT['horn_u'][0])):
                    horn.append((*prism(Mw, hp, ua+a, ua+b), 0))
                horn.append((*prism(Mw, circ((R0.y, R0.z), 0.0032, 10), ua-ACT['pin_hw'], ua+ACT['pin_hw']), 1))
                ob = build('WING_SplHorn_%s_%s' % (pn, s), horn, ['M_BayPrimer', 'M_Chrome'], 'EXT_WingDetails', parent=o.name)
                ob['detail'] = "Ground spoiler actuator connection fitting on the panel nose face (TMJ FC Fig. 57 item 7) - ESTIMATED; moves with the panel"
                ywa = wall_y(ua)
                cuts.append((*box(Mw, ua-ACT['pocket_hw'], ua+ACT['pocket_hw'], ywa-ACT['pocket_fwd'], ywa+0.0012, ACT['pocket_z'][0], ACT['pocket_z'][1]), 0))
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
                    Rth = Pv+(Matrix.Rotation(math.radians(th), 4, 'X') @ (R0-Pv))
                    dd = (Rth-B).normalized(); dl = math.atan2(dd.z, dd.y)-a0
                    MB = Matrix.Translation(Mw @ B) @ Q0 @ Matrix.Rotation(dl, 4, 'X')
                    MR = Matrix.Translation(Mw @ Rth) @ Q0 @ Matrix.Rotation(dl, 4, 'X')
                    return MB, MR, (Rth-B).length
                strokes = []; prev = {}
                for ob_ in (obB, obR): ob_.rotation_mode = 'XYZ'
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
                                     monotonic=mono, overlap_min=round(ACT['barrel_len']+ACT['rod_len']-max(strokes), 4), B=[round(B.y, 4), round(B.z, 4)],
                                     R0=[round(R0.y, 4), round(R0.z, 4)])
            # LE lift at full deflection (old frame top LE corner)
            corner = Vector((0.5*(x0+x1), 0.0, (ztop(0.5*(x0+x1), 0.001) or 0.0)))
            Rc = Vector((0.5*(x0+x1), yP, zP))+(Matrix.Rotation(math.radians(P['deg']), 4, 'X') @ (corner-Vector((0.5*(x0+x1), yP, zP))))
            RS[pn] = dict(pivot=[round(v, 5) for v in o['pivot72']], x=[round(x0, 3), round(x1, 3)], lip=lipinfo, arms=ainfo,
                          le_lift_full=[round(Rc.y-corner.y, 4), round(Rc.z-corner.z, 4)])
            cuts.append((*loft(Mw, lipcut), 0))
        ob = build('WING_SplArmFix_'+s, fix, ['M_BayPrimer', 'M_Chrome'], 'EXT_WingDetails')
        ob['detail'] = "Spoiler gooseneck hinge fittings on the rear spar (fork lugs + bolt on the hinge line under the fixed skin) - ESTIMATED"
        ob = build('WING_SplSlotSeal_'+s, slotseal, ['M_SealRubber'], 'EXT_WingDetails')
        ob['detail'] = "Rubber seals over the bearing-arm cut-outs in the fixed upper trailing-edge panels (TMJ Structures 5.2.3; dark bands in TMJ FC Fig. 49)"
        cut = build('CUTW_SplLip_'+s, cuts, ['M_BayPrimer', 'M_Dark'], 'CUT_WingDet', cutter=True)
        cut['detail'] = "Removes the fixed shroud lip under each spoiler (now WING_SplNose), the bearing-arm slots and the actuator pockets (boolean on WING_Main)"
        boolmod(WM, 'SplLip_'+s, cut, 'TRANSFER', self_=True)
        R['spoilers_'+s] = RS
finally:
    prefs.keyframe_new_interpolation_type = interp0
sc.frame_set(0)
# =====================================================================  B. wingtip nav / strobe lights (unchanged from v0.72)
T = TIP
XM = 0.5*(T['x_in']+T['x_out']); XR = 0.5*(T['x_out']-T['x_in'])
def h_ex(t): return 1.0-0.85*max(0.0, abs(2*t-1)-0.75)/0.25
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
    parts.append((*dome(nc+nd*0.004, nd, 0.008, 10, 4), 4))
    sc_ = mx(T['stb_c']); sd = mx(T['stb_dir']).normalized()
    parts.append((*capsule(sc_+sd*0.004, sd, T['stb_r'], T['stb_len'], 18, 6), 2))
    parts.append((*tube(sc_-sd*0.002, sc_+sd*0.0055, T['stb_r']+0.0028, 18), 3))
    up = Vector((0, 0, 1)); side = sd.cross(up).normalized()
    parts.append((*tube(sc_+sd*0.010, sc_+sd*0.050, 0.0042, 10), 4))
    rv = []; rf = []
    for j in range(2):
        for k in range(9):
            th = math.pi*(0.15+0.7*k/8); r_ = T['stb_r']*0.85*0.9
            rv.append(tuple(sc_+sd*(0.008+0.040*j)+up*math.cos(th)*r_-side*math.sin(th)*r_))
    for k in range(8): rf.append((k, k+1, 9+k+1, 9+k))
    parts.append((rv, rf, 3))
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
if globals().get('BUILD_LIGHTS', True):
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
if globals().get('CHECKS', True):
    TW = obvh('WING_Main')
    for s in ('L', 'R'):
        TF = obvh('WING_Flap_'+s); TX = obvh('WING_SplArmFix_'+s)
        for pn, P in PANELS.items():
            o = bpy.data.objects['WING_Spoiler%s_%s' % (pn, s)]
            for th in (0.0, 5.0, 10.0, 20.0, 35.0, 50.0, P['deg']):
                D = o.matrix_world @ Matrix.Rotation(math.radians(th), 4, 'X') @ o.matrix_world.inverted()
                k = '%s_%s_%02.0f' % (pn, s, th)
                parts_ = [('panel', 'WING_Spoiler%s_%s'), ('nose', 'WING_SplNose_%s_%s'), ('arm', 'WING_SplArm_%s_%s'), ('seal', 'WING_SplSeal_%s_%s')]
                if P['act_bl']: parts_.append(('horn', 'WING_SplHorn_%s_%s'))
                for tag, part in parts_:
                    t = obvh(part % (pn, s), D)
                    chk[k+'_'+tag+'_wing'] = len(t.overlap(TW)); chk[k+'_'+tag+'_flap'] = len(t.overlap(TF))
                chk[k+'_arm_fix'] = len(obvh('WING_SplArm_%s_%s' % (pn, s), D).overlap(TX))
        for f in (0, 50, 100):
            sc.frame_set(f); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
            for pn in ('GndIn', 'GndOut'):
                chk['act_%s_%s_f%03d_rod_wing' % (pn, s, f)] = len(obvh('WING_SplActRod_%s_%s' % (pn, s)).overlap(TW))
                chk['act_%s_%s_f%03d_barrel_wing' % (pn, s, f)] = len(obvh('WING_SplActBarrel_%s_%s' % (pn, s)).overlap(TW))
        sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
R['checks'] = chk
oe = WM.evaluated_get(dg); me_ = oe.to_mesh(); R['wing_eval'] = [len(WM.data.vertices), len(me_.vertices)]; oe.to_mesh_clear()
R['actions'] = sorted(a.name for a in bpy.data.actions if a.name.startswith(('spoilers_gnd_', 'spoiler_roll_')))
R['verts'] = {n: len(bpy.data.objects[n].data.vertices) for n in bpy.data.objects.keys() if n.startswith(('WING_Spl', 'CUTW_SplLip'))}
result = R
