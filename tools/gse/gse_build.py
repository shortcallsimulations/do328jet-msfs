# Ground equipment r1 candidate (the author 2026-11-20: GPU + conditioned-air cart, generic; shown / hidden from the EFB later); r2 2026-11-21 =
# r1 + BAY_LPAir_Cover in its own exporter group (deploy build); r3 = EXT_GSE linked under EXT (was the scene root - not exported):
#   blender -b <main> --python gse_build.py -- <out blend> <log json>
# Adds collection EXT_GSE with GSE_GPU (+ GSE_GPU_Cable) parked off the LH nose (cable to the external power receptacle) and GSE_ACU
# (+ GSE_ACU_Hose) parked outboard of the RH engine (yellow 8 in hose under the belly to the LP ground-air connector).  Nothing else
# changes.  Sizes from the datasheets' overall dimensions (GPU 2.94 x 1.68 x 1.64 m; ACU 5.94 x 2.46 x 2.44 m); details ESTIMATED.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gse_geom import B, spline
a = sys.argv[sys.argv.index('--') + 1:]; OUT, LOG = a[0], a[1]
log = {'main': bpy.data.filepath}
bpy.context.scene.frame_set(0)
GZ = 0.523                                                         # ground = main gear tyre bottoms (static)
MATS = {'M_GSE_White': ((0.88, 0.88, 0.86), 0.0, 0.55), 'M_GSE_Black': ((0.035, 0.035, 0.038), 0.0, 0.6), 'M_GSE_Dark': ((0.10, 0.10, 0.11), 0.0, 0.5),
        'M_GSE_Galv': ((0.62, 0.63, 0.64), 0.6, 0.45), 'M_GSE_Yellow': ((0.92, 0.70, 0.05), 0.0, 0.5), 'M_GSE_Tyre': ((0.03, 0.03, 0.03), 0.0, 0.85),
        'M_GSE_Rim': ((0.75, 0.75, 0.76), 0.7, 0.35), 'M_GSE_Hose': ((0.90, 0.66, 0.08), 0.0, 0.6), 'M_GSE_Cable': ((0.02, 0.02, 0.02), 0.0, 0.5),
        'M_GSE_Amber': ((1.0, 0.55, 0.05), 0.0, 0.3), 'M_GSE_Panel': ((0.35, 0.37, 0.40), 0.0, 0.5), 'M_GSE_Screen': ((0.15, 0.25, 0.30), 0.0, 0.2),
        'M_GSE_Placard': ((0.92, 0.92, 0.88), 0.0, 0.5), 'M_GSE_RedLens': ((0.75, 0.05, 0.04), 0.0, 0.3)}
for n, (c, met, rough) in MATS.items():
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
    m.diffuse_color = (*c, 1.0); m.metallic = met; m.roughness = rough; m.use_nodes = True
    bs = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if bs: bs.inputs['Base Color'].default_value = (*c, 1.0); bs.inputs['Metallic'].default_value = met; bs.inputs['Roughness'].default_value = rough
ML = list(MATS)
col = bpy.data.collections.get('EXT_GSE') or bpy.data.collections.new('EXT_GSE')
EXTC = bpy.data.collections['EXT']                                    # r3: under EXT - the exporter takes the objects of EXT / EXT_Details
if col.name not in EXTC.children: EXTC.children.link(col)
def finish(name, b, mw, detail):
    import bmesh
    bmesh.ops.recalc_face_normals(b.bm, faces=list(b.bm.faces)); b.bm.normal_update()
    me = bpy.data.meshes.new(name); b.bm.to_mesh(me); b.bm.free()
    for n in ML: me.materials.append(bpy.data.materials[n])
    me.validate(); me.update(); o = bpy.data.objects.new(name, me); col.objects.link(o); o.matrix_world = mw
    o['detail'] = detail; o['gse'] = 'gse r1 2026-11-20'; log[name] = dict(verts=len(me.vertices), faces=len(me.polygons))
    o['msfs_group'] = 'gse_gpu' if name.startswith('GSE_GPU') else 'gse_acu'     # exporter: own static group / node -> Exterior.xml visibility (EFB)
    return o

