# DO328JET - MAIN INSTRUMENT PANEL v2 (cockpit detail pass 3, 2026-10-07).  Pipeline step 14f (after build_glare.py).
# v4.1 (2026-10-19): DU FREEZE - the unwrapped DU parts (texture set 'DU') keep their UV_TEX through a rebuild (section 2 end).
# v4.2 (2026-10-19): ... and their textured material M_DU_Bezel_TX (when present).
# v4.0 (2026-10-16, the author: 'the screen is a separate unit from the 7 buttons and knob ... highest detail possible'): section 2's DU-870
#   bezels come from build_du.py (display unit + separate key strip with sloped tick ledge, fins, smaller keys, knob collar, two
#   cross-head screws sunk in side notches; PFDs: blank strip).  Outline, aperture, node names, CRT faceplates and glasses unchanged.
# v3.8 (2026-10-12, v0.60; the author's sim test: 'theres some clipping going on near the panel'): the wings, their fairings and the
#   side-console forward sections are fitted to the lining WHERE THEY WILL SIT - the panel group is built in the panel frame and lifted
#   reg_dz by _register.py, the lining is airframe.  v2.5-3.7 fitted them at build height, so after the lift each wing's outboard end
#   stood 3-5 cm through the lining and up to 1 cm out of the skin (visible from outside), and liner_earcut's v0.59 wing press / cut
#   chewed the lining into shards.  Outer edge now 3 mm INTO the lining (mainpanel_geom WING clear -0.003, was 10 mm short), the slab's
#   back edge follows the lining too (it narrows forward), so the wing face meets the wall with no gap and nothing reaches the skin.
# v3.6 (2026-10-11, texture plan phase 1, item B + LBS / KG): cabin-pressure placard and RADIO CALL re-measured on the front photo
#   (white border / outline style; RADIO CALL under the cabin plate with a registration label + decal quad CKPT_RadioCallReg_<s>
#   for the sim's registration); FUEL placard second line split into CKPT_FuelUnits_LBS / _KG (L:DO328_UNITS_KG)
# v3.5 (2026-10-11, v0.57b; the author: 'move the placard closer to the screen and enlarge / bold it slightly'): SPEED LIMITATIONS lettering
#   x SPEED_LIM_K, 0.70 mm outline, emboldened text (legend_lib emb), moved inboard / down (mainpanel_geom WING_ITEMS) - front photo.
# v3.4 (2026-10-11, v0.57): with v7 the soffit runs on outboard over the panel shoulder / wing top to the glareshield hook (SOFFIT u_end_v7).
# v3.3 (2026-10-11, v0.57 glareshield v7): soffit rear edge / flood housings from the v7 face's lower edge (lip_at; the v7 body is
#   closed underneath down to the deck front, which 'lowest vertex' picked) - build in the PANEL frame (_register.py undo first).
# v3.2 (2026-10-11, v0.53 gear / hydraulics pass): NWS switch-light live (mainpanel_geom SWL_LIVE: cap node CKPT_MP_NWS_Cap, clip mp_nws,
#   legends NWS / OFF white per F-LG p8, lit twins _Cap_LegU_Lit <- L:DO328_LT_NWS, _Cap_LegL_Lit <- L:DO328_LT_NWS_OFF).
# v3.1 (2026-10-10, the author: AIRFLOW / mic face 'flush with the panel'): face in the panel plane.
# v3.0 (final panel pass, 2026-10-09; the author's wide blue cockpit photo + the tan / Spokesman close-ups): panel top down to the red warning
#   strip's top with a glareshield soffit over it (1c, GS_UnderLights rebuilt on it), wing outline re-measured (top edge, concave outer arc),
#   AIRFLOW + hand-mic bay in one face under each wing as the side console's forward face (1b, CKPT_WingLower_<s>; the ConsoleFwdUnit boxes
#   are gone), PFDs without keys / knob, DU screen aperture re-measured, charcoal DU bezels.  Re-run build_wsframe.py (14j) after this.
# v2.9 (traffic + weather build, 2026-10-09): TCAS ALRT L / R switch-lights live (mainpanel_geom SWL_LIVE: cap nodes
#   CKPT_MP_TCAS_ALRT_<L|R>_Cap, clips mp_tcas_alrt_<l|r>, lit twins _Cap_LegU_Lit / _Cap_LegL_Lit <- L:DO328_LT_TCAS_ALRT).
# v2.8 (cockpit pass, 2026-10-08, the author: 'We also need to get the annunciator panel and flap over speed light working'):
#   * RWP per TMJ 31 Fig. 42: 9 cells, the 7 middle ones split into upper / lower lenses = 15 warnings + 1 spare; dead-front legends
#     (dark smoked lens, lettering barely visible unlit) and lit twins CKPT_RWP_<key>_Lit (red lettering + dim red lens glow,
#     M_OH_LitR / M_OH_LitRg) shown while L:DO328_RWP_<key> = 1 (CasLogic.ts: sensor condition or lamp test, RWP powered)
#   * switch-lights: lettered dead-front legends (overhead style) instead of tinted plates; FLAPS OVR live = cap node CKPT_MP_FLAPS_OVR_Cap
#     (clip mp_flaps_ovr, click = L:DO328_GPWS_FLAP_OVRD toggle) with lit twins _Cap_LegU_Lit / _Cap_LegL_Lit (L:DO328_LT_FLAPS_OVR)
#   * TO/GA hidden button: click spot CKPT_SlipInd_<L|R>_Click over the whole slip-indicator housing (was the 6 mm ball)
# v2.7 (v0.25c bug report, 2026-10-08, the author: 'PFDs are missing analog turn coordinator ball above them'): slip indicators over the
# PFDs (section 2b, ball nodes CKPT_SlipInd_<L|R>_Ball, clips slip_ball_<l|r>).
# v2.5 (the author: 'on either side of the PFD we have the panel angle inwards ... it's one flat panel'): the wings are in the centre-panel
# plane (v2-2.4: 30 deg aft), wing furniture re-measured on the flat UHQ rectification; the side consoles now run forward to the panel
# (CKPT_ConsoleFwd_L/R) with an AIRFLOW unit under each wing (CKPT_ConsoleFwdUnit_L/R, replaces the LH-only v2 unit of build_cockpit2).
# v2.3 (v0.21 bug report, 2026-10-07): every unit flush with the panel (DU bezels 1.5 mm proud in holes cut in CKPT_Panel, standby cases
# sunk 11.5 mm into holes, CD-850 / RWP / gear panel 1.5-3 mm proud); landing-gear panel per TMJ Fig. 78 (UNLK + green DOWN lights as
# dark lenses with lit twins, DN LCK REL slide in its slot, lever = export node with clip gear_lever, in-handle lamp lit twin, TEST);
# SPEED LIMITATIONS placard lettered (photo + TCDS EASA.A.096 MOD 10 values); eyeball vents instead of the red lenses; CD-850 LCD =
# gauge screen $CDH with cover glass, keys / TUNE knobs = export nodes.
# the author: "run another detail pass on the glareshield and main panel. I uploaded a very high definition picture of the cockpit ...
# Since you know the dimensions of the screens and crono please try to make it as accurate as possible" + "Also added a document
# from the radio manufacturer that includes data on that radio tuning unit above the landing gear lever" + the DU-870 listing
# ("6.5 x 9 x 14 in").  Scale / sources / measurements: mainpanel_geom.py (K = 0.8895; the v1 panel was 12 % too big).
# Replaces the v1 objects CKPT_Panel, CKPT_PanelWing_L/R, CKPT_DU_<n>_Bezel/_Screen/_Glass, CKPT_PanelInstruments, CKPT_GearLever.
# OBJECTS (collection INT_Cockpit / INT_MainPanel).  Frames: X = towards the F/O (image right), Y = up the face, Z = out of the face.
#   CKPT_Panel, CKPT_PanelWing_L/R     centre panel (crease at |BL| 0.5745) + wings in the same plane (v2.5) trimmed 10 mm off the lining
#   CKPT_ConsoleFwd_L/R                v2.5: side-console forward ends (panel face to STA 3.325, console section, lining colour)
#   CKPT_ConsoleFwdUnit_L/R            v2.5: AIRFLOW unit under each wing (lever slot + tab, label, black knob) - static
#   CKPT_DU_<n>_Bezel                  DU-870 bezel 172.9 x 229.3 mm: front frame, screen aperture + reveal + black mask, key strip,
#                                      'Honeywell', photocell, screw; children _KEY0.._KEY5 (push -Z 1.5 mm, _Leg legend nodes),
#                                      _KNOB (rotation_euler.z), _Ticks (lit tick marks)
#   CKPT_DU_<n>_Screen / _Glass        CRT faceplate (render target, UV 0-1 over 150 x 171 mm, 8:7) and cover glass (names kept)
#   CKPT_StbyADI, CKPT_StbyAlt         3ATI standby horizon / altimeter-airspeed: case, window glass, _Dial (UV 0-1 = gauge render
#                                      target $STBY_ADI / $STBY_ALT), _KNOB (ADI: PULL TO CAGE, clip stby_cage; ALT: BARO, clip
#                                      stby_baro), miniature airplane (ADI), datum screw (ALT) - v2.2 standby pass
#   CKPT_CDH                           CD-850 clearance-delivery head: _LCD (display node, UV 0-1), _XFER _EMRG _NAVAUD _SQ (push),
#                                      _TUNE_O / _TUNE_I (concentric tuning knobs)
#   CKPT_RWP                           red warning panel (TMJ 31 Fig. 42): 16 lenses, lit twin nodes CKPT_RWP_<key>_Lit (v2.8)
#   CKPT_MP_<id>                       switch-lights FLAPS_OVR, COM1_HOT, TCAS_ALRT_L/R, NWS (overhead type: _Cap push -1.8 mm,
#                                      _LegU / _LegL) + label pills; CKPT_MP_Blanks (two blank covers)
#   CKPT_GearPanel                     LDG GEAR plate: green DOWN lights _G_L/_G_C/_G_R (lens nodes), _DNLCKREL (push), _TEST (push)
#   CKPT_GearLever                     origin on the lever pivot 50 mm behind the face; rest = DOWN (rotation_euler.x +21 deg,
#                                      UP = -21 deg); wheel knob with the red in-handle light _Lamp
#   CKPT_PanelPlacards                 FUEL INDICATION placard + wing placards (SPEED LIMITATIONS, LOAD FACTORS, CABIN DIFF, RADIO CALL)
#   CKPT_FuelUnits_LBS / _KG           v3.6: the FUEL placard's second line, one per unit (visibility L:DO328_UNITS_KG)
#   CKPT_RadioCallReg_<s>              v3.6: registration decal quad on the RADIO CALL label (UVs; panel.cfg [VPainting01])
#   CKPT_PanelWing_<s>_RedLight        red lens on each wing (function not identified - INFERRED indicator)
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
T0 = time.time()
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())
KG = {}; exec(open(SCR+r"\ckpt_geom.py", encoding="utf-8").read(), KG)
MP = {}; exec(open(SCR+r"\mainpanel_geom.py", encoding="utf-8").read(), MP)
PALETTE.update({
    'M_CkPanel': (0.10, 0.16, 0.40, 1), 'M_CkBezel': (0.17, 0.18, 0.19, 1), 'M_CkCRT': (0.015, 0.02, 0.025, 1),
    'M_CkGlass': (0.70, 0.78, 0.85, 0.12), 'M_CkPlacard': (0.88, 0.86, 0.78, 1),
    # v3.0 (the author: 'The bezel is darker in the plane vs in the sim'; UHQ studio light / blue photo: charcoal, near black) - was 0.16 / 0.10 / 0.06
    'M_DU_Face': (0.042, 0.044, 0.048, 1), 'M_DU_Strip': (0.026, 0.027, 0.030, 1), 'M_DU_Mask': (0.01, 0.01, 0.012, 1),
    'M_DU_Key': (0.034, 0.034, 0.037, 1), 'M_DU_Logo': (0.55, 0.56, 0.58, 1), 'M_DU_Tick': (0.85, 0.85, 0.85, 1),
    'M_DU_KeyLeg': (0.80, 0.80, 0.78, 1), 'M_DU_Cell': (0.30, 0.32, 0.34, 1),
    # v2.1 (EICAS pass, 2026-10-07): each CRT faceplate has its own material = the gauge render target in the sim (msfs_export GAUGE_MAT)
    'M_DU_PFD_L_Screen': (0.015, 0.02, 0.025, 1), 'M_DU_MFD_L_Screen': (0.015, 0.02, 0.025, 1), 'M_DU_EICAS_Screen': (0.015, 0.02, 0.025, 1),
    'M_DU_MFD_R_Screen': (0.015, 0.02, 0.025, 1), 'M_DU_PFD_R_Screen': (0.015, 0.02, 0.025, 1),
    'M_IN_Case': (0.08, 0.08, 0.085, 1), 'M_IN_Dial': (0.03, 0.03, 0.035, 1), 'M_IN_Glass': (0.75, 0.80, 0.85, 0.15),
    # v2.2 (standby pass): dials = gauge render targets (msfs_export GAUGE_MAT), miniature airplane, knob rings / brackets
    'M_STBY_ADI_Dial': (0.02, 0.02, 0.022, 1), 'M_STBY_ALT_Dial': (0.02, 0.02, 0.022, 1),
    'M_STBY_Plane': (0.95, 0.62, 0.06, 1), 'M_STBY_Bracket': (0.035, 0.035, 0.04, 1),
    'M_CDH_Body': (0.20, 0.22, 0.22, 1), 'M_CDH_Frame': (0.40, 0.42, 0.42, 1), 'M_CDH_LCD': (0.01, 0.012, 0.015, 1),
    'M_CDH_Btn': (0.12, 0.13, 0.13, 1), 'M_CDH_Leg': (0.85, 0.85, 0.83, 1),
    'M_RWP_Body': (0.05, 0.05, 0.055, 1), 'M_RWP_Lens': (0.035, 0.028, 0.03, 1), 'M_RWP_Leg': (0.10, 0.075, 0.075, 1),   # v2.8 dead front
    'M_MP_Label': (0.05, 0.05, 0.055, 1), 'M_MP_LabelW': (0.90, 0.90, 0.88, 1), 'M_MP_Blank': (0.62, 0.58, 0.50, 1),
    'M_GP_Plate': (0.13, 0.14, 0.15, 1), 'M_GP_Green': (0.05, 0.30, 0.10, 1), 'M_GP_Housing': (0.06, 0.06, 0.065, 1),
    'M_GP_Red': (0.55, 0.04, 0.04, 1), 'M_GP_Knob': (0.85, 0.85, 0.88, 0.85), 'M_GP_Slot': (0.01, 0.01, 0.012, 1),
    'M_GP_Stalk': (0.60, 0.62, 0.65, 1), 'M_GP_Screw': (0.35, 0.36, 0.38, 1),
    'M_PL_Grey': (0.70, 0.72, 0.74, 1), 'M_PL_Dark': (0.06, 0.06, 0.07, 1), 'M_PL_TxtDark': (0.08, 0.08, 0.09, 1),
    'M_PL_TxtW': (0.90, 0.90, 0.88, 1), 'M_MP_RedLens': (0.60, 0.05, 0.04, 1), 'M_MP_Chrome': (0.80, 0.81, 0.83, 1),
    'M_OH_CapBody': (0.03, 0.03, 0.035, 1), 'M_OH_Lens': (0.015, 0.015, 0.02, 1), 'M_OH_BezelSilver': (0.55, 0.57, 0.60, 1),
    'M_OH_Back': (0.02, 0.02, 0.025, 1), 'M_OH_LegW': (0.07, 0.07, 0.075, 1), 'M_OH_LegA': (0.10, 0.055, 0.015, 1),
    'M_OH_LegR': (0.12, 0.018, 0.02, 1), 'M_OH_Knob': (0.06, 0.06, 0.065, 1), 'M_OH_KnobLine': (0.92, 0.92, 0.90, 1),   # v2.3 dim unlit legends
    # v2.3: gear panel lenses (unlit), lit twins (msfs_export LIT colours), eyeball vents
    'M_GP_LensOff': (0.012, 0.013, 0.014, 1), 'M_GP_UnlkOff': (0.075, 0.02, 0.012, 1), 'M_GP_GreenOff': (0.01, 0.03, 0.016, 1),
    'M_GP_RedOff': (0.16, 0.02, 0.02, 1), 'M_GP_KnobLine': (0.80, 0.55, 0.55, 1), 'M_GP_SlotPlate': (0.30, 0.31, 0.33, 1),
    'M_OH_LitG': (0.25, 1.0, 0.30, 1), 'M_OH_LitR': (1.0, 0.10, 0.08, 1),
    'M_OH_LitA': (1.0, 0.55, 0.05, 1), 'M_OH_LitW': (1.0, 0.93, 0.80, 1), 'M_OH_LitRg': (0.30, 0.03, 0.025, 1),   # v2.8 (Rg = dim lens glow)
    'M_OH_Click': (1.0, 0.0, 1.0, 0.0),                                                                         # v2.8 click spots
    'M_MP_Vent': (0.42, 0.25, 0.15, 1), 'M_MP_VentBall': (0.06, 0.045, 0.04, 1),
    # v2.7 slip indicators
    'M_SLIP_Body': (0.035, 0.035, 0.04, 1), 'M_SLIP_Back': (0.86, 0.84, 0.78, 1), 'M_SLIP_Ball': (0.015, 0.015, 0.018, 1),
    'M_SLIP_Wire': (0.02, 0.02, 0.02, 1),
    # v3.6: registration label (white) and the registration decal (the sim paints the atc_id into it; white in Blender)
    'M_PL_RegLabel': (0.86, 0.86, 0.84, 1), 'DO328_Registration_Int': (1.0, 1.0, 1.0, 1),
})
for k in ('M_CkGlass', 'M_IN_Glass', 'M_GP_Knob', 'M_DU_Face', 'M_DU_Strip', 'M_DU_Key'):       # v3.0: DU colours forced (mat() keeps old ones)
    m = mat(k); m.diffuse_color = PALETTE[k]
