# DO328JET cabin fix batch cpm5 (2026-10-25) - forward partition + door area.  the author: "Yup go for the partition and door area"; photos
#   p60 (cabin looking forward), p61 (cockpit through the door), p62 (RH bulkhead), p63 (main door from inside), p64 (RH forward exit);
#   "You can leave out the crew name board".  Photos are local reference only.
#   Runs in BACKGROUND on the main file, saves a COPY:  blender -b <main.blend> --python _cpm5_build.py -- <out.blend> <result.json> [sections]
#   sections (comma list, default all): colours, exit, door, bulk, exitR, hatch, maindoor, curtain
#   colours   bulkhead upholstery (LH entrance bulkhead + RH partition panel) dark slate (p60 / p62: not the bright blue); FA seat cushions
#             charcoal, harness straps navy (p60) - new materials on the FA seat objects only
#   exit      the EXIT sign hanging over the cockpit doorway moves to a '<EXIT' box on the FA seat's top housing, under the passenger
#             information panel, arrow to the main door (p60); its lit twin moves with it (CAB_LitExit)
#   door      FLIGHT DECK DOOR / AUTHORIZED PERSONNEL ONLY placard + a door viewer on the cockpit door's cabin face (p60); child of the door
#   bulk      two LIFE VEST UNDER YOUR SEAT / FASTEN SEAT BELT WHILE SEATED placards on the RH partition panel (p62)
#   exitR     on the frame forward of the RH Type III exit: vertical red EXIT strip, pictogram strip (4 steps), EMERGENCY EXIT WEIGHT
#             30.2 LBS / 13.7 KG placard (p62 / p64)
#   hatch     REMOVE COVER AND PULL HANDLE on the exit handle cover (p64) - child of the hatch trim (exterior model)
#   maindoor  OPEN placard + vertical EXIT on the lining at the main door's forward edge (p63)
#   curtain   gathered bronze curtain stowed against the forward partition outboard of the FA seat (p63: the curtain at the door's forward
#             side; its colour reads brown / bronze, not navy)
import bpy, bmesh, math, json, sys, time, traceback, hashlib, os
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A_ = sys.argv[sys.argv.index('--') + 1:]; OUT, RES = A_[0], A_[1]
SECTIONS = A_[2].split(',') if len(A_) > 2 else ['colours', 'exit', 'door', 'bulk', 'exitR', 'hatch', 'maindoor', 'curtain']
SCR = r"C:\dev\do328jet\blender"; TAG = 'cpm5'; made = []; R = {'sections': SECTIONS, 'checks': {}, 'err': None, 't0': time.strftime('%H:%M:%S')}
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def save_res(): json.dump(R, open(RES, 'w'), indent=1)
try:
    R['base_md5'] = md5(bpy.data.filepath)
    exec(open(SCR + r"\geo_lib.py", encoding="utf-8").read())
    CG = {}; exec(open(SCR + r"\cabin_geom.py", encoding="utf-8").read(), CG)
    D = bpy.data; scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0)
    FW = CG['FLOOR_WL']; CK = R['checks']
    def M(name): return D.materials[name]
    def lin(c): return ((c / 255 + 0.055) / 1.055) ** 2.4
    def bvh_world(o):
        dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); Mw = o.matrix_world
        V = [Mw @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; mi = [p.material_index for p in me.polygons]
        mats = [m.name if m else '' for m in me.materials]; oe.to_mesh_clear()
        return BVHTree.FromPolygons(V, F), V, F, mi, mats
    def overlaps(A, B):
        out = {}; TB = {}
        for a in A:
            ta = bvh_world(a)[0]
            for b in B:
                if b is a or b.type != 'MESH': continue
                if b.name not in TB: TB[b.name] = bvh_world(b)[0]
                k = len(ta.overlap(TB[b.name]))
                if k: out[a.name + '|' + b.name] = k
        return out
    _TS = D.scenes.new('_cpm5_txt'); _TVL = _TS.view_layers[0]
    def text_vf(body, size, extrude=0.0002, align='CENTER', res=4):
        cu = D.curves.new("_c5txt", 'FONT'); cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'; cu.resolution_u = res
        o = D.objects.new("_c5txt", cu); _TS.collection.objects.link(o); _TVL.update()
        me = D.meshes.new_from_object(o.evaluated_get(_TVL.depsgraph))
        D.objects.remove(o); D.curves.remove(cu)
        V = [v.co.copy() for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; D.meshes.remove(me)
        return V, F
    def frame(c, nn, up=(0, 0, 1)):
        """plane frame at c, normal nn (towards the viewer): ex = viewer's right, ez = up in the plane"""
        nn = Vector(nn).normalized(); ez = Vector(up) - nn * Vector(up).dot(nn); ez.normalize(); ex = ez.cross(nn).normalized()
        c = Vector(c); return (lambda a, b, d: c + ex * a + ez * b + nn * d), ex, ez, nn
    def rrect(w, h, r, n=3): return fillet(ccw([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]), r, n)
    def text_on(mb, f, label, size, a0, b0, d0, mt, rot=0.0, align='CENTER'):
        V, F = text_vf(label, size, 0.0002, align)
        ca, sa = math.cos(rot), math.sin(rot)
        mb.add(([f(a0 + v.x * ca - v.y * sa, b0 + v.x * sa + v.y * ca, d0 + v.z) for v in V], F), mt)
    def ray_obj(objs):
        V = []; F = []; owner = []
        for o in objs:
            T, VO, FO, mi, mats = bvh_world(o); off = len(V); V += VO; F += [tuple(off + i for i in f) for f in FO]
            owner += [(o.name, mats[m] if m < len(mats) else '') for m in mi]
        return BVHTree.FromPolygons(V, F), owner
    def hit(T, org, d, L=3.0):
        h = T.ray_cast(Vector(org), Vector(d).normalized(), L)
        return h if h[0] is not None else None
    def newobj(name, mb, colls, props, parent=None, sharp=40):
        old = D.objects.get(name)
        if old is not None: kill(old)
        me = mb.mesh(name, sharp=sharp); o = D.objects.new(name, me)
        for c in colls: c.objects.link(o)
        for k, v in props.items(): o[k] = v
        o["tag"] = TAG; made.append(name)
        if parent is not None: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
        return o
    def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
    M_PLAC = M('M_PlacardWhite'); M_RED = M('M_ExitSignRed'); M_SIGNF = M('M_ExitSignFace'); M_DARK = M('M_PSUDark'); M_LITR = M('M_OH_LitR')
    M_GREY = M('M_LavGrey'); M_CHR = D.materials.get('M_OH_Chrome') or M('M_Chrome'); M_SCR = M('M_ScreenDark')
    M_ORANGE = mat("M_PictoOrange", (lin(232), lin(140), lin(30), 1), 0.0, 0.5)
    M_PRED = mat("M_PlacardRed", (lin(176), lin(26), lin(26), 1), 0.0, 0.55)
    C_FUR = D.collections.get('INT_Furnishing') or D.collections['INT_Cabin']; C_OH = D.collections['INT_Overhead']

    # ===================================================================================== colours
    if 'colours' in SECTIONS:
        bf = M('M_BulkheadFabric'); bf.diffuse_color = (lin(62), lin(66), lin(78), 1.0); bf.roughness = 0.88
        M_CUSH = mat("M_FACushionDark", (lin(40), lin(42), lin(46), 1), 0.0, 0.55)
        M_STRAP = mat("M_FAStrapNavy", (lin(32), lin(48), lin(100), 1), 0.0, 0.70)
        swaps = {}
        for o in D.objects:
            if o.type != 'MESH' or not o.name.startswith('CAB_FASeat'): continue
            for s_ in o.material_slots:
                if s_.material and s_.material.name == 'M_FALeather': s_.material = M_CUSH; swaps[o.name] = swaps.get(o.name, 0) + 1
                elif s_.material and s_.material.name == 'M_FAStrap': s_.material = M_STRAP; swaps[o.name] = swaps.get(o.name, 0) + 1
        CK['fa_slot_swaps'] = swaps
        users = {}
        for o in D.objects:
            if o.type == 'MESH':
                for m_ in o.data.materials:
                    if m_ and m_.name in ('M_BulkheadFabric', 'M_FALeather', 'M_FAStrap'): users.setdefault(m_.name, set()).add(o.name)
        CK['material_users_after'] = {k: sorted(v) for k, v in users.items()}
        save_res()

    # ===================================================================================== exit: '<EXIT' box on the FA housing
    if 'exit' in SECTIONS:
        ES = D.objects['CAB_ExitSigns']; LE = D.objects['CAB_LitExit']; dropped = {}
        for o in (ES, LE):
            Wm = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
            kill_f = [f for f in bm.faces if (Wm @ f.calc_center_median()).y < 6.0]
            dropped[o.name] = len(kill_f); bmesh.ops.delete(bm, geom=kill_f, context='FACES')
            loose = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=loose, context='VERTS'); bm.to_mesh(o.data); bm.free(); o.data.update()
        CK['doorway_sign_faces_removed'] = dropped
        FA = [D.objects[n] for n in ('CAB_FASeatUnit', 'CAB_FASeatPanel') if n in D.objects]
        TF, own = ray_obj(FA)
        xc, zc = 0.430, 3.150
        h_ = hit(TF, (xc, 5.60, zc), (0, -1, 0))
        if not h_: raise RuntimeError('FA housing face not found for the EXIT box')
        yh = h_[0].y; CK['exit_box_face'] = [round(yh, 4), own[h_[2]]]
        BW, BH, BD = 0.140, 0.066, 0.026
        f, ex, ez, nn = frame((xc, yh, zc), (0, 1, 0))
        mb = MB()
        mb.add(pillow(rrect(BW, BH, 0.008), BD, 0.004, f), M_SIGNF)                                   # box housing
        fz = lambda d: (lambda a, b, c: f(a, b, d + c))
        mb.add(pillow(rrect(BW - 0.010, BH - 0.012, 0.005), 0.0006, 0.0002, fz(BD)), M_PLAC)         # face
        tri = ccw([(-0.058, 0.0), (-0.040, 0.013), (-0.040, -0.013)])                                  # arrow to the viewer's left (main door)
        mb.add(pillow(tri, 0.0004, 0.0, fz(BD + 0.0006)), M_RED)
        text_on(mb, f, "EXIT", 0.030, 0.012, -0.001, BD + 0.0006, M_RED)
        bx = newobj('CAB_ExitSignFA', mb, [C_OH], {'detail': "'<EXIT' box on the FA seat top housing under the passenger information panel, arrow to the main door (cpm5, photo p60); "
                                                            "replaces the sign that hung over the cockpit doorway; lit twin in CAB_LitExit"})
        lt = MB(); lt.add(pillow(tri, 0.0004, 0.0, fz(BD + 0.0011)), M_LITR); text_on(lt, f, "EXIT", 0.030, 0.012, -0.001, BD + 0.0011, M_LITR)
        bm = bmesh.new(); bm.from_mesh(LE.data); Wi = LE.matrix_world.inverted(); mi_l = list(LE.data.materials).index(M_LITR) if M_LITR in list(LE.data.materials) else 0
        base = len(bm.verts); vv = [bm.verts.new(Wi @ Vector(p)) for p in lt.v]; bm.verts.ensure_lookup_table()
        for fc in lt.f:
            try: nf = bm.faces.new([vv[i] for i in fc]); nf.material_index = mi_l
            except ValueError: pass
        bm.to_mesh(LE.data); bm.free(); LE.data.update()
        CK['litexit_tris'] = tris(LE); CK['exit_box_tris'] = tris(bx)
        vl.update()
        CK['exit_box_clash'] = overlaps([bx], [D.objects[n] for n in ('CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_FA_InfoPanel', 'CAB_FA_Panel', 'CAB_FCD_JambL', 'CAB_FCD_Door', 'CAB_Liner') if n in D.objects])
        save_res()

    # ===================================================================================== door: placard + viewer on the cockpit door
    if 'door' in SECTIONS:
        DR = D.objects['CAB_FCD_Door']; yf = 5.0205                                                    # door slab cabin face (build_fcdoor D y0 + t)
        TD_, _o = ray_obj([DR]); h_ = hit(TD_, (-0.05, 5.30, 3.18), (0, -1, 0))
        if h_: yf = h_[0].y
        CK['door_face_y'] = round(yf, 4)
        mb = MB()
        f, ex, ez, nn = frame((-0.050, yf, 3.180), (0, 1, 0))
        mb.add(pillow(rrect(0.150, 0.046, 0.004), 0.0008, 0.0003, f), M_PLAC)
        mb.add(plate_hole(rrect(0.144, 0.040, 0.003), rrect(0.140, 0.036, 0.002), 0.0002, lambda a, b, c: f(a, b, 0.0008 + c), n=24), M_PRED)
        text_on(mb, f, "FLIGHT DECK DOOR", 0.0105, 0.0, 0.0065, 0.0008, M_PRED)
        text_on(mb, f, "AUTHORIZED PERSONNEL ONLY", 0.0068, 0.0, -0.0085, 0.0008, M_PRED)
        g, _a, _b, _c = frame((-0.050, yf, 3.020), (0, 1, 0))                                         # door viewer: square bezel + dark lens
        mb.add(plate_hole(rrect(0.046, 0.052, 0.006), rrect(0.032, 0.038, 0.004), 0.0012, g, n=24), M_GREY)
        mb.add(pillow(rrect(0.032, 0.038, 0.004), 0.0004, 0.0, g), M_SCR)
        dp = newobj('CAB_FCD_DoorPlacard', mb, list(DR.users_collection), {'detail': "FLIGHT DECK DOOR / AUTHORIZED PERSONNEL ONLY placard and a door viewer on the cockpit door's cabin face "
                                                                                       "(cpm5, photo p60); child of CAB_FCD_Door (slides with it), max 1.2 mm proud (pocket skin 2 mm)"}, parent=DR)
        CK['door_placard_tris'] = tris(dp)
        # the door slides into the RH pocket: check the placard against the pocket skin / partition trim through the clip
        sw = {}
        if DR.animation_data and DR.animation_data.action:
            for f_ in (0, 25, 50, 75, 100):
                scn.frame_set(f_); vl.update()
                k_ = overlaps([dp], [D.objects[n] for n in ('CAB_FCD_PocketSkin', 'CAB_PartitionFwdTrim', 'CAB_FCD_JambL', 'CAB_FCD_Head') if n in D.objects])
                if k_: sw[str(f_)] = k_
            scn.frame_set(0); vl.update()
        CK['door_placard_sweep'] = sw
        save_res()

    # ===================================================================================== bulk: LIFE VEST placards on the RH partition panel
    if 'bulk' in SECTIONS:
        PT = D.objects['CAB_PartitionFwdTrim']; TP, own = ray_obj([PT]); mb = MB(); log = []
        for xc in (-0.640, -0.880):
            zc = 3.040; h_ = None
            for dz in (0.0, -0.04, -0.08, -0.12):
                h_ = hit(TP, (xc, 5.60, zc + dz), (0, -1, 0))
                if h_ and own[h_[2]][1] == 'M_BulkheadFabric': zc = zc + dz; break
                h_ = None
            if not h_: log.append([xc, 'no fabric hit']); continue
            nrm = h_[1] if h_[1].y > 0 else -h_[1]
            f, ex, ez, nn = frame(h_[0], nrm)
            mb.add(pillow(rrect(0.112, 0.034, 0.005), 0.0010, 0.0004, f), M_PLAC)
            mb.add(plate_hole(rrect(0.110, 0.032, 0.004), rrect(0.107, 0.029, 0.003), 0.0002, lambda a, b, c, f=f: f(a, b, 0.0010 + c), n=24), M_GREY)
            text_on(mb, f, "LIFE VEST UNDER YOUR SEAT", 0.0056, 0.0, 0.0068, 0.0010, M_DARK)
            mb.add(box(f(0.0, 0.0, 0.0011), ex, ez, nn, 0.046, 0.0003, 0.0001), M_DARK)
            text_on(mb, f, "FASTEN SEAT BELT WHILE SEATED", 0.0056, 0.0, -0.0068, 0.0010, M_DARK)
            log.append([xc, round(zc, 3), [round(c, 4) for c in h_[0]]])
        CK['bulk_placards'] = log
        if mb.v:
            bp = newobj('CAB_BulkheadPlacardsR', mb, list(PT.users_collection), {'detail': "LIFE VEST UNDER YOUR SEAT / FASTEN SEAT BELT WHILE SEATED placards on the RH partition panel over row 1 (cpm5, photo p62)"})
            CK['bulk_placard_tris'] = tris(bp)
        save_res()

    # ===================================================================================== exitR: strips on the frame forward of the RH exit
    WALL_R = [D.objects[n] for n in ('CAB_SidewallPanels_R', 'CAB_Liner') if n in D.objects]
    if 'exitR' in SECTIONS or 'maindoor' in SECTIONS:
        TW_R, ownR = ray_obj(WALL_R)
        WALL_L = [D.objects[n] for n in ('CAB_Liner',) if n in D.objects]
        TW_L, ownL = ray_obj(WALL_L)
        def on_wall(T, side, y, z, off):
            """point on the cabin wall at (y, z) (side -1 RH / +1 LH), offset along the wall normal into the cabin"""
            h_ = hit(T, (0.0, y, z), (side, 0, 0), 2.0)
            if not h_: return None, None
            n_ = h_[1] if h_[1].x * side < 0 else -h_[1]
            return h_[0] + n_ * off, n_
        def wall_strip(mb, T, side, y0, y1, z0, z1, off, mt, nz=16):
            """thin plate on the wall: grid (2 x nz) following the surface, with a back face and edges"""
            rows = []
            for k in range(nz + 1):
                z = z0 + (z1 - z0) * k / nz; row = []
                for y in (y0, y1):
                    p, n_ = on_wall(T, side, y, z, off)
                    if p is None: return False
                    row.append((p, n_))
                rows.append(row)
            V = []; F = []
            for row in rows:
                for (p, n_) in row: V += [tuple(p), tuple(p - n_ * (off * 0.8))]
            for k in range(nz):
                a = k * 4; b = (k + 1) * 4
                F += [(a, a + 2, b + 2, b), (a + 1, b + 1, b + 3, a + 3), (a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2)]
            F += [(0, 1, 3, 2), (nz * 4, nz * 4 + 2, nz * 4 + 3, nz * 4 + 1)]
            mb.add((V, F), mt); return True
        def wall_map(T, side, yc, zc, off, rot):
            """(a, b, d) in a wall-following text frame at (yc, zc) -> world; a = viewer's right (rot 0) or down (rot -90)"""
            _, n0 = on_wall(T, side, yc, zc, 0.0)
            f0, ex0, ez0, nn0 = frame((0, yc, zc), n0)
            def fm(a, b, d):
                ca, sa = math.cos(rot), math.sin(rot); aa = a * ca - b * sa; bb = a * sa + b * ca
                q = Vector((0, yc, zc)) + ex0 * aa + ez0 * bb
                p, n_ = on_wall(T, side, q.y, q.z, off + d)
                return p if p is not None else Vector((0, q.y, q.z))
            return fm, ex0
    if 'exitR' in SECTIONS:
        mb = MB(); okk = {}
        YE0, YE1, YP0, YP1 = 5.074, 5.106, 5.114, 5.160                                         # EXIT strip / pictogram strip (STA)
        okk['exit_strip'] = wall_strip(mb, TW_R, -1, YE0, YE1, 2.50, 2.96, 0.0015, M_PLAC)
        fm, exw = wall_map(TW_R, -1, 0.5 * (YE0 + YE1), 2.73, 0.0015, 0.0)
        V, F = text_vf("EXIT", 0.050, 0.0002)
        # reads top -> bottom: text 'right' runs DOWN the strip, letter tops towards the exit (aft)
        down = Vector((0, 0, -1)); aft_ = Vector((0, 1, 0))
        def fmv(a, b, d, yc=0.5 * (YE0 + YE1), zc=2.73):
            q_y = yc + b * (1 if exw.y < 0 else 1) * 1.0; q_z = zc - a
            p, n_ = on_wall(TW_R, -1, yc + b, zc - a, 0.0015 + 0.0003 + d)
            return p if p is not None else Vector((0, yc + b, zc - a))
        mb.add(([fmv(v.x, v.y, v.z) for v in V], F), M_RED)
        okk['picto_strip'] = wall_strip(mb, TW_R, -1, YP0, YP1, 2.47, 2.95, 0.0015, M_PLAC)
        for k in range(4):                                                                     # 4 cells, simple step pictograms
            z1 = 2.95 - k * 0.12; z0 = z1 - 0.12; zc = 0.5 * (z0 + z1); yc = 0.5 * (YP0 + YP1)
            for (ya, yb, za, zb) in ((YP0 + 0.003, YP1 - 0.003, z0 + 0.004, z0 + 0.0055), (YP0 + 0.003, YP1 - 0.003, z1 - 0.0055, z1 - 0.004)):
                wall_strip(mb, TW_R, -1, ya, yb, za, zb, 0.0019, M_DARK, nz=1)
            hy = 0.012; hz = 0.020                                                             # orange hatch shape, moves through the steps
            ho = (-0.004 + 0.004 * k, -0.012 + 0.012 * k)
            wall_strip(mb, TW_R, -1, yc + ho[0] - hy / 2, yc + ho[0] + hy / 2, zc + 0.012 - hz / 2 + ho[1] * 0.3, zc + 0.012 + hz / 2 + ho[1] * 0.3, 0.0020, M_ORANGE, nz=2)
            # person: head + body bar
            wall_strip(mb, TW_R, -1, yc - 0.012 + 0.006 * k, yc - 0.006 + 0.006 * k, zc - 0.006, zc + 0.000, 0.0020, M_DARK, nz=1)
            wall_strip(mb, TW_R, -1, yc - 0.011 + 0.006 * k, yc - 0.007 + 0.006 * k, zc - 0.045, zc - 0.008, 0.0020, M_DARK, nz=4)
        okk['weight'] = wall_strip(mb, TW_R, -1, YE0, YP1, 2.985, 3.045, 0.0015, M_PLAC)
        fmw, _ = wall_map(TW_R, -1, 0.5 * (YE0 + YP1), 3.015, 0.0018, 0.0)
        for (t_, bz) in (("EMERGENCY EXIT", 0.019), ("WEIGHT", 0.007), ("30.2 LBS / 13.7 KG", -0.007)):
            V, F = text_vf(t_, 0.0058, 0.0002); mb.add(([fmw(v.x, v.y + bz, v.z) for v in V], F), M_DARK)
        er = newobj('CAB_ExitTrimR', mb, [C_FUR], {'detail': "RH forward Type III exit, frame forward of the hatch: vertical red EXIT strip, 4-step pictogram strip, EMERGENCY EXIT WEIGHT 30.2 LBS / 13.7 KG "
                                                             "placard (cpm5, photos p62 / p64); pictograms SIMPLIFIED"})
        CK['exitR'] = dict(ok=okk, tris=tris(er)); vl.update()
        CK['exitR_clash'] = overlaps([er], [D.objects[n] for n in ('CAB_PartitionFwdTrim', 'HATCH_TypeIII_R_Trim', 'HATCH_TypeIII_R', 'CAB_Seat_R01', 'CAB_WinBezels') if n in D.objects])
        save_res()

    # ===================================================================================== hatch: cover text
    if 'hatch' in SECTIONS:
        HT = D.objects['HATCH_TypeIII_R_Trim']; me_ = HT.data; Wm = HT.matrix_world; best = None
        for p in me_.polygons:
            if me_.materials[p.material_index].name != 'M_PlacardWhite': continue
            nw = (Wm.to_3x3() @ p.normal).normalized()
            if nw.x <= 0.5: continue                                                          # faces the cabin (+x on the RH side)
            a_ = p.area * (Wm.to_3x3().determinant() ** (2 / 3))
            if best is None or a_ > best[0]: best = (a_, Wm @ p.center, nw)
        if best is None: raise RuntimeError('hatch cover face not found')
        CK['hatch_cover'] = [round(best[0], 5), [round(c, 4) for c in best[1]], [round(c, 3) for c in best[2]]]
        # the cover plate: the white faces near the best face, their extent in the plate frame
        f, ex, ez, nn = frame(best[1], best[2])
        mb = MB()
        for (t_, bz, sz) in (("REMOVE COVER", 0.016, 0.0125), ("AND", 0.0, 0.0105), ("PULL HANDLE", -0.016, 0.0125)):
            text_on(mb, f, t_, sz, 0.0, bz - 0.006, 0.0004, M_DARK)
        ht = newobj('HATCH_TypeIII_R_CoverText', mb, list(HT.users_collection), {'detail': "REMOVE COVER AND PULL HANDLE on the exit handle cover (cpm5, photo p64); child of the hatch trim"}, parent=HT)
        CK['hatch_text_tris'] = tris(ht)
        save_res()

    # ===================================================================================== maindoor: OPEN + EXIT at the door's forward edge
    if 'maindoor' in SECTIONS:
        mb = MB(); ok2 = {}
        yo = 5.062
        p0, n0 = on_wall(TW_L, 1, yo, 3.120, 0.0)
        ok2['open_hit'] = [round(c, 4) for c in p0] if p0 is not None else None
        if p0 is not None:
            ok2['open_plate'] = wall_strip(mb, TW_L, 1, yo - 0.036, yo + 0.036, 3.104, 3.136, 0.0016, M_PLAC, nz=2)
            ok2['open_rim'] = wall_strip(mb, TW_L, 1, yo - 0.038, yo + 0.038, 3.101, 3.139, 0.0010, M_DARK, nz=2)
            fmo, exo = wall_map(TW_L, 1, yo, 3.120, 0.0019, 0.0)
            V, F = text_vf("OPEN", 0.022, 0.0002); mb.add(([fmo(v.x, v.y, v.z) for v in V], F), M_PRED)
            ok2['exit_strip'] = wall_strip(mb, TW_L, 1, yo - 0.016, yo + 0.016, 2.56, 2.98, 0.0015, M_PLAC)
            def fme(a, b, d):
                p, n_ = on_wall(TW_L, 1, yo - b, 2.77 - a, 0.0018 + d)
                return p if p is not None else Vector((0, yo - b, 2.77 - a))
            V, F = text_vf("EXIT", 0.044, 0.0002); mb.add(([fme(v.x, v.y, v.z) for v in V], F), M_RED)
            md = newobj('CAB_MainDoorPlacards', mb, [C_FUR], {'detail': "OPEN placard and vertical EXIT on the lining at the main door's forward edge (cpm5, photo p63)"})
            ok2['tris'] = tris(md); vl.update()
            ok2['clash'] = overlaps([md], [D.objects[n] for n in ('CAB_FASeatPanel', 'CAB_FASeatUnit', 'CAB_FA_Panel', 'DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainStairs_L', 'DOOR_MainRailsStowed_L') if n in D.objects])
        CK['maindoor'] = ok2
        save_res()

    # ===================================================================================== curtain
    if 'curtain' in SECTIONS:
        TLn, _o = ray_obj([D.objects['CAB_Liner']])
        X0, X1 = 0.800, 0.960; Y0, Y1 = 5.026, 5.112; yc = 0.5 * (Y0 + Y1)
        tops = [hit(TLn, (x, yy, 2.6), (0, 0, 1)) for x in (X0 - 0.010, 0.5 * (X0 + X1), X1 + 0.012) for yy in (Y0 - 0.006, yc, Y1 + 0.008)]
        zl = min(h_[0].z for h_ in tops if h_) if any(tops) else FW + 1.55
        # the wall near the floor curves in: the curtain's outboard edge per height = min(X1, lining - 0.012)
        def wall_x(z):                                                                                 # nearest lining across the pleat depth
            xs = []
            for yy in (Y0 - 0.006, yc, Y1 + 0.008):
                h_ = hit(TLn, (0.5, yy, z), (1, 0, 0))
                if h_: xs.append(h_[0].x)
            return min(xs) if xs else 2.0
        zt = zl - 0.030; zb = FW + 0.015; NZ = 14; NP = 7; NS = NP * 8
        rings = []
        for k in range(NZ + 1):
            z = zb + (zt - zb) * k / NZ; flare = 1.0 + 0.25 * (1 - k / NZ) ** 2
            xo = min(X1, wall_x(z) - 0.016); xi = X0
            amp = 0.5 * (Y1 - Y0) * 0.55 * flare
            ring = []
            for j in range(NS):
                u = j / (NS - 1)
                ring.append((xi + (xo - xi) * u, yc + amp * math.sin(2 * math.pi * NP * u), z))
            rings.append(ring)
        V = []; F = []; th = 0.003
        for ring in rings:
            for (x, y, z) in ring: V.append((x, y, z))
            for (x, y, z) in ring: V.append((x, y + th, z))
        W2 = 2 * NS
        for k in range(NZ):
            a = k * W2; b = (k + 1) * W2
            for j in range(NS - 1):
                F.append((a + j, a + j + 1, b + j + 1, b + j)); F.append((a + NS + j, b + NS + j, b + NS + j + 1, a + NS + j + 1))
            F.append((a, b, b + NS, a + NS)); F.append((a + NS - 1, a + 2 * NS - 1, b + 2 * NS - 1, b + NS - 1))
        M_CUR = mat("M_CurtainBronze", (lin(78), lin(52), lin(30), 1), 0.0, 0.95)
        mb = MB(); mb.add((V, F), M_CUR, True)
        tx0 = X0 - 0.008; tx1 = min(X1 + 0.010, min(wall_x(zl - 0.006), wall_x(zl - 0.018)) - 0.008)       # track stops short of the curved lining
        mb.add(box(Vector((0.5 * (tx0 + tx1), yc + 0.0015, zl - 0.014)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.5 * (tx1 - tx0), 0.008, 0.006), M_GREY)
        cu = newobj('CAB_EntranceCurtain', mb, [C_FUR], {'detail': "Entrance curtain, gathered (open) against the forward partition outboard of the FA seat on a short ceiling track (cpm5, photo p63: the "
                                                                   "curtain at the main door's forward side; colour bronze / brown as it reads in the photo); pleats ESTIMATED"}, sharp=0)
        CK['curtain'] = dict(z_lining=round(zl, 3), z_top=round(zt, 3), track_x=[round(tx0, 3), round(tx1, 3)], tris=tris(cu))
        vl.update()
        _ta, _Va, _Fa, _mi, _ma = bvh_world(cu); _tb = bvh_world(D.objects['CAB_Liner'])[0]
        CK['curtain_liner_pts'] = [[round(c, 3) for c in sum((_Va[i] for i in _Fa[a]), Vector()) / len(_Fa[a])] for a, b in _ta.overlap(_tb)][:12]
        CK['curtain_clash'] = overlaps([cu], [D.objects[n] for n in ('CAB_Liner', 'CAB_FASeatPanel', 'CAB_FASeatUnit', 'CAB_FA_Panel', 'CAB_PartitionFwd', 'CAB_Floor', 'DOOR_MainStairs_L', 'DOOR_MainRailsStowed_L', 'DOOR_MainStructure_L', 'DOOR_Main_L') if n in D.objects])
        save_res()

    D.scenes.remove(_TS)
    CK['made'] = made
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)
    R['out_md5'] = md5(OUT); R['ok'] = True
except Exception:
    R['err'] = traceback.format_exc()[-4000:]; R['ok'] = False
R['t1'] = time.strftime('%H:%M:%S'); save_res()
print('CPM5_DONE', R.get('ok'))
