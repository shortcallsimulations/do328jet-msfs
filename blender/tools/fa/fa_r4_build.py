# DO328JET flight-attendant jump-seat area pass r4 (2026-11-16; the author, away: "give the jumpseat area another pass referencing all of the pics
# you can" - "The flight attendant jumpseat that is").  Background on MAIN, saves a REVIEW COPY (+ <out>.json for _v112_swap.py).
#   blender -b <main.blend> --python fa_r4_build.py -- <main.blend> <out.blend> [nopanel]
# References (reference only, never shipped): jet-pano D-CIRJ entrance node 21 (cube faces + the solved camera of
# tools\ck\cab\views_cabpano.json, measured with proj.py / unproj.py), the author's wide screenshot "flight attendant panel jumpseat and door
# closed", the D-CIRJ front view, the author's r3 markups.  Measurements on the housing face plane (STA 5.107) unless noted.
# A  header: ONE framed box on the housing (brass trim BL 0.221-0.411 / WL 3.100-3.258): NO SMOKING + FASTEN SEAT BELT lenses on top, the
#    legend strip (OCCUPIED, unlit in the pano) and a big <EXIT> plate below; pictogram column outboard (smoke hood / torch / extinguisher /
#    arrow, BL 0.43-0.47); small O2 door above (BL 0.222-0.322 from WL 3.266).  Housing bottom 3.16 -> 3.088.  The old high dark panel, the
#    small info panel and the separate EXIT box under the housing are gone.  Lit twins keep their node names / materials / L:vars:
#    CAB_FA_INFO_NS (rebuilt: amber cigarette + red X), _FSB / _OCC (same symbols, scaled into the new lens / strip), _EXIT (rebuilt <EXIT>);
#    the FA sign's 97 lit letters in CAB_LitExit (same L:var as _EXIT) are removed - _EXIT now carries the big sign.
# B  seat: headrest 2.84-3.10 -> 2.809-3.086 (sits on the back under the housing, band 2.95-3.01); tube straps + white buckle removed, two
#    flat webbing shoulder straps on the back (pano: converge towards the pan); bolsters half as proud; back frame beside the cushions dark;
#    seat unit's outboard edge 0.555 -> 0.530 (pano: dark back-frame strip ends at ~0.53, the curtain hangs right beside it);
#    folded pan top 2.46 -> 2.56 (hinge +5 cm, pan +5 cm; box top + hinge brackets follow), pan 5 cm inboard (pano / front view: the
#    pan is centred on the back cushion and overhangs the doorway edge a little); pan shell blue-grey (M_FAPanShell).
#    r4d (the author on r4: "the side nearest the cockpit door appears to move outward a bit in the pics"): the back cushion's doorway side
#    flares out below the headrest - 0 at WL 2.80, -0.09 m per m down to -3 cm (pano: -1.9 cm at WL 2.59, -2.2 at 2.55), faded to 0 at
#    BL 0.30; pan a further 1.5 cm inboard (BL 0.165-0.465, edge just past the flared back like the pano); hinge brackets inside the pan
#    sides (inboard one stays at 0.199-0.211 so it never floats past the seat unit).
# C  new CAB_FACurtain: tied-back grey curtain against the partition between the seat unit and the FA panel (BL 0.533-0.643, STA
#    5.005-5.095, floor to the liner, strap at WL 2.565); new CAB_FAHandsetCord: coiled cord hanging just aft of the panel's inboard edge,
#    in front of the curtain's edge (both ends into the curtain - handset assumed behind it).
# D  FA panel 19VE + toggles / lamps / clicks / knob + its backplate 14.5 cm lower (pano + front view: panel top level with the headrest's
#    lower half).  Rigid move of object locations (clip pivots move with the parts; clips are built at export).  'nopanel' skips D.
import bpy, bmesh, sys, json, time, hashlib, traceback, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; MAINF, OUT = a[0], a[1]; MOVE_PANEL = not (len(a) > 2 and a[2] == 'nopanel')
D = bpy.data; sc = bpy.context.scene
R = {'src': D.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'move_panel': MOVE_PANEL, 'problems': []}
DZP = -0.145; HOUSE_BOT = 3.088
def _ctr(o):
    import mathutils
    cs = [o.matrix_world @ mathutils.Vector(c) for c in o.bound_box]; return sum(cs, mathutils.Vector()) / 8.0
FAP = sorted(o.name for o in D.objects if o.type == 'MESH' and o.name.startswith('CAB_FA_') and not o.name.startswith(('CAB_FA_INFO', 'CAB_FA_InfoPanel'))
             and 0.6 < _ctr(o).x < 0.9 and 4.95 < _ctr(o).y < 5.05 and 2.8 < _ctr(o).z < 3.15)

def md5f(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
def world_bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = ev.matrix_world
    b = BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons]); ev.to_mesh_clear(); return b
def fp():
    out = {}
    for o in D.objects:
        if o.type != 'MESH': continue
        me = o.data; arr = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', arr)
        out[o.name] = (len(me.vertices), len(me.polygons), round(float(arr.sum()), 5), tuple(round(x, 5) for x in o.matrix_world.translation),
                       tuple(s.material.name if s.material else '' for s in o.material_slots))
    return out
def overlaps(pairs, frames):
    res = {}
    for f in frames:
        sc.frame_set(f); B = {}
        for p, q in pairs:
            if D.objects.get(p) is None or D.objects.get(q) is None: continue
            for n in (p, q):
                if n not in B: B[n] = world_bvh(D.objects[n])
            k = len(B[p].overlap(B[q]))
            if k: res.setdefault(str(f), {})[p + '|' + q] = k
    sc.frame_set(0); return res
