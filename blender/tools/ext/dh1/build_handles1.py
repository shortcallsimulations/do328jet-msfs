# DO328JET - EXTERIOR DOOR HANDLES v1 r4 (2026-10-29; r4 = Type III flange seam welded (closed -> single-sided); r3 = main lever pops out 12 deg + short pivot stub; the author: "I want to go high detail with the exterior too especially the door handles").
# Replaces the flat 'sticker' handles (recess plate + lever lying 0.2-0.8 mm on the skin) with real flush handles:
#   - a keyhole-shaped POCKET cut into the door skin (boolean, ~16 mm deep, small lip chamfer, walls/floor in the door material with
#     UVs projected from the skin so they carry the livery colour),
#   - a LEVER that sits flush in it: round PUSH paddle at the pivot, bevelled bar, chrome lock cylinder with a key slot,
#   - pivot bush on the pocket floor; main door: the small round hole above the handle as a real hole with a dark lens.
#   Type III exits: raised doubler flange with a screw ring, slot pocket, flush bar lever with a round PUSH end.
# Main-door lever keeps its object / frame / door_main animation (it tilts ~8 deg out of the pocket, then turns 90 deg).
#   blender -b <main copy> --factory-startup --python build_handles1.py -- preview <out.npz> | save <out.blend> <report.json> | none
# Sources (reference only): VH-PPF walkaround 'main door handle close up', 'service door gutter handle detail', 'door handle detail'
#   (Type III L), '1r door detail' (Type III R); FCOM Doors p14 (PUSH + rotate); door_geom.HANDLE (pivot / size).  Sizes ESTIMATED.
import bpy, bmesh, math, json, time, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
ARGS = globals().get('DH_ARGS') or (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['preview', r'C:\dev\do328jet\_stage\dh\prev.npz'])
MODE = ARGS[0]
SCR = r"C:\dev\do328jet\blender"
TAG = "doorhandle_v1"; made = []; checks = {}; warn = []; T0 = time.time()
exec(open(SCR + r"\geo_lib.py", encoding="utf-8").read())
scn = bpy.context.scene; vl = bpy.context.view_layer; scn.frame_set(0); vl.update()
def M_(name, rgba=None, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name)
    if m is None: m = mat(name, rgba or (0.5, 0.5, 0.5, 1), metal, rough)
    return m
