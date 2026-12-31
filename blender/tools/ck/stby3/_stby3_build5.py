# DO328JET standby instruments v3 (2026-10-20) - high detail pass, REVIEW / APPLY patch.  Rebuilds the two standby instruments IN PLACE on
# their live frames (object matrices, i.e. after _register / cr_lift): same objects, names, parents and props; new meshes; one new node.
# the author: 'The standby altimeter and airspeed indicator is a Smiths WL101AMS1 and the attitude indicator is an AI-330K - P/N 501-1568-10
# ... high detail pass on both instruments ... our standby attitude indicator is the one without the built inclinometer' + one product
# photo of each; ball: 'Curved ball in a deep well'.  Never saves.  No os.remove.
# Frames (as build_mainpanel 14f): X towards the F/O, Y up the face, Z out of the face (mm below); the case face is z 13.0, the panel
# surface z 11.5 (STBY_SINK), the panel hole (CUTMP octo w/2+0.15, chamfer 11) is unchanged.
#   CKPT_StbyADI (body)   case in the hole; L3 AI-330K bezel (charcoal, 9 mm corner chamfers, 1.5 mm proud, rounded edge), flat
#                         glass, DEEP WELL: wall r 35.5 -> 33 down to the mask face z -4, mask annulus 24.5 .. 33 with the roll scale
#                         (10 20 short, 30 60 long, 90; no 45 - product photo + UHQ + front photo), fixed index triangle, 4 screws;
#                         miniature airplane (amber wings at -1.9 mm, inner drops, black centre bar, amber stub up to the centre dot,
#                         black outline, black support arms to the well wall - photo), cage-knob collar.
#   CKPT_StbyADI_Dial     the BALL: spherical cap R 30.1 mm (front pole z 8, edge at the 24.5 mm aperture just behind the mask), planar UV
#                         over the aperture (u -> F/O, v up; R 256 px = 24.5 mm) - the Stby gauge v0.89 draws the ball only.
#   CKPT_StbyADI_KNOB     PULL TO CAGE knob at (35, -35): black, 13 mm, white PULL / TO / CAGE on the face (product photo; was chrome).
#   CKPT_StbyADI_Flag     NEW node: the OFF flag (red, black OFF) on a hinge at (30, 20.9) in front of the ball edge; built in view,
#                         clip stby_adi_flag RZ 75 / 37.5 / 0 deg at frames 0 / 50 / 100 (frame = L:DO328_STBY_ADI_FLAG, Stby gauge).
#   CKPT_StbyAlt (body)   case in the hole; Smiths WL101 bezel (black, 7 mm chamfers), raised glossy window ring, glass, dial wall,
#                         datum-adjuster screw (34.7, 25.6), two dial screws (photo), BARO knob collar.
#   CKPT_StbyAlt_Dial     flat dial r 36 mm (UV R 256 px = 36 mm; was 35).
#   CKPT_StbyAlt_KNOB     BARO knob at (-28.6, -35.3) on the bezel corner outside the window ring: 12.4 mm, 8 scalloped lobes, large
#                         BARO (cap 2.5 mm) on the end face (product photo; v0.88 was (-32, -32); first proposal overlapped the ring).
import bpy, bmesh, math, json, os
from mathutils import Vector, Matrix
A_ = globals().get('ARGS', {}) or {}
SCR = A_.get('scr', r"C:\dev\do328jet\blender")
G_ = {}
for f_ in ('eng_lib.py', 'ctl_lib.py', 'legend_lib.py'):
    exec(compile(open(os.path.join(SCR, f_), encoding='utf-8').read(), f_, 'exec'), G_)
MB, Acc, prism, lathe, loft, ring_loft, box, circ, offset, fluted, T, mm, text_vfm, mat, PALETTE = (G_[k] for k in (
    'MB', 'Acc', 'prism', 'lathe', 'loft', 'ring_loft', 'box', 'circ', 'offset', 'fluted', 'T', 'mm', 'text_vfm', 'mat', 'PALETTE'))
