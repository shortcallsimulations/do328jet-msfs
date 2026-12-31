# DO328JET v0.91 step D - crew (roof) escape hatch, cabin side (2026-10-21; the author: "artifacting around escape hatch and escape hatch needs
# to be detailed", "zooming too far removes the hatch"; 10-21: "then roof hatch").  Shared by the review build and the live apply.
#   Sources: TMJ Doors 52-15 Fig. 9 (hatch with the lining removed: locking shaft + red T pull lever along one edge, track rollers / spring
#   elements at both ends) and 52-17 Fig. 10 (hatch lining 7 = a shallow tray covering the mechanism, removable cover over the pull lever,
#   handgrip recess; pressure seal 13 round the hatch structure); text: 'opened from the inside by removing the cover and pulling down the
#   pull lever ... held by the pull lever and by the handgrip in the lining and then pulled inward'.  the author's reel frames (privatewings):
#   hand at the hatch's FRONT edge from the cockpit doorway -> lever / cover at the front, handgrip aft.  Sizes ESTIMATED; cover / grip
#   positions INFERRED.
#   * CKPT_HatchLining (NEW, INT_Cockpit, one node): lining tray (M_CkLiner) inset 12 mm in the opening, face at Z_FACE, 6 mm fillet to a
#     wall 6 mm inside the reveal up to Z_TOP; pressure seal ring (M_SealRubber) from the tray wall to the reveal; removable cover over
#     the pull lever (front centre, 2 mm proud, dark gap ring, two quarter-turn fasteners M_PedScrew); handgrip recess aft (oval, 25 mm
#     deep, M_GripDark).  Origin = HATCH_Roof's; its clip is a copy of hatch_crew_HATCH_Roof -> 'hatch_crew' in the Interior glTF, so it
#     moves with the exterior hatch (the cabin-side face is now an INTERIOR part - the zoom-out loss came from the exterior hatch face).
#   * CKPT_Reveal_RoofHatch: top ring (z > 3.64) raised to Z_REVEAL (was 3.655-3.675; hatch inner face 3.695): no gap above the reveal.
#   * CKPT_RoofHatchFill: faces inside the opening outline removed (v0.65d strip reached 5 cm into the opening at liner level = the light
#     sliver along the front edge).
#   * CKPT_Rack_L: top inner edge 3.591 -> RACK_TOP (it poked 4 mm through the liner at the hatch side = the light strip across the outline).
import bpy, bmesh, math, json, hashlib
from mathutils import Vector
CX, CY, HX, HY, RC = 0.0, 4.575, 0.261, 0.247, 0.050        # opening (CUTK_RoofHatch / reveal outline)
P = dict(Z_FACE=3.650, Z_TOP=3.690, R_FIL=0.006, INSET_WALL=0.006, Z_REVEAL=3.693, RACK_TOP=3.583, NC=12,
         COVER=(0.100, 4.364, 4.436), COVER_PROUD=0.002, FAST_X=0.072, FAST_R=0.0065, GRIP=(0.0, 4.712, 0.060, 0.019), GRIP_D=0.025)
