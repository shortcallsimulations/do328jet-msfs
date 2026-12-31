# DO328JET - sim aids + control columns / yokes (v3, 2026-10-09 yoke pass).  Pipeline step 14i (after build_pedestal.py; re-run after build_cockpit.py).
# v3 (the author: "really nail the shape of the yoke ... as true to life as possible.  Trim switches need to be modeled and functional and so
#     does the autopilot disconnect switch.  I'd like the TCS switch to be there as well ... I'd also like the yoke to be animated now"):
#   * WHEEL from tools/yoke/yoke_mesh.npz (tools/yoke/yoke_gen.py): outline = TMJ 27 Fig. 21 vector art (600 dpi), 323 mm wide (both
#     photos agree within ~2 %); round tubes (Poisson inflation), flat shield pad on a plateau, hub = rounded casting running forward into
#     a 72 mm bearing boss, flattened outboard head (switch face), inboard knob with its chin notch.  Depth ESTIMATED from the photos
#     ('ultra high qualiry cockpit.jpg', the author's night photo, the blue-cockpit photos).  Decimated here to ~16k triangles.
#   * TILT: the wheel leans back 14 deg (top forward, roll axis aft-and-up) - both photos show the pad almost face-on from above
#     (v2 had 10 deg the other way).  HUB (roll axis at the wheel mid-plane) BL +-0.436, STA 3.460, WL 2.508: fitted to 8 switch / pad
#     points of both yokes in 'ultra high qualiry cockpit.jpg' (solved camera tools/uhq camA4, k1 applied; rms 8 px at half res) -
#     v2 BL 0.448 / WL 2.530.  Outline check: tools/yoke/yoke_mask_render.py + yoke_overlay.py.
#   * SWITCHES (TMJ 27 Fig. 21, photos; Autoflight 'EXTERNAL SWITCHES'): outboard head aft face = pitch-trim double rocker (both rockers
#     move together, top half = ND, bottom = NU - INFERRED), AP DISC (blue ring, red button), ribbed PTT rocker (static); TCS button on
#     the FORWARD face of the outboard head ('at the rear of each control wheel' - position INFERRED); inboard knob push button (static,
#     function not documented).  Animated nodes + invisible click boxes (make_cfg yoke_components, gauges YokeLogic.ts).
#   * COLUMN rebuilt per TMJ 27 Fig. 17: square column (80 x 90 mm, r 14) with a separate elbow cover bending aft 76 deg (bend radius 70 mm)
#     into a round collar round the wheel's bearing boss; the column moves 65 mm forward (STA 3.325) so the elbow reaches the hub.
#   * ANIMATION: CKPT_Column_<s> pitch about the floor pivot (clip yoke_pitch_<s>, RX -10 deg aft .. +10 deg fwd - ESTIMATED; the boot
#     gets a wider top and the column a clamp flange over it), CKPT_Yoke_<s> roll about its local Y = roll axis (clip yoke_roll_<s>,
#     RY +-70 deg - INFERRED, no data); switch clips below.  Full aft + more than ~50 deg roll touches the (empty) seat cushion front.
# v2 (2026-10-07): column at BL +-0.448 (photo solve), photo-estimated yoke.  v1 (v0.22): column node hidden by L:XMLVAR_YokeHidden1 / 2,
# floor boot = click spot.
# OBJECTS: CKPT_Column_<L|R> (node; origin = pitch pivot below the floor, world-aligned), child CKPT_Yoke_<L|R> (node; origin on the
#          roll axis at the wheel mid-plane, local X = +BL, Y = roll axis aft-up, Z = up-forward), its children CKPT_YK_TRIM_<s> (rocker
#          pair, RX), CKPT_YK_APDISC_<s> / CKPT_YK_TCS_<s> (buttons, LZ), click boxes CKPT_YK_*_Click_<s>; CKPT_ColumnBoot_<L|R> (node, click)
import bpy, math, json
import numpy as np
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
PALETTE.update({'M_CkBoot': (0.035, 0.035, 0.04, 1), 'M_CkYoke': (0.14, 0.23, 0.48, 1), 'M_CkYokePad': (0.11, 0.18, 0.39, 1),
                'M_CkLever': (0.12, 0.12, 0.13, 1), 'M_YK_Black': (0.025, 0.025, 0.03, 1), 'M_YK_Rocker': (0.07, 0.07, 0.075, 1),
                'M_YK_BtnRed': (0.62, 0.05, 0.04, 1), 'M_YK_BtnBlue': (0.06, 0.16, 0.55, 1), 'M_YK_Screw': (0.42, 0.42, 0.44, 1),
                'M_YK_KnobBtn': (0.30, 0.31, 0.33, 1), 'M_OH_Click': (1.0, 0.0, 1.0, 0.0)})