PALETTE.update({
    'M_STBY_BezelA': (0.050, 0.050, 0.055, 1), 'M_STBY_BezelB': (0.022, 0.022, 0.024, 1), 'M_STBY_Mask': (0.014, 0.014, 0.016, 1),
    'M_STBY_Mark': (0.86, 0.86, 0.84, 1), 'M_STBY_Plane': (0.95, 0.62, 0.06, 1), 'M_STBY_PlaneK': (0.012, 0.012, 0.012, 1),
    'M_STBY_Flag': (0.80, 0.10, 0.08, 1), 'M_STBY_Knob': (0.025, 0.025, 0.028, 1), 'M_STBY_Ring': (0.010, 0.010, 0.011, 1),
    'M_IN_Case': (0.08, 0.08, 0.085, 1), 'M_IN_Glass': (0.75, 0.80, 0.85, 0.15), 'M_GP_Screw': (0.35, 0.36, 0.38, 1),
    'M_OH_KnobLine': (0.92, 0.92, 0.90, 1), 'M_PL_TxtDark': (0.08, 0.08, 0.09, 1)})
N = 96
def octo(hx, hy, c, n=N):
    """chamfered-square loop sampled by angle (point k on the ray at 2 pi k / n) - corresponds point-by-point with circ(r, n)"""
    P = [(hx, -hy+c), (hx, hy-c), (hx-c, hy), (-hx+c, hy), (-hx, hy-c), (-hx, -hy+c), (-hx+c, -hy), (hx-c, -hy)]; out = []
    for k in range(n):
        t = 2*math.pi*k/n; d = (math.cos(t), math.sin(t)); best = None
        for i in range(8):
            (x0, y0), (x1, y1) = P[i], P[(i+1) % 8]; ex, ey = x1-x0, y1-y0; den = d[0]*(-ey)-d[1]*(-ex)
            if abs(den) < 1e-12: continue
            r = (x0*(-ey)-y0*(-ex))/den; w = (d[0]*y0-d[1]*x0)/den
            if r > 0 and -1e-9 <= w <= 1+1e-9 and (best is None or r < best): best = r
        out.append((best*d[0], best*d[1]))
    return out
def C(r, n=N): return circ(r, n)
def shrink(loop, d): return offset(loop, -d)
def face_up(me):
    """open dial surfaces must face the viewer (+Z local)"""
    nz = sum(p_.normal.z*p_.area for p_ in me.polygons)
    if nz < 0:
        for p_ in me.polygons: p_.flip()
        me.update()
def replace_mesh(ob, mb, W, sharp=40.0):
    """new mesh data for an existing object from an MB built in world space (Acc with frame W) - keeps the object, parent, props"""
    me = bpy.data.meshes.new(ob.name+'_v3'); Wi = W.inverted()
    me.from_pydata([tuple(Wi @ Vector(v)) for v in mb.v], [], mb.f); me.update()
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
def tri_fan_disc(acc, loop, z, mt):
    V = [(x*mm, y*mm, z*mm) for x, y in loop]+[(0.0, 0.0, z*mm)]; n = len(loop)
    acc.add((V, [(k, (k+1) % n, n) for k in range(n)], [mt]*n))
def strip(acc, p0, p1, w, z0, z1, mt):
    """flat bar from p0 to p1 (mm, in the face plane), width w, thickness z0..z1"""
    d = Vector((p1[0]-p0[0], p1[1]-p0[1], 0)); L = d.length; d.normalize(); n_ = Vector((-d.y, d.x, 0))*(w/2)
    q = [Vector((p0[0], p0[1], 0))+n_, Vector((p1[0], p1[1], 0))+n_, Vector((p1[0], p1[1], 0))-n_, Vector((p0[0], p0[1], 0))-n_]
    loopq = [(v.x, v.y) for v in q]
    if (q[1]-q[0]).cross(q[3]-q[0]).z < 0: loopq.reverse()
    acc.add(loft([(loopq, z0), (loopq, z1)], True, True, (mt, mt, mt)))