scn = bpy.context.scene; vl = bpy.context.view_layer
C_CK = bpy.data.collections["INT_Cockpit"]
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name); parent.children.link(c)
    return c
def kill(n):
    o = bpy.data.objects.get(n)
    if o:
        for ch in list(o.children): kill(ch.name)
        me = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
# v2.2: 'CKPT_Stby' prefix narrowed to the two standby instruments - it also matched CKPT_StbyCompass (build_glare.py, 14e) and
# deleted the compass whenever 14f was re-run after 14e
# v4.1 (2026-10-19, texture set 'DU' unwrapped and approved - FREEZE, tools/ck/du_uv): the DU bezels / keys / knobs carry UV_TEX (the
# Painter layout; props tex_set 'DU' / tex_master).  A rebuild must not lose it: UV_TEX + props are saved here, written back after the
# DU section by loop index (positions do not matter - _register / cr_lift / jn_clip move vertices, not topology); a part whose topology
# changed is reported (WARNING DU FREEZE) and left without UV_TEX - never re-unwrapped silently.
DU_UV = {}
for _o in bpy.data.objects:
    if _o.type == 'MESH' and _o.get('tex_set') == 'DU' and 'UV_TEX' in _o.data.uv_layers:
        _m = _o.data
        DU_UV[_o.name] = {'sig': ([len(_p.vertices) for _p in _m.polygons], [_l.vertex_index for _l in _m.loops]),
                          'uv': [tuple(_d.uv) for _d in _m.uv_layers['UV_TEX'].data], 'master': _o.get('tex_master')}
OLD = ["CKPT_Panel", "CKPT_PanelWing_L", "CKPT_PanelWing_R", "CKPT_PanelInstruments", "CKPT_GearLever"]
OLD += [o.name for o in bpy.data.objects if o.name.startswith(("CKPT_DU_", "CKPT_StbyADI", "CKPT_StbyAlt", "CKPT_CDH", "CKPT_RWP", "CKPT_MP_", "CKPT_Gear",
                                                                  "CKPT_PanelPlacards", "CKPT_PanelWing_", "CKPT_SlipInd_"))]
