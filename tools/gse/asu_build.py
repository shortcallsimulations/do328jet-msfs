# DO328JET HP air-start cart r1 candidate (the author 2026-11-21: "Sure" to the HP air-start cart + his air-start-unit datasheet, CONCEPT
# REFERENCE ONLY - overall dimensions only, no maker names / logos / wordmarks on our model):
#   blender -b <main> --python asu_build.py -- <out blend> <log json>
# ADD ONLY - nothing in the main changes:
#   GSE_ASU / GSE_ASU_Hose (EXT_GSE, msfs_group gse_asu): generic diesel air-start unit 4.59 x 1.57 x 1.95 m (wheelbase 3.10, 20.5 in
#        tyres, ground clearance 0.45 - the sheet's overall data; details ESTIMATED), parked behind the tail on the centreline, tow bar
#        raised (parking brake), outlet end to the aircraft; 3 in hose along the ramp and up to the HP ground connection under the keel.
#   FUS_HpAirDoor (EXT_Bays): the HP ground-connection door on the keel (the painted cover in BAKE_TailCone: STA 20.13-20.36, BL +-0.105,
#        TMJ Pneumatic photo, ESTIMATED +-5 cm, 2 quarter-turn fasteners forward) as a 4 mm shell 1.2 mm proud of FUS_Fuselage, outer
#        skin UV_TEX copied from the skin (paints as the cover), hinged on its aft edge, hangs open; anim door_ext_air (0 shut -> 100 open,
#        driven by the existing L:DO328_DOOR_EXT_AIR = EXT on the ECS panel); tex_slots M_Blockout.
#   FUS_HpAirRecess (EXT_Bays, msfs_group hpair_recess): dark opening 1.5 mm proud (no cut in the frozen skin) + the 3 in HP connector
#        (flange, body, poppet, bayonet lugs), shown only while the door is open (Exterior.xml).
import bpy, bmesh, sys, os, json, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gse_geom import B, spline
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
TAG = 'asu r1 2026-11-21'
log = {'main': bpy.data.filepath, 'r': TAG}
sc = bpy.context.scene; sc.frame_set(0); O = bpy.data.objects
GZ = 0.523
# ---------------------------------------------------------------- skin (FUS_Fuselage: identity, no modifiers) as a BVH with UVs / normals
sk = O['FUS_Fuselage']; assert not sk.modifiers and sk.parent is None
me = sk.data; mw = sk.matrix_world; nm3 = mw.to_3x3().inverted().transposed()
try: me.calc_loop_triangles()
except AttributeError: pass
VW = [mw @ v.co for v in me.vertices]
LT = [(tuple(t.vertices), tuple(t.loops), t.polygon_index) for t in me.loop_triangles]
bvh = BVHTree.FromPolygons(VW, [t[0] for t in LT], all_triangles=True)
UVL = me.uv_layers['UV_TEX'].data; CN = me.corner_normals; MATN = [m.name if m else None for m in me.materials]
def hit(x, y):
    loc, nrm, idx, dist = bvh.ray_cast(Vector((x, y, 0.6)), Vector((0, 0, 1)))                # from below: the keel is the first skin
    if loc is None: raise RuntimeError('no skin at %.3f %.3f' % (x, y))
    vs, ls, pi = LT[idx]; A, Bv, C = (VW[k] for k in vs)
    v0, v1, v2 = Bv - A, C - A, loc - A; d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01; wb = (d11 * d20 - d01 * d21) / den; wc = (d00 * d21 - d01 * d20) / den; w = (1 - wb - wc, wb, wc)
    uv = sum((Vector(UVL[l].uv) * wk for l, wk in zip(ls, w)), Vector((0, 0)))
    n = sum(((nm3 @ Vector(CN[l].vector)) * wk for l, wk in zip(ls, w)), Vector((0, 0, 0))).normalized()
    return loc, n, uv, MATN[me.polygons[pi].material_index]
