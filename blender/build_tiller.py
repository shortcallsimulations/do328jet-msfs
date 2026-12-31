# DO328JET - nose-wheel steering TILLER v5 (v4 2026-10-11; the author: "Go for the J fix and tiller remodel", with the TMJ Furnishing & Equipment
# p25 photo of the captain's side console, his top-down photo of a tan cockpit and the tan wide shot).
# SOURCES
#   [TMJ25] TMJ Furnishing & Equipment p25 (refphotos/tiller/tmj_furnishing_p25_console.png): blue-grey console sides, navy top; the
#           tiller is a smooth, console-side-coloured handle: a rounded boot base in a round recess (dark gap) in the console top, a thick
#           neck rising from it and turning ~100 deg forward into a club-shaped grip (thicker towards the tip, rounded nose) with a small
#           bright metal push knob in the nose.  Neck ~0.55 x the base width, grip head ~0.5 x.  No light trim ring.
#   [TAN]   refphotos/tiller/tiller_top_down.jpg + tiller_wide2.png: same handle in the tan cockpit's console colour (cream), broad from
#           above, grip forward; dark-blue plate with white print under the grip (the PRESS TO STEER placard).
#   [UHQ]   v3 (build_docdoor.py section 5): black handle on a bell base in a light trim ring - that aircraft's tiller is black; the two new
#           photos agree with each other, so v4 follows them.  Placard, position, heading, node names, clips and click spot unchanged.
# Builds in the PANEL frame (registration undone; _register SHIFT_NAMES moves CKPT_Tiller / _Knob / TillerPlacard): _tex1run step 4.6.
#   CKPT_Tiller        recess ring + boot base + neck + grip, origin on the steering axis at the console top, steering = rotation_euler.z
#   CKPT_Tiller_Knob   metal push knob in the grip nose (child), local Z along the grip, push -3 mm (pedal-steering disconnect)
#   CKPT_TillerPlacard PRESS TO STEER / LEFT <-> RIGHT / PUSH KNOB TO DISCONNECT PEDAL STEERING (black, white print) - as v3
# Sizes scaled on the base (72 mm, photo proportions) - ESTIMATED.
import bpy, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
for _lib in ("eng_lib.py", "ctl_lib.py", "legend_lib.py"):
    exec(open(SCR+"\\"+_lib, encoding="utf-8").read())
G2 = {}; exec(open(SCR+r"\cockpit2_geom.py", encoding="utf-8").read(), G2)
PALETTE.update({'M_TIL_Body': (0.66, 0.70, 0.74, 1), 'M_TIL_Gap': (0.015, 0.015, 0.018, 1), 'M_TIL_Pin': (0.62, 0.60, 0.55, 1),
                'M_TIL_Black': (0.025, 0.025, 0.028, 1),
                'M_PL_Dark': (0.06, 0.06, 0.07, 1), 'M_PL_TxtW': (0.90, 0.90, 0.88, 1)})
for k_, (rg, mt) in {'M_TIL_Body': (0.45, 0.0), 'M_TIL_Gap': (0.8, 0.0), 'M_TIL_Pin': (0.30, 0.9), 'M_TIL_Black': (0.6, 0.0)}.items():
    m_ = mat(k_); m_.diffuse_color = PALETTE[k_]; m_.roughness = rg; m_.metallic = mt