M_ALU = M_("M_Alu"); M_CHR = M_("M_Chrome"); M_DARK = M_("M_Dark"); M_REC = M_("M_Recess")
M_SCR = M_("M_HandleScrew", (0.62, 0.63, 0.65, 1), 0.9, 0.35)
M_LENS = M_("M_HandleLens", (0.02, 0.02, 0.025, 1), 0.2, 0.15)
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ------------------------------------------------------------------ helpers
def world_bvh(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [o.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
class Frame:
    """o + X a + Y b + Z c, with Z = outward skin normal; h(a, b) = skin height (c of the outer surface) from a ray cast"""
    def __init__(self, o, X, Y, Z, bvh):
        self.o = Vector(o); self.X = Vector(X).normalized(); self.Z = Vector(Z).normalized(); self.Y = self.Z.cross(self.X).normalized()
        self.X = self.Y.cross(self.Z).normalized(); self.bvh = bvh; self._h = {}
    def p(self, a, b, c): return self.o + self.X * a + self.Y * b + self.Z * c
    def h(self, a, b):
        k = (round(a, 5), round(b, 5))
        if k not in self._h:
            loc, nrm, idx, d = self.bvh.ray_cast(self.p(a, b, 0.06), -self.Z, 0.12)
            self._h[k] = (0.06 - d) if loc is not None else 0.0
        return self._h[k]
    def s(self, a, b, c): return self.p(a, b, self.h(a, b) + c)          # c relative to the local skin surface
    def M(self):
        m = Matrix((self.X, self.Y, self.Z)).transposed().to_4x4(); m.translation = self.o; return m
def circle(c, r, n): return [(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
def keyhole(R, w, L, n=96):
    """outline of a round paddle (radius R at the origin) + a bar of half width w to x = L (round end), CCW"""
    a0 = math.asin(min(w / R, 0.999))
    P = [(R * math.cos(t), R * math.sin(t)) for t in [a0 + (2 * math.pi - 2 * a0) * k / 40 for k in range(41)]]   # big arc (left)
    P += [(x, -w) for x in [R * math.cos(a0) + (L - w - R * math.cos(a0)) * k / 12 for k in range(1, 13)]]
    P += [(L - w + w * math.cos(t), w * math.sin(t)) for t in [-math.pi / 2 + math.pi * k / 16 for k in range(1, 16)]]
    P += [(x, w) for x in [L - w - (L - w - R * math.cos(a0)) * k / 12 for k in range(0, 12)]]
    return ccw(resample(P, n))
def racetrack(L, W, n=72, cx=0.0):
    r = W / 2; P = []
    for t in [math.pi / 2 + math.pi * k / 18 for k in range(19)]: P.append((cx - L / 2 + r + r * math.cos(t), r * math.sin(t)))
    for t in [-math.pi / 2 + math.pi * k / 18 for k in range(19)]: P.append((cx + L / 2 - r + r * math.cos(t), r * math.sin(t)))
    return ccw(resample(P, n))
def uv_project(me_cut, door, layer_names):
    """give the cutter's vertices the door's UVs at the nearest skin point (so the pocket carries the livery colour)"""
    dme = door.data; Mi = door.matrix_world.inverted()
    tri = []; dme.calc_loop_triangles()
    Vd = [door.matrix_world @ v.co for v in dme.vertices]
    bvh = BVHTree.FromPolygons(Vd, [tuple(t.vertices) for t in dme.loop_triangles])
    uvl = {n: dme.uv_layers[n].data for n in layer_names}
    for n in layer_names:
        if n not in me_cut.uv_layers: me_cut.uv_layers.new(name=n)
    for poly in me_cut.polygons:
        for li in poly.loop_indices:
            vi = me_cut.loops[li].vertex_index; pw = Vector(me_cut.vertices[vi].co)
            loc, nrm, ti, d = bvh.find_nearest(pw)
            if loc is None: continue
            t = dme.loop_triangles[ti]; A, B, C = (Vd[i] for i in t.vertices)
            for n in layer_names:
                ua, ub, uc = (Vector((*uvl[n][l].uv, 0)) for l in t.loops)
                uv = barycentric_transform(loc, A, B, C, ua, ub, uc)
                me_cut.uv_layers[n].data[li].uv = (uv.x, uv.y)
def cut_pocket(door, solids, mat_name='door'):
    """boolean DIFFERENCE of world-space closed solids [(V, F)] from the door (cutter faces take the door's slot 0 material + projected UVs)"""
    V = []; F = []
    for (v_, f_) in solids:
        o_ = len(V); V += [tuple(p) for p in v_]; F += [tuple(o_ + i for i in f) for f in f_]
    me = bpy.data.meshes.new('_dh_cut'); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    if len(door.data.uv_layers): uv_project(me, door, [l.name for l in door.data.uv_layers])
    for s in door.material_slots[:1]: me.materials.append(s.material)
    cut = bpy.data.objects.new('_dh_cut', me); scn.collection.objects.link(cut)
    n0 = len(door.data.polygons)
    m = door.modifiers.new('_DH', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.object = cut; m.material_mode = 'INDEX'
    m.use_hole_tolerant = False
    # the boolean must be first in the stack so later modifiers (if any) see the pocket
    if door.modifiers.find('_DH') > 0: door.modifiers.move(door.modifiers.find('_DH'), 0)
    others = [mm for mm in door.modifiers if mm.name != '_DH']
    saved = [(mm.name, mm.show_viewport, mm.show_render) for mm in others]
    for mm in others: mm.show_viewport = False; mm.show_render = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    oe = door.evaluated_get(dg); me2 = bpy.data.meshes.new_from_object(oe, preserve_all_data_layers=True, depsgraph=dg)
    for mm, (nm, sv, sr) in zip(others, saved): mm.show_viewport = sv; mm.show_render = sr
    door.modifiers.remove(door.modifiers['_DH'])
    old = door.data; me2.name = old.name; door.data = me2
    if old.users == 0: bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cut, do_unlink=True); bpy.data.meshes.remove(me)
    return len(door.data.polygons) - n0
def closed_info(o):
    me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    nb = sum(1 for e in bm.edges if len(e.link_faces) != 2)
    vol = bm.calc_volume(signed=True); bm.free(); return nb, round(vol, 6)
def set_mesh_world(o, mb, sharp=40):
    """replace o's mesh with mb's world-space geometry, keeping o's transform / parent / animation"""
    me = mb.mesh(o.data.name + '_dh1', sharp, origin=o.matrix_world.copy())
    old = o.data; o.data = me
    if old.users == 0: bpy.data.meshes.remove(old)
    me.name = o.name; made.append(o.name)

# ------------------------------------------------------------------ 1. flush lever handles (main, service, baggage)
HAND = [dict(door='DOOR_Main_L', lever='DOOR_MainHandleLever_L', rec='DOOR_MainHandle_L', side=1, dot=(0.11, 0.25)),
        dict(door='DOOR_Service_R', lever='DOOR_ServiceHandleLever_R', rec='DOOR_ServiceHandle_R', side=-1, dot=None),
        dict(door='DOOR_Baggage_L', lever='DOOR_BaggageHandleLever_L', rec='DOOR_BaggageHandle_L', side=1, dot=None)]
L_, R_PAD, W_BAR, T_LEV, GAP, DEPTH = 0.270, 0.036, 0.015, 0.0050, 0.0035, 0.016     # lever length (pivot -> tip), paddle radius, bar half width
for H in HAND:
    door = bpy.data.objects.get(H['door']); lev = bpy.data.objects.get(H['lever']); rec = bpy.data.objects.get(H['rec'])
    if not (door and lev and rec): warn.append('missing ' + str(H)); continue
    bvh0 = world_bvh(door)
    # frame: pivot = centre of the old PUSH pad (M_Recess faces of the lever), X = lever direction, Z = outward skin normal
    lme = lev.data; Mw = lev.matrix_world
    pad_i = [i for i, s in enumerate(lev.material_slots) if s.material and s.material.name == 'M_Recess']
    padv = {v for p in lme.polygons if p.material_index in pad_i for v in p.vertices}
    allw = [Mw @ v.co for v in lme.vertices]
    piv = sum((allw[i] for i in padv), Vector()) / max(len(padv), 1)
    far = max(allw, key=lambda q: (q - piv).length)
    loc, nrm, idx, d = bvh0.find_nearest(piv)
    Z = nrm if nrm.x * H['side'] > 0 else -nrm
    X = (far - piv); X = (X - Z * X.dot(Z)).normalized()
    if H['lever'] == 'DOOR_MainHandleLever_L':                     # animated: keep its exact frame
        X = (Mw.to_3x3() @ EX).normalized(); Z = (Mw.to_3x3() @ EZ).normalized(); piv = Mw.translation.copy()
    fr = Frame(piv, X, Z.cross(X), Z, bvh0)
    checks.setdefault('frames', {})[H['lever']] = dict(piv=[round(c, 4) for c in piv], X=[round(c, 3) for c in fr.X], Z=[round(c, 3) for c in fr.Z],
                                                        h0=round(fr.h(0, 0) * 1000, 2), hL=round(fr.h(L_, 0) * 1000, 2))
    # ---- pocket cutter: keyhole offset by GAP; top ring 4 mm proud (+2 mm wider = lip chamfer), floor DEPTH below the local skin
    KH = keyhole(R_PAD + GAP, W_BAR + GAP, L_ + GAP, 120)
    K0 = offset_in(KH, -0.0020); K2 = offset_in(KH, 0.0010)
    rings = [[fr.s(a, b, 0.004) for a, b in K0], [fr.s(a, b, -0.0015) for a, b in KH], [fr.s(a, b, -DEPTH) for a, b in K2]]
    solids = [loop_tube(rings)]
    if H['dot']:                                                   # small round hole above the handle (photo; identity unclear)
        da, db = H['dot']
        C0 = circle((da, db), 0.0105, 28); C1 = circle((da, db), 0.0080, 28)
        solids.append(loop_tube([[fr.s(a, b, 0.004) for a, b in C0], [fr.s(a, b, -0.0012) for a, b in C1], [fr.s(a, b, -0.008) for a, b in C1]]))
    nb0, vol0 = closed_info(door)
    nf = cut_pocket(door, solids)
    nb1, vol1 = closed_info(door)
    checks.setdefault('pocket', {})[H['door']] = dict(new_faces=nf, open_edges_before=nb0, open_edges_after=nb1, vol=(vol0, vol1))
    # ---- lever (in the lever frame, following the skin: top 0.8 mm under the local surface)
    mb = MB(); top = -0.0008
    fpad = lambda a, b, c: fr.s(a, b, top - T_LEV + c)
    PAD = ccw(circle((0, 0), R_PAD, 48))
    mb.add(pillow(PAD, T_LEV, 0.0012, fpad, nr=3), M_ALU, True)
    mb.add(tube([fr.s(a, b, top + 0.0001) for a, b in circle((0, 0), R_PAD * 0.84, 48) + [circle((0, 0), R_PAD * 0.84, 48)[0]]], 0.0007, 5), M_ALU, True)
    BAR = racetrack(L_ - R_PAD * 0.55, 2 * W_BAR, 64, cx=(L_ + R_PAD * 0.55) / 2)
    mb.add(pillow(BAR, T_LEV - 0.0004, 0.0013, fpad, nr=3), M_ALU, True)              # bar top 0.4 mm under the paddle (no coplanar overlap)
    lk = L_ * 0.53                                                  # lock cylinder + key slot (FCOM p14 lock symbol)
    c0 = fr.s(lk, 0, top); mb.add(cyl(c0 - fr.Z * 0.0008, c0 + fr.Z * 0.0005, 0.0062, 24), M_CHR, True)
    mb.add(cyl(c0 + fr.Z * 0.0005, c0 + fr.Z * 0.0007, 0.0048, 20), M_CHR, True)
    mb.add(box(c0 + fr.Z * 0.00075, fr.X, fr.Y, fr.Z, 0.0030, 0.0006, 0.0001), M_DARK)
    mb.add(cyl(fr.s(0, 0, top - T_LEV - 0.0040), fr.s(0, 0, top - T_LEV + 0.0004), 0.0045, 16), M_ALU)     # pivot stub (hidden; r3: 4 mm, clears the floor at 12 deg tilt)
    set_mesh_world(lev, mb, 45)
    lev['detail_dh1'] = 'v1 2026-10-29: flush lever in a real pocket (PUSH paddle R %.0f mm, bar %.0f mm, lock cylinder); sizes ESTIMATED' % (R_PAD * 1000, 2 * W_BAR * 1000)
    # ---- recess object: pivot bush on the pocket floor (+ the dot's dark lens)
    mb = MB()
    mb.add(cyl(fr.s(0, 0, -DEPTH + 0.0001), fr.s(0, 0, -DEPTH + 0.0025), 0.010, 24), M_REC, True)
    mb.add(cyl(fr.s(L_ - 0.004, 0, -DEPTH + 0.0001), fr.s(L_ - 0.004, 0, -DEPTH + 0.0012), 0.006, 16), M_REC, True)   # tip stop pad
    if H['dot']:
        da, db = H['dot']; cc = fr.s(da, db, -0.0075); mb.add(cyl(cc - fr.Z * 0.0004, cc, 0.0082, 24), M_LENS, True)
    set_mesh_world(rec, mb, 40)
    rec['detail_dh1'] = 'v1 2026-10-29: the pocket is now cut into the door skin; this object = pivot bush / stop pad (+ lens of the small hole)'

# ------------------------------------------------------------------ 2. Type III exits: doubler flange + screw ring + slot pocket + flush bar
T3 = [dict(hatch='HATCH_TypeIII_L', h='HATCH_TypeIII_L_ExtHandle', side=1), dict(hatch='HATCH_TypeIII_R', h='HATCH_TypeIII_R_ExtHandle', side=-1)]
FL_L, FL_W, SL_L, SL_W, B_L, B_W = 0.240, 0.080, 0.176, 0.032, 0.164, 0.022
for H in T3:
    hat = bpy.data.objects.get(H['hatch']); ho = bpy.data.objects.get(H['h'])
    if not (hat and ho): warn.append('missing ' + str(H)); continue
    bvh0 = world_bvh(hat)
    ws = [ho.matrix_world @ v.co for v in ho.data.vertices]; c = sum(ws, Vector()) / len(ws)
    loc, nrm, idx, d = bvh0.find_nearest(c)
    Z = nrm if nrm.x * H['side'] > 0 else -nrm
    X = Vector((0, 1, 0))                                                               # bar along the fuselage
    X = (X - Z * X.dot(Z)).normalized()
    fr = Frame(loc, X, Z.cross(X), Z, bvh0)
    # slot pocket (cut into the hatch skin)
    SL = racetrack(SL_L, SL_W, 72)
    rings = [[fr.s(a, b, 0.004) for a, b in offset_in(SL, -0.0015)], [fr.s(a, b, -0.0012) for a, b in SL], [fr.s(a, b, -0.013) for a, b in offset_in(SL, 0.001)]]
    nb0, vol0 = closed_info(hat); nf = cut_pocket(hat, [loop_tube(rings)]); nb1, vol1 = closed_info(hat)
    checks.setdefault('pocket', {})[H['hatch']] = dict(new_faces=nf, open_edges_before=nb0, open_edges_after=nb1, vol=(vol0, vol1))
    mb = MB()
    # doubler flange 0.9 mm proud with a chamfered outer edge; its hole = the slot (ring solid: bottom edge -> top edge -> slot lip -> into the slot)
    FL = racetrack(FL_L, FL_W, 96); SLr = racetrack(SL_L, SL_W, 96)
    rings = [[fr.s(a, b, -0.0008) for a, b in FL], [fr.s(a, b, 0.0009) for a, b in offset_in(FL, 0.0008)],
             [fr.s(a, b, 0.0009) for a, b in offset_in(SLr, -0.0010)], [fr.s(a, b, -0.0012) for a, b in SLr]]
    mb.add(loop_tube(rings + [rings[0]], False, False), hat.material_slots[0].material, True)
    for P in resample(offset_in(FL, 0.0075), 16):                  # screw ring on the flange (pan heads + slot)
        sc = fr.s(P[0], P[1], 0.0009)
        mb.add(cyl(sc - fr.Z * 0.0003, sc + fr.Z * 0.0004, 0.0021, 10), M_SCR, True)
        mb.add(cyl(sc + fr.Z * 0.0004, sc + fr.Z * 0.0007, 0.0015, 10), M_SCR, True)
        mb.add(box(sc + fr.Z * 0.00072, fr.X, fr.Y, fr.Z, 0.0013, 0.00025, 0.00004), M_DARK)
    # flush bar lever with a round PUSH end at the forward end (-X for the LH exit = forward is -y)
    fwd = -1.0
    BR = racetrack(B_L, B_W, 64)
    mb.add(pillow(BR, 0.0045, 0.0011, lambda a, b, c: fr.s(a, b, -0.0012 - 0.0045 + c)), M_ALU, True)
    pc = (fwd * (B_L / 2 - B_W / 2), 0.0)
    mb.add(pillow(ccw(circle(pc, B_W / 2 + 0.003, 32)), 0.0049, 0.0011, lambda a, b, c: fr.s(a, b, -0.0012 - 0.0045 + c)), M_ALU, True)   # PUSH end 0.4 mm proud of the bar
    mb.add(tube([fr.s(a, b, -0.0012 + 0.00045) for a, b in circle(pc, B_W / 2 - 0.001, 32) + [circle(pc, B_W / 2 - 0.001, 32)[0]]], 0.0005, 5), M_ALU, True)
    mb.add(cyl(fr.s(-pc[0], 0, -0.013 + 0.0002), fr.s(-pc[0], 0, -0.0012 - 0.0045), 0.004, 12), M_ALU)      # hinge pin (hidden)
    set_mesh_world(ho, mb, 40)
    # r4: the flange ring solid repeats ring 0 as its last ring (duplicate verts -> 2 open seams of 96 edges); weld so the handle is
    # closed again (exporter: closed + outward -> single-sided; an open child made the whole hatch's M_Door primitive double-sided)
    _bm = bmesh.new(); _bm.from_mesh(ho.data); _n0 = len(_bm.verts)
    bmesh.ops.remove_doubles(_bm, verts=list(_bm.verts), dist=1e-6); bmesh.ops.recalc_face_normals(_bm, faces=list(_bm.faces))
    _nb = sum(1 for e in _bm.edges if len(e.link_faces) != 2); _bm.to_mesh(ho.data); _bm.free(); ho.data.update()
    checks.setdefault('t3_weld', {})[H['h']] = dict(merged=_n0 - len(ho.data.vertices), open_edges=_nb, vol=closed_info(ho)[1])
    ho['detail_dh1'] = 'v1 2026-10-29: doubler flange (%.0f x %.0f mm) + 16 screws, slot pocket cut into the hatch, flush bar with PUSH end; sizes ESTIMATED' % (FL_L * 1000, FL_W * 1000)

# ------------------------------------------------------------------ 2b. r3: main lever pops out 12 deg (was 8) before it turns
# probe (dh1_test2, frames 5.5-7.5): with 8 deg the bar's underside just past the paddle (30-58 mm from the pivot) is still ~0.2 mm under the
# skin when it swings out of the slot -> it cut the pocket rim.  Keys were q = q0 * Rz(phi) * R(-Y, theta) with theta 0/4/8/8.. and phi
# 0/0/0/23.3/66.7/90 at frames 0/2/4/6/8/10 (local frame: X along the lever, Z out of the skin); theta is scaled x1.5, phi kept.
def _fcurves(act):
    try: return list(act.fcurves)
    except Exception:
        out = []
        for l in act.layers:
            for st in l.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
        return out
from mathutils import Quaternion
lev = bpy.data.objects.get('DOOR_MainHandleLever_L')
if lev and lev.animation_data and lev.animation_data.action:
    fcs = sorted([fc for fc in _fcurves(lev.animation_data.action) if fc.data_path == 'rotation_quaternion'], key=lambda fc: fc.array_index)
    frames = sorted({round(k.co[0], 3) for fc in fcs for k in fc.keyframe_points})
    Q = {f: Quaternion([fc.evaluate(f) for fc in fcs]) for f in frames}
    q0 = Q[frames[0]].normalized(); new = {}; dec = {}
    for f in frames:
        r = (q0.inverted() @ Q[f].normalized())
        # decompose r = Rz(phi) @ Ry'(theta) with Ry' about -Y: solve by sampling (exact for these keys)
        best = None
        for th10 in range(0, 161):
            th = th10 / 10.0; ry = Quaternion((0, -1, 0), math.radians(th))
            rz = (r @ ry.inverted()).normalized()
            err = math.hypot(rz.x, rz.y)                              # 0 for a pure rotation about local Z
            if best is None or err < best[0]: best = (err, th, math.degrees(2 * math.atan2(rz.z, rz.w)))
        err, th, ph = best; dec[f] = (round(th, 1), round(ph, 2), round(err, 4))
        q = q0 @ Quaternion((0, 0, 1), math.radians(ph)) @ Quaternion((0, -1, 0), math.radians(th * 1.5))
        if q.dot(Q[f]) < 0: q.negate()
        new[f] = q
    for fc in fcs:
        for k in fc.keyframe_points:
            f = round(k.co[0], 3); v = new[f][fc.array_index]; d = v - k.co[1]
            k.co[1] = v; k.handle_left[1] += d; k.handle_right[1] += d
        fc.update()
    checks['lever_keys_r3'] = {str(f): dec[f] for f in frames if f <= 12}
    lev['detail_dh1_anim'] = 'r3 2026-10-29: pops out 12 deg (was 8) about its lateral axis before it turns (clears the pocket rim)'
else: warn.append('main lever has no action')

# ------------------------------------------------------------------ 3. checks
vl.update()
def bvh_of(o): return world_bvh(o)
for H in HAND:
    lev = bpy.data.objects.get(H['lever']); door = bpy.data.objects.get(H['door'])
    if not (lev and door): continue
    bl = bvh_of(lev); bd = bvh_of(door)
    checks.setdefault('lever_vs_door', {})[H['lever']] = len(bl.overlap(bd))
    # clearance: lever verts to the door surface
    dm = 1e9
    for v in list(lev.data.vertices)[::2]:
        p = lev.matrix_world @ v.co; hit = bd.find_nearest(p, 0.02)
        if hit[0] is not None: dm = min(dm, hit[3])
    checks.setdefault('lever_clear_mm', {})[H['lever']] = round(dm * 1000, 2) if dm < 1e8 else '>20'
lev = bpy.data.objects.get('DOOR_MainHandleLever_L'); door = bpy.data.objects.get('DOOR_Main_L')
if lev and door:
    for f10 in range(0, 205, 5):
        f = f10 / 10.0; scn.frame_set(int(f), subframe=f - int(f)); vl.update()
        n_ = len(bvh_of(lev).overlap(bvh_of(door)))
        if n_ or f10 % 20 == 0: checks.setdefault('main_lever_anim', {})[f] = n_
    scn.frame_set(0); vl.update()
checks['tris'] = {n: sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons) for n in made + [h['door'] for h in HAND] + [h['hatch'] for h in T3] if bpy.data.objects.get(n)}
checks['made'] = made; checks['warn'] = warn; checks['t'] = round(time.time() - T0, 1)

# ------------------------------------------------------------------ 4. output
def dump(path, names):
    import numpy as np
    arr = {}; meta = {}; dg = bpy.context.evaluated_depsgraph_get()
    for n in names:
        o = bpy.data.objects.get(n)
        if o is None: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles(); M = o.matrix_world
        T = [[tuple(M @ me.vertices[i].co) for i in t.vertices] for t in me.loop_triangles]
        mi = [me.polygons[t.polygon_index].material_index for t in me.loop_triangles]
        arr[n + '__T'] = np.array(T, np.float32).reshape(-1, 3, 3); arr[n + '__mi'] = np.array(mi, np.int16)
        meta[n] = {'mats': [m.name if m else None for m in o.data.materials], 'n': len(T)}
        oe.to_mesh_clear()
    np.savez(path, **arr); json.dump(meta, open(path + '.json', 'w'))
ALLN = sorted(set(made + [h['door'] for h in HAND] + [h['hatch'] for h in T3]))
if MODE == 'preview':
    dump(ARGS[1], ALLN); json.dump(dict(ok=True, checks=checks), open(ARGS[1] + '.report.json', 'w'), indent=1, default=str)
elif MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=ARGS[1], compress=True)
    json.dump(dict(ok=True, checks=checks), open(ARGS[2], 'w'), indent=1, default=str)
print('DH1_DONE', json.dumps(checks, default=str)[:3000])