for n in OLD: kill(n)
C_MP = coll("INT_MainPanel", C_CK)
def wtree(o):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F), V
LT, _ = wtree(bpy.data.objects["CKPT_Liner"])
# v3.8: the lining as the LIFTED parts will meet it - taken down by reg_dz into the panel frame (as glare_v7.py does for the ears).  Used for
# the wing outline / fairing (rigidly lifted) and, above _register.py's SPLIT, the stretched console sections (lin_x); LT stays for the rest.
RDZ = float(MP['GLARE']['v7']['reg_dz']) if MP['GLARE'].get('v7') else 0.0; REG_SPLIT = 2.07
def _wtree_dz(o, dz):
    dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg); me = oe.to_mesh(); D = Vector((0.0, 0.0, dz))
    V = [oe.matrix_world @ v.co - D for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
LTr = _wtree_dz(bpy.data.objects["CKPT_Liner"], RDZ)
SKTr = _wtree_dz(bpy.data.objects["FUS_Body"], RDZ) if MP['GLARE']['v7'].get('v76') else None   # v3.10: nose skin (inner surface), panel frame
def link_part(ob, parent, W, PW):
    ob.parent = parent; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = PW.inverted() @ W
made = []
# =================================================================== panel frame
P0 = Vector(KG['PANEL_P0']); TL = math.radians(KG['PANEL_TILT'])
EX = Vector((1, 0, 0)); PV = Vector((0, -math.sin(TL), math.cos(TL))); PN = Vector((0, math.cos(TL), math.sin(TL)))
def pp(u, v, d=0.0): return P0+u*EX+v*PV+d*PN
def pframe(u, v, d=0.0, X=None, Y=None):
    X = X or -EX; Y = Y or PV; Z = X.cross(Y).normalized()
    M = Matrix(((X.x, Y.x, Z.x, 0), (X.y, Y.y, Z.y, 0), (X.z, Y.z, Z.z, 0), (0, 0, 0, 1))); M.translation = pp(u, v, d); return M
# =================================================================== generic parts (same scheme as build_glare.py)
class Part:
    def __init__(s, name, W, parent, **props): s.name, s.W, s.parent, s.props = name, W, parent, props; s.acc = Acc(W)
PARTS = []
def part(name, W, parent=None, **props):
    p = Part(name, W, parent, **props); PARTS.append(p); return p.acc
def realize(body_name, body_mb, body_W, coll_, detail=None, rest=None):
    global PARTS
    ob = body_mb.build(body_name, coll_, frame=body_W, sharp=40); made.append(ob.name)
    if detail: ob["detail"] = detail
    objs = {body_name: (ob, body_W)}
    for p in [p for p in PARTS if p.props.get('_body') == body_name]:
        o = p.acc.mb.build(p.name, coll_, frame=p.W, sharp=40)
        par, PW = objs.get(p.parent or body_name, (ob, body_W))
        link_part(o, par, p.W, PW)
        for k, v in p.props.items():
            if not k.startswith('_'): o[k] = v
        objs[p.name] = (o, p.W); made.append(o.name)
    PARTS = [p for p in PARTS if p.props.get('_body') != body_name]
    return ob
def pill(acc, cx, cy, w, h, txt, cap, z0=0.0, outline=True, mat_b='M_MP_Label', mat_t='M_MP_LabelW', wmax=None):
    """label pill (dark, rounded ends, white outline + text) - local mm"""
    lp = [(x+cx, y+cy) for x, y in rr_loop(w/2, h/2, h/2-0.05, 5)]
    acc.add(prism(lp, z0-0.3, z0+0.6, bev=0.2, nb=1, mats=(mat_b,)*3), True)
    if outline:
        o_ = [(x+cx, y+cy) for x, y in rr_loop(w/2-0.5, h/2-0.5, h/2-0.55, 5)]; i_ = [(x+cx, y+cy) for x, y in rr_loop(w/2-1.0, h/2-1.0, h/2-1.05, 5)]
        V = [(x*mm, y*mm, (z0+0.62)*mm) for x, y in o_+i_]; n = len(o_)
        acc.add((V, [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], [mat_t]*n))
    acc.add(text_vfm(txt, cap, cx, cy, z0+0.64, mat_t, wmax=wmax or (w-2.6*h/3)))
# ---- switch-light (overhead type: 21.8 x 20.9 mm bezel, 16.3 x 15.1 mm cap)
# v2.8: lettered dead-front legends (legend_lib text, overhead sizes: upper 2.5 mm at +3.35, lower 2.4 mm at -3.35, 0.1 mm over the cap);
# live = (clip, lamp L:var): the cap becomes an export node with a push clip, each legend gets a lit twin 0.1 mm above it
def switchlight(body, name, W, leg, col, live=None):
    n = 4; stat = Acc(W, body)
    seq = [(rr_loop(10.9, 10.45, 1.6, n), -0.4), (rr_loop(10.9, 10.45, 1.6, n), 2.4), (rr_loop(10.3, 9.85, 1.0, n), 3.0),
           (rr_loop(9.0, 8.4, 1.4, n), 3.0), (rr_loop(8.6, 8.0, 1.0, n), 2.6), (rr_loop(8.6, 8.0, 1.0, n), -0.4)]
    stat.add(ring_loft(seq, 'M_OH_BezelSilver'))
    stat.add(loft([(rr_loop(8.6, 8.0, 1.0, n), -0.2), (rr_loop(8.6, 8.0, 1.0, n), 0.05)], True, True, ('M_OH_Back',)*3))
    props = dict(_body=BODY, control=name, kind='pb', part='cap', motion='push: location.z -1.8 mm', rest='out (0)')
    if live: props.update(msfs_node=1, anim_clip=live[0], anim_kind='LZ', anim_keys=[0.0, -0.0009, -0.0018])
    cap = part(name, W, None, **props)
    cap.add(prism(rr_loop(8.15, 7.55, 0.8, 3), -2.0, 3.6, bev=0.35, nb=2, mats=('M_OH_CapBody', 'M_OH_CapBody', 'M_OH_Lens')), True)
    for suf, txt, c_, yc, ch in (('_LegU', leg[0], col[0], 3.35, 2.5), ('_LegL', leg[1], col[1], -3.35, 2.4)):
        if not txt: continue
        lg = part(name+suf, W, name, _body=BODY, control=name, part='legend', legend=txt, colour=c_, motion='rides with its cap', rest='-')
        lg.add(text_vfm(txt, ch, 0.0, yc, 3.70, 'M_OH_Leg'+c_, wmax=12.6))
        if live:
            lamp_ = live[2] if (suf == '_LegL' and len(live) > 2) else live[1]             # v3.2: own lamp for the lower legend (NWS OFF)
            lt = part(name+suf+'_Lit', W, name, _body=BODY, control=name, part='lamp', lamp=lamp_, colour=c_, msfs_node=1,
                      motion='rides with its cap; visible while %s = 1' % lamp_, rest='-')
            lt.add(text_vfm(txt, ch, 0.0, yc, 3.80, 'M_OH_Lit'+c_, wmax=12.6))
BODY = None
# =================================================================== 1. centre panel + wings  [UHQ]
def slab(mb, poly_uv, d0, d1, mname, fn=pp, back=None):
    a = [fn(u, v, d0) for (u, v) in poly_uv]; b = [fn(*(back(u, v) if back else (u, v)), d1) for (u, v) in poly_uv]
    rings = [a, b]; n = len(a); V = a+b; F = [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    F.append(tuple(range(n))[::-1]); F.append(tuple(range(n, 2*n)))
    mb.add(V, F, mname, smooth=False)
cu = MP['PANEL_CREASE_U']; tv = MP['PANEL_TOP_V']; bv = MP['PANEL_BOT_V']
top = [(-u, v) for (u, v) in reversed(MP['PANEL_SHOULDER'])]+[(u, v) for (u, v) in MP['PANEL_SHOULDER']]
poly = [(cu, bv)]+list(reversed(top))+[(-cu, bv)]
mb = MB(); slab(mb, poly, 0.0, -MP['PANEL_DEPTH'], 'M_CkPanel', back=lambda u, v: (u*0.88, v-0.04 if v > 0 else v))
PANEL_MB = mb; CUTMP = MB()                     # v2.3: holes for the flush units are cut at the end (bool_cut, ctl_lib.py)
ob = mb.build("CKPT_Panel", C_MP, sharp=35); made.append(ob.name)
ob["detail"] = ("Main instrument panel v2 (UHQ photo at scale K %.4f): centre panel |BL| <= %.4f (vertical joint just outboard of the PFDs), "
                "face STA %.3f / WL %.3f at the DU-row centre, tilted %.0f deg; top v %.3f under the glareshield, bottom v %.4f"
                % (MP['K'], cu, P0.y, P0.z, KG['PANEL_TILT'], tv, bv))
W_ = MP['WING']; wing_info = {}
for sg, tag in ((1, 'L'), (-1, 'R')):
    a = math.radians(W_['angle']); wdir = (sg*math.cos(a))*EX+math.sin(a)*PN; wdir.normalize()
    org = pp(sg*cu, 0.0, 0.0); nrm = PV.cross(wdir).normalized()
    if nrm.dot(PN) < 0: nrm = -nrm
    def wp(s, v, d=0.0, org=org, wdir=wdir, nrm=nrm): return org+s*wdir+v*PV+d*nrm
    # v2.5: outer edge = the lining at the face (10 mm clear; v2 took the minimum over the slab depth, 0.03 m too narrow low down) or
    # the photo's wing / lining junction, whichever is further inboard.  The junction (UHQ flat rectification) is a straight line in
    # (s, v): s = 0.222 - 1.60 v (photo points 0.318/-0.064, 0.297/-0.051, 0.255/-0.025, 0.212/0.000, 0.10/0.07, +-0.01) - from about
    # v -0.07 up it runs inboard of the lining to the top edge near the crease; the opening to the lining is closed by a lining-colour
    # fairing angled aft (CKPT_PanelWing_<s>_Fairing, angle ESTIMATED)
    def s_face(v, ds=(-0.001, -0.008)):
        best = W_['s_max']
        for d in ds:
            h = LTr.ray_cast(wp(0.0, v, d), wdir, 2.0)                    # v3.8: LTr (the lining where the lifted wing meets it)
            if h[0]: best = min(best, (h[0]-wp(0.0, v, d)).length-W_['clear'])
        return best
    def s_arc(v):
        # v3.0: measured concave arc (mainpanel_geom WING arc_pts, (v, s) top -> bottom), linear between the points, held beyond the ends
        A = W_.get('arc_pts')
        if not A: return W_['arc'][0]+W_['arc'][1]*v
        if v >= A[0][0]: return A[0][1]
        for (va, sa), (vb, sb) in zip(A[:-1], A[1:]):
            if vb <= v <= va: return sa+(sb-sa)*(v-va)/(vb-va)
        return A[-1][1]
    def s_skin(v, d=-0.004):
        # v3.10 (v0.70): the photo outline lies 3-7 cm OUTSIDE our nose skin outboard of BL ~0.62 - the wing keeps 15 mm inside the skin's
        # inner surface (it stood through the skin where the lining no longer clips it, glareshield v7.6 + the pressed lining)
        if SKTr is None: return W_['s_max']
        h = SKTr.ray_cast(wp(0.0, v, d), wdir, 2.0)
        return (h[0]-wp(0.0, v, d)).length-0.015 if h[0] else W_['s_max']
    def s_end(v): return min(s_face(v), s_arc(v), s_skin(v))
    def v_top(s): return W_['top_v0']+W_['top_slope']*s
    outer = []
    vv = bv
    while vv < W_['top_v0']:
        se = s_end(vv)
        if vv > v_top(se): break
        outer.append((se, vv)); vv += 0.006
    # last point: where the outer edge meets the top edge (bisection)
    lo_, hi_ = outer[-1][1], min(vv, W_['top_v0'])
    for _ in range(30):
        mid = (lo_+hi_)/2
        if mid > v_top(s_end(mid)): hi_ = mid
        else: lo_ = mid
    outer.append((s_end(lo_), lo_))
    wpoly = [(0.0, bv)]+outer+[(0.0, W_['top_v0'])]
    if sg < 0: wpoly = wpoly[::-1]
    # fairing: from the photo edge (where it is inboard of the lining) aft-outboard to the lining
    fa_ = math.radians(W_['fair_deg']); fdir = (math.cos(fa_)*wdir+math.sin(fa_)*nrm).normalized()
    ia = [i for i, (se, vv) in enumerate(outer) if s_arc(vv) < s_face(vv)-0.001]
    FAIR = []
    if ia:
        i0 = max(0, ia[0]-1)
        for (se, vv) in outer[i0:]:
            A = wp(se, vv, 0.0); h = LTr.ray_cast(A+0.001*fdir, fdir, 1.0)          # v3.8: LTr
            # v3.9 (v0.61, the author's v0.60 sim test: jagged white shards where the side wall meets the panel wing): the fairing ended ON
            # the lining and crossed its coarse facets between the rays - it now stops FAIR_GAP short (the lining shows through the slit
            # like a panel seam)
            B = (h[0]-fdir*W_.get('fair_gap', 0.006)) if h[0] else A+0.15*fdir
            FAIR.append((A, B))
    if len(FAIR) > 1:
        fm = MB(); V = []; F = []; eye = Vector((sg*0.50, 3.94, 3.08))
        for (A, B) in FAIR: V += [A, B]
        for i in range(len(FAIR)-1):
            q = [2*i, 2*i+2, 2*i+3, 2*i+1]
            c = sum((V[j] for j in q), Vector())/4; n_ = (V[q[1]]-V[q[0]]).cross(V[q[3]]-V[q[0]])
            if n_.dot(eye-c) < 0: q = q[::-1]
            F.append(tuple(q))
        fm.add(V, F, 'M_CkLiner', smooth=True)
        fo = fm.build("CKPT_PanelWing_%s_Fairing" % tag, C_MP, recalc=False, sharp=60); made.append(fo.name)
        fo["detail"] = ("Wing / lining fairing (v2.5): closes the opening between the photo's wing edge (s = %.3f %+.2f v, UHQ) and the "
                        "lining, angled %.0f deg aft of the panel plane - ESTIMATED" % (W_['arc'][0], W_['arc'][1], W_['fair_deg']))
        FAIR_INFO = {'n': len(FAIR), 'max_len': round(max((B-A).length for A, B in FAIR), 3)}
    # v3.8: the slab's back outline follows the lining as well (the wall closes in forward of the face - the back edge stood out of it)
    # (top edge points: the back edge 30 mm lower - the crease-top corner stood 2 mm out of the skin under the windshield sill)
    def _wback(s, v):
        vb = v-0.03*max(0.0, min(1.0, v/0.06))                          # ramped (monotonic in v: the back outline cannot fold)
        return (min(s, s_face(vb, (-W_['depth']+0.002,))), vb) if s > 1e-6 else (s, vb)
    mb = MB(); slab(mb, wpoly, 0.0, -W_['depth'], 'M_CkPanel', fn=lambda s, v, d: wp(s, v, d), back=_wback)
    # recessed handle (frame + dark inset) and the red lens bezel  [UHQ wing rect]
    X_ = (wdir if sg < 0 else -wdir); Z_ = nrm; Y_ = Z_.cross(X_).normalized()      # local X = towards the F/O, Y = up, Z = out
    def wframe(s, v, d=0.0, X_=X_, Y_=Y_, Z_=Z_, wp=wp):
        M = Matrix(((X_.x, Y_.x, Z_.x, 0), (X_.y, Y_.y, Z_.y, 0), (X_.z, Y_.z, Z_.z, 0), (0, 0, 0, 1))); M.translation = wp(s, v, d); return M
    for (nm, kind, s0, v0, w, h) in MP['WING_ITEMS']:
        if kind == 'recess':
            fa = Acc(wframe(s0, v0), mb)
            fa.add(ring_loft([(rr_loop(w/2, h/2, 4.0, 4), -0.5), (rr_loop(w/2, h/2, 4.0, 4), 3.0), (rr_loop(w/2-2.5, h/2-2.5, 2.5, 4), 3.4),
                              (rr_loop(w/2-6.0, h/2-6.0, 2.0, 4), 3.4), (rr_loop(w/2-7.0, h/2-7.0, 1.5, 4), -3.0)], 'M_CkPanel'))
            fa.add(box(-(w/2-7.0), w/2-7.0, -(h/2-7.0), h/2-7.0, -3.2, -2.9, 'M_DU_Mask'))
    ob = mb.build("CKPT_PanelWing_"+tag, C_MP, sharp=35); made.append(ob.name)
    ob["detail"] = ("Outboard panel wing v2.5: from the crease |BL| %.4f in the centre-panel plane (angle %.0f deg; v2-2.4 30 deg aft), outline "
                    "from the UHQ photo (top edge falls %.0f mm per 100 mm), outer edge trimmed %.0f mm off the lining; recessed handle "
                    "(function not identified) - ESTIMATED" % (cu, W_['angle'], -W_['top_slope']*100, W_['clear']*1000))
    wing_info[tag] = dict(outer_s=[round(p[0], 3) for p in outer], wframe=wframe, fair=globals().get('FAIR_INFO'),
                          corner=(round(outer[-1][0], 4), round(outer[-1][1], 4)))
    # v2.3 (the author: 'red circle under speed limitations should actually be an eyeball vent'; Hainan B-3972 photo: bronze bezel ring,
    # dark ball with a bronze nozzle ring and a dark bore): eyeball air vent, ball dia 22 mm, ring 30 mm (ESTIMATED)
    for (nm, kind, s0, v0, w, h) in MP['WING_ITEMS']:
        if kind == 'vent':
            lm = MB(); la = Acc(wframe(s0, v0), lm); rb_ = w/2
            la.add(lathe([(-1.0, 0.0), (-1.0, rb_+4.0), (1.2, rb_+4.0), (2.6, rb_+3.2), (3.1, rb_+1.8), (3.1, rb_+0.6), (1.0, rb_-0.3), (-6.0, rb_-0.3),
                          (-6.0, 0.0)], 40, mat='M_MP_Vent'), True)                                     # bezel ring + throat
            zc_ = -2.6; NB_ = 20
            la.add(lathe([(zc_-rb_*math.cos(math.pi*k/NB_), rb_*0.97*math.sin(math.pi*k/NB_)) for k in range(NB_+1)], 32, mat='M_MP_VentBall'), True)
            zf_ = zc_+math.sqrt(max(0.0, (rb_*0.97)**2-6.0**2))
            la.add(lathe([(zf_-1.0, 6.0), (zf_+1.6, 5.6), (zf_+1.8, 4.2), (zf_+1.8, 3.4), (zf_-1.0, 3.4)], 32, mat='M_MP_Vent'), True)   # nozzle
            la.add(lathe([(zf_-1.0, 0.0), (zf_-1.0, 3.45), (zf_-0.9, 0.0)], 20, mat='M_DU_Mask'), True)                                # bore
            ob = lm.build("CKPT_PanelWing_%s_Vent" % tag, C_MP, frame=wframe(s0, v0), sharp=40); made.append(ob.name)
            ob["detail"] = ("Eyeball air vent (v2.3, Hainan B-3972 photo; v2 'red lens'): bronze bezel ring %.0f mm, dark ball %.0f mm with a "
                            "bronze nozzle - sizes ESTIMATED" % (w+8.0, w))
# =================================================================== 1b. v3.0: side-console forward ends with the AIRFLOW / mic-bay face  [CMP] [photos]
# v3.0 (final panel pass, the author: 'Right now the hand mic and vent control are in their own seperate box when they should be under the
# panel'): one panel-colour face right under each wing = the forward face of the side console (mainpanel_geom WING_LOWER): AIRFLOW label,
# vertical slot with a light lever tab ('FEET' below) on the inboard half, the hand-mic bay (rounded opening + dark pocket, the coiled cord
# leaves it - build_handmic.py) on the outboard half.  Console top WL 2.290 (cockpit2_geom v3.0, console_lower.py).
#   CKPT_WingLower_<s>    v3.1: the face in the panel plane under the wing (seam 1.5 mm, no ledge), console inner face |BL| x_in to the
#                         lining - 4 mm, wing bottom edge down to the console top; + the footwell's outboard wall below the console top
#   CKPT_ConsoleFwd_<s>   console section (top 2.290) from the face aft to 5 mm into CKPT_SideConsole_<s> (was: from the panel face, top 2.400)
# v2.5-2.9 CKPT_ConsoleFwdUnit_<s> (box on the console top with a knob - the knob was the mic in its bay) is deleted.
G2 = {}; exec(open(SCR+r"\cockpit2_geom.py", encoding="utf-8").read(), G2)
CS2 = G2['CONSOLE']; FL2 = G2['FL']; WLW = MP['WING_LOWER']
for n_ in ("CKPT_ConsoleFwd_L", "CKPT_ConsoleFwd_R", "CKPT_ConsoleFwdUnit_L", "CKPT_ConsoleFwdUnit_R", "CKPT_WingLower_L", "CKPT_WingLower_R"): kill(n_)
def lin_x(sg, y, z):
    T_ = LTr if z > REG_SPLIT else LT                                   # v3.8: stretched above SPLIT -> meets the lining reg_dz higher
    h = T_.ray_cast(Vector((sg*0.5, y, z)), Vector((sg, 0.0, 0.0)), 1.0)
    return abs(h[0].x) if h[0] else 0.95
CONSOLE_FWD = {}; WING_LOWER = {}
zT = WLW['z_top']; zC = CS2['top']
# v3.1 (the author, on the v3.0 renders: 'it looks like the mic holder should pretty much be flush with the panel'): the AIRFLOW / mic face is
# IN the panel plane (8 deg, like the wing above it), separated from the wing's bottom edge by a 1.5 mm seam - no ledge, no box standing
# proud; it runs from the seam down to the console top.  The console starts where the console top meets the panel plane.
vT = MP['PANEL_BOT_V']-0.0015; vB = (zC+0.0005-P0.z)/math.cos(TL)          # face top (seam under the wing) / bottom (console top) in v
yC = pp(0.0, vB, 0.0).y                                                  # panel plane STA at the console top (3.202)
yB = yC-0.060
for sg, tag in ((1, 'L'), (-1, 'R')):
    # ---- console forward section, from the panel plane at the console top -> 5 mm into the side console
    y0_, y1_ = yC, CS2['y0']+0.005; z0_, z1_ = FL2+0.001, zC
    ys_ = [y0_+(y1_-y0_)*k/3 for k in range(4)]; rings = []
    for y in ys_:
        xt = lin_x(sg, y, z1_)-0.004; xb = lin_x(sg, y, FL2+0.002)-0.004
        rings.append([Vector((sg*CS2['x_in'], y, z0_)), Vector((sg*xb, y, z0_)), Vector((sg*xt, y, z1_)), Vector((sg*CS2['x_in'], y, z1_))])
    V = [p for r_ in rings for p in r_]; F = []
    for i in range(len(rings)-1):
        for k in range(4): F.append((i*4+k, i*4+(k+1) % 4, (i+1)*4+(k+1) % 4, (i+1)*4+k))
    F.append((3, 2, 1, 0)); F.append(tuple(range(len(V)-4, len(V))))
    FMc = ['M_CkLiner']*len(F)                                        # v3.0: console top in panel colour (photos: navy / tan, as the panel)
    for i_ in range(len(rings)-1): FMc[i_*4+2] = 'M_CkPanel'          # the top quad of each segment (ring corners 2-3 = top)
    cm = MB(); cm.add(V, F, FMc, smooth=False)
    ob = cm.build("CKPT_ConsoleFwd_"+tag, C_MP, sharp=30); made.append(ob.name)
    ob["detail"] = ("Side-console forward section (v3.1): console section (inner |BL| %.3f, lining - 4 mm, top WL %.3f - photos) from the panel "
                    "plane at the console top (STA %.4f) to STA %.3f (5 mm into CKPT_SideConsole_%s)" % (CS2['x_in'], zC, y0_, y1_, tag))
    # v3.8b: the AIRFLOW face's inboard edge from the front photo (BL 0.76 at the wing bottom; the footwell wall build_pedals v3.1 puts
    # at 0.745 carries the console forward to the pedals) - was the console's x_in 0.820
    xi_ = WLW.get('x_in', CS2['x_in']); bxo, byt, bw_, bh_, br_, bd_ = WLW['bay']
    def xo_(y, z): return lin_x(sg, y, z)-0.004
    xo_face = min(xo_(q_.y, q_.z) for q_ in (pp(0.0, vB, 0.0), pp(0.0, vT, 0.0), pp(0.0, vB, -0.010), pp(0.0, vT, -0.010)))
    # (the slab's forward outboard edge may run into the lining further forward - hidden behind it)
    bm_ = MB()
    # ---- closed block below the console top under the wing (the footwell's outboard wall, console colour), yB -> the console's front
    def blk(y0b, y1b, z0b, z1b, xo_fn):
        c = [Vector((sg*xi_, y0b, z0b)), Vector((sg*xo_fn(y0b, z0b), y0b, z0b)), Vector((sg*xo_fn(y0b, z1b), y0b, z1b)), Vector((sg*xi_, y0b, z1b)),
             Vector((sg*xi_, y1b, z0b)), Vector((sg*xo_fn(y1b, z0b), y1b, z0b)), Vector((sg*xo_fn(y1b, z1b), y1b, z1b)), Vector((sg*xi_, y1b, z1b))]
        return [tuple(p) for p in c], [(0, 3, 2, 1), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5), (4, 5, 6, 7)]
    xi_blk = xi_; xi_ = xi_+0.010                                       # v3.9b: the block below the console top stays 10 mm inside the
    V_, F_ = blk(yB, yC, FL2+0.001, zC-0.0005, lambda y, z: xo_(y, max(z, FL2+0.002)))   # footwell wall (its face is the wall's plane now)
    xi_ = xi_blk
    bm_.add(V_, F_, ['M_CkLiner']*6, smooth=False)
    # ---- the face: panel-plane frame (local X = towards the F/O, Y = up the face, Z = out of the face), a 55 mm slab behind the face with
    #      the bay through it, 0.5 mm under the panel face
    uc_ = sg*(xi_+xo_face)/2; vc_ = (vB+vT)/2; HW, HH = (xo_face-xi_)*500, (vT-vB)*500
    Wf = pframe(uc_, vc_, -0.0005)
    fa = Acc(Wf, bm_)
    # v3.8: the outboard edge follows the wall at every height (lining - 4 mm; the wall closes in towards the wing - v3.7 took the narrowest
    # corner for the whole face, which with the lifted fit left 75 mm for the slot and the mic bay); the bay is placed from the edge at
    # its own height.  HW stays the half-width at the narrowest corner (inboard edge, label and slot are measured from the inboard side).
    def xo_at(v): return min(xo_(q_.y, q_.z) for q_ in (pp(0.0, v, 0.0), pp(0.0, v, -0.010)))
    def wo_mm(y_mm): return (xo_at(vc_+y_mm/1000.0)-abs(uc_))*1000.0          # face centre -> outboard edge at local height y (mm)
    by = HH-byt; bx = -sg*(wo_mm(by)-bxo)
    outer = [((x*wo_mm(y)/HW) if x*(-sg) > 0 else x, y) for x, y in rr_loop(HW, HH, 0.6, 8)]
    bay = [(x+bx, y+by) for x, y in rr_loop(bw_/2, bh_/2, br_, 8)]
    RV_, RF_, RM_ = ring_loft([(outer, 0.0), (bay, 0.0), (bay, -bd_), (outer, -bd_)], 'M_CkPanel')   # face slab with the bay through it;
    RM_ = RM_[:3*len(outer)]+['M_CkLiner']*(len(RM_)-3*len(outer))                                    # its edge walls in console colour
    nO_ = len(outer); RM_[nO_:2*nO_] = ['M_CkLiner']*nO_                                               # v3.7: bore walls light (the lip)
    fa.add((RV_, RF_, RM_))
    # dark pocket: bottom plate + inner lining of the bay (v3.7: from bay_lip mm down - the light lip shows as the photo's rim)
    lip_ = WLW.get('bay_lip', 0.5)
    fa.add(prism([(x+bx, y+by) for x, y in rr_loop(bw_/2-0.4, bh_/2-0.4, br_-0.4, 8)], -bd_+0.3, -bd_+0.8, mats=('M_GP_Slot',)*3), True)
    fa.add(ring_loft([(bay, -lip_), ([(x+bx, y+by) for x, y in rr_loop(bw_/2-0.3, bh_/2-0.3, br_-0.3, 8)], -lip_),
                      ([(x+bx, y+by) for x, y in rr_loop(bw_/2-0.3, bh_/2-0.3, br_-0.3, 8)], -bd_+0.5), (bay, -bd_+0.5)], 'M_GP_Slot'))
    # jack socket at the bottom of the pocket (the cord's end - build_handmic.py reads CKPT_WingLower_<s>['jack'])
    jx, jy, jz = bx, by-bh_/2+11.0, -bd_*0.45
    JV, JF, JM = lathe([(-4.0, 0.0), (-4.0, 5.5), (2.0, 5.5), (2.5, 4.8), (2.5, 0.0)], 16, mat='M_OH_Knob')     # socket (axis = face normal)
    fa.add(([(v[0]+jx*mm, v[1]+jy*mm, v[2]+jz*mm) for v in JV], JF, JM), True)
    # AIRFLOW label pill, slot (chrome rails), lever tab at the top, FEET
    lx, ly, lw, lh = WLW['label']; ax_ = sg*(HW-lx); ay_ = HH-ly
    pill(fa, ax_, ay_, lw, lh, 'AIRFLOW', 3.0)
    sx_, sy_, sw_, sh_ = WLW['slot']; sxx = sg*(HW-sx_); syy = HH-sy_
    fa.add(box(sxx-sw_/2-3.0, sxx+sw_/2+3.0, syy-sh_/2-3.0, syy+sh_/2+3.0, -0.2, 0.6, 'M_MP_Label', r=1.5))                 # dark slot plate
    for dx_ in (-sw_/2-1.0, sw_/2+1.0):
        fa.add(box(sxx+dx_-0.8, sxx+dx_+0.8, syy-sh_/2, syy+sh_/2, 0.5, 1.4, 'M_MP_Chrome', r=0.6))                         # chrome rails
    fa.add(box(sxx-sw_/2+0.2, sxx+sw_/2-0.2, syy-sh_/2+0.5, syy+sh_/2-0.5, 0.0, 0.62, 'M_GP_Slot'))                           # the slot
    tw, th, tp = WLW['tab']; ty_ = syy+sh_/2-th/2-2.0
    fa.add(box(sxx-1.6, sxx+1.6, ty_-th/2, ty_+th/2, 0.0, tp-3.0, 'M_MP_Chrome'))                                             # lever stem
    fa.add(box(sxx-tw/2, sxx+tw/2, ty_-th/2-0.5, ty_+th/2+0.5, tp-4.0, tp, 'M_CkPlacard', r=1.2))                              # light tab
    fa.add(text_vfm('FEET', 2.2, sxx, syy-sh_/2-5.2, 0.62, 'M_PL_TxtW'))
    ob = bm_.build("CKPT_WingLower_"+tag, C_MP, sharp=35); made.append(ob.name)
    jack_w = Wf @ Vector((jx*mm, jy*mm, jz*mm))
    ob['jack'] = [round(c, 4) for c in jack_w]; ob['bay'] = [round(c, 4) for c in (Wf @ Vector((bx*mm, by*mm, 0.0)))]
    ob["detail"] = ("AIRFLOW / hand-mic face (v3.1, the author: 'the hand mic and vent control ... should be under the panel' / 'should pretty much be "
                    "flush with the panel'): in the panel plane right under the wing (1.5 mm seam), v %.4f..%.4f (WL %.3f to the console top), BL %.3f-%.3f; "
                    "AIRFLOW label, vertical slot with a light lever tab ('FEET' below) inboard, hand-mic stowage hole %.0f x %.0f mm (v3.7: round, light lip, "
                    "dark pocket %.0f mm, jack at its bottom) outboard - photos 'cockpit main panel.jpg', UHQ, tan close-up, Spokesman; static (air distribution not modelled), "
                    "sizes ESTIMATED" % (vB, vT, pp(0.0, vT, 0.0).z, xi_, xo_face, bw_, bh_, bd_))
    CONSOLE_FWD[tag] = dict(face=(round(sg*xi_, 3), round(sg*xo_face, 3), round(vB, 4), round(vT, 4)), console=(round(y0_, 4), round(y1_, 4)), jack=list(ob['jack']))
    # ---- v3.0: side-console top in panel colour (every photo: the console top matches the panel - navy, tan; the inboard side stays lining
    #      grey), upward faces of CKPT_SideConsole_<s> at the top level + the stowage lid; idempotent
    sc_ = bpy.data.objects.get("CKPT_SideConsole_"+tag); npan = 0
    if sc_ is not None:
        me_ = sc_.data; mi_ = [m.name for m in me_.materials if m]
        if 'M_CkPanel' not in mi_: me_.materials.append(mat('M_CkPanel'))
        ip_ = [i for i, m in enumerate(me_.materials) if m and m.name == 'M_CkPanel'][0]; R3 = sc_.matrix_world.to_3x3()
        for pl in me_.polygons:
            c = sc_.matrix_world @ pl.center; nz = (R3 @ pl.normal).normalized().z
            if nz > 0.9 and c.z > zC-0.004: pl.material_index = ip_; npan += 1
        me_.update()
    lid_ = bpy.data.objects.get("CKPT_StowageLid_"+tag)
    if lid_ is not None and lid_.data.materials:
        for i_ in range(len(lid_.data.materials)):
            if lid_.data.materials[i_] and lid_.data.materials[i_].name == 'M_CkLiner': lid_.data.materials[i_] = mat('M_CkPanel')
    # ---- v3.0: 'NO STORAGE AREA' placard on the console top (three photos: BL 0.79-0.82, STA 3.37-3.39, near the inboard edge - here 28 mm
    #      in from the model's console edge at |BL| 0.82) - black pill, white outline + text
    Wp = Matrix(((-1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); Wp.translation = Vector((sg*(MP.get('CONSOLE_XI', CS2['x_in'])+0.028), 3.378, zC+0.0003))   # X = towards the F/O when
    pm_ = MB(); pa_ = Acc(Wp, pm_)                                                                                             # read from the seat
    pa_.add(prism(rr_loop(19.0, 6.5, 6.4, 6), 0.0, 0.4, mats=('M_MP_Label',)*3), True)
    pa_.add(frame_vfm(0.0, 0.0, 37.0, 12.0, 0.5, 0.42, 'M_PL_TxtW'))
    pa_.add(text_vfm('NO STORAGE', 2.6, 0.0, 2.0, 0.44, 'M_PL_TxtW', wmax=30.0)); pa_.add(text_vfm('AREA', 2.6, 0.0, -2.6, 0.44, 'M_PL_TxtW'))
    kill("CKPT_ConsolePlacard_"+tag); ob = pm_.build("CKPT_ConsolePlacard_"+tag, C_MP, frame=Wp, sharp=40); made.append(ob.name)
    ob["detail"] = "'NO STORAGE AREA' placard on the side-console top (v3.0; photos - triangulated BL 0.79-0.82, STA 3.37-3.39)"
    CONSOLE_FWD[tag]['top_faces_panel'] = npan
# =================================================================== 1c. v3.0: glareshield soffit + under-lip lights on it  [photos]
# mainpanel_geom SOFFIT: ruled surface from the panel top edge (v 0.153 = the RWP top, |u| <= u_end) up to the glareshield face's lower edge
# (read from CKPT_Glareshield: lowest, then aft-most vertex per BL bin - as build_wsframe.py), 3 mm shell, glareshield face colour.  The
# flood housings (BL +-0.39, 30 mm forward of the lip) and spot lamps (BL +-0.152, STA 3.220) of build_glare.py 6b hung under the old level
# underside - now above the soffit - and are rebuilt here on the soffit (same sizes / materials, local Z = the soffit's outward normal).
SF = MP['SOFFIT']; kill("CKPT_GS_Soffit"); kill("GS_UnderLights")
gso = bpy.data.objects.get("CKPT_Glareshield")
GV = [gso.matrix_world @ v.co for v in gso.data.vertices] if gso else []
_GV7 = MP['GLARE'].get('v7')
def lip_at(u):
    if _GV7:                    # v3.3: glareshield v7 - the face's lower edge on the FGP plane, from the same parameters (glare_v7.py
        G = MP['GLARE']; a = abs(u)   # v7_zb / face_y; its closed underside reaches lower, forward, so 'lowest vertex' found the deck)
        zb = G['zb_c'] if (a <= _GV7['zb_u1'] or _GV7.get('v76')) else G['zb_c']+(_GV7['zb_end']-G['zb_c'])*min(1.0, (a-_GV7['zb_u1'])/(_GV7['face_end_u']-_GV7['zb_u1']))
        return Vector((u, G['lip_sta']-G['lean_k']*(zb-G['zb_c']), zb))
    S = [p for p in GV if abs(abs(p.x)-abs(u)) < 0.006 and (p.x*u >= 0 or abs(u) < 0.006)]
    if not S: return Vector((u, 3.270, 2.752))
    zmin = min(p.z for p in S); L = [p for p in S if p.z < zmin+0.003]; q = max(L, key=lambda p: p.y)
    return Vector((u, q.y, q.z))
UE = SF['u_end']; U0 = MP['PANEL_SHOULDER'][0][0]; NI = SF['nu']; _RE_U = {}
if _GV7 and SF.get('u_end_v7'):         # v3.4 (v0.57): with the v7 glareshield the light-grey wedge of build_wsframe is gone, so the soffit runs
    UE = SF['u_end_v7']                 # on outboard over the panel shoulder / wing top to the glareshield hook (closes the slot between the panel
    def _vtop(a):                       # top and the glareshield bottom above the ear's tip, which showed the fuselage through it)
        S_ = MP['PANEL_SHOULDER']
        if a <= S_[0][0]: return SF['v_front']
        for (u1, v1), (u2, v2) in zip(S_[:-1], S_[1:]):
            if a <= u2: return v1+(v2-v1)*(a-u1)/(u2-u1)
        return MP['WING']['top_v0']+MP['WING']['top_slope']*(a-S_[-1][0])
    _uo = [0.502, 0.520, 0.540, 0.5745, 0.595, UE]
    us_ = [-u for u in reversed(_uo)]+[-U0]+[-U0+0.006+(2*U0-0.012)*k/NI for k in range(NI+1)]+[U0]+_uo; NU = len(us_)-1
    FR = [pp(u, _vtop(abs(u)), 0.0005) for u in us_]
    if _GV7.get('v76'):                 # v3.10 (v0.70, glareshield v7.6): the soffit ends on the trim diagonal - panel top at |BL| U0 (= diag[0])
        _D1 = MP['GLARE']['v76']['diag'][1]   # up to the face bottom at diag[1]; outboard of it the light shelf of glare_v76.py (photos)
        us_ = [-U0]+[-U0+0.006+(2*U0-0.012)*k/NI for k in range(NI+1)]+[U0]; NU = len(us_)-1
        FR = [pp(u, _vtop(abs(u)), 0.0005) for u in us_]; _RE_U = {0: -_D1, NU: _D1}
else:
    us_ = [-UE, -U0]+[-U0+0.006+(2*U0-0.012)*k/NI for k in range(NI+1)]+[U0, UE]; NU = len(us_)-1
    FR = [pp(u, SF['v_front'], 0.0005) for u in us_]
    for k in (0, NU):                                          # outboard ends: down to the fairing tip (= build_wsframe Q0, shoulder point)
        FR[k] = pp(us_[k], MP['PANEL_SHOULDER'][1][1], 0.004)
RE = [lip_at(_RE_U.get(k_, u))+Vector((0, -0.0008, -0.0004)) for k_, u in enumerate(us_)]
sm = MB(); V = []; F = []; t_ = 0.003
for k in range(NU+1):
    a, b = FR[k], RE[k]; d = (b-a).normalized(); nrm = Vector((1, 0, 0)).cross(d).normalized()
    if nrm.z > 0: nrm = -nrm                                # outward = down-aft
    V += [tuple(a), tuple(b), tuple(a-nrm*t_), tuple(b-nrm*t_)]
for k in range(NU):
    i, j = 4*k, 4*(k+1)
    F += [(i, j, j+1, i+1), (i+2, i+3, j+3, j+2), (i, i+2, j+2, j), (i+1, j+1, j+3, i+3)]
F += [(0, 1, 3, 2), (4*NU, 4*NU+2, 4*NU+3, 4*NU+1)]
sm.add(V, F, 'M_CkGlare', smooth=False)
ob = sm.build("CKPT_GS_Soffit", C_MP, sharp=30); made.append(ob.name)
ob["detail"] = ("Glareshield soffit (v3.0, the author: 'the underside of the glareshield has a panel over it. That lines up pretty much exactly "
                "with the top of the annunciation panel'): from the panel top edge v %.3f (= the red warning strip's top) up to the glareshield "
                "face's lower edge, |BL| <= %.3f (the light-grey fairing / skirt of build_wsframe.py outboard), glareshield face colour" % (SF['v_front'], UE))
SOFFIT_INFO = dict(front=[round(c, 4) for c in FR[NU//2]], rear=[round(c, 4) for c in RE[NU//2]],
                   slope_deg=round(math.degrees(math.atan2(RE[NU//2].z-FR[NU//2].z, RE[NU//2].y-FR[NU//2].y)), 1))
def soffit_at(u, y):
    """point + outward normal on the soffit at BL u, STA y"""
    k = min(range(NU+1), key=lambda i: abs(us_[i]-u)); a, b = FR[k], RE[k]
    t = max(0.0, min(1.0, (y-a.y)/max(1e-6, b.y-a.y))); p = a.lerp(b, t); p.x = u
    d = (b-a).normalized(); nrm = Vector((1, 0, 0)).cross(d).normalized()
    if nrm.z > 0: nrm = -nrm
    return p, nrm, d
ub = MB()
for sg in (1, -1):
    for (bu, back, hx, hy, dep, lens) in ((0.390, 0.030, 32.0, 7.5, 13.0, (24.0, 3.2)), (0.152, None, 7.0, 7.0, 9.0, (4.6, 4.6))):
        u_ = sg*bu; y_ = (lip_at(u_).y-back) if back is not None else 3.220
        p_, n_, d_ = soffit_at(u_, y_); Z_ = n_; X_ = Vector((-1.0, 0.0, 0.0)); Y_ = Z_.cross(X_).normalized()
        Wu = Matrix(((X_.x, Y_.x, Z_.x, 0), (X_.y, Y_.y, Z_.y, 0), (X_.z, Y_.z, Z_.z, 0), (0, 0, 0, 1))); Wu.translation = p_+n_*0.0003
        ua = Acc(Wu, ub)
        if hx > 10:
            ua.add(prism(rr_loop(hx, hy, hy-0.5, 6), 0.0, dep*0.55, bev=2.5, nb=2, mats=('M_GS_Flood',)*3), True)      # v3.0: flatter on the slope
            ua.add(box(-lens[0], lens[0], -lens[1], lens[1], dep*0.55-0.2, dep*0.55+0.35, 'M_GS_FloodLens', r=1.5))
        else:
            ua.add(lathe([(0.0, 0.0), (0.0, hx), (dep-1.5, hx), (dep, hx-1.5), (dep, 0.0)], 20, mat='M_GS_Flood'), True)
            ua.add(lathe([(dep-0.1, 0.0), (dep-0.1, lens[0]), (dep+0.5, lens[0]-0.6), (dep+0.6, 0.0)], 16, mat='M_GS_FloodLens'), True)
C_GS_ = bpy.data.collections.get("INT_Glareshield") or C_MP
ob = ub.build("GS_UnderLights", C_GS_, sharp=40); made.append(ob.name)
ob["detail"] = ("Lights under the glareshield (v3.0: on the soffit, build_mainpanel.py 1c; v4-v5.7 under the level underside, build_glare.py 6b): "
                "flood-light housings at BL +-0.39 30 mm forward of the lip (64 x 15 mm, lamp lens) and spot lamps over FLAPS OVR / COM1 HOT at "
                "BL +-0.152, STA 3.220 - positions / sizes ESTIMATED")
# =================================================================== 2. DU-870 display units  [UHQ] [DU]
BW, BH = MP['BW'], MP['BH']; DP = MP['DU_PROUD']; apw, aph, apy, apr = MP['DU_AP']
DPm = DP*1000; APW, APH, APY, APR = apw*1000/2, aph*1000/2, apy*1000, apr*1000
NL = 36                                     # rr_loop(.., 8): 4 x 9 corner points - loops correspond corner by corner
def shifted(loop, dy): return [(x, y+dy) for x, y in loop]
exec(open(SCR+r"\build_du.py", encoding="utf-8").read())                 # v4: du_build (DU-870 display unit + key strip)
for nm, uc in MP['DU_U'].items():
    # v4 (2026-10-16, the author: 'the screen is a separate unit from the 7 buttons and knob ... highest detail possible again with screw
    # placement'; 'the screws are sunken similar to the CDU'): the bezel is build_du.py (display unit + separate key strip, same outline,
    # same node names); the panel-hole cutter, CRT faceplate and cover glass stay here
    W = pframe(uc, 0.0, 0.0)
    Acc(W, CUTMP).add(prism([(x, y) for x, y in rr_loop(BW*500+0.15, BH*500+0.15, 6.1, 8)], -25.0, 0.6, mats=('M_DU_Mask',)*3), True)
    du_build(nm, W, C_MP, made)
    scr_w, scr_h = MP['DU_SCR']
    # CRT faceplate (render target) + cover glass - names kept from v1
    d_apex = DP-MP['DU_SCREEN_RECESS']; sag = MP['DU_SAG']; ni, nj = 14, 16; Vs = []; Fs = []; UV = []
    for j in range(nj+1):
        for i in range(ni+1):
            a_ = i/ni-0.5; b_ = j/nj-0.5
            Vs.append(pp(uc-a_*scr_w, apy+b_*scr_h, d_apex-sag*((2*a_)**2+(2*b_)**2)/2)); UV.append((i/ni, j/nj))
    for j in range(nj):
        for i in range(ni):
            k = j*(ni+1)+i; Fs.append((k, k+ni+1, k+ni+2, k+1))
    centre = pp(uc, apy, d_apex)
    me = bpy.data.meshes.new("CKPT_DU_%s_Screen" % nm); me.from_pydata([tuple(p-centre) for p in Vs], [], Fs); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for poly_ in me.polygons:
        for li in poly_.loop_indices: uvl.data[li].uv = UV[me.loops[li].vertex_index]
    me.materials.append(mat('M_DU_%s_Screen' % nm)); me.shade_smooth()
    os_ = bpy.data.objects.new(me.name, me); C_MP.objects.link(os_); os_.location = centre
    os_["detail"] = ("DU-870 CRT faceplate v2: lit raster %.0f x %.0f mm (8:7, UHQ), domed %.0f mm, UV 0-1 = gauge render target (u -> F/O side)"
                     % (scr_w*1000, scr_h*1000, sag*1000)); made.append(os_.name)
    g0 = pp(uc, apy, d_apex+MP['DU_GLASS_GAP'])
    gq = [pp(uc-a_*(scr_w+0.003), apy+b_*(scr_h+0.003), d_apex+MP['DU_GLASS_GAP'])-g0 for (a_, b_) in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]
    me = bpy.data.meshes.new("CKPT_DU_%s_Glass" % nm); me.from_pydata([tuple(p) for p in gq], [], [(0, 3, 2, 1)]); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.polygons[0].loop_indices, ((0, 0), (0, 1), (1, 1), (1, 0))): uvl.data[li].uv = uv
    me.materials.append(mat('M_CkGlass'))
    og = bpy.data.objects.new(me.name, me); C_MP.objects.link(og); og.location = g0
    og["detail"] = "Cover glass (single plane, anti-glare layer), %.0f mm in front of the CRT apex" % (MP['DU_GLASS_GAP']*1000); made.append(og.name)
# v4.1 DU FREEZE: UV_TEX + props back on the rebuilt DU parts (same topology), see above
DU_UV_LOG = {'restored': 0, 'changed': []}
for _n, _d in DU_UV.items():
    _o = bpy.data.objects.get(_n)
    if _o is None: DU_UV_LOG['changed'].append(_n + ' (missing)'); continue
    _m = _o.data
    if ([len(_p.vertices) for _p in _m.polygons], [_l.vertex_index for _l in _m.loops]) != _d['sig']: DU_UV_LOG['changed'].append(_n); continue
    _lay = _m.uv_layers.get('UV_TEX') or _m.uv_layers.new(name='UV_TEX')
    for _k, _uv in enumerate(_d['uv']): _lay.data[_k].uv = _uv
    _m.uv_layers.active = _lay; _o['tex_set'] = 'DU'; _o['tex_master'] = _d['master']; DU_UV_LOG['restored'] += 1
if DU_UV_LOG['changed']: print('WARNING DU FREEZE: topology changed - UV_TEX NOT restored for', DU_UV_LOG['changed'])
print('DU FREEZE: UV_TEX restored on %d parts' % DU_UV_LOG['restored'])
# v4.2 (2026-10-19, DU textures in the sim - tools/ck/du_uv/_du_tex_assign.py): the paint faces of the restored parts go back on
# M_DU_Bezel_TX (only when that material exists = the textures are applied); screens, glass, legends, ticks and the logo keep theirs
_TX = bpy.data.materials.get('M_DU_Bezel_TX'); _DU_TX = ('M_DU_Face', 'M_DU_Strip', 'M_DU_Mask', 'M_DU_Cell', 'M_DU_Key', 'M_GP_Screw'); _ntx = 0
if _TX is not None:
    for _n in DU_UV:
        _o = bpy.data.objects.get(_n)
        if _o is None or _n in DU_UV_LOG['changed']: continue
        _names = [_s.material.name if _s.material else '' for _s in _o.material_slots]
        if 'M_DU_Bezel_TX' not in _names: _o.data.materials.append(_TX); _names.append('M_DU_Bezel_TX')
        _k = _names.index('M_DU_Bezel_TX')
        for _p in _o.data.polygons:
            if _names[_p.material_index] in _DU_TX: _p.material_index = _k
        _o['du_tex'] = 1; _ntx += 1
    print('DU TEX: M_DU_Bezel_TX re-applied on %d parts' % _ntx)
# =================================================================== 2b. v2.7: slip indicators (inclinometers) above the PFDs  [UHQ]
# the author (v0.25c bug report): 'PFDs are missing analog turn coordinator ball above them'.  UHQ photo: a black curved housing ('smile',
# ends ~8 mm higher than the middle) centred over each PFD, ~60 x 12 mm, its bottom ~6 mm above the DU bezel, with the tube window in
# the middle third (light background, black ball, two reference wires).  Sizes from the DU bezel width (173.5 mm) - ESTIMATED +-2 mm.
# Ball = node CKPT_SlipInd_<L|R>_Ball (origin on the arc centre, clip slip_ball_<l|r>: rotation about the panel normal -10 / 0 / +10 deg
# at frames 0 / 50 / 100 = ball full left / centre / full right; make_cfg slip_components from TURN COORDINATOR BALL).
SR = 60.0                                                   # arc radius of the tube / ball path (mm)
def arcp(r, a): return (r*math.sin(math.radians(a)), SR-r*math.cos(math.radians(a)))    # angle a from straight down, + = pilot's right
def sector(r1, r2, a0, a1, n=24, cap0=False, cap1=False, nc=8):
    """annular sector (local mm, CCW) round the arc centre (0, SR); optional semicircular end caps"""
    P_ = [arcp(r2, a0+(a1-a0)*k/n) for k in range(n+1)]
    h = (r2-r1)/2; rc = (r1+r2)/2
    if cap1:
        c = arcp(rc, a1); ur = (math.sin(math.radians(a1)), -math.cos(math.radians(a1))); t = (math.cos(math.radians(a1)), math.sin(math.radians(a1)))
        P_ += [(c[0]+h*(math.cos(math.pi*k/nc)*ur[0]+math.sin(math.pi*k/nc)*t[0]), c[1]+h*(math.cos(math.pi*k/nc)*ur[1]+math.sin(math.pi*k/nc)*t[1])) for k in range(1, nc)]
    P_ += [arcp(r1, a1+(a0-a1)*k/n) for k in range(n+1)]
    if cap0:
        c = arcp(rc, a0); ur = (math.sin(math.radians(a0)), -math.cos(math.radians(a0))); t = (-math.cos(math.radians(a0)), -math.sin(math.radians(a0)))
        P_ += [(c[0]+h*(-math.cos(math.pi*k/nc)*ur[0]+math.sin(math.pi*k/nc)*t[0]), c[1]+h*(-math.cos(math.pi*k/nc)*ur[1]+math.sin(math.pi*k/nc)*t[1])) for k in range(1, nc)]
    return P_
SL_V = BH/2+0.006+0.0055                                    # housing centre (bottom of the middle 6 mm above the bezel top)
SLIP = {}
for nm, sx in (('PFD_L', 'L'), ('PFD_R', 'R')):
    uc = MP['DU_U'][nm]; W = pframe(uc, SL_V, 0.0); sb = MB(); sa = Acc(W, sb); BODY = 'CKPT_SlipInd_%s' % sx
    R1, R2, AE, AW = SR-5.5, SR+5.5, 25.0, 13.0             # housing band, end angle, window half angle
    sa.add(prism(sector(R1, R2, -AE, AE, 30, True, True), -1.0, 3.2, mats=('M_SLIP_Body',)*3))                       # back
    sa.add(prism(sector(R1, R2, -AE, -AW, 12, True, False), 3.0, 9.0, bev=0.8, nb=2, mats=('M_SLIP_Body',)*3), True)   # frame ends
    sa.add(prism(sector(R1, R2, AW, AE, 12, False, True), 3.0, 9.0, bev=0.8, nb=2, mats=('M_SLIP_Body',)*3), True)
    sa.add(prism(sector(R1, R1+2.0, -AW-0.5, AW+0.5, 16), 3.0, 9.0, bev=0.5, nb=1, mats=('M_SLIP_Body',)*3), True)    # window top / bottom rails
    sa.add(prism(sector(R2-2.0, R2, -AW-0.5, AW+0.5, 16), 3.0, 9.0, bev=0.5, nb=1, mats=('M_SLIP_Body',)*3), True)
    def strip(r1, r2, a0, a1, z, m, n=20):
        V_ = []
        for k in range(n+1):
            a = a0+(a1-a0)*k/n; V_ += [arcp(r1, a), arcp(r2, a)]
        return [(x*mm, y*mm, z*mm) for x, y in V_], [(2*k, 2*k+2, 2*k+3, 2*k+1) for k in range(n)], [m]*n
    sa.add(strip(R1+1.8, R2-1.8, -AW+0.2, AW-0.2, 3.25, 'M_SLIP_Back'))
    for a_ in (-3.6, 3.6):                                                                                              # reference wires
        w_ = [arcp(R1+1.8, a_-0.17), arcp(R2-1.8, a_-0.17), arcp(R2-1.8, a_+0.17), arcp(R1+1.8, a_+0.17)]
        sa.add(([(x*mm, y*mm, 8.15*mm) for x, y in w_], [(0, 3, 2, 1)], ['M_SLIP_Wire']))
    sa.add(strip(R1+1.6, R2-1.6, -AW+0.1, AW-0.1, 8.6, 'M_IN_Glass'))
    # ball node: origin on the arc centre, ball on the 60 mm path at the bottom
    Wb = W @ T(0.0, SR, 0.0)
    b_ = part(BODY+'_Ball', Wb, None, _body=BODY, control='SLIP_%s' % sx, part='inclinometer ball', motion='rotation_euler.z (+ = ball to the pilot\'s right)',
              rest='0', msfs_node=1, anim_clip='slip_ball_%s' % sx.lower(), anim_kind='RZ', anim_keys=[-10.0, 0.0, 10.0])
    b_.add(lathe([(4.8-3.1*math.cos(math.pi*k/12), 3.1*math.sin(math.pi*k/12)) for k in range(13)], 20, c=(0.0, -SR), mat='M_SLIP_Ball'), True)
    # v2.8: hidden TO / GA button = invisible click box over the whole housing (make_cfg slip_components -> L:DO328_TOGA_N)
    ck = part(BODY+'_Click', W, None, _body=BODY, control='TOGA_%s' % sx, part='click spot (hidden TO/GA button)', msfs_node=1, motion='-', rest='-')
    ck.add(box(-31.0, 31.0, -8.0, 13.0, 9.6, 10.6, 'M_OH_Click'))
    realize(BODY, sb, W, C_MP, detail=("Slip indicator (inclinometer) v2.7 over %s (UHQ photo): black curved housing 62 x 11 mm on a %.0f mm arc, "
            "tube window +-%.0f deg with light background, black ball r 3.1 mm, two reference wires; ball = child %s_Ball (clip slip_ball_%s)"
            % (nm, SR, AW, BODY, sx.lower())))
    SLIP[sx] = [round(v, 4) for v in pp(uc, SL_V, 0.0)]
# =================================================================== 3. standby horizon + altimeter/airspeed (3ATI)  [UHQ]
def octo(hx, hy, c, n=64):
    """chamfered-square loop sampled by angle (k-th point on the ray at 2 pi k / n) so it corresponds point-by-point with circ(r, n)"""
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
# v2.2 (standby pass, 2026-10-07): the author "detail and activate the two standby instruments".  UHQ photo: the black dial fills ~0.85 of
# the case width (window r 35 mm, was 30 / 33.5); ADI: chrome PULL TO CAGE knob lower right on a dark ring, yellow miniature airplane
# (bars from the sphere edge to 0.25 R with inner drops, dark side brackets, centre dot) in front of the sphere; ALT: BARO knob lower
# left, datum-adjuster screw upper right (TMJ Navigation 2.6.3).  The dials are gauge render targets ($STBY_ADI / $STBY_ALT, Stby gauge).
STBY_WIN = 35.0
for nm, (u, v, w, h), knob, what, dmat in (('CKPT_StbyADI', MP['STBY_ADI'], (32.0, -32.0), 'standby attitude indicator 1FM', 'M_STBY_ADI_Dial'),
                                            ('CKPT_StbyAlt', MP['STBY_ALT'], (-32.0, -32.0), 'standby altimeter / airspeed indicator 1FB', 'M_STBY_ALT_Dial')):
    win_r = STBY_WIN
    SK = MP['STBY_SINK']*1000                                   # v2.3: sunk into the panel, case face 1.5 mm proud
    W = pframe(u, v, -MP['STBY_SINK']); body = MB(); st = Acc(W, body); BODY = nm
    ol = octo(w/2, h/2, 11.0); oi = octo(w/2-1.5, h/2-1.5, 10.0)
    st.add(ring_loft([(ol, -30.0), (ol, 12.0), (oi, 13.0), (circ(win_r+2.0, 64), 13.0), (circ(win_r, 64), 11.5),
                      (circ(win_r, 64), 4.0), (circ(win_r+2.0, 64), -2.0)], 'M_IN_Case'))
    Acc(W, CUTMP).add(prism(octo(w/2+0.15, h/2+0.15, 11.0), SK-22.0, SK+0.6, mats=('M_DU_Mask',)*3), True)
    st.add(lathe([(11.2, 0.0), (11.2, win_r+0.2), (11.6, win_r+0.2), (12.4, 0.0)], 48, mat='M_IN_Glass'), True)   # domed glass
    dl = part(nm+'_Dial', W, None, _body=BODY, control=nm, part='dial', legend='gauge render target (UV 0-1, u -> F/O side)', motion='-', rest='-')
    V = [(win_r*math.cos(2*math.pi*k/64)*mm, win_r*math.sin(2*math.pi*k/64)*mm, 4.2*mm) for k in range(64)]
    dl.add((V+[(0.0, 0.0, 4.2*mm)], [(k, (k+1) % 64, 64) for k in range(64)], [dmat]*64))
    kx, ky = knob
    st.add(lathe([(12.9, 6.9), (13.5, 6.9), (13.8, 6.4), (13.8, 5.5), (12.9, 5.5)], 48, c=(kx, ky), mat='M_STBY_Bracket'))   # knob ring
    Wk = W @ T(kx, ky, 0.0)
    if 'ADI' in nm:
        # miniature airplane (photo): bars +-(8.8 .. 21.7) mm, 1.4 mm high, 3.5 mm inner drops, dark brackets to the case, centre dot
        for s_ in (-1, 1):
            st.add(box(min(s_*8.8, s_*21.9), max(s_*8.8, s_*21.9), -0.7, 0.7, 6.2, 7.2, 'M_STBY_Plane', r=0.3))
            st.add(box(min(s_*8.8, s_*10.0), max(s_*8.8, s_*10.0), -3.5, 0.7, 6.2, 7.2, 'M_STBY_Plane', r=0.3))
            st.add(box(min(s_*21.5, s_*29.0), max(s_*21.5, s_*29.0), -1.7, -0.1, 5.4, 6.4, 'M_STBY_Bracket'))
            st.add(lathe([(6.4, 0), (6.4, 1.0), (6.9, 0.8), (7.0, 0)], 12, c=(s_*26.5, -0.9), mat='M_GP_Screw'))
        st.add(box(-0.9, 0.9, -0.9, 0.9, 6.2, 7.2, 'M_STBY_Plane', r=0.4))
        kb = part(nm+'_KNOB', Wk, None, _body=BODY, control='STBY_CAGE', kind='knob', part='knob', legend='PULL TO CAGE',
                  motion='pull: location.z +4 mm while L:DO328_STBY_CAGE = 1', rest='in (0)', msfs_node=1,
                  anim_clip='stby_cage', anim_kind='LZ', anim_keys=[0.0, 0.002, 0.004])
        kb.add(prism(circ(5.2, 48), 12.8, 18.0, bev=1.0, nb=3, mats=('M_MP_Chrome',)*3), True)
        for t_, y_ in (('PULL', 1.75), ('TO', 0.0), ('CAGE', -1.75)): kb.add(text_vfm(t_, 0.95, 0.0, y_, 18.03, 'M_PL_TxtDark', wmax=4.6))
    else:
        st.add(lathe([(12.95, 0), (12.95, 1.9), (13.4, 1.7), (13.6, 0)], 16, c=(35.0, 30.0), mat='M_GP_Screw'))       # datum adjuster
        st.add(box(34.9-1.5, 35.1+1.5, 29.8, 30.2, 13.55, 13.7, 'M_STBY_Bracket'))
        kb = part(nm+'_KNOB', Wk, None, _body=BODY, control='STBY_BARO', kind='knob', part='knob', legend='BARO',
                  motion='rotation_euler.z: 36 deg per hPa (L:DO328_STBY_BARO)', rest='0', msfs_node=1,
                  anim_clip='stby_baro', anim_kind='RZ', anim_keys=[0.0, -180.0, -360.0])
        kb.add(prism(fluted(5.2, 20, 0.08, 80), 12.8, 19.0, bev=0.8, nb=2, mats=('M_OH_Knob',)*3), True)
        kb.add(text_vfm('BARO', 1.3, 0.0, 0.0, 19.03, 'M_OH_KnobLine', wmax=6.4))
    ob = realize(BODY, body, W, C_MP, detail="%s, 3ATI case %.1f x %.1f mm (UHQ edge fit), window %.0f mm (UHQ: 0.85 of the case), "
                 "knob at the lower %s corner; dial = gauge render target %s" % (what, w, h, 2*win_r, 'right' if kx > 0 else 'left',
                                                                                 '$STBY_ADI' if 'ADI' in nm else '$STBY_ALT'))
    ob['_uv'] = [round(u, 4), round(v, 4)]
    dme = bpy.data.objects[nm+'_Dial'].data; uvl = dme.uv_layers.new(name='UVMap')        # UV 0-1 over the window disc
    for lp in dme.loops:
        co = dme.vertices[lp.vertex_index].co; uvl.data[lp.index].uv = (0.5+co.x/(2*win_r*mm), 0.5+co.y/(2*win_r*mm))
# =================================================================== 4. CD-850 clearance-delivery control display head  [CDH] [UHQ]
cd = MP['CDH']; fg = MP['CDH_FIG']; ux0, ux1, uy0, uy1 = fg['unit']
sxf = cd['w']/(ux1-ux0); syf = cd['h']/(uy1-uy0); fcx = (ux0+ux1)/2; fcy = (uy0+uy1)/2
def fxy(x, y): return ((x-fcx)*sxf, (fcy-y)*syf)
W = pframe(cd['u'], cd['v'], 0.0); body = MB(); st = Acc(W, body); BODY = 'CKPT_CDH'; ZF = cd['proud']
st.add(prism(rr_loop(cd['w']/2, cd['h']/2, 1.5, 3), -2.0, ZF, bev=0.8, nb=2, mats=('M_CDH_Body',)*3), True)
dx0, dx1, dy0, dy1 = fg['disp']; (a0, b0), (a1, b1) = fxy(dx0, dy1), fxy(dx1, dy0)
lx0, lx1, ly0, ly1 = fg['lcd']; (c0, e0), (c1, e1) = fxy(lx0, ly1), fxy(lx1, ly0)
fr = Acc(W @ T((a0+a1)/2, (b0+b1)/2, 0.0), body)
# v2.6 (v0.24a, the author: 'the panel mounted backup radio ... the screen is grey'): the LCD (ZF-0.8) and its glass (ZF-0.2) sat INSIDE the
# solid unit body (top face at ZF) - the grey seen in the window was the body face.  Frame 1.0 mm proud now (was 0.5), LCD 0.45 mm in
# front of the body face, glass 0.85.
fr.add(ring_loft([(rr_loop((a1-a0)/2, (b1-b0)/2, 2.5, 4), ZF-0.3), (rr_loop((a1-a0)/2, (b1-b0)/2, 2.5, 4), ZF+1.0),
                  (rr_loop((c1-c0)/2+0.4, (e1-e0)/2+0.4, 1.2, 4), ZF+1.0), (rr_loop((c1-c0)/2+0.4, (e1-e0)/2+0.4, 1.2, 4), ZF-1.0)], 'M_CDH_Frame'))
lcdW = W @ T((c0+c1)/2, (e0+e1)/2, ZF+0.45)
lcd = part('CKPT_CDH_LCD', lcdW, None, _body=BODY, control='CDH', part='display', legend='COM / NAV frequencies, 123 AUDIO TX SQ EMRG',
           colour='LCD', motion='-', rest='-', msfs_node=1, screen='$CDH')      # v2.3: gauge screen (DO328/Cdh, panel.cfg VCockpit13)
hw_, hh_ = (c1-c0)/2, (e1-e0)/2
lcd.add(([(-hw_*mm, -hh_*mm, 0.0), (hw_*mm, -hh_*mm, 0.0), (hw_*mm, hh_*mm, 0.0), (-hw_*mm, hh_*mm, 0.0)], [(0, 1, 2, 3)], ['M_CDH_LCD']))
# v2.3 (the author: 'standby radio is ready for glass and coding'): cover glass (DU glass material) 0.6 mm in front of the LCD, inside the frame
Acc(W @ T((c0+c1)/2, (e0+e1)/2, ZF+0.85), body).add(([(x*mm, y*mm, 0.0) for x, y in rr_loop(hw_+0.3, hh_+0.3, 1.1, 4)],
                                                    [tuple(range(len(rr_loop(hw_+0.3, hh_+0.3, 1.1, 4))))], ['M_CkGlass']))
CDH_LCD_MM = (round(2*hw_, 2), round(2*hh_, 2))
bw_, bh_ = fg['btn'][0]*sxf, fg['btn'][1]*syf
for bn, bx, by, legs in (('XFER', fg['xfer'], fg['row_y'], None), ('EMRG', fg['emrg'], fg['row_y'], ('EMRG',)), ('NAVAUD', fg['navaud'], fg['row_y'], ('NAV', 'AUDIO')),
                         ('SQ', fg['sq'][0], fg['sq'][1], ('SQ',))):
    x_, y_ = fxy(bx, by); Wb = W @ T(x_, y_, ZF)
    Acc(Wb, body).add(ring_loft([(rr_loop(bw_/2+0.8, bh_/2+0.8, 1.2, 3), -0.3), (rr_loop(bw_/2+0.8, bh_/2+0.8, 1.2, 3), 0.6),
                                 (rr_loop(bw_/2+0.2, bh_/2+0.2, 1.0, 3), 0.6), (rr_loop(bw_/2+0.2, bh_/2+0.2, 1.0, 3), -0.3)], 'M_CDH_Frame'))
    b_ = part('CKPT_CDH_'+bn, Wb, None, _body=BODY, control='CDH_'+bn, kind='pb', part='button', legend=' '.join(legs) if legs else 'transfer arrow',
              motion='push: location.z -1.0 mm', rest='out (0)', msfs_node=1,                     # v2.3: click node + push clip
              anim_clip='cdh_'+bn.lower(), anim_kind='LZ', anim_keys=[0.0, -0.0005, -0.001])
    b_.add(prism(rr_loop(bw_/2, bh_/2, 1.0, 3), -1.0, 2.6, bev=0.4, nb=2, mats=('M_CDH_Btn',)*3), True)
    if legs is None:                                          # transfer key: bent arrow
        b_.add(box(-3.0, 2.6, -0.3, 0.3, 2.6, 2.72, 'M_CDH_Leg')); b_.add(box(2.2, 2.8, -1.6, 0.3, 2.6, 2.72, 'M_CDH_Leg'))
        b_.add(([(-3.4*mm, 0.0, 2.72*mm), (-2.2*mm, -0.9*mm, 2.72*mm), (-2.2*mm, 0.9*mm, 2.72*mm)], [(0, 1, 2)], ['M_CDH_Leg']))
    elif len(legs) == 1: b_.add(text_vfm(legs[0], 1.5, 0.0, 0.0, 2.65, 'M_CDH_Leg', wmax=bw_-2.0))
    else:
        b_.add(text_vfm(legs[0], 1.3, 0.0, 1.0, 2.65, 'M_CDH_Leg', wmax=bw_-2.0)); b_.add(text_vfm(legs[1], 1.3, 0.0, -1.0, 2.65, 'M_CDH_Leg', wmax=bw_-2.0))
for (x, y) in fg['screws']:
    x_, y_ = fxy(x, y); st.add(lathe([(ZF-0.3, 0), (ZF-0.3, fg['screw_r']*sxf), (ZF+0.3, fg['screw_r']*sxf*0.85), (ZF+0.45, 0)], 12, c=(x_, y_), mat='M_GP_Screw'), True)
kx, ky = fxy(fg['knob'][0], fg['knob'][1]); Ro, Ri = fg['knob'][2]*sxf, fg['knob'][3]*sxf; Wk = W @ T(kx, ky, ZF)
ko = part('CKPT_CDH_TUNE_O', Wk, None, _body=BODY, control='CDH_TUNE', kind='knob', part='outer knob (MHz)', motion='rotation_euler.z', rest='0',
          msfs_node=1, anim_clip='cdh_tune_o', anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])      # v2.3: 24 detents per turn
ko.add(ring_loft([(fluted(Ro, 30, 0.05, 120), 0.0), (fluted(Ro, 30, 0.05, 120), 7.0), (circ(Ro-0.8, 120), 7.6), (circ(Ri+0.6, 120), 7.6), (circ(Ri+0.6, 120), 0.0)], 'M_OH_Knob'))
ki = part('CKPT_CDH_TUNE_I', Wk, 'CKPT_CDH_TUNE_O', _body=BODY, control='CDH_TUNE', kind='knob', part='inner knob (kHz)', motion='rotation_euler.z', rest='0',
          msfs_node=1, anim_clip='cdh_tune_i', anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])
ki.add(prism(fluted(Ri, 24, 0.07, 96), 6.0, 14.0, bev=0.8, nb=2, mats=('M_OH_Knob',)*3), True)
tx, ty = fxy(*fg['tune']); st.add(text_vfm('TUNE', 1.6, tx, ty, ZF+0.12, 'M_CDH_Leg'))
lx, ly = fxy(*fg['logo']); st.add(text_vfm('Honeywell', 1.4, lx, ly, ZF+0.12, 'M_CDH_Leg'))
realize(BODY, body, W, C_MP, detail=("Honeywell CD-850 clearance-delivery control display head, 8.33/25 kHz version (PRIMUS II pilot's guide "
        "A28-1146-121 fig. 13-3/13-4: transfer / EMRG / NAV AUDIO keys, SQ key, concentric TUNE knob, LCD with COM + NAV lines); face "
        "%.1f x %.1f mm from the UHQ photo, layout scaled from fig. 13-4; BL %+.4f above the gear panel" % (cd['w'], cd['h'], cd['u'])))
_lo = bpy.data.objects['CKPT_CDH_LCD']; _me = _lo.data; _uvl = _me.uv_layers.new(name='UVMap')          # v2.3: gauge UVs 0-1 (u -> F/O side)
_xs = [v.co.x for v in _me.vertices]; _ys = [v.co.y for v in _me.vertices]
for _lp in _me.loops:
    _co = _me.vertices[_lp.vertex_index].co
    _uvl.data[_lp.index].uv = ((_co.x-min(_xs))/(max(_xs)-min(_xs)), (_co.y-min(_ys))/(max(_ys)-min(_ys)))
# =================================================================== 5. red warning panel (RWP)  [UHQ] [TMJ 31 Fig. 42]
# v2.8: TMJ 31 Fig. 42 - LH ENG FIRE / RH ENG FIRE full-height end cells, the 7 middle cells split into an upper and a lower lens
# (15 warnings + 1 spare, mainpanel_geom RWP_LEG).  Dead front: smoked lens (M_RWP_Lens), lettering barely visible (M_RWP_Leg);
# lit twin per warning CKPT_RWP_<key>_Lit = dim red lens glow (M_OH_LitRg) + red lettering (M_OH_LitR), shown while L:DO328_RWP_<key> = 1.
rw = MP['RWP']; W = pframe(rw['u'], rw['v'], 0.0); body = MB(); st = Acc(W, body); BODY = 'CKPT_RWP'; ZF = rw['proud']
top_mm = (tv-rw['v'])*1000-1.0
st.add(prism([(x, y) for x, y in rr_loop(rw['w']/2, rw['h']/2, 2.0, 3)], -2.0, ZF, bev=1.0, nb=2, mats=('M_RWP_Body',)*3), True)
if ZF-6.0 > -1.0: st.add(box(-rw['w']/2+1.5, rw['w']/2-1.5, rw['h']/2-2.0, top_mm, -2.0, ZF-6.0, 'M_RWP_Body'))   # hood (v2.3: none when flush)
# lens surface 0.25 mm under the cell rim (the v2.3 lenses sat 1.1 mm under the body face - hidden inside the closed body prism)
CW_, CH_ = rw['cell_w'], rw['cell_h']; Z_LENS, Z_GLOW, Z_LEG, Z_LIT = 0.05, 0.11, 0.17, 0.23
def rwp_text(acc, txt, yc, z, m, cap=2.25):
    lines = txt.split('|'); n = len(lines)
    for k, ln in enumerate(lines):
        acc.add(text_vfm(ln, cap, 0.0, yc+(n-1)*cap*0.8-k*cap*1.6, z, m, wmax=CW_-3.0))
RWP_KEYS = []
for i, (cu_, lg_) in enumerate(zip(rw['cells'], MP['RWP_LEG'])):
    x_ = -(cu_-rw['u'])*1000; Wc = W @ T(x_, 1.5, ZF)
    Acc(Wc, body).add(ring_loft([(rr_loop(CW_/2+0.8, CH_/2+0.8, 1.0, 3), -0.2), (rr_loop(CW_/2+0.8, CH_/2+0.8, 1.0, 3), 0.3),
                                 (rr_loop(CW_/2, CH_/2, 0.8, 3), 0.3), (rr_loop(CW_/2, CH_/2, 0.8, 3), -1.5)], 'M_RWP_Body'))
    if lg_[0] == 'full':
        segs = [(lg_[1], lg_[2], -CH_/2+0.3, CH_/2-0.3, 2.6)]
    else:
        Acc(Wc, body).add(box(-CW_/2, CW_/2, -0.55, 0.55, -0.2, 0.3, 'M_RWP_Body'))                   # divider between the halves
        segs = [(sg_[0], sg_[1], y0_, y1_, 2.25) if sg_ else (None, None, y0_, y1_, 0)
                for sg_, (y0_, y1_) in ((lg_[0], (0.55, CH_/2-0.3)), (lg_[1], (-CH_/2+0.3, -0.55)))]
    for key_, txt_, y0_, y1_, cap_ in segs:
        nm_ = 'CKPT_RWP_%s' % (key_ or 'SPARE')
        ln = part(nm_+'_Lens', Wc, None, _body=BODY, control='RWP', part='lens', legend=txt_ or 'spare (blank)', colour='R', motion='-', rest='-')
        ln.add(box(-CW_/2+0.2, CW_/2-0.2, y0_, y1_, Z_LENS-0.3, Z_LENS, 'M_RWP_Lens', r=0.4))
        if not key_: continue
        rwp_text(ln, txt_, (y0_+y1_)/2, Z_LEG, 'M_RWP_Leg', cap_)
        lt = part(nm_+'_Lit', Wc, None, _body=BODY, control='RWP_'+key_, part='lamp', lamp='L:DO328_RWP_'+key_, colour='R', msfs_node=1,
                  motion='visible while L:DO328_RWP_%s = 1 (CasLogic.ts)' % key_, rest='-')
        lt.add(box(-CW_/2+0.6, CW_/2-0.6, y0_+0.4, y1_-0.4, Z_GLOW-0.01, Z_GLOW, 'M_OH_LitRg', r=0.4))
        rwp_text(lt, txt_, (y0_+y1_)/2, Z_LIT, 'M_OH_LitR', cap_)
        RWP_KEYS.append(key_)
for (su, sy) in rw['screws']:
    st.add(lathe([(ZF-0.3, 0), (ZF-0.3, 1.6), (ZF+0.3, 1.4), (ZF+0.45, 0)], 12, c=(-(su-rw['u'])*1000, sy), mat='M_GP_Screw'), True)
realize(BODY, body, W, C_MP, detail=("Red warning panel under the glareshield (UHQ size, TMJ 31 Fig. 42 legends): %.0f x %.0f mm face, %.0f mm "
        "proud, 9 cells / 16 lenses (15 warnings + 1 spare), dead-front legends; lit twins CKPT_RWP_<key>_Lit (L:DO328_RWP_<key>)"
        % (rw['w'], rw['h'], ZF)))
# v0.36 (the author: annunciator panel 'Both / blurry text'): the lens / lit-twin lettering becomes texture atlases (rwp_tex.py, tex/gen_rwp.py)
_rt = {}; exec(open(SCR+r"\rwp_tex.py", encoding="utf-8").read(), _rt); RWP_TEX = _rt.get('RWP_TEX_DONE')
# =================================================================== 6. switch-lights + labels, blank covers  [UHQ]
for sid, (u, v, lu, ll, cols, lbl, (lu_, lv_, lw, lh)) in MP['SWL'].items():
    W = pframe(u, v, 0.0); body = MB(); BODY = 'CKPT_MP_'+sid
    switchlight(body, BODY+'_Cap', W, (lu, ll), cols, MP['SWL_LIVE'].get(sid))
    pill(Acc(W @ T(-(lu_-u)*1000, (lv_-v)*1000, 0.0), body), 0.0, 0.0, lw, lh, lbl, min(3.0, lh*0.42))
    realize(BODY, body, W, C_MP, detail="%s switch-light (overhead type 21.8 x 20.9 mm; UHQ 21.0 x 20.4) with its label pill '%s', BL %+.4f "
            "v %.4f; legend split %s / %s INFERRED" % (sid, lbl, u, v, lu, ll))
mb = MB()
for (u, v) in MP['SWL_BLANKS']:
    a_ = Acc(pframe(u, v, 0.0), mb)
    a_.add(prism(rr_loop(10.5, 10.5, 1.5, 3), -0.5, 2.0, bev=0.6, nb=2, mats=('M_MP_Blank',)*3), True)
    for sx_, sy_ in ((-7.0, 7.0), (7.0, -7.0)): a_.add(lathe([(1.8, 0), (1.8, 1.3), (2.2, 1.1), (2.35, 0)], 10, c=(sx_, sy_), mat='M_GP_Screw'), True)
ob = mb.build("CKPT_MP_Blanks", C_MP, sharp=40); made.append(ob.name); ob["detail"] = "Two blank switch-light covers right of NWS (UHQ: light plates)"
# =================================================================== 7. landing-gear panel + lever  [UHQ] [TMJ LG Fig. 78]
# v2.3 (the author: 'landing gear panel shouldn't display 3 green with the power off and can use a detail pass'): TMJ Landing Gear Fig. 78 -
# each of the three lights is one square lens with a red 'UNLK' legend over a green DOWN triangle (dark unless lit: lit twins
# CKPT_GearPanel_UNLK_<s>_Lit / _DN_<s>_Lit, s = L / N / R, driven by GearLogic L:DO328_GEAR_UNLK_<s> / _DN_<s>), the nose light in a
# raised centre housing; DN LCK REL = red knob in a slanted slot (slides down; clip gear_dnlckrel), TEST = black push button (clip
# gear_test), lever = node with clip gear_lever (frame 0 UP .. 100 DOWN), red in-handle lamp lit twin (L:DO328_GEAR_WARN).
# The plate face is 1.5 mm proud of the panel (frame sunk 3.5 mm; local plate face stays z 5.0); a hole is cut for the lever slot.
gp = MP['GEAR']; (pu, pv, pw, ph) = gp['plate']; GSK = 0.0035
W = pframe(pu, pv, -GSK); body = MB(); st = Acc(W, body); BODY = 'CKPT_GearPanel'
def gl(u, v): return (-(u-pu)*1000, (v-pv)*1000)
st.add(prism(rr_loop(pw/2, ph/2, 2.5, 4), -8.0, 5.0, bev=0.8, nb=2, mats=('M_GP_Plate',)*3), True)
su_, sv_, sw_, sh_ = gp['slot']; sx_, sy_ = gl(su_, sv_)
st.add(ring_loft([([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2+1.2, sh_/2+1.2, sw_/2+1.0, 6)], 5.0),
                  ([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2, sh_/2, sw_/2-0.2, 6)], 5.0),
                  ([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2, sh_/2, sw_/2-0.2, 6)], -12.0),
                  ([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2+1.2, sh_/2+1.2, sw_/2+1.0, 6)], -12.0)], 'M_GP_Slot'))
st.add(box(sx_-sw_/2, sx_+sw_/2, sy_-sh_/2, sy_+sh_/2, -12.0, -11.7, 'M_GP_Slot'))
Acc(W, CUTMP).add(prism([(x+sx_, y+sy_) for x, y in rr_loop(sw_/2+0.6, sh_/2+0.6, sw_/2+0.4, 6)], 3.5-20.0, 3.5+0.6, mats=('M_GP_Slot',)*3), True)
# raised centre housing behind the nose light (Fig. 78: the nose light sits in a tower above the plate edge)
(u1_, v1_, w1_, h1_) = gp['greens'][1]; x1_, y1_ = gl(u1_, v1_)
st.add(prism([(x+x1_, y+y1_-2.0) for x, y in rr_loop(w1_/2+3.0, h1_/2+4.0, 2.0, 3)], -8.0, 5.0, bev=0.6, nb=1, mats=('M_GP_Housing',)*3), True)
SIDE = 'LNR'
for i, (u, v, w, h) in enumerate(gp['greens']):
    x_, y_ = gl(u, v); Wg = W @ T(x_, y_, 5.0); sd = SIDE[i]
    Acc(Wg, body).add(ring_loft([(rr_loop(w/2, h/2, 1.5, 3), -6.0), (rr_loop(w/2, h/2, 1.5, 3), 4.0), (rr_loop(w/2-1.2, h/2-1.2, 1.0, 3), 4.6),
                                 (rr_loop(w/2-2.4, h/2-2.4, 0.8, 3), 4.6), (rr_loop(w/2-2.4, h/2-2.4, 0.8, 3), 1.0)], 'M_GP_Housing'))
    lw_, lh_ = w/2-2.4, h/2-2.4
    gn = part('CKPT_GearPanel_G_%s' % 'LCR'[i], Wg, None, _body=BODY, control='GEAR_%s' % ('LH', 'NOSE', 'RH')[i], part='lens',
              legend='UNLK (red) over a green DOWN triangle - dark when unlit', colour='R/G', motion='-', rest='-')
    gn.add(box(-lw_, lw_, -lh_, lh_, 1.0, 1.3, 'M_GP_LensOff'))
    t_ = 0.30*min(w, h); ty_ = -0.22*h; uy_ = 0.22*h; cap_ = 0.17*h
    tri = ([(-t_*mm, (ty_+t_*0.45)*mm, 1.34*mm), (0.0, (ty_-t_*0.55)*mm, 1.34*mm), (t_*mm, (ty_+t_*0.45)*mm, 1.34*mm)], [(0, 1, 2)])
    gn.add((tri[0], tri[1], ['M_GP_GreenOff'])); gn.add(text_vfm('UNLK', cap_, 0.0, uy_, 1.34, 'M_GP_UnlkOff', wmax=2*lw_-1.2))
    lu = part('CKPT_GearPanel_UNLK_%s_Lit' % sd, Wg, 'CKPT_GearPanel_G_%s' % 'LCR'[i], _body=BODY, control='GEAR_%s' % sd, part='lamp',
              lamp='L:DO328_GEAR_UNLK_%s' % sd, colour='R', motion='-', rest='-', msfs_node=1)
    lu.add(text_vfm('UNLK', cap_, 0.0, uy_, 1.50, 'M_OH_LitR', wmax=2*lw_-1.2))
    ld = part('CKPT_GearPanel_DN_%s_Lit' % sd, Wg, 'CKPT_GearPanel_G_%s' % 'LCR'[i], _body=BODY, control='GEAR_%s' % sd, part='lamp',
              lamp='L:DO328_GEAR_DN_%s' % sd, colour='G', motion='-', rest='-', msfs_node=1)
    ld.add(([(p_[0], p_[1], 1.50*mm) for p_ in tri[0]], tri[1], ['M_OH_LitG']))
for (txt, u, v, cap) in gp['labels']:
    if txt in ('DN LCK', 'REL'): continue                    # v2.3: re-placed beside the DN LCK REL slot below
    x_, y_ = gl(u, v); st.add(text_vfm(txt, cap, x_, y_, 5.12, 'M_MP_LabelW'))
for (u, v, dn) in ((-0.1215, -0.0525, False), (-0.1560, -0.0525, True)):   # UP / DN outline arrows under the words
    x_, y_ = gl(u, v); s_ = -1 if dn else 1
    pts = [(x_-3.6, y_-s_*1.6), (x_+3.6, y_-s_*1.6), (x_+3.6, y_), (x_+5.4, y_), (x_, y_+s_*4.4), (x_-5.4, y_), (x_-3.6, y_)]
    for a, b in zip(pts, pts[1:]+pts[:1]):
        d = Vector((b[0]-a[0], b[1]-a[1], 0)); n = Vector((-d.y, d.x, 0)).normalized()*0.25
        st.add(([((a[0]+n.x)*mm, (a[1]+n.y)*mm, 5.12*mm), ((b[0]+n.x)*mm, (b[1]+n.y)*mm, 5.12*mm), ((b[0]-n.x)*mm, (b[1]-n.y)*mm, 5.12*mm),
                 ((a[0]-n.x)*mm, (a[1]-n.y)*mm, 5.12*mm)], [(0, 1, 2, 3)], ['M_MP_LabelW']))
lx_, ly_ = gl(-0.1385, -0.0230); st.add(text_vfm('+', 2.4, lx_-22.0, ly_-6.5, 5.12, 'M_MP_LabelW'))         # Fig. 78 '+' under the left screw
for (u, v) in gp['screws']:                                                                                    # cross-head screws (Fig. 78)
    x_, y_ = gl(u, v); st.add(lathe([(4.7, 0), (4.7, 2.2), (5.4, 1.9), (5.6, 0)], 12, c=(x_, y_), mat='M_GP_Screw'), True)
    st.add(box(x_-1.6, x_+1.6, y_-0.22, y_+0.22, 5.55, 5.66, 'M_DU_Mask')); st.add(box(x_-0.22, x_+0.22, y_-1.6, y_+1.6, 5.55, 5.66, 'M_DU_Mask'))
# DN LCK REL: red knob at the upper end of a slanted slot (Fig. 78: slot runs down towards the lever); slides 8 mm down the slot
du_, dv_, dr_ = gp['dnlckrel']; dx_, dy_ = gl(du_, dv_)
ang = math.radians(28.0); sdir = Vector((math.sin(ang), -math.cos(ang), 0.0))       # down and towards the lever (local +X = F/O side)
slot_c = Vector((dx_, dy_, 0.0))+sdir*4.0
Ws_ = W @ T(slot_c.x, slot_c.y, 5.0) @ Matrix.Rotation(ang, 4, 'Z')
Acc(Ws_, body).add(ring_loft([(rr_loop(dr_+2.6, 4.0+dr_+2.6, dr_+2.4, 6), -0.4), (rr_loop(dr_+2.6, 4.0+dr_+2.6, dr_+2.4, 6), 1.0),
                              (rr_loop(dr_+1.6, 4.0+dr_+1.6, dr_+1.4, 6), 1.3), (rr_loop(dr_+0.6, 4.0+dr_+0.6, dr_+0.5, 6), 1.3),
                              (rr_loop(dr_+0.6, 4.0+dr_+0.6, dr_+0.5, 6), -3.0)], 'M_GP_SlotPlate'))
Acc(Ws_, body).add(box(-(dr_+0.6), dr_+0.6, -(4.0+dr_+0.6), 4.0+dr_+0.6, -3.0, -2.8, 'M_GP_Slot'))
Zs = sdir.normalized(); Ys = Vector((0.0, 0.0, 1.0)); Xs = Ys.cross(Zs)                          # part frame: local Z = slide direction
Rm = Matrix(((Xs.x, Ys.x, Zs.x, 0), (Xs.y, Ys.y, Zs.y, 0), (Xs.z, Ys.z, Zs.z, 0), (0, 0, 0, 1)))
Wd = W @ T(dx_, dy_, 5.0) @ Rm
b_ = part('CKPT_GearPanel_DNLCKREL', Wd, None, _body=BODY, control='GEAR_DNLCKREL', kind='slide', part='knob', legend='DN LCK REL',
          motion='slides 8 mm down the slot while L:DO328_GEAR_DNLCKREL = 1', rest='up (0)', msfs_node=1,
          anim_clip='gear_dnlckrel', anim_kind='LZ', anim_keys=[0.0, 0.004, 0.008])
Acc(W @ T(dx_, dy_, 5.0), b_.mb).add(lathe([(-2.0, 0), (-2.0, dr_*0.75), (0.5, dr_*0.95), (2.6, dr_), (4.6, dr_*0.7), (5.4, 0)], 28, mat='M_GP_Red'), True)
for k_, t_ in enumerate(('DN LCK', 'REL')):
    st.add(text_vfm(t_, 2.2, dx_-1.0, dy_+16.5-k_*3.4, 5.12, 'M_MP_LabelW'))
# TEST: black push button in a bezel
tu_, tv_, tr_ = gp['test']; tx_, ty2_ = gl(tu_, tv_); Wb = W @ T(tx_, ty2_, 5.0)
Acc(Wb, body).add(ring_loft([(circ(tr_+2.2, 32), -0.4), (circ(tr_+2.2, 32), 1.6), (circ(tr_+0.6, 32), 1.9), (circ(tr_+0.6, 32), -0.4)], 'M_GP_Housing'))
b_ = part('CKPT_GearPanel_TEST', Wb, None, _body=BODY, control='GEAR_TEST', kind='pb', part='button', legend='TEST', motion='push: location.z -1.5 mm',
          rest='out (0)', msfs_node=1, anim_clip='gear_test', anim_kind='LZ', anim_keys=[0.0, -0.00075, -0.0015])
b_.add(lathe([(-1.0, 0), (-1.0, tr_), (2.6, tr_), (3.6, tr_*0.75), (4.0, 0)], 28, mat='M_DU_Key'), True)
# lever: child part of the gear panel, origin on the pivot behind the slot centre, axes = panel axes; built pointing straight out (+Z),
# rest = DOWN (rotation_euler.x +21 deg turns +Z towards -Y).  v2.3: node + clip gear_lever (frame 0 = UP -42 deg from the rest pose)
Wp = pframe(su_, sv_, gp['pivot_d'])
L = gp['lever_len']*1000; kr = gp['knob_r']; kw = gp['knob_w']
la = part('CKPT_GearLever', Wp, None, _body=BODY, control='GEAR_LEVER', kind='lever', part='lever',
          motion='rotation_euler.x: DOWN +%.0f deg (rest), UP %+.0f deg' % (-gp['dn_deg'], -gp['up_deg']), rest='DOWN', msfs_node=1,
          anim_clip='gear_lever', anim_kind='RX', anim_keys=[-2.0*gp['up_deg'], -gp['up_deg'], 0.0])
la.add(lathe([(0.0, 0.0), (0.0, 4.0), (L-kr*0.6, 4.0), (L-kr*0.6, 0.0)], 16, mat='M_GP_Stalk'), True)
la.add(cyl_x(-6.0, 6.0, 0.0, 0.0, 5.0, 16, 'M_GP_Stalk'))
Wkn = Wp @ T(5.5, 0.0, L) @ Matrix.Rotation(math.radians(90), 4, 'Y')            # wheel knob: axis lateral, offset 5.5 mm to the right (photo)
Acc(Wkn, la.mb).add(lathe([(-kw/2, 0.0), (-kw/2, kr-3.0), (-kw/2+1.5, kr-0.5), (-kw/2+4.0, kr), (kw/2-4.0, kr), (kw/2-1.5, kr-0.5), (kw/2, kr-3.0),
                           (kw/2, 0.0)], 40, mat='M_GP_Knob'), True)
for gx_ in (-5.5, 0.0, 5.5):                                                       # grooves round the tread (Fig. 78)
    Acc(Wkn, la.mb).add(lathe([(gx_-0.35, kr-1.0), (gx_-0.35, kr+0.12), (gx_+0.35, kr+0.12), (gx_+0.35, kr-1.0)], 40, mat='M_GP_KnobLine'), True)
lp_ = part('CKPT_GearLever_Lamp', Wp, 'CKPT_GearLever', _body=BODY, control='GEAR_LEVER_LIGHT', part='lamp', legend='red in-handle light (gear unsafe)',
           colour='R', motion='rides with the lever', rest='-')
Acc(Wp @ T(5.5, 0.0, L-kr+1.5), lp_.mb).add(lathe([(-0.5, 0.0), (-0.5, 6.0), (2.5, 5.0), (3.2, 0.0)], 20, mat='M_GP_RedOff'), True)
ll_ = part('CKPT_GearLever_Lamp_Lit', Wp, 'CKPT_GearLever', _body=BODY, control='GEAR_LEVER_LIGHT', part='lamp', lamp='L:DO328_GEAR_WARN',
           colour='R', motion='rides with the lever', rest='-', msfs_node=1)
Acc(Wp @ T(5.5, 0.0, L-kr+1.5), ll_.mb).add(lathe([(-0.45, 0.0), (-0.45, 6.06), (2.56, 5.06), (3.27, 0.0)], 20, mat='M_OH_LitR'), True)
realize(BODY, body, W, C_MP, detail=("Landing-gear panel v2.3 (UHQ + TMJ LG Fig. 78): plate %.1f x %.1f mm 1.5 mm proud, three UNLK / DOWN lights (nose one "
        "in a raised housing; dark lenses + lit twins), LDG GEAR / UP / DN legends, lever slot %.0f mm, DN LCK REL slide (red) and TEST "
        "button; cross-head screws" % (pw, ph, sh_)))
lv = bpy.data.objects["CKPT_GearLever"]; lv.rotation_mode = 'XYZ'; lv.rotation_euler.x = math.radians(-gp['dn_deg'])
lv["detail"] = ("Landing-gear lever: stalk from the pivot %.0f mm behind the face through the slot, wheel knob %.0f x %.0f mm (translucent, 3 "
                "grooves) with the red in-handle light (+ lit twin); origin on the pivot, child of CKPT_GearPanel (panel axes); clip gear_lever"
                % (-gp['pivot_d']*1000, 2*kr, kw))
# =================================================================== 8. placards  [UHQ]
mb = MB()
u, v, w, h = MP['FUEL_PLACARD']; a_ = Acc(pframe(u, v, 0.0), mb)
a_.add(prism(rr_loop(w/2, h/2, 4.0, 4), -0.3, 0.8, bev=0.3, nb=1, mats=('M_PL_Dark',)*3), True)
# v3.6 (the author: 'the white outline of the fuel placard goes beyond the actual placard'): the square frame's corners stuck out past the
# plate's 4 mm rounded corners - now a rounded ring 0.9 mm inside the plate edge (clear of its 0.3 mm top bevel), 0.6 mm wide
o_ = rr_loop(w/2-0.9, h/2-0.9, 3.1, 6); i_ = rr_loop(w/2-1.5, h/2-1.5, 2.5, 6); n_ = len(o_)
a_.add(([(x*mm, y*mm, 0.82*mm) for x, y in o_+i_], [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)], ['M_PL_TxtW']*n_))
a_.add(text_vfm('FUEL', 4.2, 0.0, 3.6, 0.84, 'M_PL_TxtW'))
# v3.6 (the author: LBS / KG option for European operators): the second line is two nodes, one shown by L:DO328_UNITS_KG
for unit_, txt_ in MP['FUEL_UNITS'].items():
    mbu_ = MB(); Acc(pframe(u, v, 0.0), mbu_).add(text_vfm(txt_, 4.2, 0.0, -3.6, 0.84, 'M_PL_TxtW', wmax=w-8.0))
    ou_ = mbu_.build('CKPT_FuelUnits_'+unit_, C_MP, sharp=40); made.append(ou_.name)
    ou_['msfs_node'] = 1; ou_['vis_var'] = 'L:DO328_UNITS_KG'; ou_['vis_on'] = 1 if unit_ == 'KG' else 0
    ou_['detail'] = 'FUEL placard, second line %r: shown while L:DO328_UNITS_KG = %d (EFB weight units)' % (txt_, ou_['vis_on'])
for tag in ('L', 'R'):
    wf = wing_info[tag]['wframe']
    for (nm, kind, s0, v0, w, h) in MP['WING_ITEMS']:
        if not kind.startswith('placard'): continue
        a_ = Acc(wf(s0, v0, 0.0), mb); dark = kind == 'placard_dark'
        if nm == 'SPEED_LIM':
            # v2.4: lettered straight onto the panel (colour handout main panel; the author: 'lasered into the panel') - white words + rounded
            # outline 0.35 mm proud of the wing face (the overhead silk-screen offset: closer z-fights in the sim), no plate
            ow_, oh_, orr, olw = MP['SPEED_LIM_OUTLINE']; ZT = 0.35
            K_ = MP.get('SPEED_LIM_K', 1.0); EMB_ = MP.get('SPEED_LIM_BOLD', 0.0)        # v3.5: x 1.09, bolder (the author, front photo)
            ow_, oh_, orr = ow_*K_, oh_*K_, orr*K_; olw = MP.get('SPEED_LIM_LINE', olw)
            # v3.7 (v0.60, the author 2026-10-12 sim test: 'there's a line going through the speed limitations placard that shouldn't be there'):
            # the placard straddles the panel / wing joint at |BL| 0.5745 and the joint's bevels showed between the words.  A panel-colour
            # backing plate 0.25 mm proud (rounded like the outline, 0.6 mm larger) bridges the joint; words and outline go to 0.60 mm
            ZT = 0.60
            a_.add(prism(rr_loop(ow_/2+0.6, oh_/2+0.6, orr+0.6, 6), -0.3, 0.25, bev=0.08, nb=1, mats=('M_CkPanel',)*3), True)
            o_ = rr_loop(ow_/2, oh_/2, orr, 6); i_ = rr_loop(ow_/2-olw, oh_/2-olw, orr-olw, 6); n_ = len(o_)
            a_.add(([(x*mm, y*mm, ZT*mm) for x, y in o_+i_], [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)], ['M_PL_TxtW']*n_))
            for (t_, x0_, x1_, yc_, cap_) in MP['SPEED_LIM_TEXT']:
                sub = cap_ < 1.6 and t_ in ('MO', 'A', 'FE', 'LE', 'LO', '=')
                if t_ in ('g',): yc_ -= 0.25; cap_ *= 0.85
                a_.add(text_vfm(t_, cap_*K_, (x0_+x1_)/2*K_, (yc_-(0.35 if sub else 0.0))*K_, ZT+0.02, 'M_PL_TxtW', wfit=max(0.3, x1_-x0_)*K_,
                                emb=EMB_))
            SPEED_LIM_WORDS = len(MP['SPEED_LIM_TEXT'])
            continue
        if kind == 'placard_outline':
            # v3.6 (item B, front photo): RADIO CALL lettered on the panel - white rounded outline and words 0.35 mm proud, no plate - with a
            # white registration label; the registration is a decal quad (CKPT_RadioCallReg_<tag>, own UVs) that the sim paints with the
            # livery's atc_id (panel.cfg [VPainting01], material DO328_Registration_Int, location interior)
            ZT = 0.35; lw_ = MP['PLACARD_LINE']; R_ = MP['RADIO_CALL_R']
            o_ = rr_loop(w/2, h/2, R_, 6); i_ = rr_loop(w/2-lw_, h/2-lw_, R_-lw_, 6); n_ = len(o_)
            a_.add(([(x*mm, y*mm, ZT*mm) for x, y in o_+i_], [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)], ['M_PL_TxtW']*n_))
            tx_, ty_, tc_, tw_ = MP['RADIO_CALL_TEXT']; a_.add(text_vfm('RADIO CALL', tc_, tx_, ty_, ZT+0.02, 'M_PL_TxtW', wfit=tw_))
            lw2, lh2, lx2, ly2 = MP['REG_LABEL']
            a_.add(prism([(x+lx2, y+ly2) for x, y in rr_loop(lw2/2, lh2/2, 1.0, 3)], -0.3, 0.45, bev=0.15, nb=1, mats=('M_PL_RegLabel',)*3), True)
            dw_, dh_ = MP['REG_DECAL']; mbr_ = MB(); zr_ = 0.62
            Acc(wf(s0, v0, 0.0), mbr_).add(([((lx2-dw_/2)*mm, (ly2-dh_/2)*mm, zr_*mm), ((lx2+dw_/2)*mm, (ly2-dh_/2)*mm, zr_*mm),
                                             ((lx2+dw_/2)*mm, (ly2+dh_/2)*mm, zr_*mm), ((lx2-dw_/2)*mm, (ly2+dh_/2)*mm, zr_*mm)],
                                            [(0, 1, 2, 3)], ['DO328_Registration_Int']))
            orr_ = mbr_.build('CKPT_RadioCallReg_'+tag, C_MP, recalc=False, sharp=0); made.append(orr_.name)
            me_ = orr_.data; Mw_ = orr_.matrix_world; P_ = [Mw_ @ vv.co for vv in me_.vertices]
            if me_.polygons[0].normal.dot(Mw_.to_3x3().inverted().transposed() @ Vector((0, 1, 0))) < 0: me_.polygons[0].flip()   # face aft (cockpit)
            sw_ = (P_[1]-P_[0]).x > 0                     # local +x must run to the reader's right (world -x, looking forward)
            uv_ = me_.uv_layers.new(name='UVMap')
            for li_, lp_ in enumerate(me_.loops):
                uu_, vv_ = ((0, 0), (1, 0), (1, 1), (0, 1))[lp_.vertex_index]
                uv_.data[li_].uv = ((1-uu_) if sw_ else uu_, vv_)
            orr_['msfs_registration'] = 'DO328_Registration_Int'
            orr_['detail'] = ('Registration on the RADIO CALL label (%s wing): decal quad %.0f x %.0f mm, UVs 0-1; the sim paints the livery atc_id '
                              '(panel.cfg [VPainting01] texture DO328_Registration_Int, location interior, font black)' % (tag, dw_, dh_))
            continue
        a_.add(prism(rr_loop(w/2, h/2, (MP['CABIN_DP_R'] if nm == 'CABIN_DP' else 2.0), 3), -0.3, 0.9, bev=0.3, nb=1,
                     mats=(('M_PL_Dark' if dark else 'M_PL_Grey'),)*3), True)
        tm = 'M_PL_TxtW' if dark else 'M_PL_TxtDark'
        if nm == 'SPEED_LIM_PLATE':                     # v2.3 dark plate version (Hainan photo), kept for reference - not built
            # v2.3 (the author: 'speed limitations decal needs to be drawn'): lettering as on the Hainan B-3972 placard (layout), values from
            # TCDS EASA.A.096 (328-300, 'Mod 10' VFE 12 deg = 205): VMO 270 KIAS to 8 000 ft / 300 KIAS from 10 000 ft, MMO 0.66 from
            # 20 700 ft, VA 190, VFE 205 / 180 / 160, VLO = VLE 200 KIAS; max altitude flaps extended FL 180 and the load factors ESTIMATED
            # (photo, not legible).  White on the dark grey placard; 'c' = centred heading, 'l' = left / right columns
            y_ = h/2-4.0; xl = -w/2+3.5; xr = w/2-3.5
            KS = 1.35                                                     # fills the 121 mm placard (layout below at KS 1)
            def cl(t, cap, gap=0.0):
                global y_
                cap *= KS; gap *= KS; y_ -= gap+cap*0.5; a_.add(text_vfm(t, cap, 0.0, y_, 0.92, tm, wmax=w-6.0)); y_ -= cap*0.5+cap*0.42
            def lr(lt, rt, cap):
                global y_
                cap *= KS; y_ -= cap*0.5
                if lt: a_.add(text_vfm(lt, cap, xl+text_w(lt, cap)/2, y_, 0.92, tm))
                if rt: a_.add(text_vfm(rt, cap, xr-text_w(rt, cap)/2, y_, 0.92, tm))
                y_ -= cap*0.5+cap*0.45
            cl('DORNIER 328-300  MOD 10', 1.5)
            cl('SPEED', 3.4, 0.6); cl('LIMITATIONS', 3.4)
            cl('MAX. OPERATING SPEED', 2.1, 1.0)
            lr('< FL 080', 'VMO: 270 KIAS', 1.75); lr('> FL 100', 'VMO: 300 KIAS', 1.75); lr('> FL 207', 'MMO: 0.66 M', 1.75)
            cl('MANEUVERING SPEED', 2.1, 1.0); lr('', 'VA: 190 KIAS', 1.75)
            cl('MAX. FLAP', 2.1, 1.0); cl('EXTENDED SPEED', 2.1)
            for (ph_, fl_, sp_) in (('TAKE OFF', 'FLAPS 12', '205'), ('APPROACH', 'FLAPS 20', '180'), ('LANDING', 'FLAPS 32', '160')):
                a_.add(text_vfm(fl_, 1.5*KS, -4.5, y_-0.75*KS, 0.92, tm)); lr(ph_, 'VFE: %s KIAS' % sp_, 1.5)     # 3 columns
            cl('MAX. ALT WITH', 2.1, 1.0); cl('FLAP EXTENDED', 2.1); lr('', 'FL 180', 1.75)
            cl('MAX. LDG GEAR', 2.1, 1.0); cl('OPERATING SPEED', 2.1); lr('', 'VLO, VLE: 200 KIAS', 1.75)
            cl('MAX. MANEUVERING', 2.6, 1.2); cl('LOAD FACTORS', 2.6)
            lr('FLAPS UP', '+2.5 g / -1.0 g', 1.6); lr('FLAPS DOWN', '+2.0 g / 0 g', 1.6)
            PLACARD_FILL = round(h/2-y_, 1)
        elif nm == 'LOAD_FACT':
            for k in range(10): a_.add(box(-w/2+4.0, w/2-(4.0 if k % 2 else 12.0), h/2-6.0-k*6.2, h/2-5.0-k*6.2, 0.9, 0.93, tm))
        elif nm == 'CABIN_DP':
            # v3.6 (item B, front photo): white rounded border at the plate edge (inside the 0.3 mm top bevel) and five lines of lettering
            lw_ = MP['PLACARD_LINE']; R_ = MP['CABIN_DP_R']-0.3
            o_ = rr_loop(w/2-0.3, h/2-0.3, R_, 6); i_ = rr_loop(w/2-0.3-lw_, h/2-0.3-lw_, R_-lw_, 6); n_ = len(o_)
            a_.add(([(x*mm, y*mm, 0.92*mm) for x, y in o_+i_], [(k, (k+1) % n_, n_+(k+1) % n_, n_+k) for k in range(n_)], [tm]*n_))
            for (t_, cap_, yc_, wf_) in MP['CABIN_DP_TEXT']:
                a_.add(text_vfm(t_, cap_, 0.0, yc_, 0.92, tm, wfit=wf_))
        elif nm == 'RADIO_CALL':
            a_.add(text_vfm('RADIO CALL', 3.6, 0.0, 4.5, 0.92, tm, wmax=w-6.0))
