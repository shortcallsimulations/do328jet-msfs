# DO328JET landing-gear panel detail pass "gp1" .. gp7 (v0.90: no lens bezels, see 3.) (the author 2026-10-20: "you can do the landing gear pass you mentioned earlier") - rebuilds
# the CKPT_GearPanel body mesh and the CKPT_GearLever mesh IN PLACE (objects, children, transforms, clips and props kept).
# Sources: TMJ Landing Gear Fig. 78 (Gear Position Indication) + the solved photo cameras uhq / gsf (lever UP) / p14 / lg.
#   1. Light block: ONE black block across the top of the panel (Fig. 78 + photos), the nose light's tower rising above it, the three
#      square lens bezels standing on it (v2.3 had three separate housings on the grey plate).
#   2. Three cross-head screws (Fig. 78: upper left / upper right beside LDG GEAR, lower left - now 2.5 mm lower, clear of the DN LCK
#      REL bezel) - v2.3 had a 4th under TEST (not there).
#   3. U-notch in the bottom edge under the lever slot (front photo, lever UP).
#   4. Lever knob: 5 grooves round the tread (photos show 5-6; v2.3 had 3).
#   5. The lever slot is a real opening in the plate (v2.3: the plate's top face covered it - the dark slot ring z-fought with it and the
#      stalk was hidden), and the UP / DN outline arrows are thin solid strips (v2.3 single quads rendered only in part).
#   6. gp4 (the author on gp3: "the downlock release should be open similar to the lever slot" + his photo): the DN LCK REL slot is an open dark
#      well like the lever slot (thin flush dark lip, walls + floor 12 mm down) instead of the raised grey bezel over a closed plate; the
#      knob mesh is rebuilt unchanged (CKPT_GearPanel_DNLCKREL, clip / props kept). gp5: well floor 1.0 mm down (see 7.).
# Everything else as build_mainpanel 14f v2.3 section 7 (plate 59.4 x 110.9, labels, UP / DN arrows, '+', DN LCK REL slot, TEST bezel).
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
A_ = globals().get('ARGS', {}) or {}
SCR = A_.get('scr', r"C:\dev\do328jet\blender")
G_ = {}
for f_ in ('eng_lib.py', 'ctl_lib.py', 'legend_lib.py'):
    exec(compile(open(os.path.join(SCR, f_), encoding='utf-8').read(), f_, 'exec'), G_)
MP = {}; exec(compile(open(os.path.join(SCR, 'mainpanel_geom.py'), encoding='utf-8').read(), 'mainpanel_geom.py', 'exec'), MP)
MB, Acc, prism, lathe, loft, ring_loft, box, circ, rr_loop, cyl_x, T, mm, text_vfm, mat, PALETTE, bool_cut = (G_[k] for k in (
    'MB', 'Acc', 'prism', 'lathe', 'loft', 'ring_loft', 'box', 'circ', 'rr_loop', 'cyl_x', 'T', 'mm', 'text_vfm', 'mat', 'PALETTE', 'bool_cut'))
I4 = Matrix.Identity(4)
R_ = {}
def replace_mesh(ob, mb, sharp=40.0):
    """new mesh data (object-local metres) for an existing object - keeps the object, parent, transform, props, children"""
    me = bpy.data.meshes.new(ob.name+'_gp1'); me.from_pydata([tuple(v) for v in mb.v], [], mb.f); me.update()
    names = []
    for n_ in mb.m:
        if n_ not in names: names.append(n_)
    for n_ in names: me.materials.append(mat(n_))
    idx = {n_: i for i, n_ in enumerate(names)}
    me.polygons.foreach_set('material_index', [idx[n_] for n_ in mb.m]); me.polygons.foreach_set('use_smooth', mb.s)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    old = ob.data; ob.data = me
    if old and old.users == 0: bpy.data.meshes.remove(old)
    return me