C_SW = bpy.data.collections.get("INT_SideWall") or bpy.data.collections["INT_Cockpit"]
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
for n in ("CKPT_Tiller_Knob", "CKPT_Tiller", "CKPT_TillerPlacard"): kill(n)
made = []
TI = G2['TILLER']; CS = G2['CONSOLE']
base = Vector((0.885, TI['y'], CS['top']))                              # v5: STA 3.650 (cockpit2_geom TILLER, TMJ / UHQ photos)
HDG = math.radians(20.0)                                                # grip heading: forward, 20 deg inboard (photos)
gx = Vector((-math.sin(HDG), -math.cos(HDG), 0.0))                      # LH console: inboard = -X, forward = -Y
gz = Vector((0, 0, 1)); gy = gz.cross(gx)
Wt = Matrix(((gx.x, gy.x, gz.x, 0), (gx.y, gy.y, gz.y, 0), (gx.z, gy.z, gz.z, 0), (0, 0, 0, 1))); Wt.translation = base
tm = MB(); ta = Acc(Wt, tm)
# ---- v5 (2026-10-11, the author: 'the tiller has a more complex shape'; TMJ25 zoom, HDR sheepskin cockpit, alamy top view):
#   * black collar ring (HDR: a dark band ~8 mm tall between the console and the light base) standing in the round recess
#   * base: short vertical skirt (dia 59) whose shoulder runs into a FLARE - the aft side a near-straight cone, the forward side concave
#     (TMJ25 side view: back edge straight, front edge hollow), so the stem's sections are egg-shaped (front extent > back extent)
#   * thin neck (~25 mm) right over the base centre, a tight swan-neck bend (centreline radius 24 mm, hollow saddle under it)
#   * grip drooping forward ~18 deg, a fat club / teardrop: widest in plan (alamy) ~36 mm two thirds of the way out, ~31 mm deep,
#     tapering to a small nose (dia ~11 mm) with the dark push knob and its bright end (TMJ25 / HDR)
#   Sections: centreline (x fwd, z up, mm) + extents e_pos (aft / top side), e_neg (forward / under side), b (half-width) -
#   swept along the planar centreline, Catmull-Rom between the control sections - all ESTIMATED from the photos.
RB = 31.5                                                               # collar radius (mm); recess just outside it
ta.add(lathe([(-4.0, RB+0.4), (0.2, RB+0.4), (0.2, RB+3.0), (-4.0, RB+3.0)], 48, mat='M_TIL_Gap'), True)        # recess gap ring
ta.add(lathe([(-4.0, 0.0), (-4.0, RB+3.0), (-3.6, RB+3.0), (-3.6, 0.0)], 48, mat='M_TIL_Gap'), True)            # recess floor
ta.add(lathe([(-3.5, 0.0), (-3.5, RB), (6.2, RB), (7.0, RB-0.8), (7.0, 0.0)], 48, mat='M_TIL_Black'), True)    # black collar  [HDR]
Z0 = 5.0                                                                # body foot (inside the collar top)
SEC = [  # (x, z, e_pos, e_neg, b)
    (0.0, Z0-1.0, 29.5, 29.5, 29.5), (0.0, Z0+2.0, 29.5, 29.5, 29.5), (0.0, Z0+11.0, 29.2, 29.3, 29.2), (0.0, Z0+17.0, 27.6, 28.8, 27.8),
    (0.0, Z0+25.0, 25.2, 27.6, 25.6), (0.0, Z0+36.0, 22.0, 24.6, 22.0), (0.5, Z0+46.0, 19.2, 20.6, 18.2), (1.0, Z0+56.0, 16.6, 16.8, 15.0),
    (1.2, Z0+65.0, 14.6, 14.2, 13.4), (1.2, Z0+74.0, 13.2, 12.8, 12.6), (1.2, Z0+82.0, 12.8, 12.4, 12.3), (1.2, Z0+89.0, 12.8, 12.2, 12.4),
    (4.4, Z0+101.0, 13.2, 11.6, 13.2), (13.2, Z0+109.8, 13.8, 11.8, 14.6), (25.2, Z0+113.0, 14.3, 12.6, 16.0),       # swan-neck bend
    (41.0, Z0+109.5, 15.0, 14.4, 17.4), (56.0, Z0+103.8, 15.5, 15.0, 18.0), (70.0, Z0+98.4, 14.2, 13.6, 16.2),         # club grip
    (81.0, Z0+94.2, 11.0, 10.4, 12.0), (88.0, Z0+91.6, 7.6, 7.2, 8.2), (92.0, Z0+90.2, 5.6, 5.3, 5.9)]                # nose
SEG = 5
dense = catmull([Vector((x, 0.0, z)) for x, z, *_ in SEC], SEG)
prm = catmull([Vector((ep, en, bb)) for x, z, ep, en, bb in SEC], SEG)
NR = 36; RV = []; RF = []
for i, p in enumerate(dense):
    d = dense[min(i+1, len(dense)-1)]-dense[max(i-1, 0)]; Tt = d.normalized()
    Nn = Vector((-Tt.z, 0.0, Tt.x)).normalized(); Bb = Vector((0.0, 1.0, 0.0))     # N: aft side of the stem / top of the grip
    ep, en, bb = prm[i]
    for k in range(NR):
        t = 2*math.pi*k/NR; c_ = math.cos(t)
        RV.append(p+Nn*(c_*(ep if c_ >= 0 else en))+Bb*(math.sin(t)*bb))