C_CK = bpy.data.collections["INT_Cockpit"]
FL = KG['FLOOR_WL']; CO = KG['COL']
COL_X2 = 0.436                                    # v3: hub BL from the 'ultra high qualiry cockpit.jpg' camera (tools/uhq camA4: 8 switch / pad
                                                  # points, both yokes, distortion k1 included) - v2 0.448 ('blue' photo, +-0.43..0.46)
HUB = (3.460, 2.508)                              # v3: STA kept, WL from the same fit (v2 / ckpt_geom COL hub 2.530)
TILT = 14.0                                       # v3: wheel leans back (roll axis aft and up)
YK_DEC = 16000                                    # wheel triangles after decimation
COLW, COLD, COLR = 0.080, 0.090, 0.014            # column section (lateral, fore-aft, corner r) - Fig. 17 / photos, ESTIMATED
RE = 0.070                                        # elbow bend radius (centre line)
BOSS_FRONT, COLLAR_L, COLLAR_R = 0.072, 0.013, 0.041   # boss front face fwd of the mid-plane, collar length / radius
PITCH = (-10.0, 0.0, 10.0)                        # column deg at frames 0 / 50 / 100 (full aft / neutral / full fwd) - ESTIMATED
                                                  # (hub +-95 mm; full aft + roll > 50 deg touches the empty seat cushion front, where
                                                  # the pilot's thighs are)
ROLL = (70.0, 0.0, -70.0)                         # wheel deg at frames 0 / 50 / 100 (full left / neutral / full right) - INFERRED
YK = json.load(open(SCR+r"\tools\yoke\yoke_parts.json")); YA = YK['anchors']
EX_ = Vector((1, 0, 0))
mm_ = 0.001

def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
def xf(VFM, M):
    V, F, Mt = VFM; return [tuple(M @ Vector(v)) for v in V], F, list(Mt)
def frame(o_mm, e1, e2, e3):
    M = Matrix((e1, e2, e3)).transposed().to_4x4(); M.translation = Vector(o_mm)*mm_; return M
def swap_yz(VFM):
    """prism / lathe geometry (extruded along z) -> object coords with the extrusion along Y (faces fixed by recalc_face_normals)"""
    V, F, Mt = VFM; return [(x, z, y) for (x, y, z) in V], F, Mt

# ------------------------------------------------------------------ wheel body (generated surface, decimated)
def wheel_body(sg):
    d = np.load(SCR+r"\tools\yoke\yoke_mesh.npz"); V = d['v'].astype(np.float64)*1e-5; F = d['f'].astype(np.int64)
    if sg < 0: V[:, 0] *= -1.0; F = F[:, ::-1]
    me = bpy.data.meshes.new('_YK_TMP'); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    ob = bpy.data.objects.new('_YK_TMP', me); C_CK.objects.link(ob)
    md = ob.modifiers.new('dec', 'DECIMATE'); md.decimate_type = 'COLLAPSE'; md.ratio = YK_DEC/len(F); md.use_collapse_triangulate = True
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); m2 = ev.to_mesh()
    Vd = [tuple(v.co) for v in m2.vertices]; Fd = [tuple(p.vertices) for p in m2.polygons]
    ev.to_mesh_clear(); bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
    return Vd, Fd