gp = MP['GEAR']; (pu, pv, pw, ph) = gp['plate']
def gl(u, v): return (-(u-pu)*1000, (v-pv)*1000)
# ===================================================================== body (object-local mm = the v2.3 plate frame)
body = MB(); st = Acc(I4, body)
su_, sv_, sw_, sh_ = gp['slot']; sx_, sy_ = gl(su_, sv_)
HW, HH = pw/2, ph/2                                                      # 29.7 x 55.45
BLK_Y0 = 31.5                                                            # light block lower edge (just above LDG GEAR)
# 1. plate below the light block, rounded bottom corners, U-notch under the slot (front photo)
NR, R0 = 4.5, 2.5
def arc(cx, cy, r, a0, a1, n):
    return [(cx+r*math.cos(math.radians(a0+(a1-a0)*k/n)), cy+r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
plate = (arc(-HW+R0, -HH+R0, R0, 180, 270, 4)[:-1]                      # bottom-left corner
         + [(-HW+R0, -HH), (sx_-NR, -HH)] + arc(sx_, -HH, NR, 180, 0, 12)[1:-1] + [(sx_+NR, -HH), (HW-R0, -HH)]
         + arc(HW-R0, -HH+R0, R0, 270, 360, 4)[1:] + [(HW, BLK_Y0+0.5), (-HW, BLK_Y0+0.5)])
# DN LCK REL slot frame (as v2.3): knob at the upper end, slot slanted 28 deg down towards the lever, 8 mm travel
du_, dv_, dr_ = gp['dnlckrel']; dx_, dy_ = gl(du_, dv_)
ang = math.radians(28.0); sdir = Vector((math.sin(ang), -math.cos(ang), 0.0))
slot_c = Vector((dx_, dy_, 0.0))+sdir*4.0
Ws_ = T(slot_c.x, slot_c.y, 5.0) @ Matrix.Rotation(ang, 4, 'Z')
L_DIN = rr_loop(dr_+0.6, 4.0+dr_+0.6, dr_+0.5, 8)                     # well (knob clearance 0.6 mm)
L_DCUT = rr_loop(dr_+1.2, 4.0+dr_+1.2, dr_+1.1, 8)                    # opening in the plate = outer edge of the 0.6 mm dark lip
pmb = MB(); Acc(I4, pmb).add(prism(plate, -8.0, 5.0, bev=0.8, nb=2, mats=('M_GP_Plate',)*3), True)
cmb = MB(); Acc(I4, cmb).add(prism([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2+1.2, sh_/2+1.2, sw_/2+1.0, 6)], -20.0, 12.0, mats=('M_GP_Slot',)*3), True)
Acc(Ws_, cmb).add(prism(L_DCUT, -25.0, 7.0, mats=('M_GP_Slot',)*3), True)
pmb = bool_cut(pmb, cmb, bpy.context.scene.collection, name='_GP1TMP'); body.merge(pmb)       # lever slot + DN LCK REL openings
R_['plate_faces'] = len(pmb.f)
# 2. black light block across the top with the nose light's tower (Fig. 78)
(u1_, v1_, w1_, h1_) = gp['greens'][1]; x1_, y1_ = gl(u1_, v1_)
tx0, tx1, ttop = x1_-(w1_/2+3.0), x1_+(w1_/2+3.0), y1_+h1_/2+2.0        # tower = v2.3 raised housing footprint
c_ = 1.6
blk = [(-HW-0.05, BLK_Y0), (HW+0.05, BLK_Y0), (HW+0.05, HH-R0), (HW-R0+0.05, HH+0.05), (tx1, HH+0.05), (tx1, ttop-c_), (tx1-c_, ttop),
       (tx0+c_, ttop), (tx0, ttop-c_), (tx0, HH+0.05), (-HW+R0-0.05, HH+0.05), (-HW-0.05, HH-R0)]
st.add(prism(blk, -8.0, 5.8, bev=0.6, nb=2, mats=('M_GP_Housing',)*3), True)
R_['block'] = dict(y0=BLK_Y0, top=round(HH, 2), tower=[round(tx0, 2), round(tx1, 2), round(ttop, 2)])
# 3. gp7 (the author 2026-10-20 in the sim: 'bezels around the 3 landing gear position indicators are way too large, on the reference photos it
#    looks like there is no bezel at all'): NO lens bezels - the dark lenses (CKPT_GearPanel_G_L / _C / _R, 12.2 x 12.8 mm, 0.2 mm above
#    the block top) read as windows straight in the black block, so the UNLK legends are no longer clipped by a 9.4 mm bezel opening.
R_['lens_bezels'] = 0
# 4. lever slot (as v2.3)
st.add(ring_loft([([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2+1.2, sh_/2+1.2, sw_/2+1.0, 6)], 5.0),
                  ([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2, sh_/2, sw_/2-0.2, 6)], 5.0),
                  ([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2, sh_/2, sw_/2-0.2, 6)], -12.0),
                  ([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2+1.2, sh_/2+1.2, sw_/2+1.0, 6)], -12.0)], 'M_GP_Slot'))