# ---------------------------------------------------------------- cover outline (x, y) = the baked panel line's centre (BAKE_TailCone)
XC, YC, HA, HB, RR = 0.0, 20.245, 0.105, 0.115, 0.030
def rrect(s, t, ha, hb, r):
    p = Vector((s * ha, t * hb)); m = max(abs(s), abs(t))
    if m < 1e-9: return p
    q = p / m; cy, cz = ha - r, hb - r
    if abs(q.x) > cy and abs(q.y) > cz:
        c = Vector((math.copysign(cy, q.x), math.copysign(cz, q.y)))
        A_ = q.dot(q); B_ = -2 * q.dot(c); C_ = c.dot(c) - r * r; lam = (-B_ + math.sqrt(max(B_ * B_ - 4 * A_ * C_, 0))) / (2 * A_)
        if lam < 1: p = p * lam
    return p
NS, NT = 12, 12
def sheet(ha, hb, r, off):
    G = {}
    for i in range(NS + 1):
        for j in range(NT + 1):
            s, t = -1 + 2 * i / NS, -1 + 2 * j / NT; p = rrect(s, t, ha, hb, r)
            loc, n, uv, mat = hit(XC + p.x, YC + p.y); G[i, j] = (loc + n * off, n, uv, mat, loc)
            if i == NS // 2:                                          # r1b: the keel is the L / R UV seam of FUS_Fuselage - keep both UVs
                G[i, j] = G[i, j] + (hit(XC - 2e-4, YC + p.y)[2], hit(XC + 2e-4, YC + p.y)[2])
    return G