NAME = 'CKPT_HatchLining'
def rrect(hx, hy, rc, nc, cx=CX, cy=CY):
    """rounded rectangle, counter-clockwise seen from ABOVE (+z), starting at the front-right corner"""
    pts = []
    for (sx, sy, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ox, oy = cx + sx * (hx - rc), cy + sy * (hy - rc)
        for k in range(nc + 1):
            a = math.radians(a0 + 90.0 * k / nc); pts.append((ox + rc * math.cos(a), oy + rc * math.sin(a)))
    return pts
def inside_open(x, y, m=0.0):
    hx, hy, rc = HX - m, HY - m, RC - m
    dx, dy = abs(x - CX) - (hx - rc), abs(y - CY) - (hy - rc)
    if dx <= 0 or dy <= 0: return abs(x - CX) <= hx and abs(y - CY) <= hy
    return dx * dx + dy * dy <= rc * rc
def mat(name):
    m = bpy.data.materials.get(name)
    if m is None: raise RuntimeError('material missing: ' + name)
    return m
def build_lining(origin):
    """bmesh of the lining in LOCAL coords (world - origin); every face oriented to be seen from the cockpit (below)"""
    p = P; bm = bmesh.new(); ox, oy, oz = origin
    def V(x, y, z): return bm.verts.new((x - ox, y - oy, z - oz))
    MI = {'liner': 0, 'seal': 1, 'grip': 2, 'screw': 3}
    nc = p['NC']; inw = p['INSET_WALL']; r = p['R_FIL']
    todo = []                                            # (faces, desired-direction function of the WORLD face centre)
    down = lambda c: Vector((0, 0, -1))
    def toward(ax, ay, dz=-0.3): return lambda c: Vector((ax - c.x, ay - c.y, dz))
    def away(ax, ay, dz=-0.5): return lambda c: Vector((c.x - ax, c.y - ay, dz))
    def ring(ins, z): return [V(x, y, z) for x, y in rrect(HX - ins, HY - ins, RC - ins, nc)]
    def bridge(a, b, mi):
        out = []; n = len(a)
        for i in range(n):
            j = (i + 1) % n; f = bm.faces.new([a[i], a[j], b[j], b[i]]); f.material_index = mi; out.append(f)
        return out
    def face(vs, mi):
        f = bm.faces.new(vs); f.material_index = mi; return [f]
    rows = []
    for k in range(5):                                   # fillet from the tray face (0 deg) up to the wall (90 deg)
        t = math.radians(90.0 * k / 4); off = inw + r - r * math.sin(t); z = p['Z_FACE'] + r - r * math.cos(t)
        rows.append(ring(off, z))
    rows.append(ring(inw, p['Z_TOP']))
    for a, b in zip(rows[:-1], rows[1:]): todo.append((bridge(a, b, MI['liner']), toward(CX, CY)))
    # pressure seal: flat ring from the tray wall top out to the reveal (1 mm behind it), seen from below
    todo.append((bridge(rows[-1], ring(-0.001, p['Z_TOP']), MI['seal']), down))
    # tray face with the handgrip hole
    gx, gy, ga, gb = p['GRIP']; ng = 24
    grip = [V(gx + ga * math.cos(2 * math.pi * k / ng), gy + gb * math.sin(2 * math.pi * k / ng), p['Z_FACE']) for k in range(ng)]
    edges = []
    for loop in (rows[0], grip):
        for i in range(len(loop)):
            a_, b_ = loop[i], loop[(i + 1) % len(loop)]; e_ = bm.edges.get((a_, b_)); edges.append(e_ if e_ is not None else bm.edges.new((a_, b_)))
    res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
    ff = [f for f in res['geom'] if isinstance(f, bmesh.types.BMFace)]
    # scanfill may also cover the hole: drop faces whose centre is inside the grip oval
    hole = [f for f in ff if ((f.calc_center_median().x + ox - gx) / ga) ** 2 + ((f.calc_center_median().y + oy - gy) / gb) ** 2 < 1.0]
    if hole: bmesh.ops.delete(bm, geom=hole, context='FACES_ONLY'); ff = [f for f in ff if f.is_valid]
    for f in ff: f.material_index = MI['liner']
    todo.append((ff, down))
    gtop = [V(v.co.x + ox, v.co.y + oy, p['Z_FACE'] + p['GRIP_D']) for v in grip]
    todo.append((bridge(grip, gtop, MI['grip']), toward(gx, gy)))
    todo.append((face(gtop, MI['grip']), down))
    # removable cover over the pull lever: plate 2 mm proud with a chamfer, dark gap ring round it, two quarter-turn fasteners
    cx, y0, y1 = p['COVER']; zc = p['Z_FACE'] - p['COVER_PROUD']; e = 0.0015; ycm = 0.5 * (y0 + y1)
    def rect(x0, x1, ya, yb, z): return [V(x0, ya, z), V(x1, ya, z), V(x1, yb, z), V(x0, yb, z)]
    top = rect(-cx, cx, y0, y1, p['Z_FACE'] - 0.0006); bot = rect(-cx + e, cx - e, y0 + e, y1 - e, zc)
    todo.append((bridge(top, bot, MI['liner']), away(0.0, ycm)))
    todo.append((face(bot, MI['liner']), down))
    gap_o = rect(-cx - 0.0015, cx + 0.0015, y0 - 0.0015, y1 + 0.0015, p['Z_FACE'] - 0.0005)
    todo.append((bridge(gap_o, top, MI['seal']), down))
    for sx in (-1, 1):
        fx = sx * p['FAST_X']; fy = ycm; n = 16; rr = p['FAST_R']; zh = zc - 0.0012
        ringb = [V(fx + rr * 1.15 * math.cos(2 * math.pi * k / n), fy + rr * 1.15 * math.sin(2 * math.pi * k / n), zc - 0.0003) for k in range(n)]
        ringh = [V(fx + rr * math.cos(2 * math.pi * k / n), fy + rr * math.sin(2 * math.pi * k / n), zh) for k in range(n)]
        todo.append((bridge(ringb, ringh, MI['screw']), away(fx, fy)))
        todo.append((face(ringh, MI['screw']), down))
        todo.append((face(rect(fx - rr * 0.85, fx + rr * 0.85, fy - 0.0007, fy + 0.0007, zh - 0.0004), MI['grip']), down))
    O = Vector(origin); flipped = 0
    for fs, fn in todo:
        for f in fs:
            if not f.is_valid: continue
            f.normal_update()
            if f.normal.dot(fn(f.calc_center_median() + O)) < 0: f.normal_flip(); flipped += 1
    bm.normal_update()
    return bm

def apply_all(report=None):
    """build / fix in the open file; returns a report dict (counts, hashes)"""
    R = {}
    hatch = bpy.data.objects['HATCH_Roof']; sc = bpy.context.scene; sc.frame_set(0)
    origin = tuple(hatch.matrix_world.translation)
    if bpy.data.objects.get(NAME) is not None: raise RuntimeError(NAME + ' exists already')
    bm = build_lining(origin); me = bpy.data.meshes.new(NAME); bm.to_mesh(me); bm.free()
    for mn in ('M_CkLiner', 'M_SealRubber', 'M_GripDark', 'M_PedScrew'): me.materials.append(mat(mn))
    for pl in me.polygons: pl.use_smooth = False
    ob = bpy.data.objects.new(NAME, me); bpy.data.collections['INT_Cockpit'].objects.link(ob)
    ob.location = origin; ob['hd_v091'] = 'D1'
    src = hatch.animation_data.action; act = src.copy(); act.name = 'hatch_crew_' + NAME
    ob.animation_data_create(); ob.animation_data.action = act
    try:
        if getattr(act, 'slots', None) and len(act.slots): ob.animation_data.action_slot = act.slots[0]
    except Exception as ex: R['slot_note'] = repr(ex)
    co = [tuple(round(c, 5) for c in v.co) for v in me.vertices]
    R['lining'] = {'verts': len(me.vertices), 'faces': len(me.polygons), 'hash': hashlib.md5(json.dumps(co).encode()).hexdigest()[:12],
                   'mats': {m.name: sum(1 for p in me.polygons if p.material_index == i) for i, m in enumerate(me.materials)}}
    # follows the hatch?
    chk = []
    for f in (0, 50, 100):
        sc.frame_set(f); chk.append([round((hatch.matrix_world.translation - ob.matrix_world.translation).length, 6),
                                     round(hatch.matrix_world.to_euler().x - ob.matrix_world.to_euler().x, 6)])
    sc.frame_set(0); R['follow'] = chk
    # reveal top
    rv = bpy.data.objects['CKPT_Reveal_RoofHatch']; Mi = rv.matrix_world.inverted(); M = rv.matrix_world; n = 0
    for v in rv.data.vertices:
        w = M @ v.co
        if w.z > 3.64: w.z = P['Z_REVEAL']; v.co = Mi @ w; n += 1
    R['reveal_raised'] = n; rv['hd_v091'] = 'D1'
    # fill strip faces inside the opening
    fl = bpy.data.objects['CKPT_RoofHatchFill']; M = fl.matrix_world; bm = bmesh.new(); bm.from_mesh(fl.data); bm.faces.ensure_lookup_table()
    dead = [f for f in bm.faces if inside_open(*(M @ f.calc_center_median()).xy, m=0.0005)]
    R['fill_removed'] = len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(fl.data); bm.free(); fl['hd_v091'] = 'D1'
    # rack top
    rk = bpy.data.objects['CKPT_Rack_L']; Mi = rk.matrix_world.inverted(); M = rk.matrix_world; n = 0
    for v in rk.data.vertices:
        w = M @ v.co
        if w.z > P['RACK_TOP']: w.z = P['RACK_TOP']; v.co = Mi @ w; n += 1
    R['rack_clamped'] = n; rk['hd_v091'] = 'D1'
    for o in (rv, fl, rk): o.data.update()
    return R