# ------------------------------------------------------------------ GPU (local: X fwd = tow bar / control end, Y left, Z up; ground 0)
b = B(ML)
for x in (-0.98, 0.98):
    for y in (-0.66, 0.66): b.wheel((x, y, 0.25), 0.25, 0.17, 'M_GSE_Tyre', 'M_GSE_Rim')
    b.cyl((x, 0, 0.25), 'y', 0.03, 1.2, 'M_GSE_Galv', 8)
for s in (-1, 1): b.box(-1.22, 1.12, min(s * 0.56, s * 0.64), max(s * 0.56, s * 0.64), 0.38, 0.50, 'M_GSE_Galv')
for x in (-1.15, 0.0, 0.9): b.box(x - 0.04, x + 0.04, -0.60, 0.60, 0.40, 0.48, 'M_GSE_Galv')
b.cyl((0.98, 0, 0.46), 'z', 0.30, 0.05, 'M_GSE_Galv', 24)
for x in (-0.45, 0.35): b.box(x - 0.12, x + 0.12, -0.80, 0.80, 0.41, 0.50, 'M_GSE_Dark')
b.box(-1.24, 0.86, -0.58, 0.58, 0.50, 0.82, 'M_GSE_Black', bev=0.02)
sec = [(0.56, 0.50), (0.72, 0.50), (0.86, 0.86), (0.82, 0.88), (0.69, 0.55), (0.56, 0.55)]
for s in (1, -1):
    sc_ = [(s * y, z) for y, z in sec]; sc_ = sc_ if s > 0 else sc_[::-1]
    b.prism(sc_, -1.24, 0.86, 'M_GSE_Black')
    lo, hi = (0.56, 0.86) if s > 0 else (-0.86, -0.56)
    b.box(-1.24, -1.20, lo, hi, 0.50, 0.86, 'M_GSE_Black'); b.box(0.82, 0.86, lo, hi, 0.50, 0.86, 'M_GSE_Black')
    for x in (-0.80, -0.35, 0.10, 0.50): b.box(x - 0.015, x + 0.015, min(s * 0.58, s * 0.84), max(s * 0.58, s * 0.84), 0.52, 0.84, 'M_GSE_Black')
    b.box(-1.0, 0.2, min(s * 0.742, s * 0.752), max(s * 0.742, s * 0.752), 1.05, 1.08, 'M_GSE_Dark')               # canopy grab strip