ob = mb.build("CKPT_PanelPlacards", C_MP, sharp=40); made.append(ob.name)
ob["detail"] = ("Panel placards (UHQ): FUEL INDICATION IN LBS (centre), and on each wing SPEED LIMITATIONS (with MAX. MANEUVERING LOAD FACTORS), "
                "a second limitations placard, MAX. CABIN DIFFERENTIAL PRESSURE FOR LANDING 0.4 PSIG (28 MBAR REL.), RADIO CALL (registration "
                "left blank); fine print as line blocks for the texture pass")
_ls = bpy.data.scenes.get('_LEG_SCENE')
if _ls: bpy.data.scenes.remove(_ls)
# =================================================================== 9. v2.3: holes in the centre panel for the flush units (DUs, standby cases, gear lever slot)
_pd = bpy.data.objects["CKPT_Panel"].get("detail", "")
_pm = bool_cut(PANEL_MB, CUTMP, C_MP, '_MPCUT')
ob = _pm.build("CKPT_Panel", C_MP, sharp=35)
ob["detail"] = _pd+" | v2.3: holes for the flush-mounted DU-870s, standby cases and the gear-lever slot (boolean, walls black)"
PANEL_CUT = {'faces_before': len(PANEL_MB.f), 'faces_after': len(_pm.f)}
vl.update()
# =================================================================== checks
chk = {'wing': {t: dict(s=i['outer_s'][:3]+['...']+i['outer_s'][-2:], corner=i['corner'], fair=i['fair']) for t, i in wing_info.items()}}
OT = {}
for n in made:
    o = bpy.data.objects.get(n)
    if o and o.type == 'MESH' and len(o.data.polygons) and o.parent is None: OT[n] = wtree(o)[0]