st.add(box(sx_-sw_/2, sx_+sw_/2, sy_-sh_/2, sy_+sh_/2, -12.0, -11.7, 'M_GP_Slot'))
# 5. legends, UP / DN arrows, '+' (as v2.3)
for (txt, u, v, cap) in gp['labels']:
    if txt in ('DN LCK', 'REL'): continue
    x_, y_ = gl(u, v); st.add(text_vfm(txt, cap, x_, y_, 5.12, 'M_MP_LabelW'))
for (u, v, dn) in ((-0.1215, -0.0525, False), (-0.1560, -0.0525, True)):
    x_, y_ = gl(u, v); s_ = -1 if dn else 1
    pts = [(x_-3.6, y_-s_*1.6), (x_+3.6, y_-s_*1.6), (x_+3.6, y_), (x_+5.4, y_), (x_, y_+s_*4.4), (x_-5.4, y_), (x_-3.6, y_)]
    for a, b in zip(pts, pts[1:]+pts[:1]):
        d = Vector((b[0]-a[0], b[1]-a[1], 0)); e = d.normalized()*0.3; n = Vector((-d.y, d.x, 0)).normalized()*0.3
        q = [(a[0]-e.x-n.x, a[1]-e.y-n.y), (b[0]+e.x-n.x, b[1]+e.y-n.y), (b[0]+e.x+n.x, b[1]+e.y+n.y), (a[0]-e.x+n.x, a[1]-e.y+n.y)]
        st.add(loft([(q, 4.9), (q, 5.14)], True, True, ('M_MP_LabelW',)*3))
lx_, ly_ = gl(-0.1385, -0.0230); st.add(text_vfm('+', 2.4, lx_-22.0, ly_-6.5, 5.12, 'M_MP_LabelW'))
# 6. cross-head screws - THREE (Fig. 78): drop the v2.3 screw under TEST
scr = [p for k, p in enumerate(gp['screws']) if k != 3]
scr[2] = (scr[2][0], scr[2][1]-0.0025)            # lower-left screw 2.5 mm lower: clear of the DN LCK REL bezel (was overlapping it)
for (u, v) in scr:
    x_, y_ = gl(u, v); st.add(lathe([(4.7, 0), (4.7, 2.2), (5.4, 1.9), (5.6, 0)], 12, c=(x_, y_), mat='M_GP_Screw'), True)
    st.add(box(x_-1.6, x_+1.6, y_-0.22, y_+0.22, 5.55, 5.66, 'M_DU_Mask')); st.add(box(x_-0.22, x_+0.22, y_-1.6, y_+1.6, 5.55, 5.66, 'M_DU_Mask'))
R_['screws'] = [tuple(round(c, 1) for c in gl(u, v)) for (u, v) in scr]
# 7. DN LCK REL: open dark well (gp5) - flush 0.6 mm dark lip, dark walls and floor 1.0 mm down: the main panel face runs 1.5 mm under
#    the plate face here (the panel is only cut for the lever slot), so the floor stays 0.5 mm above it (gp4's 12 mm well showed the
#    blue panel through the opening); legend as v2.3
Acc(Ws_, body).add(ring_loft([(L_DCUT, 0.0), (L_DIN, 0.0), (L_DIN, -1.0), (L_DCUT, -1.0)], 'M_GP_Slot'))
Acc(Ws_, body).add(loft([(L_DIN, -1.0), (L_DIN, -0.9)], True, True, ('M_GP_Slot',)*3))     # floor = the well outline (a box's corners poked out)
for k_, t_ in enumerate(('DN LCK', 'REL')):
    st.add(text_vfm(t_, 2.2, dx_-1.0, dy_+16.5-k_*3.4, 5.12, 'M_MP_LabelW'))