def polar(r, a): return (r*math.sin(math.radians(a)), r*math.cos(math.radians(a)))     # a from 12 o'clock, cw (+ = F/O side)
R_ = {}
# ===================================================================================================== standby horizon (AI-330K)
ADI = bpy.data.objects['CKPT_StbyADI']; W = ADI.matrix_world.copy(); body = MB(); st = Acc(W, body)
hx, hy = 83.8/2, 84.1/2
OL = octo(hx, hy, 11.0); OB = octo(hx, hy, 9.0)
st.add(loft([(octo(hx-0.3, hy-0.3, 11.0), -30.0), (octo(hx-0.3, hy-0.3, 11.0), 11.4)], False, False, ('M_IN_Case',)*3))   # case walls (open: the window!)                          # case inside the panel hole
# bezel: outer edge rounded, flat front, window opening r 37.6 with a small inner lip down to the glass seat
st.add(ring_loft([(OB, 11.4), (OB, 12.4), (shrink(OB, 0.35), 12.85), (shrink(OB, 0.8), 13.0), (C(38.2), 13.0), (C(37.6), 12.8),
                  (C(37.4), 12.0), (C(37.4), 11.4)], 'M_STBY_BezelA'))
st.add(lathe([(12.15, 37.5), (12.25, 37.5), (12.35, 30.0), (12.42, 0.0)], N, mat='M_IN_Glass'))        # flat glass (slight crown)
# deep well: seat ring, wall r 35.5 -> 33 down to the mask face z -4, mask annulus to the 24.5 aperture, short lip behind
st.add(ring_loft([(C(37.4), 11.8), (C(35.5), 11.8), (C(34.6), 6.0), (C(33.4), 0.0), (C(33.0), -3.6), (C(32.6), -4.0), (C(24.5), -4.0),
                  (C(24.5), -4.7), (C(37.2), -4.7)], 'M_STBY_Mask'))
# roll scale on the mask face (product photo: 10 / 20 short, 30 / 60 long, 90 short; no 45), fixed index triangle at the top
for s_ in (-1, 1):
    for a_, r1, w_ in ((10, 27.6, 0.75), (20, 27.6, 0.75), (30, 29.8, 1.05), (60, 29.8, 1.05), (90, 28.4, 1.05)):
        strip(st, polar(25.6, s_*a_), polar(r1, s_*a_), w_, -4.0, -3.85, 'M_STBY_Mark')
idx_loop = [(0.0, 25.4), (2.1, 30.2), (-2.1, 30.2)]
st.add(loft([(list(reversed(idx_loop)), -4.0), (list(reversed(idx_loop)), -3.82)], True, True, ('M_STBY_Mark',)*3))
for a_ in (76, 104, -76, -104):                                                                       # mask screws
    cx_, cy_ = polar(31.4, a_); st.add(lathe([(-4.0, 1.05), (-3.7, 1.05), (-3.45, 0.75), (-3.35, 0.0)], 12, c=(cx_, cy_), mat='M_GP_Screw'))
# miniature airplane (photo): reference = centre dot at the ball axis; wings 1.2 mm high centred 1.9 mm below it, |x| 7.0 .. 16.5,
# inner drops to -5.6, black centre bar, amber stub to the dot; 0.3 mm black outline behind; black support arms to the wall
ZP0, ZP1 = 9.0, 9.8
def plane_part(x0, x1, y0, y1, mt=('M_STBY_Plane'), z0=ZP0, z1=ZP1): st.add(box(x0, x1, y0, y1, z0, z1, mt, r=0.15))
for s_ in (-1, 1):
    a, b = sorted((s_*7.0, s_*16.5)); plane_part(a, b, -2.5, -1.3)
    a, b = sorted((s_*7.0, s_*8.2)); plane_part(a, b, -5.6, -1.3)
    a, b = sorted((s_*6.7, s_*16.8)); plane_part(a, b, -2.8, -1.0, 'M_STBY_PlaneK', ZP0-0.25, ZP0)        # outline
    a, b = sorted((s_*6.7, s_*8.5)); plane_part(a, b, -5.6, -1.0, 'M_STBY_PlaneK', ZP0-0.25, ZP0)
    strip(st, (s_*16.5, -1.9), (s_*16.5, -9.5), 1.2, 8.55, 9.45, 'M_STBY_PlaneK')                 # support arm down ...
    strip(st, (s_*16.5, -9.5), (s_*34.2, -9.5), 1.2, 8.55, 9.45, 'M_STBY_PlaneK')                 # ... and out to the wall
