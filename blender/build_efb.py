# DO328JET  -  EFB TABLETS (v4, 2026-10-07).  Pipeline step 14d (after build_overhead.py, before build_glare.py).
# v4 (the author, systems pass: "turn the suction cups 90 degrees and raise the arm" + his cockpit still): the twin-cup base is turned 90 deg
#    on the glass (cups one above the other, bridge and pivot barrels horizontal) and the case no longer hangs 130 mm below the base.
# v3 (the author: "could we make the ipad mini mount a dual suction cup cradle like this" + video still 'cockpit pilot view', then the
# products he uses: PIVOT "Double Suction Cup Mount - 0.75-inch Ball Arm" (PM-809DBL-19) and the PIVOT A35A case for iPad mini 6 /
# A17 Pro; product photos on pivotcase.com).  Sizes ESTIMATED from the product photos (arm 19 cm = 7.48 in, 0.75 in balls):
#   base   two PanaVise suction cups (90 mm) 110 mm apart along the side-window glass, each with its flip lever, joined by a hinged
#          bridge (two vertical pivot barrels with T-handle knobs) carrying a 0.75 in ball
#   arm    double-socket arm, two clamp halves each with a wing knob, ball centre to ball centre ~0.14 m
#   plate  grey square PIVOT adapter plate (62 mm) with its 0.75 in ball, clipped into the case's rear receptacle
#   case   A35A: rugged bumper 148 x 208 x 16 mm, raised front lip, side grip ribs, rear receptacle + clip, folded kickstand,
#          strap slots, camera window; iPad mini 6 front glass; SCREEN = separate UV-mapped quad (CKPT_EFB_<s>_Screen, material
#          M_EFB_Screen_<s>, UV 0..1 over the 8.3-in active area, portrait) for the in-sim EFB / systems debug page later
# (v2: iPad mini in a generic cradle on a single suction cup; v1: 9.7-in iPad on a side-wall arm.)
# Objects (INT_Cockpit / INT_EFB): CKPT_EFBMount_L/R (base + arm + plate ball), CKPT_EFB_L/R (case, origin on the plate ball so it can
# be re-aimed), CKPT_EFB_L/R_Screen (child of the case).
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
PALETTE.update({'M_EFB_Case': (0.045, 0.045, 0.05, 1), 'M_EFB_CaseDark': (0.02, 0.02, 0.022, 1), 'M_EFB_Glass': (0.01, 0.01, 0.012, 1),
                'M_EFB_Mount': (0.07, 0.07, 0.075, 1), 'M_EFB_Ball': (0.03, 0.03, 0.035, 1), 'M_EFB_Metal': (0.55, 0.56, 0.58, 1),
                'M_EFB_Cup': (0.10, 0.10, 0.11, 1), 'M_EFB_Plate': (0.42, 0.43, 0.45, 1), 'M_EFB_Logo': (0.05, 0.05, 0.055, 1),
                'M_EFB_Screen_L': (0.01, 0.015, 0.025, 1), 'M_EFB_Screen_R': (0.01, 0.015, 0.025, 1)})
EFB = dict(base_sta=3.660, base_wl=2.950,             # twin-cup base on the side-window glass (searched to stay inside the glass edge)
           eye=(0.50, 3.94, 3.08),                    # captain design eye (mirrored for the F/O) - the tablet faces it
           case=(148.0, 208.0, 16.0),                 # A35A on an iPad mini 6 (134.8 x 195.4 x 6.3 mm), mm
           scr=(116.0, 176.6),                        # iPad mini 6 8.3-in active area, portrait, mm
           arm_in=0.220, drop=0.0, aft=0.0,           # case centre: inboard of the base along the glass normal (v4: no extra drop -
                                                      # the arm is raised; v3 hung the case 130 mm lower; 0.22 gives the real ~145 mm
                                                      # ball-to-ball arm), far enough inboard that the base stays BEHIND the screen plane
           tilt_k=0.35, cup_r=45.0, cup_dx=55.0, clear=8.0,
           cups_vertical=True, base_dy=80.0)          # v4 (the author 2026-10-07): cups turned 90 deg - one above the other on the glass;
                                                      # base searched from 80 mm higher up the glass (case centre WL 2.88, was 2.71)
EFB.update(globals().get('EFB_OVR', {}))                # quick what-ifs from the runner
scn = bpy.context.scene; vl = bpy.context.view_layer
for o in [o for o in bpy.data.objects if o.name.startswith(("CKPT_EFB",))]:
    me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