b.box(-1.22, 0.42, -0.74, 0.74, 0.82, 1.50, 'M_GSE_White', bev=0.12, seg=4)                                       # canopy
b.box(0.42, 1.00, -0.74, 0.74, 0.82, 1.639, 'M_GSE_Black', bev=0.03)                                              # control / engine end
b.box(0.52, 0.92, 0.735, 0.752, 1.05, 1.50, 'M_GSE_Dark'); b.box(0.62, 0.80, 0.750, 0.758, 1.30, 1.42, 'M_GSE_Screen')
for k in range(4): b.box(0.60 + k * 0.06, 0.64 + k * 0.06, 0.750, 0.760, 1.14, 1.18, 'M_GSE_Panel')
b.cyl((0.86, 0.757, 1.44), 'y', 0.025, 0.02, 'M_GSE_RedLens', 12)
b.box(0.48, 0.60, 0.744, 0.749, 0.88, 1.00, 'M_GSE_Placard')
b.slats(0.995, 1.010, -0.60, 0.60, 0.95, 1.55, 10, 'M_GSE_Dark')
b.cyl((0.55, -0.45, 1.73), 'z', 0.045, 0.20, 'M_GSE_Galv', 12)
b.cyl((0.88, 0.58, 1.66), 'z', 0.05, 0.04, 'M_GSE_Dark', 12); b.cyl((0.88, 0.58, 1.725), 'z', 0.055, 0.09, 'M_GSE_Amber', 16, r2=0.035)
for s in (-1, 1): b.tube([(1.05, s * 0.22, 0.42), (1.10, s * 0.13, 0.86), (1.14, s * 0.04, 1.30)], 0.025, 'M_GSE_Yellow', 8)
b.tube([(1.095, -0.15, 0.80), (1.095, 0.15, 0.80)], 0.02, 'M_GSE_Yellow', 8)
b.ring((1.15, 0, 1.37), 'y', 0.055, 0.013, 'M_GSE_Yellow', 16, 6)
for s in (-1, 1): b.box(-1.255, -1.245, min(s * 0.70, s * 0.78), max(s * 0.70, s * 0.78), 0.70, 0.76, 'M_GSE_RedLens')
GPU_O = Vector((2.60, 2.00, GZ)); GPU_M = Matrix.Translation(GPU_O) @ Matrix.Rotation(math.pi / 2, 4, 'Z')       # local X -> world +Y (aft), left -> world -X (inboard)
gpu = finish('GSE_GPU', b, GPU_M, 'Generic diesel GPU, 28 V DC (ground only, EFB Ground power): 2.94 x 1.68 x 1.64 m, white canopy, black cable trays, '
             'dark control end with beacon and exhaust, yellow tow bar stowed; parked off the LH nose, control end aft by the receptacle.  ESTIMATED')
# DC cable: control-end outlet (left / inboard) -> ground -> external power receptacle (LH nose, plug into the recess)
W = lambda p: tuple(GPU_M @ Vector(p))
o_ = W((0.95, 0.76, 1.00))
REC = Vector((1.10, 4.03, 1.92))
pts = spline([o_, (o_[0] - 0.08, o_[1] + 0.20, 1.20), (1.55, 3.45, GZ + 0.03), (1.42, 3.80, GZ + 0.25), (1.34, 4.00, 1.55), (1.24, 4.03, 1.90), tuple(REC + Vector((0.08, 0, 0)))], 8)
b = B(ML); b.tube(pts, 0.025, 'M_GSE_Cable', 10)
b.cyl(tuple(REC + Vector((0.035, 0, 0))), 'x', 0.045, 0.10, 'M_GSE_Black', 16)                                      # plug body
cab = finish('GSE_GPU_Cable', b, Matrix.Identity(4), 'GPU DC cable to the external power receptacle (plug in the recess).  ESTIMATED')

# ------------------------------------------------------------------ ACU (local: X fwd = tow bar, Y left, Z up; body x -2.82..2.82)
b = B(ML)
for x in (-1.9, 1.9):
    for y in (-0.88, 0.88): b.wheel((x, y, 0.40), 0.40, 0.28, 'M_GSE_Tyre', 'M_GSE_Rim')
    b.cyl((x, 0, 0.40), 'y', 0.05, 1.6, 'M_GSE_Galv', 10)
for s in (-1, 1): b.box(-2.80, 2.60, min(s * 0.50, s * 0.60), max(s * 0.50, s * 0.60), 0.60, 0.76, 'M_GSE_Galv')
b.cyl((1.9, 0, 0.70), 'z', 0.42, 0.06, 'M_GSE_Galv', 24)
b.box(-1.2, 1.0, -0.50, 0.50, 0.42, 0.76, 'M_GSE_Dark', bev=0.02)                                                  # fuel tank
b.box(-1.50, 2.82, -1.23, 1.23, 0.82, 2.40, 'M_GSE_White', bev=0.025)                                             # body
b.box(-2.82, -1.50, -1.23, 1.23, 0.82, 0.90, 'M_GSE_Galv'); b.box(-2.82, -1.50, -1.23, 1.23, 2.34, 2.40, 'M_GSE_Galv')   # bay floor / roof
for x0, x1 in ((-2.82, -2.74), (-1.58, -1.50)):
    for y0, y1 in ((-1.23, -1.15), (1.15, 1.23)): b.box(x0, x1, y0, y1, 0.90, 2.34, 'M_GSE_Galv')