# ------------------------------------------------------------------ switch parts
def anchor(name, sg):
    a = YA[name]; n = Vector(a['n']); n.x *= sg
    return Vector((sg*a['x'], a['y'], a['z'])), n.normalized()
def block_frame(sg):
    """pitch-trim block frame in yoke-local mm: e1 = rocker pivot axis (in-plane, 'horizontal'), e2 = face normal (aft), e3 = block up"""
    c, n = anchor('trim_block', sg); ex = YA['trim_block']['ex']
    up = Vector((-sg*ex[2], 0.0, ex[0]))                                 # in-plane up of the block (tilted inboard at the top)
    e1 = n.cross(up).normalized(); e3 = e1.cross(n).normalized()
    return c, e1, n, e3
def btn_frame(c, n):
    """button frame: local Z = outward normal"""
    e3 = n.normalized(); e1 = Vector((0, 0, 1)).cross(e3); e1 = e1.normalized() if e1.length > 1e-6 else Vector((1, 0, 0))
    e2 = e3.cross(e1); return e1, e2, e3

def trim_static(sg):
    """base plate, screw bosses and screws (yoke-local metres)"""
    c, e1, e2, e3 = block_frame(sg); B = frame(c, e1, e3, e2)          # prism (x, y, z) -> (u e1 + v e3 + w e2): reflection, recalc fixes
    G = [prism(rr_loop(16.5, 16.5, 3.0, 3), -7.0, 4.0, bev=1.0, nb=2, mats=('M_YK_Black',)*3)]
    for v in (19.0, -19.0):
        G.append(prism(circ(6.0, 20, c=(-1.5, v)), -7.0, 3.4, bev=0.8, nb=2, mats=('M_YK_Black',)*3))
        G.append(lathe([(3.0, 0.0), (3.0, 2.5), (4.1, 2.5), (4.6, 2.0), (4.75, 1.2), (4.75, 0.0)], n=16, c=(-1.5, v), mat='M_YK_Screw'))
        G.append(box(-1.5-2.0, -1.5+2.0, v-0.3, v+0.3, 4.55, 4.85, 'M_YK_Black'))                     # screw slot (dark line)
    return [xf(g, B) for g in G]
def trim_rocker(sg):
    """the two rocker keys in the node frame (X = pivot axis e1, Y = face normal, Z = block up), pivot on the base top (w = 4 mm)"""
    G = []
    for u0 in (-7.0, 7.0):
        prof = [(-13.0, 0.0), (13.0, 0.0), (13.0, 3.7), (0.0, 2.2), (-13.0, 3.7)]                    # (v, w above the pivot): thumb 'V'
        V, F, Mt = prism(prof, u0-5.6, u0+5.6, bev=0.5, nb=1, mats=('M_YK_Rocker',)*3)
        G.append(([(z, y, x) for (x, y, z) in V], F, Mt))                                          # (v, w, u) -> (u, w, v)
        for v in (-11.0, -8.0, -5.0, 5.0, 8.0, 11.0):                                              # grip ribs across each half
            w = 2.2+1.5*abs(v)/13.0
            V, F, Mt = box(u0-5.0, u0+5.0, v-0.45, v+0.45, 0.0, 0.6, 'M_YK_Black')
            G.append(([(x, z+w*mm_-0.15*mm_, y) for (x, y, z) in V], F, Mt))
    return G
def ap_disc(sg):
    c, n = anchor('ap_disc', sg); e1, e2, e3 = btn_frame(c, n); B = frame(c, e1, e2, e3)
    ring = lathe([(-2.0, 0.0), (-2.0, 5.8), (1.6, 5.6), (2.1, 5.0), (2.1, 4.1), (1.6, 3.6), (1.6, 0.0)], n=24, mat='M_YK_BtnBlue')
    btn = lathe([(0.2, 0.0), (0.2, 3.3), (2.9, 3.3), (3.5, 2.9), (3.7, 2.0), (3.75, 0.0)], n=20, mat='M_YK_BtnRed')
    return [xf(ring, B)], btn, B