plane_part(-8.2, 8.2, -6.4, -5.4, 'M_STBY_PlaneK')                                                    # centre bar
plane_part(-0.6, 0.6, -5.4, -0.2)                                                                     # stub
st.add(lathe([(ZP0, 1.0), (ZP1, 1.0), (ZP1+0.15, 0.6), (ZP1+0.2, 0.0)], 16, mat='M_STBY_Plane'))      # centre dot
KX, KY = 35.0, -35.0
st.add(lathe([(12.6, 7.3), (13.15, 7.3), (13.35, 7.0), (13.35, 6.5), (12.6, 6.5)], 48, c=(KX, KY), mat='M_STBY_Mask'))   # knob collar
replace_mesh(ADI, body, W); R_['adi_body'] = len(body.v)
# ---- ball (spherical cap, planar UV over the aperture)
RB, ZC, RA = 30.1, -22.1, 24.5
dl = bpy.data.objects['CKPT_StbyADI_Dial']; dmb = MB(); da = Acc(W, dmb); V = []; F = []
NR, NS = 18, 72
for i in range(NR+1):
    r = (RA+0.15)*i/NR
    for k in range(NS if i else 1):
        t = 2*math.pi*k/NS; x, y = r*math.cos(t), r*math.sin(t); V.append((x*mm, y*mm, (ZC+math.sqrt(RB*RB-r*r))*mm))
for k in range(NS): F.append((0, 1+k, 1+(k+1) % NS))
for i in range(1, NR):
    a0, a1 = 1+(i-1)*NS, 1+i*NS
    for k in range(NS): F.append((a0+k, a1+k, a1+(k+1) % NS, a0+(k+1) % NS))
da.add((V, F, ['M_STBY_ADI_Dial']*len(F)), smooth=True)
me = replace_mesh(dl, dmb, W, sharp=0.0); face_up(me)
for p_ in me.polygons: p_.use_smooth = True
uvl = me.uv_layers.new(name='UVMap')
for lp in me.loops:
    co = me.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = (0.5+co.x/(2*RA*mm), 0.5+co.y/(2*RA*mm))
R_['adi_dial'] = (len(me.vertices), len(me.polygons))
# ---- PULL TO CAGE knob (black, white legend)
kn = bpy.data.objects['CKPT_StbyADI_KNOB']; kn.matrix_basis = Matrix.Translation((KX*mm, KY*mm, 0.0))
Wk = W @ T(KX, KY, 0.0); kmb = MB(); ka = Acc(Wk, kmb)
ka.add(prism(C(6.3, 64), 12.8, 23.0, bev=0.9, nb=3, mats=('M_STBY_Knob',)*3), True)
ka.add(prism(C(7.0, 64), 12.8, 14.2, bev=0.4, nb=2, mats=('M_STBY_Knob',)*3), True)
for t_, y_ in (('PULL', 1.85), ('TO', 0.0), ('CAGE', -1.85)): ka.add(text_vfm(t_, 1.25, 0.0, y_, 23.03, 'M_OH_KnobLine', wmax=6.6))
replace_mesh(kn, kmb, Wk); R_['adi_knob'] = len(kmb.v)
# ---- OFF flag (new node, hinge at (30, 20.9) r 36.6 = behind the well wall, plane z 1.0 .. 1.4; built IN VIEW; swung 75 deg it is
#      wholly outside the wall (closest r 34.3 vs wall 33.7), i.e. out of sight)
HX, HY, HZ = 30.0, 20.9, 1.0
fl = bpy.data.objects.get('CKPT_StbyADI_Flag')
if fl is None:
    fl = bpy.data.objects.new('CKPT_StbyADI_Flag', bpy.data.meshes.new('CKPT_StbyADI_Flag'))
    for c_ in ADI.users_collection: c_.objects.link(fl)
    fl.parent = ADI; fl.matrix_parent_inverse = Matrix.Identity(4)