C_CK = bpy.data.collections["INT_Cockpit"]
C_E = bpy.data.collections.get("INT_EFB") or bpy.data.collections.new("INT_EFB")
if C_E.name not in [c.name for c in C_CK.children]: C_CK.children.link(C_E)
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), V
GT, _ = wtree(bpy.data.objects["GLASS_Cockpit"])
def glass_edge_loop(rn):
    """the reveal's boundary loop at the glass (world points)"""
    ro = bpy.data.objects[rn]; me = ro.data; Wr = ro.matrix_world
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    seen = set(); loops = []
    for e in [e for e in bm.edges if e.is_boundary]:
        if e.index in seen: continue
        loop = []; cur = e; v = e.verts[0]
        while True:
            seen.add(cur.index); loop.append(Wr @ v.co); v = cur.other_vert(v)
            nxt = [x for x in v.link_edges if x.is_boundary and x.index not in seen]
            if not nxt: break
            cur = nxt[0]
        loops.append(loop)
    bm.free()
    return min(loops, key=lambda L: sum(GT.find_nearest(p)[3] for p in L)/len(L))
def seg_d(p, a, b):
    ab = b-a; t = max(0.0, min(1.0, (p-a).dot(ab)/max(1e-12, ab.dot(ab)))); return (p-(a+ab*t)).length
def inside(p, poly):
    c = False; n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i+1) % n]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x: c = not c
    return c
def wing(acc, z0, span=40.0, w=9.0, t=5.0, hub=7.0, hub_h=12.0, mat='M_EFB_Mount'):
    """butterfly knob along local +Z: hub + two lobes"""
    acc.add(lathe([(z0, 0), (z0, hub), (z0+hub_h-2.0, hub*0.9), (z0+hub_h, 0)], 20, mat=mat), True)
    lobe = resample(hull(circ(w/2, 16, (-span/2+w/2, 0))+circ(w/2, 16, (span/2-w/2, 0))+circ(hub*0.8, 16)), 40)
    acc.add(prism(lobe, z0+hub_h-t-1.0, z0+hub_h-1.0, bev=1.2, nb=2, mats=(mat,)*3), True)