def tcs(sg):
    c, n = anchor('tcs', sg); e1, e2, e3 = btn_frame(c, n); B = frame(c, e1, e2, e3)
    ring = lathe([(-2.0, 0.0), (-2.0, 7.2), (1.2, 7.0), (1.8, 6.4), (1.8, 5.4), (1.2, 4.8), (1.2, 0.0)], n=24, mat='M_YK_Black')
    btn = lathe([(0.2, 0.0), (0.2, 4.4), (2.6, 4.4), (3.3, 4.0), (3.5, 3.0), (3.55, 0.0)], n=20, mat='M_YK_Rocker')
    return [xf(ring, B)], btn, B
def ptt(sg):
    """ribbed oval PTT rocker in a black bezel (static)"""
    c, n = anchor('ptt', sg); a = math.radians(YA['ptt']['rot_deg'])
    maj = Vector((-sg*math.cos(a), 0.0, math.sin(a))); e3 = n
    e1 = (maj-maj.dot(e3)*e3).normalized(); e2 = e3.cross(e1); B = frame(c, e1, e2, e3)
    G = [prism(ell(10.8, 8.9, 32), -1.5, 1.4, bev=0.6, nb=2, mats=('M_YK_Black',)*3)]
    rings = []
    for z, s in ((0.8, 1.0), (2.6, 0.97), (3.5, 0.86), (3.9, 0.66), (4.0, 0.3)):
        rings.append((ell(9.2*s, 7.2*s, 32), z))
    G.append(loft(rings, True, True, ('M_YK_Rocker',)*3))
    for k in range(-3, 4):                                                                          # ribs across the major axis
        x = 2.4*k; h = 7.2*math.sqrt(max(0.0, 1-(x/9.2)**2))*0.92
        if h < 1.0: continue
        zt = 3.9 - 1.6*(abs(x)/9.2)**2
        G.append(box(x-0.45, x+0.45, -h, h, zt-0.6, zt+0.35, 'M_YK_Black'))
    return [xf(g, B) for g in G]
def knob_btn(sg):
    c, n = anchor('knob_btn', sg); e1, e2, e3 = btn_frame(c, n); B = frame(c, e1, e2, e3)
    G = [lathe([(-2.0, 0.0), (-2.0, 8.6), (1.0, 8.6), (1.6, 8.0), (1.6, 0.0)], n=28, mat='M_YK_Black'),
         lathe([(1.0, 0.0), (1.0, 7.2), (2.3, 7.0), (2.8, 6.2), (3.0, 4.5), (3.05, 0.0)], n=28, mat='M_YK_KnobBtn')]
    return [xf(g, B) for g in G]
def pad_plate(sg):
    P = [(sg*x, z) for x, z in YK['pad']]
    if sum(P[i][0]*P[(i+1) % len(P)][1]-P[(i+1) % len(P)][0]*P[i][1] for i in range(len(P))) < 0: P = P[::-1]
    P = resample(P, 96)
    V, F, Mt = prism(P, YK['pad_y']-0.8, YK['pad_y']+0.9, bev=0.6, nb=2, mats=('M_CkYokePad',)*3)
    return [(x, z, y) for (x, y, z) in V], F, Mt                                                  # (x, z_plane, y_depth) -> (x, y, z)
def click_box(c_mm, e1, e2, e3, h_mm):
    B = frame(c_mm, e1, e2, e3); v, f = rbox(Vector((0, 0, 0)), tuple(x*mm_ for x in h_mm), r=0.5*mm_, seg=1)
    return xf((v, f, ['M_OH_Click']*len(f)), B)