b.box(-2.82, -2.76, -0.04, 0.04, 0.90, 2.34, 'M_GSE_Galv')
for s in (-1, 1):
    b.cyl((-1.56, s * 0.45, 1.45), 'x', 0.155, 0.12, 'M_GSE_Dark', 24); b.cyl((-1.53, s * 0.45, 1.45), 'x', 0.205, 0.03, 'M_GSE_Galv', 24)
for z in (1.15, 1.95): b.tube([(-2.70, -1.10, z), (-2.70, 1.10, z)], 0.025, 'M_GSE_Galv', 8)
b.box(-2.86, -2.82, -2.38, -1.23, 0.95, 2.30, 'M_GSE_Galv')                                                        # bay door, open (outboard)
for s in (-1, 1):
    y0, y1 = (1.23, 1.245) if s > 0 else (-1.245, -1.23)
    b.box(0.90, 2.40, y0, y1, 1.05, 2.10, 'M_GSE_Dark')
    yy0, yy1 = (1.245, 1.26) if s > 0 else (-1.26, -1.245)
    b.slats(0.95, 2.35, yy0, yy1, 1.08, 2.07, 12, 'M_GSE_Panel', t=0.015)
    b.box(-1.30, -0.40, y0, y1, 0.95, 1.40, 'M_GSE_Galv')                                                         # side access panel
b.box(1.90, 2.50, 1.23, 1.31, 1.10, 1.75, 'M_GSE_Panel', bev=0.01)                                                 # control box (left side)
for k in range(3): b.cyl((2.0 + k * 0.2, 1.315, 1.55), 'y', 0.05, 0.012, 'M_GSE_Dark', 16)
b.box(1.98, 2.42, 1.31, 1.318, 1.18, 1.32, 'M_GSE_Screen')
b.slats(2.815, 2.835, -1.05, 1.05, 1.0, 2.25, 14, 'M_GSE_Dark', t=0.018)                                          # front grille
for xc in (-0.55, 0.95):
    b.cyl((xc, 0, 2.43), 'z', 0.56, 0.06, 'M_GSE_Dark', 32)
    b.ring((xc, 0, 2.465), 'z', 0.50, 0.012, 'M_GSE_Panel', 32, 6); b.ring((xc, 0, 2.465), 'z', 0.30, 0.010, 'M_GSE_Panel', 24, 6)
    for k in range(4):
        t = k * math.pi / 4; dx, dy = 0.5 * math.cos(t), 0.5 * math.sin(t)
        b.tube([(xc - dx, -dy, 2.468), (xc + dx, dy, 2.468)], 0.008, 'M_GSE_Panel', 6)
    b.cyl((xc, 0, 2.47), 'z', 0.09, 0.03, 'M_GSE_Panel', 16)
for x in (-2.6, 2.6):
    for y in (-1.08, 1.08): b.ring((x, y, 2.43), 'x', 0.045, 0.009, 'M_GSE_Galv', 12, 6)
