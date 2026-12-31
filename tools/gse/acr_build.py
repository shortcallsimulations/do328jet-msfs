# DO328JET AC external power receptacle r1 candidate (the author 2026-11-21: "Is the ac power in the 3d model" -> "Yes please"):
#   blender -b <main> --python acr_build.py -- <out blend> <log json>
# Reference (private, concept only): TMJ Electrical 11 - the AC GPU plugs into AC external power plug 1XD, LH side near the main landing
# gear, zone 130 (LH MLG fairing = 131: battery 1 door 131-BL, AC plug door 131-CL).  Exact cover not documented -> r1 uses the small
# forward cover P1 of the LH forward MLG fairing (BAKE_FairingPanels: STA 9.056-9.345, WL 1.32-1.74, just aft of the landing light);
# the author's photo decides.  ADD ONLY - nothing in the main changes:
#   FUS_AcPwrDoor   (EXT_Bays) top-hinged door over P1, 4 mm shell 1.2 mm proud of the skin; outer UV_TEX = the skin's UV at the same
#                   point (closed it shows exactly the painted cover); anim door_acpwr (0 shut -> 100 open), tex_slots M_Blockout
#   FUS_AcPwrRecess (EXT_Bays, msfs_group acpwr_recess) dark opening 0.6 mm proud of the skin inside the cover, receptacle (6 pins),
#                   two circuit breakers, blank placard - shown only while the door is open (Exterior.xml)
#   GSE_GPU_CableAC (EXT_GSE, msfs_group gse_gpu) AC outlet on the GPU, cable along the ramp to the plug in the receptacle
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gse_geom import B, spline
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath, 'r': 'acr r1 2026-11-21'}
sc = bpy.context.scene; sc.frame_set(0); O = bpy.data.objects
GZ = 0.523
TAG = 'acr r1 2026-11-21'
# ---------------------------------------------------------------- skin (FUS_BellyQuad, no modifiers) as a world-space BVH with UVs / normals
sk = O['FUS_BellyQuad']; assert not sk.modifiers and sk.parent is None
me = sk.data; mw = sk.matrix_world; nm3 = mw.to_3x3().inverted().transposed()
try: me.calc_loop_triangles()
except AttributeError: pass
VW = [mw @ v.co for v in me.vertices]
LT = [(tuple(t.vertices), tuple(t.loops), t.polygon_index) for t in me.loop_triangles]
bvh = BVHTree.FromPolygons(VW, [t[0] for t in LT], all_triangles=True)
UVL = me.uv_layers['UV_TEX'].data; CN = me.corner_normals
MATN = [m.name if m else None for m in me.materials]
def hit(y, z):
    loc, nrm, idx, dist = bvh.ray_cast(Vector((3.0, y, z)), Vector((-1, 0, 0)))
    if loc is None: raise RuntimeError('no skin at %.3f %.3f' % (y, z))
    vs, ls, pi = LT[idx]; A, Bv, C = (VW[k] for k in vs)
    v0, v1, v2 = Bv - A, C - A, loc - A; d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
    den = d00 * d11 - d01 * d01; wb = (d11 * d20 - d01 * d21) / den; wc = (d00 * d21 - d01 * d20) / den; w = (1 - wb - wc, wb, wc)
    uv = sum((Vector(UVL[l].uv) * wk for l, wk in zip(ls, w)), Vector((0, 0)))
    n = sum(((nm3 @ Vector(CN[l].vector)) * wk for l, wk in zip(ls, w)), Vector((0, 0, 0))).normalized()
    return loc, n, uv, MATN[me.polygons[pi].material_index]
# ---------------------------------------------------------------- cover outline (y, z) = the baked panel line's centre (BAKE_FairingPanels P1)
YC, ZC, HA, HB, RR = 9.2008, 1.53125, 0.1408, 0.20525, 0.040
def rrect(s, t, ha, hb, r):
    """unit-square grid point -> rounded rectangle (radial squeeze in the corners)"""
    p = Vector((s * ha, t * hb)); m = max(abs(s), abs(t))
    if m < 1e-9: return p
    q = p / m; cy, cz = ha - r, hb - r
    if abs(q.x) > cy and abs(q.y) > cz:
        c = Vector((math.copysign(cy, q.x), math.copysign(cz, q.y)))
        A_ = q.dot(q); B_ = -2 * q.dot(c); C_ = c.dot(c) - r * r; lam = (-B_ + math.sqrt(max(B_ * B_ - 4 * A_ * C_, 0))) / (2 * A_)
        if lam < 1: p = p * lam
    return p