fl.matrix_basis = Matrix.Translation((HX*mm, HY*mm, HZ*mm))
Wf = W @ T(HX, HY, HZ); fmb = MB(); fa = Acc(Wf, fmb)
dvec = Vector((22.0-HX, -2.0-HY)); Lf = dvec.length; ang = math.atan2(dvec.y, dvec.x)
Rf = Matrix.Rotation(ang, 4, 'Z'); fa2 = Acc(Wf @ Rf, fmb)
# narrow flag with a pointed tip (product photo); OFF runs along it, reading from the tip up towards the hinge
flag_loop = [(-1.6, -1.8), (Lf-2.4, -1.8), (Lf, -0.3), (Lf, 0.3), (Lf-2.4, 1.8), (-1.6, 1.8), (-2.4, 1.0), (-2.4, -1.0)]
fa2.add(loft([(flag_loop, 0.0), (flag_loop, 0.4)], True, True, ('M_STBY_Flag',)*3))
fa2.add(lathe([(-0.4, 1.3), (0.8, 1.3), (0.9, 0.0)], 16, mat='M_STBY_PlaneK'))                         # hinge pin boss
txv, txf, txm = text_vfm('OFF', 2.2, 0.0, 0.0, 0.0, 'M_PL_TxtDark', wmax=7.0)
Rt = Matrix.Translation((Lf*0.60*mm, 0.0, 0.43*mm)) @ Matrix.Rotation(math.pi, 4, 'Z')
fa2.add(([tuple(Rt @ Vector(v)) for v in txv], txf, txm))
replace_mesh(fl, fmb, Wf)
for k_, v_ in dict(control='STBY_ADI_FLAG', kind='flag', part='flag', legend='OFF', msfs_node=1,
                   motion='rotation about the hinge (local Z): 75 deg (behind the mask) -> 0 (in view) with L:DO328_STBY_ADI_FLAG 0..100',
                   rest='in view (built pose)', anim_clip='stby_adi_flag', anim_kind='RZ', anim_keys=[75.0, 37.5, 0.0]).items():
    fl[k_] = v_
for k_ in ('reg_dz', 'cr_dz'):
    if k_ in ADI: fl[k_] = ADI[k_]
R_['adi_flag'] = len(fmb.v)
ADI['detail'] = ("standby attitude indicator 1FM = L3 AI-330K (501-1568-10, no inclinometer), 3ATI 83.8 x 84.1 mm, bezel 9 mm chamfers, "
                 "deep well (mask face z -4), ball = spherical cap R 30.1 under a 24.5 mm aperture = gauge render target $STBY_ADI, "
                 "roll scale 10 20 30 60 90, miniature airplane, OFF flag node, PULL TO CAGE knob lower right (stby v3)")