# 8. TEST bezel (as v2.3)
tu_, tv_, tr_ = gp['test']; tx_, ty2_ = gl(tu_, tv_)
Acc(T(tx_, ty2_, 5.0), body).add(ring_loft([(circ(tr_+2.2, 32), -0.4), (circ(tr_+2.2, 32), 1.6), (circ(tr_+0.6, 32), 1.9), (circ(tr_+0.6, 32), -0.4)], 'M_GP_Housing'))
# DN LCK REL knob (part frame Wd: local Z = slide direction, local Y = panel normal) - v2.3 knob, its base below the well floor
Zs = sdir.normalized(); Ys = Vector((0.0, 0.0, 1.0)); Xs = Ys.cross(Zs)
Rm = Matrix(((Xs.x, Ys.x, Zs.x, 0), (Xs.y, Ys.y, Zs.y, 0), (Xs.z, Ys.z, Zs.z, 0), (0, 0, 0, 1)))
kmb = MB(); Kd = Rm.inverted()
Acc(Kd, kmb).add(lathe([(-2.0, 0), (-2.0, dr_*0.75), (0.5, dr_*0.95), (2.6, dr_), (4.6, dr_*0.7), (5.4, 0)], 28, mat='M_GP_Red'), True)
dko = bpy.data.objects['CKPT_GearPanel_DNLCKREL']
_old_n = len(dko.data.vertices)
me = replace_mesh(dko, kmb); R_['dnlckrel'] = (_old_n, len(me.vertices))
gpo = bpy.data.objects['CKPT_GearPanel']
me = replace_mesh(gpo, body); R_['body'] = (len(me.vertices), len(me.polygons))
gpo['detail'] = ("Landing-gear panel v2.3 + gp1 (UHQ / front / p14 photos + TMJ LG Fig. 78): plate 59.4 x 110.9 mm 1.5 mm proud, black light "
                 "block across the top with the nose light's tower, three UNLK / DOWN lights (dark lenses + lit twins), LDG GEAR / UP / DN legends, "
                 "lever slot 49 mm, U-notch in the bottom edge, DN LCK REL slide (red) in an open dark well, TEST button; three cross-head screws (gp4); lenses straight in the block, no bezels (gp7)")
# ===================================================================== lever (object-local mm = lever pivot frame, built pointing +Z)
L = gp['lever_len']*1000; kr = gp['knob_r']; kw = gp['knob_w']
lv = MB(); la = Acc(I4, lv)
la.add(lathe([(0.0, 0.0), (0.0, 4.0), (L-kr*0.6, 4.0), (L-kr*0.6, 0.0)], 16, mat='M_GP_Stalk'), True)
la.add(cyl_x(-6.0, 6.0, 0.0, 0.0, 5.0, 16, 'M_GP_Stalk'))
Wkn = T(5.5, 0.0, L) @ Matrix.Rotation(math.radians(90), 4, 'Y')       # wheel knob: axis lateral, 5.5 mm to the right (photo)
Acc(Wkn, lv).add(lathe([(-kw/2, 0.0), (-kw/2, kr-3.0), (-kw/2+1.5, kr-0.5), (-kw/2+4.0, kr), (kw/2-4.0, kr), (kw/2-1.5, kr-0.5), (kw/2, kr-3.0),
                        (kw/2, 0.0)], 40, mat='M_GP_Knob'), True)
for gx_ in (-6.6, -3.3, 0.0, 3.3, 6.6):                                  # 5 grooves round the tread (photos)
    Acc(Wkn, lv).add(lathe([(gx_-0.3, kr-1.0), (gx_-0.3, kr+0.12), (gx_+0.3, kr+0.12), (gx_+0.3, kr-1.0)], 40, mat='M_GP_KnobLine'), True)
lvo = bpy.data.objects['CKPT_GearLever']
me = replace_mesh(lvo, lv); R_['lever'] = (len(me.vertices), len(me.polygons))
R_['ok'] = True
RESULT = R_