def own_mesh(o):
    if o.data.users > 1: o.data = o.data.copy()
    return o.data
def plain(o):                                   # pure translation (so local normals == world normals)
    m = o.matrix_world
    return max(abs(m[i][j] - (1.0 if i == j else 0.0)) for i in range(3) for j in range(3)) < 1e-6
def slot(o, mname):
    m = D.materials[mname]
    for i, s in enumerate(o.material_slots):
        if s.material == m: return i
    o.data.materials.append(m); return len(o.data.materials) - 1
def mat(name, src, rgb, rough, metal=0.0):
    m = D.materials.get(name)
    if m is None: m = D.materials[src].copy(); m.name = name
    m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0); m.roughness = rough; m.metallic = metal; return m
def islands(bm):
    bm.faces.ensure_lookup_table(); seen = set(); out = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; seen.add(f.index); isl = []
        while st:
            g = st.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        out.append(isl)
    return out
def info(isl, mw, me):
    vs = {v for f in isl for v in f.verts}; W = np.array([(mw @ v.co)[:] for v in vs])
    return {me.materials[f.material_index].name for f in isl}, W.min(0), W.max(0), vs
def add_face(bm, pts, mwi, mi, want=(0.0, 1.0, 0.0)):
    f = bm.faces.new([bm.verts.new(mwi @ Vector(p)) for p in pts]); f.material_index = mi; f.normal_update()
    if f.normal.dot(Vector(want)) < 0: f.normal_flip()
    f.smooth = False; return f
def rect(x0, x1, z0, z1, y): return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
def box_ring(bm, mwi, mi, O, band, yb, yf, walls=True):     # trim ring: front face (+ outer and inner side walls)
    x0, x1, z0, z1 = O; i0, i1, j0, j1 = x0 + band, x1 - band, z0 + band, z1 - band
    for r in ((x0, x1, z0, j0), (x0, x1, j1, z1), (x0, i0, j0, j1), (i1, x1, j0, j1)): add_face(bm, rect(*r, yf), mwi, mi)
    if not walls: return
    add_face(bm, [(x0, yb, z0), (x1, yb, z0), (x1, yf, z0), (x0, yf, z0)], mwi, mi, (0, 0, -1))
    add_face(bm, [(x0, yb, z1), (x1, yb, z1), (x1, yf, z1), (x0, yf, z1)], mwi, mi, (0, 0, 1))
    add_face(bm, [(x0, yb, z0), (x0, yb, z1), (x0, yf, z1), (x0, yf, z0)], mwi, mi, (-1, 0, 0))
    add_face(bm, [(x1, yb, z0), (x1, yb, z1), (x1, yf, z1), (x1, yf, z0)], mwi, mi, (1, 0, 0))
    yi = yb + 0.001
    add_face(bm, [(i0, yi, j0), (i1, yi, j0), (i1, yf, j0), (i0, yf, j0)], mwi, mi, (0, 0, 1))
    add_face(bm, [(i0, yi, j1), (i1, yi, j1), (i1, yf, j1), (i0, yf, j1)], mwi, mi, (0, 0, -1))
    add_face(bm, [(i0, yi, j0), (i0, yi, j1), (i0, yf, j1), (i0, yf, j0)], mwi, mi, (1, 0, 0))
    add_face(bm, [(i1, yi, j0), (i1, yi, j1), (i1, yf, j1), (i1, yf, j0)], mwi, mi, (-1, 0, 0))

# <EXIT> glyphs, unit letter height, u = reading direction (to the viewer's right = decreasing BL), v up; layer 1 = X's 2nd stroke
def exit_glyphs():
    w = 0.20; P = []; u = 0.0
    def Rq(u0, u1, v0, v1): return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    P.append(([(u, 0.5), (u + 0.40, 0.925), (u + 0.40, 0.075)], 0)); u += 0.40 + 0.30
    P += [(Rq(u, u + w, 0, 1), 0), (Rq(u + w, u + 0.78, 1 - w, 1), 0), (Rq(u + w, u + 0.70, 0.5 - w / 2, 0.5 + w / 2), 0), (Rq(u + w, u + 0.78, 0, w), 0)]; u += 0.78 + 0.12
    k = 0.26
    P.append(([(u, 0), (u + k, 0), (u + 0.92, 1), (u + 0.92 - k, 1)], 0)); P.append(([(u + 0.92 - k, 0), (u + 0.92, 0), (u + k, 1), (u, 1)], 1)); u += 0.92 + 0.15
    P.append((Rq(u, u + 0.21, 0, 1), 0)); u += 0.21 + 0.10
    P += [(Rq(u, u + 0.76, 1 - w, 1), 0), (Rq(u + 0.38 - 0.105, u + 0.38 + 0.105, 0, 1 - w), 0)]; u += 0.76 + 0.04
    P.append(([(u + 0.40, 0.5), (u, 0.925), (u, 0.075)], 0)); u += 0.40
    return P, u
def put_glyphs(bm, mwi, mi, P, utot, xc, zc, H, y, dy=0.0001):
    Wt = utot * H
    for poly, layer in P:
        add_face(bm, [(xc + Wt / 2 - u * H, y + layer * dy, zc - H / 2 + v * H) for u, v in poly], mwi, mi)