NS, NT = 14, 20
def sheet(ha, hb, r, off):
    G = {}
    for i in range(NS + 1):
        for j in range(NT + 1):
            s, t = -1 + 2 * i / NS, -1 + 2 * j / NT; p = rrect(s, t, ha, hb, r); y, z = YC + p.x, ZC + p.y
            loc, n, uv, mat = hit(y, z); G[i, j] = (loc + n * off, n, uv, mat, loc)
    return G
D = sheet(HA, HB, RR, 0.0012)
log['door_hit_mats'] = sorted({g[3] for g in D.values()})
assert log['door_hit_mats'] == ['M_Blockout'], log['door_hit_mats']
# ---------------------------------------------------------------- door: hinge on the top edge (outer surface), local X = hinge line
TL, TR = D[2, NT][0], D[NS - 2, NT][0]                     # ends of the straight top edge
HX = (TR - TL).normalized(); HC = (TL + TR) / 2; NZ = D[NS // 2, NT][1]
HZ = (NZ - HX * NZ.dot(HX)).normalized(); HY = HZ.cross(HX)
MH = Matrix.Translation(HC) @ Matrix((HX, HY, HZ)).transposed().to_4x4(); MHi = MH.inverted()
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UV_TEX'); T_IN = 0.004
OV = {k: bm.verts.new(MHi @ g[0]) for k, g in D.items()}; IV = {k: bm.verts.new(MHi @ (g[0] - g[1] * T_IN)) for k, g in D.items()}
UVD = {k: g[2] for k, g in D.items()}
def face(vs, keys, mi, smooth):
    f = bm.faces.new(vs); f.material_index = mi; f.smooth = smooth
    for lp, k in zip(f.loops, keys): lp[uvl].uv = UVD[k]
    return f
DM = ['M_Blockout', 'M_BayPrimer', 'M_LatchBezel', 'M_LatchButton']
for i in range(NS):
    for j in range(NT):
        ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        face([OV[k] for k in ks], ks, 0, True); face([IV[k] for k in ks[::-1]], ks[::-1], 1, True)
ring = [(i, 0) for i in range(NS)] + [(NS, j) for j in range(NT)] + [(i, NT) for i in range(NS, 0, -1)] + [(0, j) for j in range(NT, 0, -1)]
for k in range(len(ring)):
    p, q = ring[k], ring[(k + 1) % len(ring)]; face([OV[p], IV[p], IV[q], OV[q]], [p, p, q, q], 0, False)   # edge = livery (seam)
bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)); bm.normal_update()
bad = sum(1 for f in bm.faces if f.material_index == 0 and len(f.verts) == 4 and (MH.to_3x3() @ f.normal).dot(D[NS // 2, NT // 2][1]) < -0.5)
log['door_outer_inward_faces'] = bad
# push-button latch (photo: one dot low on the cover, centred) - a flush 24 mm button on the outer face
lj = 3; lp_, ln_, luv = D[NS // 2, lj][0], D[NS // 2, lj][1], None
for r_, h_, mi in ((0.016, 0.0010, 2), (0.010, 0.0016, 3)):
    q = ln_.to_track_quat('Z', 'Y'); Mb = MHi @ Matrix.Translation(lp_ + ln_ * (h_ / 2)) @ q.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=r_, radius2=r_, depth=h_, matrix=Mb)
    for f in {f for v in res['verts'] for f in v.link_faces}:
        f.material_index = mi; f.smooth = False
        for lp in f.loops: lp[uvl].uv = UVD[NS // 2, lj]
dme = bpy.data.meshes.new('FUS_AcPwrDoor'); bm.to_mesh(dme); bm.free()
for n in DM: dme.materials.append(bpy.data.materials[n])
dme.validate(); dme.update()
door = O.new('FUS_AcPwrDoor', dme); bpy.data.collections['EXT_Bays'].objects.link(door); door.matrix_world = MH
door.rotation_mode = 'QUATERNION'; door.matrix_world = MH
# open direction: the bottom edge must swing outward; open angle so the cover ends just below horizontal
BOT = D[NS // 2, 0][0]; NC = D[NS // 2, NT // 2][1]
def pose(th): return MH @ Matrix.Rotation(th, 4, 'X')
def wpt(th, p): return pose(th) @ (MHi @ p)
sgn = 1 if (wpt(math.radians(30), BOT) - BOT).dot(NC) > (wpt(math.radians(-30), BOT) - BOT).dot(NC) else -1
OPEN = math.radians(110)
log['door'] = dict(hinge_centre=list(map(lambda v: round(v, 4), HC)), hinge_dir=list(map(lambda v: round(v, 4), HX)), sign=sgn, open_deg=110,
                   bottom_open=[round(v, 4) for v in wpt(sgn * OPEN, BOT)], faces=len(dme.polygons))
# penetration check of the moving cover against the skin (outer + inner shell vertices, away from the hinge line)
pen = {}
for deg in (5, 20, 45, 70, 90, 110):
    M_ = pose(sgn * math.radians(deg)); worst = 0.0
    for v in dme.vertices:
        if (v.co.y * v.co.y + v.co.z * v.co.z) ** 0.5 < 0.015: continue
        p = M_ @ v.co; loc, nrm, idx, dist = bvh.find_nearest(p)
        s_ = (p - loc).dot(nrm)
        if s_ < worst: worst = s_
    pen[deg] = round(worst, 4)
log['door_penetration_m'] = pen
_tp = HC + NZ * 0.05; _l, _n, _i, _d = bvh.find_nearest(_tp); log['bvh_normal_outward'] = (_tp - _l).dot(_n) > 0
door.animation_data_create()
for f in range(0, 101, 5):
    t = f / 100; e = t * t * (3 - 2 * t); door.rotation_quaternion = pose(sgn * OPEN * e).to_quaternion(); door.location = HC
    door.keyframe_insert('rotation_quaternion', frame=f); door.keyframe_insert('location', frame=f)
door.animation_data.action.name = 'door_acpwr_FUS_AcPwrDoor'
sc.frame_set(0); door.matrix_world = MH
door['tag'] = TAG; door['anim'] = 'door_acpwr'; door['anim_seconds'] = '2.0'
door['open_motion'] = 'rotate about local X (hinge line along the top edge, origin) %+d deg = up and outward (110 deg, just below horizontal)' % (110 * sgn)
door['tex_slots'] = ['M_Blockout']
door['detail'] = ('AC external power door 131-CL over AC plug 1XD (TMJ Electrical 11: LH side near the main gear, zone 130).  Cover P1 of the forward '
                  'LH MLG fairing (STA 9.06-9.34, WL 1.33-1.74) - which cover is NOT documented, r1 placement pending the author\'s photo.  Top-hinged, '
                  'push-button latch low and centred; outer skin UV_TEX copied from FUS_BellyQuad (paints as the cover).  ESTIMATED')
# ---------------------------------------------------------------- recess (visible only while the door is open)
RM = ['M_WellDark', 'M_ConnDark', 'M_PinChrome', 'M_LatchBezel', 'M_Dark', 'M_GSE_Placard']
br = B(RM); IN = 0.012
Rg = sheet(HA - IN, HB - IN, RR - IN, 0.0015)                                                       # r1b: 1.5 mm (chord sag ~0.4 mm)
vv = {k: br.bm.verts.new(g[0]) for k, g in Rg.items()}
for i in range(NS):
    for j in range(NT):
        f = br.bm.faces.new([vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]]); f.material_index = 0; f.smooth = True
def frame_at(y, z, lift):
    loc, n, uv, mat = hit(y, z); ty = Vector((0, 1, 0)); ty = (ty - n * ty.dot(n)).normalized(); tz = n.cross(ty)
    return Matrix.Translation(loc + n * lift) @ Matrix((ty, tz, n)).transposed().to_4x4(), loc, n
def part(bld, Mx, fn):
    before = set(bld.bm.verts); fn(bld); new = [v for v in bld.bm.verts if v not in before]; bmesh.ops.transform(bld.bm, matrix=Mx, verts=new)
RY, RZ = YC, ZC + 0.03
MR, RL, RN = frame_at(RY, RZ, 0.0006)
def recept(b):
    b.box(-0.058, 0.058, -0.068, 0.068, 0.0, 0.006, 'M_LatchBezel', bev=0.008, seg=2)                 # mounting flange
    for x in (-0.046, 0.046):
        for y in (-0.056, 0.056): b.cyl((x, y, 0.007), 'z', 0.004, 0.003, 'M_Dark', 8)               # flange screws
    b.box(-0.042, 0.042, -0.052, 0.052, 0.006, 0.020, 'M_ConnDark', bev=0.006, seg=2)                 # insulator block
    for x, y, r_ in ((-0.016, 0.024, 0.0055), (0.016, 0.024, 0.0055), (-0.016, -0.006, 0.0055), (0.016, -0.006, 0.0055),
                     (-0.016, -0.036, 0.003), (0.016, -0.036, 0.003)):
        b.cyl((x, y, 0.029), 'z', r_, 0.018, 'M_PinChrome', 12)                                    # 4 power pins + 2 interlock pins
part(br, MR, recept)
for k, dy in enumerate((-0.035, 0.035)):                                                              # CBs 4XD / 501XD, lower in the opening
    Mc, _, _ = frame_at(YC + dy, ZC - 0.135, 0.0006)
    part(br, Mc, lambda b: (b.cyl((0, 0, 0.003), 'z', 0.013, 0.006, 'M_LatchBezel', 16), b.cyl((0, 0, 0.010), 'z', 0.007, 0.012, 'M_Dark', 12)))
Mp, _, _ = frame_at(YC, ZC + 0.155, 0.0006)
part(br, Mp, lambda b: b.box(-0.035, 0.035, -0.012, 0.012, 0.0, 0.0012, 'M_GSE_Placard'))              # blank placard (no text / logos)
bmesh.ops.recalc_face_normals(br.bm, faces=[f for f in br.bm.faces if f.material_index != 0]); br.bm.normal_update()
flip = [f for f in br.bm.faces if f.material_index == 0 and f.normal.dot(Rg[NS // 2, NT // 2][1]) < 0]          # open sheet: face out
bmesh.ops.reverse_faces(br.bm, faces=flip); br.bm.normal_update(); log['recess_flipped'] = len(flip)
rme = bpy.data.meshes.new('FUS_AcPwrRecess'); br.bm.to_mesh(rme); br.bm.free()
for n in RM: rme.materials.append(bpy.data.materials[n])
rme.validate(); rme.update()
rec = O.new('FUS_AcPwrRecess', rme); bpy.data.collections['EXT_Bays'].objects.link(rec)
rec['tag'] = TAG; rec['msfs_group'] = 'acpwr_recess'
rec['detail'] = ('Opening behind the AC external power door: dark recess (no cut in the frozen skin - shown only while the door is open), '
                 'AC plug 1XD receptacle (flange, 4 power + 2 interlock pins), circuit breakers 4XD / 501XD, blank placard.  ESTIMATED')
# ---------------------------------------------------------------- AC cable: GPU outlet -> ramp -> plug in the receptacle
gpu = O['GSE_GPU']; GPU_M = gpu.matrix_world.copy()
W = lambda p: GPU_M @ Vector(p)
ML = [m.name for m in O['GSE_GPU_Cable'].data.materials]
bc = B(ML)
oa = W((0.80, 0.80, 0.98))                                                                            # AC outlet, left (inboard) side
bc.cyl(tuple(W((0.80, 0.770, 0.98))), 'x', 0.040, 0.050, 'M_GSE_Black', 16)
MPl = MR
def plug(b):
    b.box(-0.050, 0.050, -0.062, 0.062, 0.010, 0.120, 'M_GSE_Black', bev=0.014, seg=2)                 # plug body
    b.box(-0.054, 0.054, -0.066, 0.066, 0.085, 0.105, 'M_GSE_Black', bev=0.010, seg=2)                 # grip band
    b.cyl((0, 0, 0.150), 'z', 0.030, 0.060, 'M_GSE_Black', 14, r2=0.024)                              # strain relief
part(bc, MPl, plug)
E0 = MPl @ Vector((0, 0, 0.180)); dn = Vector((0, 0, -1)); nO = RN
pts = spline([tuple(oa), tuple(W((0.84, 0.92, 0.78))), tuple(W((1.14, 0.94, 0.30))), (1.78, 3.45, GZ + 0.026), (1.80, 4.30, GZ + 0.026),
              (1.74, 6.00, GZ + 0.026), (1.64, 7.60, GZ + 0.026), (1.58, 8.45, GZ + 0.04), tuple(RL + nO * 0.42 + dn * (RL.z - GZ - 0.30)),
              tuple(E0 + nO * 0.10 + dn * 0.16), tuple(E0 + nO * 0.02 + dn * 0.02), tuple(E0)], 8)
pts = [(p[0], p[1], max(p[2], GZ + 0.025)) for p in pts]
bc.tube(pts, 0.025, 'M_GSE_Cable', 10)
bmesh.ops.recalc_face_normals(bc.bm, faces=list(bc.bm.faces)); bc.bm.normal_update()
cme = bpy.data.meshes.new('GSE_GPU_CableAC'); bc.bm.to_mesh(cme); bc.bm.free()
for n in ML: cme.materials.append(bpy.data.materials[n])
cme.validate(); cme.update()
cab = O.new('GSE_GPU_CableAC', cme); bpy.data.collections['EXT_GSE'].objects.link(cab)
cab['tag'] = TAG; cab['gse'] = 'gse acr r1 2026-11-21'; cab['msfs_group'] = 'gse_gpu'
cab['detail'] = 'GPU AC cable: outlet on the GPU control end, along the ramp aft to the AC plug in receptacle 1XD (LH MLG fairing).  ESTIMATED'
# ---------------------------------------------------------------- clearances (cable centreline) and counts
dg = bpy.context.evaluated_depsgraph_get()
def obvh(o):
    oe = o.evaluated_get(dg); m_ = oe.to_mesh(); M_ = o.matrix_world
    b_ = BVHTree.FromPolygons([M_ @ v.co for v in m_.vertices], [tuple(p.vertices) for p in m_.polygons]); oe.to_mesh_clear(); return b_
P = [Vector(p) for p in pts]
def mind(o, pp):
    b_ = obvh(o); return min(b_.find_nearest(p)[3] for p in pp)
lo = Vector([min(p[i] for p in P) for i in range(3)]) - Vector((0.1, 0.1, 0.1)); hi = Vector([max(p[i] for p in P) for i in range(3)]) + Vector((0.1, 0.1, 0.1))
near = {}
for o in O:
    if o.type != 'MESH' or o.hide_render or o in (cab, rec, door) or not any(c.name.startswith('EXT') for c in o.users_collection): continue
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]; om = Vector([min(c[i] for c in cs) for i in range(3)]); ox = Vector([max(c[i] for c in cs) for i in range(3)])
    if not all(om[i] < hi[i] and ox[i] > lo[i] for i in range(3)): continue
    away = [p for p in P[3:-4]]                                                                          # outlet end / plug end touch by design
    d_ = mind(o, away)
    if d_ < 0.10: near[o.name] = round(d_, 4)
log['cable_near_lt_10cm'] = near
log['cable_len_m'] = round(sum((P[k + 1] - P[k]).length for k in range(len(P) - 1)), 2)
log['dc_cable_min_m'] = round(mind(O['GSE_GPU_Cable'], P), 4)
log['faces'] = {o.name: len(o.data.polygons) for o in (door, rec, cab)}
log['receptacle'] = dict(at=[round(v, 4) for v in RL], normal=[round(v, 3) for v in RN])
log['skin_untouched'] = dict(faces=len(me.polygons), verts=len(me.vertices))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT; json.dump(log, open(LOG, 'w'), indent=1, default=str); print('ACR_BUILD_DONE')