FIX = ["CKPT_Liner", "GLASS_Cockpit", "CKPT_Glareshield", "GS_FGP", "CKPT_Yoke_L", "CKPT_Yoke_R", "CKPT_Pedestal",
       "CKPT_PedestalUnits", "CKPT_SideConsole_L", "CKPT_SideConsole_R", "CKPT_Column_L", "CKPT_Column_R"]
FTt = {n: wtree(bpy.data.objects[n])[0] for n in FIX if bpy.data.objects.get(n)}
X = {}
for n, t in OT.items():
    for m_, tf in FTt.items():
        k = len(t.overlap(tf))
        if k: X["%s|%s" % (n, m_)] = k
names = list(OT)
for i, a in enumerate(names):                     # instrument units against each other (not against the panel they sit on)
    for b in names[i+1:]:
        if "CKPT_Panel" in (a, b) or a.startswith("CKPT_PanelWing") or b.startswith("CKPT_PanelWing"): continue
        k = len(OT[a].overlap(OT[b]))
        if k: X["%s|%s" % (a, b)] = k
chk['overlaps'] = X
def gap(a, b, n=400):
    oa = bpy.data.objects.get(a); tb = OT.get(b) or FTt.get(b)
    if not oa or not tb: return None
    dg = bpy.context.evaluated_depsgraph_get(); oe = oa.evaluated_get(dg); me = oe.to_mesh()
    V = [oe.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear(); st_ = max(1, len(V)//n)
    return round(min(tb.find_nearest(p)[3] for p in V[::st_]), 4)
chk['gaps'] = {f"{a}|{b}": gap(a, b) for a, b in (("CKPT_Yoke_L", "CKPT_DU_PFD_L_Bezel"), ("CKPT_Yoke_R", "CKPT_DU_PFD_R_Bezel"),
               ("CKPT_Glareshield", "CKPT_RWP"), ("CKPT_Glareshield", "CKPT_Panel"), ("CKPT_Yoke_L", "CKPT_Glareshield"),
               ("CKPT_RWP", "CKPT_GS_Soffit"), ("GS_UnderLights", "CKPT_GS_Soffit"), ("CKPT_Yoke_L", "CKPT_WingLower_L"))}
chk['n_objects'] = len(made); chk['t_s'] = round(time.time()-T0, 1)
bpy.ops.wm.save_mainfile()
result = {"slip": SLIP, "rwp_keys": RWP_KEYS, "rwp_tex": RWP_TEX, "checks": chk, "panel_cut": PANEL_CUT, "cdh_lcd_mm": CDH_LCD_MM, "speed_lim_words": globals().get("SPEED_LIM_WORDS"),
          "console_fwd": CONSOLE_FWD, "soffit": SOFFIT_INFO}