try:
    R['src_md5'] = md5f(D.filepath); R['base_md5'] = md5f(MAINF); R['fap'] = FAP
    if len(FAP) != 30: R['problems'].append('FA panel objects %d (expected 30)' % len(FAP))
    if R['src_md5'] != R['base_md5']: R['problems'].append('not run on main')
    sc.frame_set(0); F0 = fp()
    for n in FAP:
        o = D.objects[n]
        if o.parent is not None or (o.animation_data and o.animation_data.action): R['problems'].append('%s has a parent / action' % n)
    for n in ('CAB_FASeatCushions', 'CAB_FASeatUnit', 'CAB_FASeatPanel', 'CAB_FA_InfoPanel', 'CAB_ExitSignFA', 'CAB_FA_INFO_NS', 'CAB_FA_INFO_FSB',
              'CAB_FA_INFO_OCC', 'CAB_FA_INFO_EXIT', 'CAB_LitExit', 'CAB_PictoStrips'):
        if not plain(D.objects[n]): R['problems'].append('%s has a rotation / scale' % n)
    if R['problems']: raise RuntimeError(str(R['problems']))
    DOORP = ['FUS_DoorFrameMain_L', 'DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainStairs_L', 'DOOR_MainRailsStowed_L', 'DOOR_MainRails_L',
             'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L', 'DOOR_MainHandleLever_L', 'DOOR_MainHandle_L', 'DOOR_MainStepLights_L', 'FUS_DoorSeals']
    ROOM = ['CAB_PartitionFwd', 'CAB_Liner', 'CAB_Floor', 'CAB_Frames', 'CAB_MainDoorSill', 'CAB_MainDoorPlacards', 'LIGHT_Emergency']
    SEAT = ['CAB_FASeatUnit', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_FASeatPanel']
    NEI = DOORP + ROOM + SEAT + ['CAB_FA_Panel']
    PAIRS = [('CAB_FACurtain', n) for n in NEI] + [('CAB_FAHandsetCord', n) for n in NEI + ['CAB_FACurtain']] \
          + [(p, n) for p in FAP for n in ROOM + DOORP + ['CAB_FASeatPanel', 'CAB_FASeatUnit']] \
          + [('CAB_FASeatPan', n) for n in ['CAB_FASeatCushions', 'CAB_FASeatUnit', 'CAB_Floor', 'CAB_FCD_Door', 'CAB_FCD_JambL', 'CAB_FCD_Sill'] + DOORP] \
          + [('CAB_FASeatCushions', n) for n in ['CAB_FASeatUnit', 'CAB_PartitionFwd', 'CAB_FCD_JambL', 'CAB_Liner', 'CAB_FCD_Door', 'CAB_FCD_Sill', 'CAB_FASeatPan']] \
          + [('CAB_FASeatUnit', n) for n in ['CAB_Liner', 'CAB_PartitionFwd', 'CAB_Floor', 'CAB_FCD_JambL', 'CAB_FCD_Head']] \
          + [(n, 'CAB_FASeatUnit') for n in ('CAB_FA_InfoPanel', 'CAB_ExitSignFA', 'CAB_FASeatPanel')]
    FR = [0, 25, 50, 75, 100]
    R['ov_old'] = overlaps(PAIRS, FR)
    # ------------------------------------------------------------ materials (viewport colour = exported colour)
    mat('M_FAPanShell', 'M_FAUnit', (0.085, 0.100, 0.135), 0.55)          # pano: pan underside blue-grey, ~2.5x the leather
    mat('M_FACurtain', 'M_FAUnit', (0.190, 0.195, 0.210), 0.90)           # grey patterned curtain (plain colour)
    mat('M_FAFrame', 'M_FAUnit', (0.450, 0.330, 0.120), 0.45, 0.3)        # brass trim round the sign box
    ms = D.materials['M_FAStrap']; R['strap_old'] = list(ms.diffuse_color)[:3]
    ms.diffuse_color = (0.052, 0.058, 0.072, 1.0)                           # pano: webbing a little lighter / bluer than the leather
    R['strap_users'] = sorted(o.name for o in D.objects if o.type == 'MESH' and any(s.material == ms for s in o.material_slots))

    # ============================================================ A. header
    # A1 housing bottom (CAB_FASeatUnit) + B: back frame dark, box top + hinge brackets +5 cm (pan hinge)
    o = D.objects['CAB_FASeatUnit']; me = own_mesh(o); mw = o.matrix_world.copy(); mwi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(me); IS = [info(i, mw, me) + (i,) for i in islands(bm)]
    hous = [I for I in IS if I[0] == {'M_FAUnit'} and I[1][2] > 3.15]; frame = [I for I in IS if I[0] == {'M_FAUnit'} and I[1][2] < 1.75 and I[2][2] > 3.1]
    boxi = [I for I in IS if I[0] == {'M_FAUnit'} and I[2][2] < 2.1]; brk = [I for I in IS if I[0] == {'M_FAMetal'}]
    if (len(hous), len(frame), len(boxi), len(brk)) != (1, 1, 1, 2): raise RuntimeError('seat unit islands %s' % [(sorted(I[0]), I[1].round(3).tolist(), I[2].round(3).tolist()) for I in IS])
    n_h = 0
    for v in hous[0][3]:
        w = mw @ v.co
        if w.z < 3.17: w.z = HOUSE_BOT; v.co = mwi @ w; n_h += 1
    n_b = 0
    for v in boxi[0][3]:
        w = mw @ v.co
        if w.z > 2.07: w.z = 2.13; v.co = mwi @ w; n_b += 1
    for I in brk:
        dxb = 0.0 if (I[1][0] + I[2][0]) / 2 < 0.3 else -0.067                     # inboard stays, outboard to 0.452-0.464 (inside the pan)
        for v in I[3]: w = mw @ v.co; w.z += 0.05; w.x += dxb; v.co = mwi @ w
    n_n = 0
    for I in (hous[0], frame[0], boxi[0]):
        for v in I[3]:
            w = mw @ v.co
            if w.x > 0.54: w.x = 0.530; v.co = mwi @ w; n_n += 1
    md = slot(o, 'M_FACushionDark')
    for f in frame[0][4]: f.material_index = md
    bm.to_mesh(me); me.update(); bm.free()
    R['seat_unit'] = {'housing_bottom_verts': n_h, 'box_top_verts': n_b, 'frame_faces_dark': len(frame[0][4]), 'outboard_edge_verts': n_n}
    o['fa_r4'] = 'housing bottom %.3f (pano), outboard edge 0.530, back frame dark, box top 2.13 + brackets +5 cm (pan hinge, inside the pan sides), 2026-11-16' % HOUSE_BOT

    # A2 CAB_FASeatPanel: old dark panel + its top seam strip out; O2 door; FA-panel backplate down with the panel
    o = D.objects['CAB_FASeatPanel']; me = own_mesh(o); mw = o.matrix_world.copy(); mwi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(me); IS = [info(i, mw, me) + (i,) for i in islands(bm)]
    dead = [I for I in IS if I[0] == {'M_FAPanel'} or (I[0] == {'M_FASeam'} and I[1][2] > 3.4)]
    plac = [I for I in IS if I[0] == {'M_FAPlacard'}]
    if len(dead) != 2 or len(plac) != 1: raise RuntimeError('seat panel islands %s' % [(sorted(I[0]), I[1].round(3).tolist()) for I in IS])
    if MOVE_PANEL:
        for v in plac[0][3]: w = mw @ v.co; w.z += DZP; v.co = mwi @ w
    bmesh.ops.delete(bm, geom=[f for I in dead for f in I[4]], context='FACES')
    mseam, munit, mdark = slot(o, 'M_FASeam'), slot(o, 'M_FAUnit'), slot(o, 'M_PSUDark')
    O2 = (0.222, 0.322, 3.266, 3.392)
    box_ring(bm, mwi, mseam, O2, 0.002, 5.1071, 5.1075, walls=False)
    add_face(bm, rect(O2[0] + 0.002, O2[1] - 0.002, O2[2] + 0.002, O2[3] - 0.002, 5.1078), mwi, munit)
    add_face(bm, rect(0.268, 0.276, 3.274, 3.280, 5.1081), mwi, mdark)
    bm.to_mesh(me); me.update(); bm.free()
    o['fa_r4'] = 'old dark panel + seam strip removed, O2 door BL 0.222-0.322 / WL 3.266-3.392 (pano), backplate %+.3f' % (DZP if MOVE_PANEL else 0.0)

    # A3 CAB_FA_InfoPanel = brass-trimmed box: inset panel, NS / FSB lenses, legend strip
    FRM = (0.221, 0.411, 3.100, 3.258); NSL = (0.321, 0.396, 3.216, 3.241); FSBL = (0.236, 0.310, 3.215, 3.240)
    STRIP = (0.234, 0.396, 3.180, 3.207); EXP = (0.234, 0.397, 3.107, 3.172)
    o = D.objects['CAB_FA_InfoPanel']; me = own_mesh(o); mwi = o.matrix_world.inverted()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')
    for v in list(bm.verts): bm.verts.remove(v)
    mfr, mface, mdk = slot(o, 'M_FAFrame'), slot(o, 'M_ExitSignFace'), slot(o, 'M_PSUDark')
    box_ring(bm, mwi, mfr, FRM, 0.004, 5.1068, 5.1095)
    add_face(bm, rect(FRM[0] + 0.004, FRM[1] - 0.004, FRM[2] + 0.004, FRM[3] - 0.004, 5.1080), mwi, mface)
    for L_ in (NSL, FSBL, STRIP): add_face(bm, rect(*L_, 5.1085), mwi, mdk)
    bm.to_mesh(me); me.update(); bm.free()
    o['fa_r4'] = 'one framed box (pano): trim BL %.3f-%.3f WL %.3f-%.3f, NS / FSB lenses, legend strip, EXIT plate (CAB_ExitSignFA)' % FRM

    # A4 lit twins
    def remap(name, tgt, fw, fh, y):
        o = D.objects[name]; me = own_mesh(o); mw = o.matrix_world; mwi = mw.inverted()
        W = np.array([(mw @ v.co)[:] for v in me.vertices]); c0 = (W.min(0) + W.max(0)) / 2; sz = W.max(0) - W.min(0)
        s = min(fw * (tgt[1] - tgt[0]) / sz[0], fh * (tgt[3] - tgt[2]) / sz[2]); ct = ((tgt[0] + tgt[1]) / 2, (tgt[2] + tgt[3]) / 2)
        for v, w in zip(me.vertices, W):
            v.co = mwi @ Vector((ct[0] + (w[0] - c0[0]) * s, y + (w[1] - c0[1]) * 0.3, ct[1] + (w[2] - c0[2]) * s))
        me.update(); o['fa_r4'] = 'scaled x%.2f into the new box (pano)' % s; return round(float(s), 3)
    R['lit_scale'] = {'FSB': remap('CAB_FA_INFO_FSB', FSBL, 0.80, 0.64, 5.1090), 'OCC': remap('CAB_FA_INFO_OCC', STRIP, 0.60, 0.42, 5.1090)}
    o = D.objects['CAB_FA_INFO_NS']; me = own_mesh(o); mwi = o.matrix_world.inverted()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')
    for v in list(bm.verts): bm.verts.remove(v)
    mr, ma = slot(o, 'M_OH_LitR'), slot(o, 'M_OH_LitA')
    nx, nz = (NSL[0] + NSL[1]) / 2, (NSL[2] + NSL[3]) / 2
    U = lambda u: nx - u                                              # reading direction -> BL
    add_face(bm, [(U(-0.0175), 5.1090, nz - 0.0028), (U(0.032), 5.1090, nz - 0.0028), (U(0.032), 5.1090, nz + 0.0028), (U(-0.0175), 5.1090, nz + 0.0028)], mwi, ma)
    add_face(bm, [(U(-0.0235), 5.1090, nz - 0.0028), (U(-0.0195), 5.1090, nz - 0.0028), (U(-0.0195), 5.1090, nz + 0.0028), (U(-0.0235), 5.1090, nz + 0.0028)], mwi, ma)
    xc_, hw, hh, k = -0.002, 0.012, 0.0085, 0.0045
    add_face(bm, [(U(xc_ - hw), 5.1091, nz - hh), (U(xc_ - hw + k), 5.1091, nz - hh), (U(xc_ + hw), 5.1091, nz + hh), (U(xc_ + hw - k), 5.1091, nz + hh)], mwi, mr)
    add_face(bm, [(U(xc_ + hw - k), 5.1092, nz - hh), (U(xc_ + hw), 5.1092, nz - hh), (U(xc_ - hw + k), 5.1092, nz + hh), (U(xc_ - hw), 5.1092, nz + hh)], mwi, mr)
    bm.to_mesh(me); me.update(); bm.free(); o['fa_r4'] = 'rebuilt: amber cigarette + red X (pano lens)'
    # A5 EXIT plate + letters (unlit) and the lit twin
    G, ut = exit_glyphs(); H = 0.032; ex, ez = (EXP[0] + EXP[1]) / 2, (EXP[2] + EXP[3]) / 2
    o = D.objects['CAB_ExitSignFA']; me = own_mesh(o); mwi = o.matrix_world.inverted()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')
    for v in list(bm.verts): bm.verts.remove(v)
    add_face(bm, rect(*EXP, 5.1085), mwi, slot(o, 'M_PlacardWhite'))
    put_glyphs(bm, mwi, slot(o, 'M_ExitSignRed'), G, ut, ex, ez, H, 5.1089)
    bm.to_mesh(me); me.update(); bm.free(); o['fa_r4'] = '<EXIT> plate BL %.3f-%.3f WL %.3f-%.3f in the framed box (pano)' % EXP
    o = D.objects['CAB_FA_INFO_EXIT']; me = own_mesh(o); mwi = o.matrix_world.inverted()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=list(bm.faces), context='FACES')
    for v in list(bm.verts): bm.verts.remove(v)
    put_glyphs(bm, mwi, slot(o, 'M_OH_LitR'), G, ut, ex, ez, H, 5.1093)
    bm.to_mesh(me); me.update(); bm.free(); o['fa_r4'] = 'lit <EXIT> of the big FA sign (L:DO328_LTS_EMG, as before)'
    R['exit_text_width'] = round(ut * H, 4)
    # A6 CAB_LitExit: the FA sign's lit letters out (now in CAB_FA_INFO_EXIT)
    o = D.objects['CAB_LitExit']; me = own_mesh(o); mw = o.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    dead = [f for f in bm.faces if (lambda c: 0.28 < c.x < 0.41 and 5.085 < c.y < 5.095 and 3.13 < c.z < 3.17)(mw @ f.calc_center_median())]
    R['litexit_removed'] = len(dead)
    if len(dead) != 97: raise RuntimeError('CAB_LitExit FA faces %d (expected 97)' % len(dead))
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(me); me.update(); bm.free()
    # A7 pictogram column (CAB_PictoStrips: the 4 FA quads, UVs unchanged, order top -> bottom kept)
    o = D.objects['CAB_PictoStrips']; me = own_mesh(o); mw = o.matrix_world; mwi = mw.inverted()
    fa = [p for p in me.polygons if (lambda c: 0.50 < c.x < 0.57 and 5.09 < c.y < 5.12 and 3.25 < c.z < 3.40)(mw @ p.center)]
    if len(fa) != 4: raise RuntimeError('picto quads %d' % len(fa))
    fa.sort(key=lambda p: -(mw @ p.center).z)
    TGT = [(0.4325, 0.4745, 3.228, 3.265), (0.4325, 0.4745, 3.181, 3.218), (0.4325, 0.4745, 3.134, 3.171), (0.4325, 0.4745, 3.101, 3.126)]
    for p, t in zip(fa, TGT):
        W = [mw @ me.vertices[i].co for i in p.vertices]; x0, x1 = min(w.x for w in W), max(w.x for w in W); z0, z1 = min(w.z for w in W), max(w.z for w in W)
        for i, w in zip(p.vertices, W):
            s_, t_ = (w.x - x0) / (x1 - x0), (w.z - z0) / (z1 - z0)
            me.vertices[i].co = mwi @ Vector((t[0] + s_ * (t[1] - t[0]), w.y, t[2] + t_ * (t[3] - t[2])))
    me.update(); R['picto_tiles'] = TGT

    # ============================================================ B. seat
    o = D.objects['CAB_FASeatCushions']; me = own_mesh(o); mw = o.matrix_world.copy(); mwi = mw.inverted()
    bm = bmesh.new(); bm.from_mesh(me); IS = [info(i, mw, me) + (i,) for i in islands(bm)]
    head = [I for I in IS if I[1][2] >= 2.83]
    back = [I for I in IS if I[1][2] < 2.83 and 'M_FACushionDark' in I[0]]
    dead = [I for I in IS if I[0] in ({'M_FAStrap'}, {'M_FAMetal'})]
    if (len(head), len(back), len(dead)) != (1, 1, 3): raise RuntimeError('cushion islands %s' % [(sorted(I[0]), I[1].round(3).tolist()) for I in IS])
    KO, KN = [2.84, 2.996, 3.048, 3.10], [2.809, 2.950, 3.010, 3.086]
    for v in head[0][3]:
        w = mw @ v.co; w.z = float(np.interp(w.z, KO, KN)); v.co = mwi @ w
    nfl = 0
    for v in back[0][3]:
        w = mw @ v.co
        if w.y > 5.12: w.y = 5.12 + (w.y - 5.12) * 0.5; v.co = mwi @ w; nfl += 1
    nfx = 0
    for v in back[0][3]:                                                          # r4d: doorway side flares out below the headrest
        w = mw @ v.co
        if w.z < 2.80:
            dxf = -min(0.030, 0.09 * (2.80 - w.z)) * min(1.0, max(0.0, (0.30 - w.x) / 0.10))
            if dxf < 0: w.x += dxf; v.co = mwi @ w; nfx += 1
    bm.verts.index_update(); bvh = BVHTree.FromPolygons([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in back[0][4]])   # back cushion only
    bmesh.ops.delete(bm, geom=[f for I in dead for f in I[4]], context='FACES')
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    mst = slot(o, 'M_FAStrap'); straps = {}
    for nm, xt, xb, wd in (('L', 0.352, 0.344, 0.040), ('R', 0.268, 0.282, 0.046)):
        rows = []
        for k in range(15):
            t = k / 14.0; z = 2.835 + (2.47 - 2.835) * t; xc = xt + (xb - xt) * t; ys = []
            for dx in (-wd / 2, 0.0, wd / 2):
                hit = bvh.ray_cast(mwi @ Vector((xc + dx, 5.30, z)), Vector((0.0, -1.0, 0.0)), 0.5)
                if hit[0] is not None: ys.append((mw @ hit[0]).y)
            rows.append((xc, z, (max(ys) if ys else 5.1225) + 0.0010))
        straps[nm] = [round(min(r[2] for r in rows), 4), round(max(r[2] for r in rows), 4)]
        for (x0_, z0_, y0_), (x1_, z1_, y1_) in zip(rows[:-1], rows[1:]):
            yf0, yf1 = y0_ + 0.0022, y1_ + 0.0022
            add_face(bm, [(x0_ - wd / 2, yf0, z0_), (x0_ + wd / 2, yf0, z0_), (x1_ + wd / 2, yf1, z1_), (x1_ - wd / 2, yf1, z1_)], mwi, mst)
            add_face(bm, [(x0_ - wd / 2, y0_, z0_), (x0_ - wd / 2, yf0, z0_), (x1_ - wd / 2, yf1, z1_), (x1_ - wd / 2, y1_, z1_)], mwi, mst, (-1, 0, 0))
            add_face(bm, [(x0_ + wd / 2, y0_, z0_), (x0_ + wd / 2, yf0, z0_), (x1_ + wd / 2, yf1, z1_), (x1_ + wd / 2, y1_, z1_)], mwi, mst, (1, 0, 0))
    bmesh.ops.remove_doubles(bm, verts=[v for v in bm.verts if (mw @ v.co).y > 5.115 and v.link_faces and all(f.material_index == mst for f in v.link_faces)], dist=1e-6)
    bm.to_mesh(me); me.update(); bm.free()
    R['cushions'] = {'bolster_verts_flattened': nfl, 'flare_verts': nfx, 'strap_back_y': straps, 'removed_islands': [sorted(I[0]) for I in dead]}
    o['fa_r4'] = 'headrest WL 2.809-3.086 (band 2.95-3.01), tube straps + buckle out, flat webbing straps, bolsters x0.5, doorway side flared up to -3 cm below WL 2.80 (pano / front view)'
    # pan: hinge +5 cm, free end +5 cm (local y = along the folded pan, up), shell blue-grey
    o = D.objects['CAB_FASeatPan']; me = own_mesh(o)
    Y0 = np.array([v.co.y for v in me.vertices]); R['pan_local_y'] = [round(float(Y0.min()), 4), round(float(Y0.max()), 4)]
    o.location.z += 0.05; o.location.x -= 0.050
    for v in me.vertices: v.co.y += 0.05 * min(1.0, max(0.0, (v.co.y - 0.02) / 0.08))
    msh = slot(o, 'M_FAPanShell'); mu = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == 'M_FAUnit']
    nsh = 0
    for p in me.polygons:
        if p.material_index in mu: p.material_index = msh; nsh += 1
    me.update(); bpy.context.view_layer.update()
    Wp = np.array([(o.matrix_world @ v.co)[:] for v in me.vertices]); R['pan_world'] = [Wp.min(0).round(4).tolist(), Wp.max(0).round(4).tolist()]; R['pan_shell_faces'] = nsh
    o['fa_r4'] = 'folded top 2.46 -> 2.56 (pano / front view): hinge +5 cm, pan +5 cm, 5 cm inboard; shell M_FAPanShell'

    # ============================================================ C. curtain + cord
    lin = world_bvh(D.objects['CAB_Liner']); flo = world_bvh(D.objects['CAB_Floor'])
    def ceil_at(x, y):
        h = lin.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, 1)), 1.0); return h[0].z if h[0] is not None else 3.40
    hf = flo.ray_cast(Vector((0.588, 5.050, 2.5)), Vector((0, 0, -1)), 2.0); ZF = hf[0].z if hf[0] is not None else 1.707
    CX, CY, AX, BY, TIE = 0.588, 5.050, 0.055, 0.045, 2.565; HEM = ZF + 0.065; ZT = 3.45
    KN_ = [(HEM, .90, .85, .10), (HEM + .22, 1., .95, .10), (2.25, .95, .90, .10), (TIE - .09, .74, .72, .11), (TIE, .56, .56, .15),
           (TIE + .09, .72, .70, .11), (2.95, .92, .88, .10), (3.30, .86, .82, .09), (ZT, .74, .70, .08)]
    def prof(z):
        if z <= KN_[0][0]: return KN_[0][1:]
        for p_, q_ in zip(KN_[:-1], KN_[1:]):
            if z <= q_[0]:
                t = (z - p_[0]) / (q_[0] - p_[0]); t = t * t * (3 - 2 * t)
                return tuple(p_[i] + (q_[i] - p_[i]) * t for i in (1, 2, 3))
        return KN_[-1][1:]
    NS = 48; zs = list(np.arange(HEM, ZT, 0.02)) + [ZT]
    cme = D.meshes.new('CAB_FACurtain'); co = D.objects.new('CAB_FACurtain', cme); D.collections['INT_Cabin'].objects.link(co)
    cme.materials.append(D.materials['M_FACurtain']); cme.materials.append(D.materials['M_FACushionDark'])
    bm = bmesh.new(); rings = []
    for z in zs:
        fa_, fb_, amp = prof(z); ph = 0.55 * math.sin(2.3 * z) + 0.35 * z; ring = []
        for j in range(NS):
            th = 2 * math.pi * j / NS; r = 1 + amp * math.cos(7 * th + ph)
            x = CX + AX / (1 + amp) * fa_ * r * math.cos(th); y = CY + BY / (1 + amp) * fb_ * r * math.sin(th)
            zz = z
            if z > 3.30: zz = z + (ceil_at(x, y) - 0.004 - ZT) * (z - 3.30) / (ZT - 3.30)
            ring.append(bm.verts.new((x, y, zz)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for j in range(NS):
            f = bm.faces.new((r0[j], r0[(j + 1) % NS], r1[(j + 1) % NS], r1[j])); f.smooth = True
    cb = bm.verts.new((CX, CY, HEM - 0.004)); ct = bm.verts.new((CX, CY, float(np.mean([v.co.z for v in rings[-1]])) - 0.006))
    for j in range(NS):
        bm.faces.new((rings[0][(j + 1) % NS], rings[0][j], cb)); bm.faces.new((rings[-1][j], rings[-1][(j + 1) % NS], ct))
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    # tie strap: band round the curtain's envelope at the tie (+3 mm), 32 mm tall, 3 mm thick
    fam = max(prof(z)[0] for z in np.linspace(TIE - 0.016, TIE + 0.016, 9)); fbm = max(prof(z)[1] for z in np.linspace(TIE - 0.016, TIE + 0.016, 9))
    ea, eb = AX * fam + 0.003, BY * fbm + 0.003; NB = 40; band = []
    for (zz, dr) in ((TIE - 0.016, 0.0), (TIE + 0.016, 0.0), (TIE + 0.016, -0.003), (TIE - 0.016, -0.003)):
        band.append([bm.verts.new((CX + (ea + dr) * math.cos(2 * math.pi * j / NB), CY + (eb + dr) * math.sin(2 * math.pi * j / NB), zz)) for j in range(NB)])
    tie_faces = []
    for r0, r1 in zip(band, band[1:] + band[:1]):
        for j in range(NB):
            f = bm.faces.new((r0[j], r0[(j + 1) % NB], r1[(j + 1) % NB], r1[j])); f.material_index = 1; f.smooth = True; tie_faces.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=tie_faces)
    bm.to_mesh(cme); cme.update(); bm.free()
    co['fa_r4'] = 'tied-back curtain (pano): BL 0.533-0.643, STA 5.005-5.095, floor +6.5 cm to the liner, strap at WL %.3f' % TIE
    Wc = np.array([v.co[:] for v in cme.vertices]); R['curtain'] = {'min': Wc.min(0).round(4).tolist(), 'max': Wc.max(0).round(4).tolist(), 'faces': len(cme.polygons), 'floor': round(ZF, 4)}
    # coiled handset cord: U-loop beside the panel's inboard edge, both ends into the curtain bundle
    X = 0.660
    def arc(c, r, a0, a1, n):
        return [Vector((X, c[0] + r * math.cos(a0 + (a1 - a0) * i / n), c[1] + r * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    path = [Vector((0.618, 5.050, 2.952)), Vector((0.640, 5.052, 2.945)), Vector((X, 5.052, 2.925)), Vector((X, 5.052, 2.700))] \
         + arc((5.063, 2.700), 0.011, math.pi, 2 * math.pi, 10)[1:] + [Vector((X, 5.074, 2.890)), Vector((0.640, 5.066, 2.915)), Vector((0.620, 5.058, 2.925))]
    L_ = [0.0]
    for p_, q_ in zip(path[:-1], path[1:]): L_.append(L_[-1] + (q_ - p_).length)
    PITCH, RC, RW, SPT, NT = 0.005, 0.0055, 0.0017, 8, 5
    ss = np.arange(0.0, L_[-1], PITCH / SPT)
    def at(s):
        i = max(0, min(len(path) - 2, int(np.searchsorted(L_, s) - 1))); t = (s - L_[i]) / max(1e-9, L_[i + 1] - L_[i]); return path[i].lerp(path[i + 1], t)
    C_ = [at(s) for s in ss]
    T_ = [(C_[min(i + 1, len(C_) - 1)] - C_[max(i - 1, 0)]).normalized() for i in range(len(C_))]
    def transport(T, n0):
        N = [n0]
        for i in range(1, len(T)):
            n = N[-1] - T[i] * N[-1].dot(T[i]); N.append(n.normalized() if n.length > 1e-9 else N[-1])
        return N
    N_ = transport(T_, (Vector((1, 0, 0)) - T_[0] * T_[0].x).normalized())
    Hx = [C_[i] + RC * (math.cos(2 * math.pi * ss[i] / PITCH) * N_[i] + math.sin(2 * math.pi * ss[i] / PITCH) * T_[i].cross(N_[i])) for i in range(len(C_))]
    TH = [(Hx[min(i + 1, len(Hx) - 1)] - Hx[max(i - 1, 0)]).normalized() for i in range(len(Hx))]
    NH = transport(TH, (TH[0].orthogonal()).normalized())
    kme = D.meshes.new('CAB_FAHandsetCord'); ko = D.objects.new('CAB_FAHandsetCord', kme); D.collections['INT_Cabin'].objects.link(ko)
    kme.materials.append(D.materials['M_MIC_Cord'])
    bm = bmesh.new(); RG = []
    for i in range(len(Hx)):
        b_ = TH[i].cross(NH[i])
        RG.append([bm.verts.new(Hx[i] + RW * (math.cos(2 * math.pi * j / NT) * NH[i] + math.sin(2 * math.pi * j / NT) * b_)) for j in range(NT)])
    for r0, r1 in zip(RG[:-1], RG[1:]):
        for j in range(NT):
            f = bm.faces.new((r0[j], r0[(j + 1) % NT], r1[(j + 1) % NT], r1[j])); f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.to_mesh(kme); kme.update(); bm.free()
    ko['fa_r4'] = 'coiled handset cord (pano: hangs at the FA panel inboard edge in front of the curtain edge, loop bottom ~WL 2.69); handset assumed behind the curtain'
    Wk = np.array([v.co[:] for v in kme.vertices]); R['cord'] = {'min': Wk.min(0).round(4).tolist(), 'max': Wk.max(0).round(4).tolist(), 'faces': len(kme.polygons), 'turns': round(L_[-1] / PITCH, 1)}

    # ============================================================ D. FA panel down
    if MOVE_PANEL:
        for n in FAP: D.objects[n].location.z += DZP
        R['panel_moved'] = FAP
    bpy.context.view_layer.update()

    # ============================================================ checks
    R['ov_new'] = overlaps(PAIRS, FR)
    worse = []
    for f, row in R['ov_new'].items():
        for k, v in row.items():
            if v > R['ov_old'].get(f, {}).get(k, 0): worse.append((f, k, R['ov_old'].get(f, {}).get(k, 0), v))
    R['ov_worse'] = worse
    OKW = ('CAB_FAHandsetCord|CAB_FACurtain', 'CAB_FASeatCushions|CAB_FASeatUnit', 'CAB_FASeatPan|CAB_FASeatUnit', 'CAB_FA_InfoPanel|CAB_FASeatUnit',
           'CAB_ExitSignFA|CAB_FASeatUnit', 'CAB_FASeatPanel|CAB_FASeatUnit', 'CAB_FASeatUnit|CAB_FCD_JambL')   # jamb inside the seat unit since r1
    blocking = [w for w in worse if w[1] not in OKW]
    if blocking: R['problems'].append('new overlaps: %s' % blocking[:8])
    F1 = fp(); R['changed'] = sorted(k for k in set(F0) | set(F1) if F0.get(k) != F1.get(k))
    allowed = {'CAB_FASeatUnit', 'CAB_FASeatCushions', 'CAB_FASeatPan', 'CAB_FASeatPanel', 'CAB_ExitSignFA', 'CAB_FA_InfoPanel', 'CAB_FA_INFO_EXIT',
               'CAB_FA_INFO_FSB', 'CAB_FA_INFO_NS', 'CAB_FA_INFO_OCC', 'CAB_LitExit', 'CAB_PictoStrips', 'CAB_FACurtain', 'CAB_FAHandsetCord'} | (set(FAP) if MOVE_PANEL else set())
    if set(R['changed']) - allowed: R['problems'].append('other objects changed: %s' % sorted(set(R['changed']) - allowed)[:10])
    if R['problems']: raise RuntimeError(str(R['problems']))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, copy=True)
    R['out'] = OUT; R['new_md5'] = md5f(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
R['t1'] = time.strftime('%H:%M:%S')
json.dump(R, open(OUT + '.json', 'w'), indent=1, default=str); print('FA_R4_DONE', R.get('ok'))