for s in (-1, 1): b.tube([(2.2, s * 0.45, 0.62), (2.7, s * 0.20, 0.50), (3.08, 0.0, 0.40)], 0.035, 'M_GSE_Galv', 8)
b.ring((3.14, 0, 0.40), 'z', 0.065, 0.016, 'M_GSE_Galv', 16, 6)
b.cyl((2.55, 1.05, 2.43), 'z', 0.05, 0.04, 'M_GSE_Dark', 12); b.cyl((2.55, 1.05, 2.495), 'z', 0.055, 0.09, 'M_GSE_Amber', 16, r2=0.035)
b.box(0.30, 0.70, 1.23, 1.236, 1.95, 2.15, 'M_GSE_Placard')
ACU_O = Vector((-6.10, 7.22, GZ)); ACU_M = Matrix.Translation(ACU_O) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')     # local X -> world -Y (fwd), left -> world +X (inboard)
acu = finish('GSE_ACU', b, ACU_M, 'Generic conditioned-air (A/C + heat) cart (ground only, EFB Cond. air): 5.94 x 2.46 x 2.44 m trailer, white body, louvres, '
             'two roof condenser fans, open galvanized hose bay at the rear with two 12 in outlets; parked outboard of the RH engine.  ESTIMATED')
WA = lambda p: tuple(ACU_M @ Vector(p))
LP = Vector((-0.70, 9.36, 1.24))                                                    # LP connector (8 in bayonet, facing down)
st = WA((-1.62, 0.45, 1.45))
pts = spline([st, WA((-2.05, 0.55, 1.42)), WA((-2.55, 0.95, 1.10)), WA((-2.55, 1.55, 0.15)), (-4.20, 9.75, GZ + 0.10), (-2.50, 9.70, GZ + 0.10),
              (-1.20, 9.50, GZ + 0.10), (-0.78, 9.38, 0.80), tuple(LP - Vector((0, 0, 0.14)))], 8)
b = B(ML); b.tube(pts, 0.10, 'M_GSE_Hose', 14)
b.cyl(tuple(LP - Vector((0, 0, 0.09))), 'z', 0.125, 0.10, 'M_GSE_Galv', 20)                                       # bayonet coupling
hose = finish('GSE_ACU_Hose', b, Matrix.Identity(4), 'ACU 8 in yellow hose under the belly to the LP ground-air connector (coupling on the bayonet).  ESTIMATED')
# r2 (deploy, the author 2026-11-21 "Deploy and you can change it"): the LP bayonet cover gets its own node so Exterior.xml can hide it while the
# A/C cart is connected (frozen part - the only change is this exporter group property; geometry / materials untouched).
cv = bpy.data.objects['BAY_LPAir_Cover']
assert cv.get('removable') and cv.get('ext5_freeze') == 'R2' and 'msfs_group' not in cv, dict(cv.items())
cv['msfs_group'] = 'lp_cover'
cv['gse'] = 'gse r2 2026-11-21: own node lp_cover (hidden while the A/C cart is connected); the author "you can change it" (freeze exception)'
log['lp_cover'] = dict(faces=len(cv.data.polygons), group=cv['msfs_group'], parent=cv.parent.name if cv.parent else None)

# ------------------------------------------------------------------ clearance check against the aircraft (bounding boxes, 5 cm margin)
def wbb(o):
    P = [o.matrix_world @ Vector(c) for c in o.bound_box]; return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
hits = {}
for g in (gpu, acu):
    gm, gx = wbb(g); hits[g.name] = []
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('GSE_') or not any(c.name.startswith('EXT_') for c in o.users_collection) or o.hide_render: continue
        om, ox = wbb(o)
        if all(om[i] < gx[i] + 0.05 and ox[i] > gm[i] - 0.05 for i in range(3)): hits[g.name].append(o.name)
log['bbox_overlaps'] = hits
ep = bpy.data.objects.get('FUS_ExtPwrDoor')
log['ext_pwr_door'] = dict(animated=bool(ep and ep.animation_data and ep.animation_data.action), keys={k: str(v)[:100] for k, v in ep.items()} if ep else None)
log['gpu_bbox'] = [list(map(lambda v: round(v, 3), x)) for x in wbb(gpu)]; log['acu_bbox'] = [list(map(lambda v: round(v, 3), x)) for x in wbb(acu)]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True)
log['saved'] = OUT; json.dump(log, open(LOG, 'w'), indent=1, default=str); print('GSE_BUILD_DONE')