made = []; info = {}
for side, s in (('L', 1), ('R', -1)):
    # ---------------------------------------------------------------- glass frame + base position inside the glass edge
    h = GT.ray_cast(Vector((s*0.3, EFB['base_sta'], EFB['base_wl'])), Vector((s, 0, 0)), 1.5)
    if h[0] is None: info[side] = 'glass miss'; continue
    gp0 = h[0]; gn = h[1].normalized()
    if gn.x*s > 0: gn = -gn                                                    # inward (into the cockpit)
    up = Vector((0, 0, 1)); side_v = gn.cross(up).normalized(); up = side_v.cross(gn).normalized()
    G0 = Matrix(((side_v.x, up.x, gn.x, gp0.x), (side_v.y, up.y, gn.y, gp0.y), (side_v.z, up.z, gn.z, gp0.z), (0, 0, 0, 1)))
    Gi = G0.inverted()
    poly = [Vector(((Gi @ p).x*1000, (Gi @ p).y*1000)) for p in glass_edge_loop("CKPT_Reveal_SideWin_"+side)]
    best = None
    for dy in range(-80, 81, 5):
        for dx in range(-120, 121, 5):
            ok = True
            for sx in (-1, 1):
                cc = Vector((dx, dy+sx*EFB['cup_dx'])) if EFB['cups_vertical'] else Vector((dx+sx*EFB['cup_dx'], dy))
                if not inside(cc, poly) or min(seg_d(cc, poly[i], poly[(i+1) % len(poly)]) for i in range(len(poly))) < EFB['cup_r']+EFB['clear']:
                    ok = False; break
            if ok:
                d = dx*dx+(dy-EFB['base_dy'])**2
                if best is None or d < best[0]: best = (d, dx, dy)
    dx, dy = (best[1], best[2]) if best else (0, 0)
    gp = G0 @ Vector((dx*mm, dy*mm, 0.0)); h2 = GT.ray_cast(gp+gn*0.05, -gn, 0.2); gp = h2[0] if h2[0] else gp
    G = Matrix(((side_v.x, up.x, gn.x, gp.x), (side_v.y, up.y, gn.y, gp.y), (side_v.z, up.z, gn.z, gp.z), (0, 0, 0, 1)))
    Gb = G @ Matrix.Rotation(math.radians(90.0), 4, 'Z') if EFB['cups_vertical'] else G     # v4: base turned 90 deg on the glass
    mb = MB(); ga = Acc(Gb, mb); DX = EFB['cup_dx']; R = EFB['cup_r']
    # ---------------------------------------------------------------- base: two suction cups, levers, hinged bridge, ball
    for sx in (-1, 1):
        cx = sx*DX
        ga.add(lathe([(0.3, 0), (0.3, R-1.0), (1.2, R), (2.4, R-1.2), (5.0, R*0.80), (9.0, R*0.58), (13.0, R*0.47), (17.0, R*0.42), (18.0, 0)], 48,
                     c=(cx, 0.0), mat='M_EFB_Cup'), True)                                                  # cup + body
        lp = [(x+cx, y+6.0) for x, y in rr_loop(14.0, 21.0, 6.0, 3)]
        ga.add(prism(lp, 16.5, 24.0, bev=1.5, nb=2, mats=('M_EFB_Mount',)*3), True)                       # flip lever
        ga.add(box(cx-9.0, cx+9.0, 18.0, 25.0, 23.5, 24.6, 'M_EFB_Logo', r=1.5))                         # 'PRESS' pad
        bx_ = cx-sx*(R*0.42+8.0)                                                                         # hinge barrel (vertical)
        Acc(Gb @ T(bx_, 0, 30.0) @ Matrix.Rotation(math.radians(-90), 4, 'X'), mb).add(
            lathe([(-26.0, 0), (-26.0, 8.5), (26.0, 8.5), (26.0, 0)], 20, mat='M_EFB_Mount'), True)
        tz = 26.0 if sx > 0 else -26.0                                                                  # T-handle at one end
        Acc(Gb @ T(bx_, tz, 30.0) @ Matrix.Rotation(math.radians(-90 if sx > 0 else 90), 4, 'X'), mb).add(
            lathe([(0.0, 0), (0.0, 3.5), (9.0, 3.5), (9.0, 0)], 12, mat='M_EFB_Metal'), True)
        ty = tz+sx*12.0
        ga.add(box(bx_-13.0, bx_+13.0, ty-4.0, ty+4.0, 26.0, 34.0, 'M_EFB_Mount', r=2.5))
        ga.add(box(min(bx_, sx*R*0.42), max(bx_, sx*R*0.42), -9.0, 9.0, 14.0, 22.0, 'M_EFB_Mount', r=2.0))   # cup post -> barrel
    bxl = DX-(R*0.42+8.0)
    ga.add(box(-bxl+6.0, bxl-6.0, -17.0, 17.0, 22.0, 40.0, 'M_EFB_Mount', r=3.0))                       # bridge
    ga.add(lathe([(40.0, 0), (40.0, 10.0), (45.0, 8.5), (50.0, 6.5), (50.0, 0)], 28, mat='M_EFB_Mount'), True)   # ball stem
    b1 = G @ Vector((0, 0, 0.0595))
    v, f = rbox(tuple(b1), (0.0095, 0.0095, 0.0095), None, r=0.00945, seg=3); mb.add(v, f, 'M_EFB_Ball')
    # ---------------------------------------------------------------- case frame (faces the pilot's eye, portrait)
    c = gp+gn*EFB['arm_in']+Vector((0, 0, -EFB['drop']))+Vector((0, EFB['aft'], 0))
    eye = Vector((s*EFB['eye'][0], EFB['eye'][1], EFB['eye'][2]))
    d = eye-c; n = Vector((d.x, d.y, d.z*EFB['tilt_k'])).normalized()
    ex = Vector((0, 0, 1)).cross(n).normalized(); ey = n.cross(ex).normalized()
    M = Matrix(((ex.x, ey.x, n.x, c.x), (ex.y, ey.y, n.y, c.y), (ex.z, ey.z, n.z, c.z), (0, 0, 0, 1)))
    CW, CH, CT = EFB['case']
    b2 = M @ Vector((0, 0, -(CT/2+19.0)*mm))                                                            # plate ball
    # ---------------------------------------------------------------- arm: double socket, two clamp halves with wing knobs
    ax = (b2-b1); L = ax.length*1000; az = ax.normalized()
    rx = az.cross(Vector((0, 0, 1))); rx = rx.normalized() if rx.length > 1e-6 else Vector((1, 0, 0)); ry = az.cross(rx)
    A = Matrix(((rx.x, ry.x, az.x, b1.x), (rx.y, ry.y, az.y, b1.y), (rx.z, ry.z, az.z, b1.z), (0, 0, 0, 1)))
    aa = Acc(A, mb); sec = rr_loop(13.0, 11.0, 5.0, 3)
    aa.add(prism(sec, -13.0, L/2-0.6, bev=4.0, nb=2, mats=('M_EFB_Mount',)*3, bev0=10.0), True)
    aa.add(prism(sec, L/2+0.6, L+13.0, bev=10.0, nb=2, mats=('M_EFB_Mount',)*3, bev0=4.0), True)
    for zk in (0.30, 0.70):
        wing(Acc(A @ T(0, 0, L*zk) @ Matrix.Rotation(math.radians(90), 4, 'Y'), mb), 12.0)
    # ---------------------------------------------------------------- PIVOT adapter-plate ball stem (plate itself is on the case)
    pz = -CT/2
    Acc(M, mb).add(lathe([(pz-19.0, 0), (pz-19.0, 6.0), (pz-11.0, 7.5), (pz-7.6, 11.0), (pz-7.4, 11.0), (pz-7.4, 0)], 24, mat='M_EFB_Mount'), True)
    v, f = rbox(tuple(b2), (0.0095, 0.0095, 0.0095), None, r=0.00945, seg=3); mb.add(v, f, 'M_EFB_Ball')
    mt = mb.build("CKPT_EFBMount_%s" % side, C_E, origin=tuple(gp))
    mt["detail"] = ("EFB mount v4 = PIVOT double suction-cup mount, 0.75 in ball arm (PM-809DBL-19): two 90 mm PanaVise cups 110 mm apart, "
                    "one above the other on the side-window glass with flip levers, hinged bridge with T-handle knobs, ball, double-socket arm (%.0f mm ball to "
                    "ball) with two wing knobs, adapter ball on the case - product photos pivotcase.com; sizes ESTIMATED" % L)
    made.append(mt.name)
    # ---------------------------------------------------------------- A35A case + iPad mini 6
    cb = MB(); ca = Acc(M, cb)
    outer = rr_loop(CW/2, CH/2, 14.0, 5)
    ca.add(prism(outer, -CT/2, 4.6, bev=2.0, nb=2, mats=('M_EFB_Case', 'M_EFB_Case', 'M_EFB_Glass'), bev0=2.5), True)   # bumper body, glass top
    inner = rr_loop(64.8, 94.8, 7.0, 5)
    ca.add(ring_loft([(offset(outer, -0.6), 4.2), (offset(outer, -0.6), 6.4), (offset(outer, -1.8), CT/2), (offset(inner, 1.4), CT/2),
                      (inner, 6.6), (inner, 4.2)], 'M_EFB_Case'), True)                                        # raised front lip
    for sx in (-1, 1):                                                                                  # side grip ribs
        for k in range(-5, 6):
            x0_, x1_ = (CW/2-0.2, CW/2+1.0) if sx > 0 else (-CW/2-1.0, -CW/2+0.2)
            ca.add(box(x0_, x1_, k*9.0-2.0, k*9.0+2.0, -4.0, 2.0, 'M_EFB_CaseDark', r=0.4))
    ca.add(box(-26.0, 26.0, -30.0, 30.0, -CT/2-5.0, -CT/2+0.5, 'M_EFB_Case', r=3.0))                    # rear receptacle
    ca.add(box(-24.0, 24.0, 22.0, 34.0, -CT/2-6.2, -CT/2-4.5, 'M_EFB_CaseDark', r=2.0))                 # clip tab
    ca.add(box(-31.0, 31.0, -31.0, 31.0, -CT/2-7.5, -CT/2-5.0, 'M_EFB_Plate', r=7.0))                   # PIVOT plate
    ca.add(lathe([(-CT/2-7.9, 0), (-CT/2-7.9, 15.0), (-CT/2-7.4, 15.0), (-CT/2-7.4, 0)], 32, mat='M_EFB_Logo'), True)   # logo pad
    for k in (-1, 0, 1):
        for sy in (-1, 1): ca.add(box(k*12.0-3.0, k*12.0+3.0, sy*26.0-1.5, sy*26.0+1.5, -CT/2-7.7, -CT/2-7.3, 'M_EFB_Logo'))   # plate slots
    ca.add(box(-33.0, 33.0, -40.0, -34.0, -CT/2-2.6, -CT/2+0.3, 'M_EFB_Case', r=1.5))                  # folded kickstand: top bar
    ca.add(box(-22.0, 22.0, -90.0, -84.0, -CT/2-2.6, -CT/2+0.3, 'M_EFB_Case', r=1.5))                  #                   bottom bar
    for sx in (-1, 1):
        Acc(M @ T(sx*27.5, -62.0, 0) @ Matrix.Rotation(math.radians(sx*-11.0), 4, 'Z'), cb).add(
            box(-3.0, 3.0, -27.0, 27.0, -CT/2-2.6, -CT/2+0.3, 'M_EFB_Case', r=1.5))                       #                   legs
    for sx in (-1, 1): ca.add(box(sx*36.0-12.0, sx*36.0+12.0, 72.0, 78.0, -CT/2-1.4, -CT/2+0.3, 'M_EFB_CaseDark', r=3.0))   # strap slots
    ca.add(box(-CW/2+8.0, -CW/2+32.0, CH/2-32.0, CH/2-8.0, -CT/2-1.6, -CT/2+0.3, 'M_EFB_Plate', r=6.0))   # camera window
    ca.add(lathe([(-CT/2-2.0, 0), (-CT/2-2.0, 5.5), (-CT/2-1.2, 5.5), (-CT/2-1.2, 0)], 20, c=(-CW/2+16.0, CH/2-16.0), mat='M_EFB_CaseDark'), True)
    Mt = Matrix.Translation(b2) @ M.to_3x3().to_4x4()
    tab = cb.build("CKPT_EFB_%s" % side, C_E, frame=Mt)
    tab["detail"] = ("EFB = iPad mini 6 in a PIVOT A35A case (rugged bumper, raised lip, grip ribs, rear receptacle with the PIVOT plate "
                     "and clip, folded kickstand, strap slots, camera window), portrait, facing the %s's eye; origin on the mount ball; "
                     "sizes ESTIMATED from the product photos" % ('captain' if s > 0 else 'first officer'))
    made.append(tab.name)
    # ---------------------------------------------------------------- screen: UV-mapped quad (EFB gauge surface)
    sw, sh = EFB['scr'][0]/2*mm, EFB['scr'][1]/2*mm; zs = 5.4*mm          # 0.8 mm proud of the glass (4.6): at 0.06 mm the sim's
    # vertex quantisation let the opaque glass cover the gauge (screen black in the sim, 2026-10-07); still under the 6.6 mm lip
    smesh = bpy.data.meshes.new("CKPT_EFB_%s_Screen" % side)
    smesh.from_pydata([(-sw, -sh, zs), (sw, -sh, zs), (sw, sh, zs), (-sw, sh, zs)], [], [(0, 1, 2, 3)]); smesh.update()
    uvl = smesh.uv_layers.new(name="UVMap")
    for li, (u_, v_) in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = (u_, v_)
    smesh.materials.append(mat('M_EFB_Screen_%s' % side))
    so = bpy.data.objects.new("CKPT_EFB_%s_Screen" % side, smesh); C_E.objects.link(so)
    so.parent = tab; so.matrix_parent_inverse = Matrix.Identity(4); so.matrix_basis = Mt.inverted() @ M
    so["detail"] = ("iPad mini 6 active area %.1f x %.1f mm, UV 0..1 (u across, v up, portrait) - surface for the EFB / systems "
                    "debug gauge (material M_EFB_Screen_%s)" % (EFB['scr'][0], EFB['scr'][1], side))
    so["single_sided"] = True
    made.append(so.name)
    info[side] = dict(base_behind_screen_mm=round(-(b1-c).dot(n)*1000, 1), base=[round(v_, 3) for v_ in gp], base_shift_mm=[dx, dy], case_centre=[round(v_, 3) for v_ in c],
                      normal=[round(v_, 3) for v_ in n], arm_ball_to_ball_mm=round(L, 1))
vl.update()
X = {}
names = ["CKPT_Liner", "CKPT_SideConsole_L", "CKPT_SideConsole_R", "CKPT_Seat_L", "CKPT_Seat_R", "CKPT_Tiller", "CKPT_Panel",
         "CKPT_PanelWing_L", "CKPT_PanelWing_R", "CKPT_Glareshield", "GLASS_Cockpit", "CKPT_Reveal_SideWin_L", "CKPT_Reveal_SideWin_R",
         "CKPT_Reveal_Windshield_L", "CKPT_Reveal_Windshield_R", "CKPT_Yoke_L", "CKPT_Yoke_R", "CKPT_Column_L", "CKPT_Column_R"]
T_ = {n: wtree(bpy.data.objects[n])[0] for n in names if bpy.data.objects.get(n)}
for m in made:
    tm = wtree(bpy.data.objects[m])[0]
    for n, t in T_.items():
        k = len(tm.overlap(t))
        if k: X["%s|%s" % (m, n)] = k
bpy.ops.wm.save_mainfile()
result = {"made": made, "info": info, "overlaps": X}