def node(name, VFMs, Mw, parent, props, smooth=True, sharp=40):
    mb = MB()
    for V, F, Mt in VFMs: mb.add(V, F, Mt, smooth=smooth)
    ob = mb.build(name, C_CK, sharp=sharp); ob.matrix_world = Mw
    ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
    for k, v in props.items(): ob[k] = v
    return ob

# ------------------------------------------------------------------ geometry of the column (world)
t_ = math.radians(TILT); AX = Vector((0, math.cos(t_), math.sin(t_))); UPW = Vector((0, -math.sin(t_), math.cos(t_)))
PHI = math.radians(90.0-TILT)
hy, hz = HUB
E_ = Vector((0, hy, hz))-(BOSS_FRONT+COLLAR_L-0.001)*AX                       # elbow exit (collar start)
SC = E_.y-RE*(1-math.cos(PHI)); ZT = E_.z-RE*math.sin(PHI)                       # column centre STA, top of the straight part
def col_section(f):
    """rounded-rect section morphing towards a near-round end (f 0..1): (half lateral, half depth, corner r) mm"""
    hx = COLW*500+f*(-COLW*500+40.0); hd = COLD*500+f*(40.0-COLD*500); r = COLR*1000+f*(36.0-COLR*1000)
    return rr_loop(hx, hd, r, 4)