nr = len(dense)
for i in range(nr-1):
    for k in range(NR): RF.append((i*NR+k, i*NR+(k+1) % NR, (i+1)*NR+(k+1) % NR, (i+1)*NR+k))
c0 = len(RV); RV.append(dense[0]); c1 = len(RV); RV.append(dense[-1]+(dense[-1]-dense[-2]).normalized()*0.6)
RF += [(c0, (k+1) % NR, k) for k in range(NR)]+[(c1, (nr-1)*NR+k, (nr-1)*NR+(k+1) % NR) for k in range(NR)]
tm.add([tuple(Wt @ (q*mm)) for q in RV], RF, 'M_TIL_Body', smooth=True)
ob = tm.build("CKPT_Tiller", C_SW, frame=Wt, sharp=60); made.append(ob.name)
H_TOP = max((q.z for q in RV))
ob["detail"] = ("Nose-wheel steering tiller v5 (TMJ Furnishing p25 zoom, HDR sheepskin cockpit, alamy top view): black collar in a round "
                "recess; console-side-coloured body - skirt dia %.0f mm flaring (straight aft side, hollow forward side) into a ~25 mm neck "
                "over the base centre, tight swan-neck bend, club grip drooping forward-inboard (20 deg), widest ~36 mm in plan, %.0f mm "
                "tall; dark push knob with a bright end in the nose = pedal-steering disconnect; origin on the steering axis at the console "
                "top (BL %.3f, STA %.3f), steering = rotation_euler.z - sizes ESTIMATED" % (2*SEC[0][2], H_TOP, base.x, base.y))