D = sheet(HA, HB, RR, 0.0012)
log['door_hit_mats'] = sorted({g[3] for g in D.values()}); assert log['door_hit_mats'] == ['M_Blockout'], log['door_hit_mats']
# ---------------------------------------------------------------- door: hinge on the AFT edge (t = +1), local X = hinge line
TL, TR = D[2, NT][0], D[NS - 2, NT][0]
HX = (TR - TL).normalized(); HC = (TL + TR) / 2; NZ = D[NS // 2, NT][1]
HZ = (NZ - HX * NZ.dot(HX)).normalized(); HY = HZ.cross(HX)
MH = Matrix.Translation(HC) @ Matrix((HX, HY, HZ)).transposed().to_4x4(); MHi = MH.inverted()
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX'); T_IN = 0.004
OV = {k: bm.verts.new(MHi @ g[0]) for k, g in D.items()}; IV = {k: bm.verts.new(MHi @ (g[0] - g[1] * T_IN)) for k, g in D.items()}
UVD = {k: g[2] for k, g in D.items()}
def uvk(k, side):
    g = D[k]; return (g[5] if side < 0 else g[6]) if len(g) > 5 else g[2]
def face(vs, keys, mi, smooth):
    f = bm.faces.new(vs); f.material_index = mi; f.smooth = smooth
    side = -1 if max(k[0] for k in keys) <= NS // 2 else 1                    # which side of the keel seam this face is on
    for lp, k in zip(f.loops, keys): lp[uvl].uv = uvk(k, side)
    return f
DM = ['M_Blockout', 'M_BayPrimer', 'M_LatchBezel', 'M_LatchButton']
for i in range(NS):
    for j in range(NT):
        ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        face([OV[k] for k in ks], ks, 0, True); face([IV[k] for k in ks[::-1]], ks[::-1], 1, True)
ring = [(i, 0) for i in range(NS)] + [(NS, j) for j in range(NT)] + [(i, NT) for i in range(NS, 0, -1)] + [(0, j) for j in range(NT, 0, -1)]
for k in range(len(ring)):
    p, q = ring[k], ring[(k + 1) % len(ring)]; face([OV[p], IV[p], IV[q], OV[q]], [p, p, q, q], 0, False)      # edge = livery (seam)
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
_ext = [max(max(abs(a[uvl].uv[c] - b_[uvl].uv[c]) for a in f.loops for b_ in f.loops) for c in (0, 1)) * 8192 for f in bm.faces if f.material_index == 0]
log['door_uv_face_extent_px_max'] = round(max(_ext), 1)
NC = D[NS // 2, NT // 2][1]
log['door_outer_inward_faces'] = sum(1 for f in bm.faces if f.material_index == 0 and (MH.to_3x3() @ f.normal).dot(NC) < -0.5)
for xx in (-0.06, 0.06):                                              # 2 quarter-turn fasteners near the forward edge (as the painted cover)
    lp_, ln_, luv, _m = D[min(range(NS + 1), key=lambda i: abs(rrect(-1 + 2 * i / NS, 0, HA, HB, RR).x - xx)), 2][:4]
    for r_, h_, mi in ((0.011, 0.0010, 2), (0.0065, 0.0016, 3)):
        Mb = MHi @ Matrix.Translation(lp_ + ln_ * (h_ / 2)) @ ln_.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=r_, radius2=r_, depth=h_, matrix=Mb)
        for f in {f for v in res['verts'] for f in v.link_faces}:
            f.material_index = mi; f.smooth = False
            for l_ in f.loops: l_[uvl].uv = luv
dme = bpy.data.meshes.new('FUS_HpAirDoor'); bm.to_mesh(dme); bm.free()
for n in DM: dme.materials.append(bpy.data.materials[n])
dme.validate(); dme.update()
door = O.new('FUS_HpAirDoor', dme); bpy.data.collections['EXT_Bays'].objects.link(door); door.rotation_mode = 'QUATERNION'; door.matrix_world = MH
FWD = D[NS // 2, 0][0]                                                # forward edge centre (the free edge)
def pose(th): return MH @ Matrix.Rotation(th, 4, 'X')
def wpt(th, p): return pose(th) @ (MHi @ p)
sgn = 1 if wpt(math.radians(30), FWD).z < wpt(math.radians(-30), FWD).z else -1          # the free edge drops
tgt = Vector((0, math.sin(math.radians(10)), -math.cos(math.radians(10))))                # hangs 10 deg aft of vertical
best = max(range(60, 135), key=lambda d: (wpt(sgn * math.radians(d), FWD) - HC).normalized().dot(tgt)); OPEN = math.radians(best)
pen = {}
for deg in (5, 20, 45, 70, best):
    M_ = pose(sgn * math.radians(deg)); worst = 0.0
    for v in dme.vertices:
        if (v.co.y * v.co.y + v.co.z * v.co.z) ** 0.5 < 0.015: continue
        p = M_ @ v.co; loc, nrm, idx, dist = bvh.find_nearest(p); s_ = (p - loc).dot(nrm)
        if s_ < worst: worst = s_
    pen[deg] = round(worst, 4)
_tp = HC + NZ * 0.05; _l, _n, _i, _d = bvh.find_nearest(_tp)
log['door'] = dict(hinge_centre=[round(v, 4) for v in HC], hinge_dir=[round(v, 4) for v in HX], sign=sgn, open_deg=best, faces=len(dme.polygons),
                   free_edge_open=[round(v, 4) for v in wpt(sgn * OPEN, FWD)], penetration_m=pen, bvh_normal_outward=(_tp - _l).dot(_n) > 0)
door.animation_data_create()
for f in range(0, 101, 5):
    t = f / 100; e = t * t * (3 - 2 * t); door.rotation_quaternion = pose(sgn * OPEN * e).to_quaternion(); door.location = HC
    door.keyframe_insert('rotation_quaternion', frame=f); door.keyframe_insert('location', frame=f)
door.animation_data.action.name = 'door_ext_air_FUS_HpAirDoor'
sc.frame_set(0); door.matrix_world = MH
door['tag'] = TAG; door['anim'] = 'door_ext_air'; door['anim_seconds'] = '2.0'; door['tex_slots'] = ['M_Blockout']
door['open_motion'] = 'rotate about local X (hinge line along the AFT edge, origin) %+d deg = forward edge down, hangs 10 deg aft of vertical' % (best * sgn)
door['detail'] = ('HP ground-connection door on the tail-cone keel (TMJ Pneumatic photo; painted cover in BAKE_TailCone STA 20.13-20.36, BL +-0.105, '
                  'ESTIMATED +-5 cm): 2 quarter-turn fasteners forward, hinged aft, hangs open.  Outer skin UV_TEX copied from FUS_Fuselage.  '
                  'Driven by L:DO328_DOOR_EXT_AIR (EXT on the ECS panel).')
# ---------------------------------------------------------------- recess + HP connector (visible only while the door is open)
RM = ['M_WellDark', 'M_ConnDark', 'M_PinChrome', 'M_LatchBezel', 'M_Dark']
br = B(RM); IN = 0.010
Rg = sheet(HA - IN, HB - IN, RR - IN, 0.0015)
vv = {k: br.bm.verts.new(g[0]) for k, g in Rg.items()}
for i in range(NS):
    for j in range(NT):
        f = br.bm.faces.new([vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]]); f.material_index = 0; f.smooth = True
def frame_at(x, y, lift):
    loc, n, uv, mat = hit(x, y); tx = Vector((1, 0, 0)); tx = (tx - n * tx.dot(n)).normalized(); ty = n.cross(tx)
    return Matrix.Translation(loc + n * lift) @ Matrix((tx, ty, n)).transposed().to_4x4(), loc, n
def part(bld, Mx, fn):
    before = set(bld.bm.verts); fn(bld); new = [v for v in bld.bm.verts if v not in before]; bmesh.ops.transform(bld.bm, matrix=Mx, verts=new)
MR, RL, RN = frame_at(XC, YC, 0.0015)
def conn(b):
    b.cyl((0, 0, 0.004), 'z', 0.062, 0.008, 'M_LatchBezel', 24)                                       # mounting flange
    for k in range(6):
        t = k * math.pi / 3; b.cyl((0.052 * math.cos(t), 0.052 * math.sin(t), 0.0095), 'z', 0.004, 0.003, 'M_Dark', 8)
    b.cyl((0, 0, 0.032), 'z', 0.040, 0.048, 'M_LatchBezel', 24)                                       # connector body (3 in)
    b.cyl((0, 0, 0.056), 'z', 0.030, 0.002, 'M_ConnDark', 20)                                        # poppet face
    for k in range(3):                                                                                # bayonet lugs
        t = k * 2 * math.pi / 3; c, s = math.cos(t), math.sin(t)
        b.cyl((0.043 * c, 0.043 * s, 0.050), 'z', 0.007, 0.008, 'M_PinChrome', 8)
part(br, MR, conn)
bmesh.ops.recalc_face_normals(br.bm, faces=[f for f in br.bm.faces if f.material_index != 0]); br.bm.normal_update()
flip = [f for f in br.bm.faces if f.material_index == 0 and f.normal.dot(Rg[NS // 2, NT // 2][1]) < 0]
bmesh.ops.reverse_faces(br.bm, faces=flip); br.bm.normal_update(); log['recess_flipped'] = len(flip)
rme = bpy.data.meshes.new('FUS_HpAirRecess'); br.bm.to_mesh(rme); br.bm.free()
for n in RM: rme.materials.append(bpy.data.materials[n])
rme.validate(); rme.update()
rec = O.new('FUS_HpAirRecess', rme); bpy.data.collections['EXT_Bays'].objects.link(rec)
rec['tag'] = TAG; rec['msfs_group'] = 'hpair_recess'
rec['detail'] = ('Opening behind the HP ground-connection door: dark recess (no cut in the frozen skin - shown only while the door is open) and '
                 'the 3 in HP connector (flange, body, poppet, 3 bayonet lugs) on the APU bleed line (T-PN p9).  ESTIMATED')
# ---------------------------------------------------------------- the air-start unit (local: X fwd = tow bar end, Y left, Z up, ground 0)
ML = [m.name for m in O['GSE_GPU'].data.materials]
col = bpy.data.collections['EXT_GSE']
def finish(name, b, mw_, detail):
    bmesh.ops.recalc_face_normals(b.bm, faces=list(b.bm.faces)); b.bm.normal_update()
    m_ = bpy.data.meshes.new(name); b.bm.to_mesh(m_); b.bm.free()
    for n in ML: m_.materials.append(bpy.data.materials[n])
    m_.validate(); m_.update(); o = O.new(name, m_); col.objects.link(o); o.matrix_world = mw_
    o['detail'] = detail; o['gse'] = 'gse asu r1 2026-11-21'; o['tag'] = TAG; o['msfs_group'] = 'gse_asu'
    log[name] = dict(verts=len(m_.vertices), faces=len(m_.polygons)); return o
b = B(ML)
for x, yw in ((1.55, 0.3205), (-1.55, 0.59)):                                    # sheet E / F as tracks: close-set steering pair, rear wider
    for s in (-1, 1): b.wheel((x, s * yw, 0.26), 0.26, 0.20, 'M_GSE_Tyre', 'M_GSE_Rim')
    b.cyl((x, 0, 0.26), 'y', 0.035, 2 * yw, 'M_GSE_Galv', 10)
b.cyl((1.55, 0, 0.560), 'z', 0.34, 0.05, 'M_GSE_Galv', 24)                        # turntable (above the 20.5 in tyres)
for s in (-1, 1):
    lo, hi = (0.70, 0.787) if s > 0 else (-0.787, -0.70)
    b.box(-2.20, 1.95, lo, hi, 0.446, 0.60, 'M_GSE_Galv')                         # side rails
    rlo, rhi = (0.787, 0.805) if s > 0 else (-0.805, -0.787)
    b.box(-2.15, 1.90, rlo, rhi, 0.47, 0.58, 'M_GSE_Black')                        # rubbing strip
for x in (-2.15, -1.2, 0.0, 1.2, 1.90): b.box(x - 0.04, x + 0.04, -0.70, 0.70, 0.46, 0.58, 'M_GSE_Galv')
b.box(-0.95, 0.85, -0.55, 0.55, 0.24, 0.446, 'M_GSE_Black', bev=0.02)           # fuel tank under the frame
for xe, x0, x1 in ((-1, -2.30, -2.20), (1, 1.95, 2.05)):                          # end bumpers with yellow / black corner bands
    b.box(x0, x1, -0.787, 0.787, 0.45, 0.62, 'M_GSE_Black')
    for s in (-1, 1):
        for k in range(4):
            y0 = s * (0.787 - k * 0.06); y1 = s * (0.787 - (k + 1) * 0.06)
            b.box(x0 - 0.004 * xe, x1 + 0.004 * xe, min(y0, y1), max(y0, y1), 0.47, 0.60, 'M_GSE_Yellow' if k % 2 == 0 else 'M_GSE_Black')
for s in (-1, 1): b.box(-2.31, -2.296, s * 0.62 - 0.05, s * 0.62 + 0.05, 0.50, 0.56, 'M_GSE_RedLens')   # tail lamps (rear = hose end)
# body: rear white section (hose end) | dark grey service doors + control panel | engine / compressor cage (tow bar end)
b.box(-2.15, -0.92, -0.77, 0.77, 0.60, 1.954, 'M_GSE_White', bev=0.03)
b.box(-0.92, 0.30, -0.77, 0.77, 0.60, 1.954, 'M_GSE_Panel', bev=0.02)
for s in (-1, 1):
    y0, y1 = (0.770, 0.778) if s > 0 else (-0.778, -0.770)
    b.box(-0.88, -0.32, y0, y1, 0.70, 1.86, 'M_GSE_Dark')                         # door leaves
    b.box(-0.28, 0.26, y0, y1, 0.70, 1.86, 'M_GSE_Dark')
    y2, y3 = (0.778, 0.786) if s > 0 else (-0.786, -0.778)
    for x in (-0.36, 0.22): b.box(x - 0.012, x + 0.012, y2, y3, 1.20, 1.30, 'M_GSE_Galv')   # handles
    b.box(-2.05, -1.02, y0, y1, 0.72, 1.84, 'M_GSE_White', bev=0.006)             # rear access panel
b.box(-0.62, -0.30, 0.778, 0.790, 1.15, 1.55, 'M_GSE_Black')                      # control box, left side
b.box(-0.58, -0.40, 0.790, 0.794, 1.38, 1.50, 'M_GSE_Screen')
for k in range(3): b.cyl((-0.56 + k * 0.07, 0.794, 1.26), 'y', 0.018, 0.010, 'M_GSE_Amber' if k == 0 else 'M_GSE_Panel', 12)
b.box(-0.86, -0.72, 0.778, 0.782, 1.55, 1.70, 'M_GSE_Placard')                   # blank warning placards (no text / logos)
b.box(-0.86, -0.72, -0.782, -0.778, 1.55, 1.70, 'M_GSE_Placard')
b.box(0.30, 1.85, -0.77, 0.77, 0.60, 1.94, 'M_GSE_Dark')                           # cage interior (engine / screw compressor)
for s in (-1, 1):                                                                  # cage frame + mesh on both sides
    y0, y1 = (0.770, 0.790) if s > 0 else (-0.790, -0.770)
    for x in (0.30, 1.07, 1.85): b.box(x - 0.025, x + 0.025, y0, y1, 0.60, 1.954, 'M_GSE_Galv')
    for z in (0.62, 1.93): b.box(0.30, 1.85, y0, y1, z - 0.02, z + 0.02, 'M_GSE_Galv')
    ym0, ym1 = (0.790, 0.798) if s > 0 else (-0.798, -0.790)
    for k in range(1, 15): b.box(0.30 + k * 0.1033 - 0.004, 0.30 + k * 0.1033 + 0.004, ym0, ym1, 0.64, 1.91, 'M_GSE_Galv')
    for k in range(1, 12): b.box(0.32, 1.83, ym0, ym1, 0.62 + k * 0.109 - 0.004, 0.62 + k * 0.109 + 0.004, 'M_GSE_Galv')
for y in (-0.77, 0.0, 0.77): b.box(1.85, 1.875, y - 0.025, y + 0.025, 0.60, 1.954, 'M_GSE_Galv')      # front (radiator) cage
for z in (0.62, 1.93): b.box(1.85, 1.875, -0.77, 0.77, z - 0.02, z + 0.02, 'M_GSE_Galv')
for k in range(1, 15): b.box(1.875, 1.883, -0.77 + k * 0.1027 - 0.004, -0.77 + k * 0.1027 + 0.004, 0.64, 1.91, 'M_GSE_Galv')
for k in range(1, 12): b.box(1.875, 1.883, -0.75, 0.75, 0.62 + k * 0.109 - 0.004, 0.62 + k * 0.109 + 0.004, 'M_GSE_Galv')
b.box(0.30, 1.85, -0.77, 0.77, 1.94, 1.954, 'M_GSE_Galv')                         # cage roof plate
b.cyl((1.45, -0.45, 2.10), 'z', 0.055, 0.30, 'M_GSE_Galv', 14)                    # exhaust stack + rain cap
b.cyl((1.45, -0.45, 2.27), 'z', 0.075, 0.02, 'M_GSE_Dark', 14)
b.cyl((0.10, 0.50, 1.98), 'z', 0.05, 0.05, 'M_GSE_Dark', 12); b.cyl((0.10, 0.50, 2.05), 'z', 0.055, 0.09, 'M_GSE_Amber', 16, r2=0.035)   # beacon
for x in (-2.05, 1.75):
    for y in (-0.68, 0.68): b.ring((x, y, 1.995), 'x', 0.045, 0.010, 'M_GSE_Galv', 12, 6)          # lifting eyes
# tow bar (yellow, raised = parking brake on) + hitch
b.box(2.05, 2.18, -0.10, 0.10, 0.44, 0.56, 'M_GSE_Black')
for s in (-1, 1): b.tube([(2.12, s * 0.09, 0.50), (2.20, s * 0.07, 0.95), (2.24, s * 0.03, 1.55)], 0.028, 'M_GSE_Yellow', 8)
b.tube([(2.18, -0.08, 0.90), (2.18, 0.08, 0.90)], 0.022, 'M_GSE_Yellow', 8)
b.ring((2.25, 0, 1.64), 'y', 0.065, 0.016, 'M_GSE_Yellow', 16, 6)
# HP outlet on the rear (hose) end: flange + elbow
OUTL = (-2.33, 0.35, 0.95)
b.box(-2.17, -2.15, 0.20, 0.50, 0.80, 1.10, 'M_GSE_Galv')
b.cyl((-2.24, 0.35, 0.95), 'x', 0.065, 0.14, 'M_GSE_Galv', 16)
ASU_O = Vector((0.0, 25.95, GZ)); ASU_M = Matrix.Translation(ASU_O) @ Matrix.Rotation(math.pi / 2, 4, 'Z')     # local X -> world +Y (aft)
asu = finish('GSE_ASU', b, ASU_M, 'Generic diesel air-start unit (ground only, EFB HP air): 4.59 x 1.57 x 1.95 m trailer, wheelbase 3.10 m, 20.5 in '
             'tyres; white rear section, dark grey service doors with the control box, galvanised mesh cage over the engine / screw compressor, '
             'exhaust + amber beacon on the roof, yellow tow bar raised; parked behind the tail, outlet end to the aircraft.  ESTIMATED')
# ---------------------------------------------------------------- 3 in hose: outlet -> ramp -> HP connector under the keel (coupling on it)
W = lambda p: ASU_M @ Vector(p)
bh = B(ML)
def coupling(b_):
    b_.cyl((0, 0, 0.105), 'z', 0.068, 0.12, 'M_GSE_Galv', 24)                     # coupling body over the connector
    b_.cyl((0, 0, 0.180), 'z', 0.062, 0.03, 'M_GSE_Galv', 20, r2=0.058)            # hose tail (the hose starts inside it)
    b_.tube([(-0.085, 0, 0.11), (0.085, 0, 0.11)], 0.010, 'M_GSE_Black', 8)        # locking T-handle
part(bh, MR, coupling)
E0 = MR @ Vector((0, 0, 0.170)); dn = Vector((0, 0, -1))
oa = W(OUTL)
pts = spline([tuple(E0), tuple(E0 + RN * 0.14), (0.0, E0.y + 0.02, 1.60), (0.0, 20.30, GZ + 0.35), (-0.04, 20.80, GZ + 0.052), (-0.15, 21.90, GZ + 0.052),
              (-0.30, 22.95, GZ + 0.052), (-0.35, 23.35, GZ + 0.30), tuple(W((-2.45, 0.35, 0.95)) + Vector((0, 0, -0.05))), tuple(oa)], 8)
pts = [(p[0], p[1], max(p[2], GZ + 0.052)) for p in pts]
bh.tube(pts, 0.052, 'M_GSE_Dark', 12)
hose = finish('GSE_ASU_Hose', bh, Matrix.Identity(4), 'Air-start unit 3 in hose along the ramp under the tail to the HP ground connection (coupling on it, '
              'door open).  ESTIMATED')
# ---------------------------------------------------------------- clearances
dg = bpy.context.evaluated_depsgraph_get()
def obvh(o):
    oe = o.evaluated_get(dg); m_ = oe.to_mesh(); M_ = o.matrix_world
    b_ = BVHTree.FromPolygons([M_ @ v.co for v in m_.vertices], [tuple(p.vertices) for p in m_.polygons]); oe.to_mesh_clear(); return b_
def wbb(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]; return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
am, ax = wbb(asu); near_cart = []
for o in O:
    if o.type != 'MESH' or o.hide_render or o.name.startswith('GSE_') or o in (door, rec) or not any(c.name.startswith('EXT') for c in o.users_collection): continue
    om, ox = wbb(o)
    if all(om[i] < ax[i] + 0.05 and ox[i] > am[i] - 0.05 for i in range(3)): near_cart.append(o.name)
log['cart_bbox_overlaps'] = near_cart; log['cart_bbox'] = [[round(v, 3) for v in am], [round(v, 3) for v in ax]]
P = [Vector(p) for p in pts]; lo = Vector([min(p[i] for p in P) for i in range(3)]) - Vector((0.1, 0.1, 0.1)); hi = Vector([max(p[i] for p in P) for i in range(3)]) + Vector((0.1, 0.1, 0.1))
near = {}
for o in O:
    if o.type != 'MESH' or o.hide_render or o in (hose, rec, door) or not any(c.name.startswith('EXT') for c in o.users_collection): continue
    om, ox = wbb(o)
    if not all(om[i] < hi[i] and ox[i] > lo[i] for i in range(3)): continue
    b_ = obvh(o); d_ = min(b_.find_nearest(p)[3] for p in P[4:-4])
    if d_ < 0.15: near[o.name] = round(d_, 4)
log['hose_near_lt_15cm'] = near; log['hose_len_m'] = round(sum((P[k + 1] - P[k]).length for k in range(len(P) - 1)), 2)
log['connector'] = dict(at=[round(v, 4) for v in RL], normal=[round(v, 3) for v in RN]); log['faces'] = {o.name: len(o.data.polygons) for o in (door, rec, asu, hose)}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT; json.dump(log, open(LOG, 'w'), indent=1, default=str); print('ASU_BUILD_DONE')