out = {}
for s, tag in ((1, 'L'), (-1, 'R')):
    for n_ in ("CKPT_Yoke_"+tag, "CKPT_Column_"+tag, "CKPT_ColumnBoot_"+tag): kill(n_)
    xc = s*COL_X2
    # ---- column: straight part + elbow cover + collar (world)
    mb = MB()
    rbm_v, rbm_f = rbox(Vector((xc, SC, FL+0.008)), (0.065, 0.085, 0.010), r=0.004, seg=1); mb.add(rbm_v, rbm_f, 'M_CkLever', smooth=False)
    lp = rr_loop(COLW*500, COLD*500, COLR*1000, 4)
    V, F, Mt = loft([(lp, 0.0), (lp, (ZT-FL+0.020)*1000)], True, True, ('M_CkYoke', 'M_CkYoke', 'M_CkYoke'))
    mb.add([(x+xc, y+SC, z+FL) for (x, y, z) in V], F, Mt, smooth=False)
    # v0.61: no boot clamp flange on the column any more (the author: 'there's an extra section of rubber above the boot' - _register.py
    # stretched it 115 mm up with the column and floor_raise.py lifted only the boot, so it floated 40 mm above the boot; _boot61.py
    # removes it from the current model)
    # elbow cover: 1.5 mm proud of the column, starts 50 mm below the bend (seam), sweeps PHI, ends round
    rings = []; NS = 14
    for k in range(-2, NS+1):
        if k < 0: f = 0.0; C = Vector((xc, SC, ZT+k*0.025)); nrm = Vector((0, 1, 0))
        else:
            a = PHI*k/NS; f = k/NS
            C = Vector((xc, SC+RE*(1-math.cos(a)), ZT+RE*math.sin(a))); nrm = Vector((0, math.cos(a), -math.sin(a)))
        loop = offset(col_section(f), 1.5)
        rings.append([tuple(C+Vector((x*mm_, 0, 0))+nrm*(y*mm_)) for (x, y) in loop])
    n = len(rings[0]); V = [p for r_ in rings for p in r_]
    F = [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for i in range(len(rings)-1) for k in range(n)]
    F.append(tuple(reversed(range(n)))); F.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    mb.add(V, F, 'M_CkYoke', smooth=True)
    # collar ring round the bearing boss (static, part of the column)
    H = Vector((xc, hy, hz)); c0 = H-(BOSS_FRONT+COLLAR_L)*AX; c1 = H-(BOSS_FRONT-0.001)*AX
    v_, f_ = cylinder(c0-0.004*AX, c1, COLLAR_R, n=40); mb.add(v_, f_, 'M_CkYoke', smooth=True)
    v_, f_ = cylinder(c1-0.003*AX, c1+0.0005*AX, COLLAR_R+0.0012, n=40); mb.add(v_, f_, 'M_CkLever', smooth=True)  # dark trim band
    col = mb.build("CKPT_Column_"+tag, C_CK, origin=(xc, SC, FL-0.04), sharp=40)
    col["detail"] = ("Control column v3 (TMJ 27 Fig. 17): 80 x 90 mm column, elbow cover bending aft %.0f deg (r 70 mm) into a round collar "
                     "round the wheel's bearing boss; STA %.3f (v2 3.390 - moved forward so the elbow reaches the hub); origin = pitch pivot "
                     "below the floor (INFERRED); clip yoke_pitch_%s RX %+.0f / %+.0f deg (ESTIMATED)" % (90-TILT, SC, tag.lower(), PITCH[0], PITCH[2]))
    col["msfs_node"] = 1; col["yoke_hide"] = "L:XMLVAR_YokeHidden%d" % (1 if tag == 'L' else 2)
    col["anim_clip"] = "yoke_pitch_"+tag.lower(); col["anim_kind"] = "RX"; col["anim_keys"] = list(PITCH)
    # ---- wheel (local frame: X = +BL, Y = roll axis aft-up, Z = up-forward)
    M = Matrix((EX_, AX, UPW)).transposed().to_4x4(); M.translation = H
    ym = MB()
    Vw, Fw = wheel_body(s); ym.add(Vw, Fw, 'M_CkYoke', smooth=True)
    for g in [pad_plate(s)]+trim_static(s)+ptt(s)+knob_btn(s): ym.add(*g, smooth=True)
    ap_ring, ap_btn, ap_B = ap_disc(s); tc_ring, tc_btn, tc_B = tcs(s)
    for g in ap_ring+tc_ring: ym.add(*g, smooth=True)
    yo = ym.build("CKPT_Yoke_"+tag, C_CK, sharp=48); yo.matrix_world = M
    yo.parent = col; yo.matrix_parent_inverse = col.matrix_world.inverted()
    yo["detail"] = ("Yoke v3 (TMJ 27 Fig. 21 outline at 600 dpi, 323 mm wide; depth from the photos, ESTIMATED): round tubes, shield pad on a "
                    "plateau, hub casting into a 72 mm bearing boss, outboard head with the pitch-trim double rocker, AP DISC, PTT; TCS on "
                    "the forward face (INFERRED position); inboard knob button (static); leans back %.0f deg; roll about local Y, clip "
                    "yoke_roll_%s +-%.0f deg (INFERRED)" % (TILT, tag.lower(), ROLL[0]))
    yo["msfs_node"] = 1; yo["anim_clip"] = "yoke_roll_"+tag.lower(); yo["anim_kind"] = "RY"; yo["anim_keys"] = list(ROLL)
    # ---- switch nodes (children of the yoke)
    c, e1, e2, e3 = block_frame(s)
    Mr = M @ frame(c+e2*4.0, e1, e2, e3)
    rk = node("CKPT_YK_TRIM_"+tag, trim_rocker(s), Mr, yo, {"msfs_node": 1, "anim_clip": "yk_trim_"+tag.lower(), "anim_kind": "RX",
              "anim_keys": [-8.0, 0.0, 8.0], "detail": "Pitch-trim double rocker (both keys together): frame 0 NU (bottom in), 50 off, 100 ND (top in)"})
    Ma = M @ ap_B
    node("CKPT_YK_APDISC_"+tag, [ap_btn], Ma, yo, {"msfs_node": 1, "anim_clip": "yk_apdisc_"+tag.lower(), "anim_kind": "LZ",
         "anim_keys": [0.0, -0.0008, -0.0016], "detail": "AP DISC push button (red, blue ring)"})
    Mt_ = M @ tc_B
    node("CKPT_YK_TCS_"+tag, [tc_btn], Mt_, yo, {"msfs_node": 1, "anim_clip": "yk_tcs_"+tag.lower(), "anim_kind": "LZ",
         "anim_keys": [0.0, -0.001, -0.002], "detail": "TCS push button on the forward face of the outboard head (position INFERRED)"})
    # click boxes (yoke-local mm frames, invisible)
    cl = {}
    for nm, cc, hh in (('TRIM_ND', c+e2*6.0+e3*7.0, (17.0, 7.0, 7.5)), ('TRIM_NU', c+e2*6.0-e3*7.0, (17.0, 7.0, 7.5))):
        cl[nm] = node("CKPT_YK_%s_Click_%s" % (nm, tag), [click_box(cc, e1, e2, e3, hh)], M, yo, {"msfs_node": 1}, smooth=False)
    ca, na = anchor('ap_disc', s); b1, b2, b3 = btn_frame(ca, na)
    node("CKPT_YK_APDISC_Click_"+tag, [click_box(ca+b3*2.0, b1, b2, b3, (7.5, 7.5, 5.0))], M, yo, {"msfs_node": 1}, smooth=False)
    ct, nt = anchor('tcs', s); b1, b2, b3 = btn_frame(ct, nt)
    node("CKPT_YK_TCS_Click_"+tag, [click_box(ct+b3*3.0, b1, b2, b3, (11.0, 11.0, 7.0))], M, yo, {"msfs_node": 1}, smooth=False)
    # ---- floor boot (v1 shape) at the new column position
    W = Matrix.Translation((xc, SC, FL)); mb = MB(); a = Acc(W, mb); rings = []
    hx0, hy0, hx1, hy1, Hb = 75.0, 92.5, COLW*500+8.0, COLD*500+24.0, 70.0      # v3: top opening +-24 mm fore-aft (pitch travel)
    for k in range(8):
        f = k/7.0; hx = hx0+(hx1-hx0)*f; hy_ = hy0+(hy1-hy0)*f; z = Hb*f
        if 0 < k < 7 and k % 2 == 1: hx += 4.0; hy_ += 4.0
        rings.append((rr_loop(hx, hy_, min(18.0, hx*0.4), 4), z))
    rings.insert(0, (rr_loop(hx0+3.0, hy0+3.0, 20.0, 4), 0.0)); rings.insert(0, (rr_loop(hx0+3.0, hy0+3.0, 20.0, 4), -2.0))
    a.add(loft(rings, True, True, ('M_CkBoot',)*3), True)
    a.add(prism(rr_loop(hx1+1.5, hy1+1.5, 6.0, 3), Hb-1.0, Hb+6.0, bev=1.0, nb=2, mats=('M_CkLever',)*3), True)   # collar
    ob = mb.build("CKPT_ColumnBoot_"+tag, C_CK, frame=W, sharp=40)
    ob["msfs_node"] = 1; ob["control"] = "YOKE_HIDE_"+tag
    ob["detail"] = ("Rubber floor boot round the %s control column foot (150 x 185 mm, 70 mm high, three folds - ESTIMATED); click spot that "
                    "hides / shows the column + yoke (L:XMLVAR_YokeHidden%d, make_cfg yoke_components)" % ('captain' if tag == 'L' else 'F/O', 1 if tag == 'L' else 2))
    yv = [yo.matrix_world @ v.co for v in yo.data.vertices]
    out[tag] = {'column': col.name, 'yoke': yo.name, 'boot': ob.name, 'yoke_tris': sum(len(p.vertices)-2 for p in yo.data.polygons),
                'yoke_bbox': [[round(min(p[i] for p in yv), 3), round(max(p[i] for p in yv), 3)] for i in range(3)],
                'col_sta': round(SC, 4), 'col_top': round(ZT, 4), 'children': sorted(ch.name for ch in yo.children)}
result = out