ob["control"] = 'TILLER'; ob["motion"] = 'rotation_euler.z (+ = left turn, travel ESTIMATED +-75 deg)'; ob["rest"] = '0 (centred)'
ob["msfs_node"] = 1; ob["anim_clip"] = 'tiller'; ob["anim_kind"] = 'RZ'; ob["anim_keys"] = [75.0, 0.0, -75.0]
# knob: in the nose, axis along the nose's last segment (dark rubber button, bright metal end)  [TMJ25] [HDR]
tip = dense[-1]; tdir = (dense[-1]-dense[-3]).normalized()
ang = math.atan2(-tdir.z, tdir.x)                                       # the nose droops
Wk = Wt @ T(tip.x+1.0*tdir.x, 0.0, tip.z+1.0*tdir.z) @ Matrix.Rotation(math.radians(90), 4, 'Y') @ Matrix.Rotation(ang, 4, 'Y')   # stands ~4.5 mm out of the nose
km = MB(); ka = Acc(Wk, km)
ka.add(lathe([(-3.0, 0.0), (-3.0, 4.2), (2.4, 4.2), (3.0, 3.7), (3.2, 0.0)], 24, mat='M_TIL_Black'), True)
ka.add(lathe([(2.9, 0.0), (2.9, 2.4), (3.5, 2.0), (3.6, 0.0)], 20, mat='M_TIL_Pin'), True)
ko = km.build("CKPT_Tiller_Knob", C_SW, frame=Wk, sharp=40); made.append(ko.name)
ko.parent = bpy.data.objects["CKPT_Tiller"]; ko.matrix_parent_inverse = ko.parent.matrix_world.inverted()
ko["control"] = 'TILLER_PEDAL_DISC'; ko["motion"] = 'push: location.z -3 mm (local Z = along the grip)'; ko["rest"] = 'out (0)'
ko["detail"] = "Pedal-steering disconnect knob in the tiller nose ('PUSH KNOB TO DISCONNECT PEDAL STEERING'): dark button, bright end [TMJ25] [HDR]"
ko["msfs_node"] = 1; ko["anim_clip"] = 'tiller_knob'; ko["anim_kind"] = 'LZ'; ko["anim_keys"] = [0.0, -0.0015, -0.003]
# placard (as v3)  [UHQ] [TAN]
pa_ang = math.radians(8.0)
px_ = Vector((-math.sin(pa_ang), -math.cos(pa_ang), 0.0)); py_ = Vector((0, 0, 1)).cross(px_)
cen = base+px_*0.078+py_*0.006+Vector((0, 0, 0.0004))
Wp = Matrix(((-py_.x, px_.x, 0, 0), (-py_.y, px_.y, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); Wp.translation = cen
pm = MB(); pa = Acc(Wp, pm)
pa.add(prism(rr_loop(45.0, 27.0, 3.0, 4), -0.3, 0.8, bev=0.25, nb=1, mats=('M_PL_Dark',)*3), True)
pa.add(text_vfm('PRESS TO STEER', 4.0, 7.0, 17.0, 0.82, 'M_PL_TxtW', wmax=46.0))
arc = [(-18.0+36.0*k/12, 7.0+3.4*math.sin(math.pi*k/12)) for k in range(13)]
for a, b in zip(arc[:-1], arc[1:]):
    d = Vector((b[0]-a[0], b[1]-a[1], 0)); nn = Vector((-d.y, d.x, 0)).normalized()*0.35
    pa.add(([((a[0]+nn.x)*mm, (a[1]+nn.y)*mm, 0.82*mm), ((b[0]+nn.x)*mm, (b[1]+nn.y)*mm, 0.82*mm), ((b[0]-nn.x)*mm, (b[1]-nn.y)*mm, 0.82*mm),
             ((a[0]-nn.x)*mm, (a[1]-nn.y)*mm, 0.82*mm)], [(0, 1, 2, 3)], ['M_PL_TxtW']))
for (tx, ty, s_) in ((-18.0, 7.0, -1), (18.0, 7.0, 1)):
    pa.add(([((tx+s_*2.6)*mm, ty*mm, 0.82*mm), ((tx-s_*0.4)*mm, (ty+1.6)*mm, 0.82*mm), ((tx-s_*0.4)*mm, (ty-1.6)*mm, 0.82*mm)], [(0, 1, 2) if s_ > 0 else (0, 2, 1)], ['M_PL_TxtW']))
pa.add(text_vfm('LEFT', 2.7, -27.0, 1.5, 0.82, 'M_PL_TxtW')); pa.add(text_vfm('RIGHT', 2.7, 27.0, 12.0, 0.82, 'M_PL_TxtW'))
pa.add(text_vfm('PUSH KNOB TO', 2.9, -2.0, -7.0, 0.82, 'M_PL_TxtW', wmax=68.0))
pa.add(text_vfm('DISCONNECT PEDAL', 2.9, -2.0, -12.5, 0.82, 'M_PL_TxtW', wmax=68.0))
pa.add(text_vfm('STEERING', 2.9, -2.0, -18.0, 0.82, 'M_PL_TxtW', wmax=68.0))
ob = pm.build("CKPT_TillerPlacard", C_SW, frame=Wp, sharp=40); made.append(ob.name)
ob["detail"] = "Tiller placard (UHQ photo; dark plate under the grip on the tan photo): black, 'PRESS TO STEER', LEFT <-> RIGHT arc arrow, 'PUSH KNOB TO DISCONNECT PEDAL STEERING'"
_ls = bpy.data.scenes.get('_LEG_SCENE')
if _ls: bpy.data.scenes.remove(_ls)
bpy.context.view_layer.update()
def _tree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    from mathutils.bvhtree import BVHTree
    return BVHTree.FromPolygons(V, F)
clash = {}
for n_ in ('CKPT_MicCord_L', 'CKPT_SideConsole_L', 'CKPT_ConsKnob_L', 'CKPT_Liner', 'CKPT_DocDoor_Inner'):
    o_ = bpy.data.objects.get(n_)
    if o_ and o_.type == 'MESH':
        k_ = sum(len(_tree(bpy.data.objects[m]).overlap(_tree(o_))) for m in ('CKPT_Tiller', 'CKPT_Tiller_Knob'))
        if k_: clash[n_] = k_
TILLER = {'made': made, 'clash': clash, 'faces': {n: len(bpy.data.objects[n].data.polygons) for n in made}, 'knob': [round(c, 4) for c in ko.matrix_world.translation],
          'height_mm': round(H_TOP, 1)}
result = TILLER