# ===================================================================================================== altimeter / airspeed (WL101AMS1)
ALT = bpy.data.objects['CKPT_StbyAlt']; W = ALT.matrix_world.copy(); body = MB(); st = Acc(W, body)
hx, hy = 85.1/2, 84.8/2
OB = octo(hx, hy, 7.0)
st.add(loft([(octo(hx-0.3, hy-0.3, 11.0), -30.0), (octo(hx-0.3, hy-0.3, 11.0), 11.4)], False, False, ('M_IN_Case',)*3))   # case walls (open: the window!)
st.add(ring_loft([(OB, 11.4), (OB, 12.4), (shrink(OB, 0.35), 12.85), (shrink(OB, 0.8), 13.0), (C(38.6), 13.0), (C(38.6), 11.4)], 'M_STBY_BezelB'))
st.add(ring_loft([(C(38.6), 12.9), (C(38.6), 13.35), (C(38.1), 13.65), (C(36.9), 13.65), (C(36.4), 13.3), (C(36.4), 12.6), (C(37.0), 12.6)], 'M_STBY_Ring'))
st.add(lathe([(12.4, 36.6), (12.5, 36.6), (12.62, 28.0), (12.7, 0.0)], N, mat='M_IN_Glass'))
st.add(ring_loft([(C(36.5), 12.5), (C(36.2), 12.5), (C(36.2), 4.0), (C(37.0), 4.0)], 'M_STBY_Mask'))                         # dial wall
SX, SY = 34.7, 25.6                                                                                    # datum adjuster
# (photo: bright metal boss proud of the bezel, dark recess, slotted screw head)
st.add(lathe([(12.9, 3.0), (13.4, 3.0), (13.55, 2.8), (13.55, 2.3), (13.25, 2.3)], 24, c=(SX, SY), mat='M_GP_Screw'))
st.add(lathe([(13.25, 2.3), (13.25, 0.0)], 24, c=(SX, SY), mat='M_STBY_Mask'))
st.add(lathe([(13.25, 1.8), (13.45, 1.8), (13.6, 1.4), (13.65, 0.0)], 24, c=(SX, SY), mat='M_GP_Screw'))
strip(st, (SX-1.9, SY+0.5), (SX+1.9, SY-0.5), 0.45, 13.6, 13.7, 'M_STBY_Mask')
for sx_, sy_ in ((-25.0, -15.1), (23.2, -15.1)):                                                       # dial screws (photo)
    st.add(lathe([(4.2, 0.95), (4.4, 0.95), (4.55, 0.6), (4.6, 0.0)], 12, c=(sx_, sy_), mat='M_IN_Case'))
# BARO knob (the author 2026-10-20: 'The new knob extends into the bezel of the altimeter' + product photo): on the bezel's lower-left
# corner OUTSIDE the raised window ring - centre r 45.4 at -129 deg (photo direction), knob edge 0.6 mm clear of the ring (r 38.6)
BX, BY = 45.4*math.cos(math.radians(-129.0)), 45.4*math.sin(math.radians(-129.0))          # (-28.57, -35.28)
st.add(lathe([(12.8, 6.6), (13.2, 6.6), (13.3, 6.4), (13.3, 5.6), (12.8, 5.6)], 48, c=(BX, BY), mat='M_STBY_Mask'))   # thin base washer
replace_mesh(ALT, body, W); R_['alt_body'] = len(body.v)
WR = 36.0
dl = bpy.data.objects['CKPT_StbyAlt_Dial']; dmb = MB(); da = Acc(W, dmb)
tri_fan_disc(da, C(WR, 72), 4.2, 'M_STBY_ALT_Dial')
me = replace_mesh(dl, dmb, W, sharp=0.0); face_up(me)
uvl = me.uv_layers.new(name='UVMap')
for lp in me.loops:
    co = me.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = (0.5+co.x/(2*WR*mm), 0.5+co.y/(2*WR*mm))
kn = bpy.data.objects['CKPT_StbyAlt_KNOB']; kn.matrix_basis = Matrix.Translation((BX*mm, BY*mm, 0.0))
Wk = W @ T(BX, BY, 0.0); kmb = MB(); ka = Acc(Wk, kmb)
# photo: 12.4 mm scalloped knob - 8 broad rounded lobes with concave flutes between them, flat end face with a large engraved BARO
def scallop(r0, nfl, dep, n=160):
    return [((r0-dep*((1-math.cos(nfl*t))/2)**2)*math.cos(t), (r0-dep*((1-math.cos(nfl*t))/2)**2)*math.sin(t))
            for t in (2*math.pi*k/n for k in range(n))]
ka.add(prism(scallop(6.2, 8, 1.3), 12.8, 25.0, bev=0.6, nb=2, mats=('M_STBY_Knob',)*3), True)
ka.add(text_vfm('BARO', 2.5, 0.0, 0.0, 25.03, 'M_OH_KnobLine', wmax=7.6))
replace_mesh(kn, kmb, Wk)
ALT['detail'] = ("standby altimeter / airspeed indicator 1FB = Smiths WL101AMS1, 3ATI 85.1 x 84.8 mm, bezel 7 mm chamfers, raised window "
                 "ring, dial r 36 = gauge render target $STBY_ALT, datum adjuster upper right, BARO knob lower left (stby v3)")
R_['ok'] = True
RESULT = R_
