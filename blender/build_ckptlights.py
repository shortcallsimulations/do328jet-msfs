# DO328JET - COCKPIT LIGHTING fixtures (v0.43, 2026-10-10).  Pipeline step 21 (after the cockpit builders).  Run from a
# bpy.app.timers callback (_genrun.make).  Sources: TMJ Lights (ATA 33, 328-300) 2 instrument lights (Fig. 1), 3 flight-compartment
# lights (Fig. 5: reading lights LH 2LR / RH 3LR at the overhead's aft corners, dome light 12LJ aft of the overhead - here aft of the roof hatch -, pedestal light
# 4LR in the overhead), 4 console lights (Fig. 7: console light LH 7LR / RH 8LR in the furnishing panel above each side console,
# potentiometers 9LR / 10LR at the console's forward inboard end); the author's night photos (2026-10-10: 328JET panel + wide view, 328
# turboprop in flight) for the warm lamps under the glareshield.  Sizes ESTIMATED.
#   CKPT_ReadLt_<L|R>       fixture (base + eyeball) on the ceiling lining; ring knob CKPT_ReadLt_<s>_Knob (node, clip rdl_<s> RZ,
#                           L:DO328_RDL_<s> 0..100 = ON/OFF DIM), click CKPT_ReadLt_<s>_Click, lit lens CKPT_ReadLt_<s>_Lit
#   CKPT_DomeLt             oval dome light, lit lens CKPT_DomeLt_Lit (CKP ON / time relay 3LJ / emergency lamp 10LK)
#   CKPT_ConsLt_<L|R>       console light in the sidewall above the console, lit lens CKPT_ConsLt_<s>_Lit
#   CKPT_ConsKnob_<L|R>     potentiometer knob (node, clip conslt_<s> RZ, L:DO328_CONSLT_<s> 0..100) + click _Click
#   GS_FloodLens_Lit        lit twin of the four glareshield flood lenses (GS_UnderLights): floodlight 7LF, FLOOD potentiometer
#   OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit   lit twin of the pedestal light 4LR lens
# The light sources themselves are lightdefs (msfs/positions.py); checks['light_aims'] gives their position / aim for positions.py.
import bpy, bmesh, math, json, time
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
TAG = "ckptlt"; made = []; checks = {}; warn = []
exec(open(SCR+r"\geo_lib.py", encoding="utf-8").read())
T0 = time.time(); scn = bpy.context.scene; vl = bpy.context.view_layer
scn.frame_set(0)
C_CK = bpy.data.collections['INT_Cockpit']
C_LT = bpy.data.collections.get("INT_CkptLights") or bpy.data.collections.new("INT_CkptLights")
if C_CK.children.get(C_LT.name) is None: C_CK.children.link(C_LT)
for o in [o for o in bpy.data.objects if o.get("tag") == TAG]: kill(o)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
def node(o, **props):
    o["msfs_node"] = 1
    for k, v in props.items(): o[k] = v
    return o
def nb(name, mb, sharp=35, origin=None, recalc=True):
    return mb.build(name, [C_LT], sharp=sharp, origin=origin, recalc=recalc)
M_HOUS = mat("M_CkLtHousing", (0.78, 0.79, 0.78, 1), 0.0, 0.45)       # off-white moulded housing (lining colour)
M_RIM = bpy.data.materials.get("M_OH_Chrome") or mat("M_OH_Chrome", (0.80, 0.80, 0.82, 1), 1.0, 0.2)
M_LENS = bpy.data.materials.get("M_GS_FloodLens") or mat("M_GS_FloodLens", (0.9, 0.88, 0.8, 1), 0.0, 0.2)
M_KNOB = bpy.data.materials.get("M_OH_Knob") or mat("M_OH_Knob", (0.05, 0.05, 0.055, 1), 0.0, 0.5)
M_KLINE = bpy.data.materials.get("M_OH_KnobLine") or mat("M_OH_KnobLine", (0.92, 0.92, 0.9, 1))
M_GRIP = mat("M_CkLtGrip", (0.62, 0.63, 0.63, 1), 0.0, 0.5)
M_CLICK = bpy.data.materials.get("M_OH_Click") or mat("M_OH_Click", (1.0, 0.0, 1.0, 0.2))
M_LITW = mat("M_OH_LitW", (1.0, 0.93, 0.8, 1))
def ray(o_, d_, dist=1.5, skip=()):
    o_ = Vector(o_); d_ = Vector(d_).normalized()
    for _ in range(6):
        h = scn.ray_cast(dg, o_, d_, distance=dist)
        if not h[0]: return None
        if h[4].name in skip or h[4].get("tag") == TAG or h[4].name.endswith(("_Click", "_Lit")):
            o_ = h[1]+d_*0.0005; continue
        return h[1], h[2].normalized(), h[4].name
    return None
def frame(z):
    """orthonormal frame with local Z = z"""
    z = Vector(z).normalized(); x = Vector((0, 1, 0)).cross(z)
    if x.length < 1e-6: x = Vector((1, 0, 0)).cross(z)
    x.normalize(); y = z.cross(x)
    return x, y, z
def M4(c, x, y, z):
    return Matrix(((x.x, y.x, z.x, c.x), (x.y, y.y, z.y, c.y), (x.z, y.z, z.z, c.z), (0, 0, 0, 1)))
def disc(c, n, r, t, seg=32):
    c = Vector(c); n = Vector(n).normalized(); return cyl(c, c+n*t, r, seg)
aims = {}
def aim(name, p, tgt, fx, typ, idx, pot):
    """lightdef helper: position (STA, BL, WL) + LocalRotation 'pitch,0,heading' (+ pitch = up, + heading = to the left / CCW from
    above, forward = -STA; see msfs/positions.py v0.23b)"""
    d = Vector(tgt)-Vector(p); hd = math.degrees(math.atan2(d.x, -d.y)); pt = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
    aims[name] = dict(type=typ, index=idx, p=[round(p[1], 3), round(p[0], 3), round(p[2], 3)], rot="%.0f,0,%.0f" % (pt, hd), fx=fx, pot=pot)

# ---------------------------------------------------------------- reading lights 2LR / 3LR (ceiling, overhead's aft corners)
for s, sd in ((1, 'L'), (-1, 'R')):
    P0 = Vector((s*0.405, 4.195, 3.0))
    h = ray(P0, (0, 0, 1))
    if h is None: warn.append("reading light %s: no ceiling" % sd); continue
    hp, hn, hname = h
    if hn.z > 0: hn = -hn                                                           # normal into the cabin (downwards)
    tgt = Vector((s*0.44, 3.98, 2.58))                                              # pilot's lap / chart on the knee (ESTIMATED)
    ax = (tgt-hp).normalized()
    x, y, z = frame(hn)
    mb = MB()
    mb.add(disc(hp+hn*0.0005, hn, 0.036, 0.004), M_HOUS)                            # trim ring on the lining
    mb.add(disc(hp+hn*0.0045, hn, 0.028, 0.010), M_HOUS)                            # socket
    ec = hp+hn*0.020                                                                # eyeball centre
    sph = bmesh.new(); bmesh.ops.create_uvsphere(sph, u_segments=24, v_segments=12, radius=0.019)
    V = [ec+Vector(v.co) for v in sph.verts]; F = [tuple(v.index for v in f.verts) for f in sph.faces]; sph.free()
    mb.add((V, F), M_HOUS, True)
    mb.add(disc(ec+ax*0.012, ax, 0.016, 0.010), M_HOUS)                             # nozzle towards the target
    mb.add(disc(ec+ax*0.0215, ax, 0.0165, 0.0010), M_RIM)                           # bezel
    mb.add(disc(ec+ax*0.0222, ax, 0.0135, 0.0006), M_LENS)                          # lens
    o = nb("CKPT_ReadLt_%s" % sd, mb, sharp=40)
    o["detail"] = "reading light %s (TMJ Lights Fig. 5 %s): eyeball on the ceiling at the overhead's aft corner, aimed at the pilot's lap - ESTIMATED" % (sd, "2LR" if s > 0 else "3LR")
    ml = MB().add(disc(ec+ax*0.0229, ax, 0.0130, 0.0003), M_LITW)
    o = nb("CKPT_ReadLt_%s_Lit" % sd, ml); node(o); o["detail"] = "reading light %s lens lit (L:DO328_LTS_RDL_%s)" % (sd, sd)
    # ON/OFF DIM ring knob round the socket (node, RZ about the ceiling normal)
    Mk = M4(hp+hn*0.0045, x, y, z)
    mk = MB()
    ring_o = [(0.034*math.cos(2*math.pi*k/36)*(1.0+0.04*(k % 2)), 0.034*math.sin(2*math.pi*k/36)*(1.0+0.04*(k % 2))) for k in range(36)]
    ring_i = [(0.0285*math.cos(2*math.pi*k/36), 0.0285*math.sin(2*math.pi*k/36)) for k in range(36)]
    mk.add(plate_hole(ring_o, ring_i, 0.007, lambda a, b, c, Mk=Mk: Mk @ Vector((a, b, c)), n=36), M_GRIP)     # knurled ring
    mk.add(box(Mk @ Vector((0.0, 0.031, 0.0072)), x, y, z, 0.0012, 0.0030, 0.0004), M_KLINE)                   # index mark
    o = nb("CKPT_ReadLt_%s_Knob" % sd, mk, sharp=40, origin=Mk)
    node(o, anim_clip="rdl_%s" % sd.lower(), anim_kind="RZ", anim_keys=[0.0, -135.0, -270.0])
    o["detail"] = "reading light %s ON/OFF DIM ring (TMJ 3.3: 'regulated by an ON/OFF DIM potentiometer'), L:DO328_RDL_%s 0..100" % (sd, sd)
    mc = MB().add(disc(hp+hn*0.001, hn, 0.040, 0.034), M_CLICK)
    o = nb("CKPT_ReadLt_%s_Click" % sd, mc); node(o)
    aim("reading_%s" % sd, ec+ax*0.025, tgt, 'LIGHT_ASOBO_CockpitSpotNarrow', 4, 3, 7 if s > 0 else 8)
    checks['reading_%s' % sd] = [round(hp.x, 3), round(hp.y, 3), round(hp.z, 3), hname]

# ---------------------------------------------------------------- dome light 12LJ (ceiling, centre, aft of the overhead)
h = ray((0.0, 4.89, 3.0), (0, 0, 1))                                    # aft of the roof hatch (v0.65d 4.33-4.82, was 4.27-4.77 with the dome at 4.86), ahead of the partition (4.957)
if h:
    hp, hn, hname = h
    if hn.z > 0: hn = -hn
    x, y, z = frame(hn)
    el_o = ellipse((0, 0), 0.105, 0.055, 40); el_i = ellipse((0, 0), 0.088, 0.040, 40)
    Md = M4(hp, x, y, z)                                                            # local x = across, y = along STA, z = into the cabin
    md = MB()
    md.add(pillow(el_o, 0.006, 0.003, lambda a, b, c: Md @ Vector((a, b, 0.0005+c))), M_HOUS, True)            # frame (long across: hatch / partition)
    md.add(pillow(el_i, 0.003, 0.002, lambda a, b, c: Md @ Vector((a, b, 0.0062+c))), M_LENS, True)            # diffuser
    o = nb("CKPT_DomeLt", md, sharp=40)
    o["detail"] = "dome light 12LJ (TMJ Lights Fig. 5) on the ceiling aft of the overhead, with the emergency lamp 10LK - size ESTIMATED"
    ml = MB().add(pillow(ellipse((0, 0), 0.086, 0.038, 40), 0.0003, 0.0, lambda a, b, c: Md @ Vector((a, b, 0.0094+c))), M_LITW)
    o = nb("CKPT_DomeLt_Lit", ml); node(o); o["detail"] = "dome light lit (L:DO328_LTS_DOME_CKP)"
    aim("dome", hp+hn*0.03, hp+hn*1.0, 'LIGHT_ASOBO_CabinBounce', 4, 5, 11)
    checks['dome'] = [round(hp.x, 3), round(hp.y, 3), round(hp.z, 3), hname]
else:
    warn.append("dome light: no ceiling")

# ---------------------------------------------------------------- console lights 7LR / 8LR (sidewall above the side console, forward)
CONS_LT = {'L': (3.930, 2.690, (0.95, 3.70, 2.40)), 'R': (3.930, 2.690, (-0.95, 3.70, 2.40))}   # (STA, WL, aim target)
# v0.66: the document alcove moved 3.8 cm aft / its arch 2.5 cm up (hatch re-measured) - its aft edge is now at STA 3.81, where the
# light was: light 3.800 / 2.665 -> 3.930 / 2.690 (above the cup holder), dimmer 3.740 / 2.695 -> 3.850 / 2.700 (just aft of the alcove at
# its arch-top height, as the TMJ Furnishing p25 photo); both sides (RH mirrors the LH panel)
# v0.61 (the author: the F/O side 'should match the captains side just without the tiller and document door'): RH light mirrored from the LH
# v0.59f: LH light moved aft of the re-placed document alcove onto the moulded hood the TMJ Furnishing p25 photo shows there (the v0.43
# spot STA 3.56 / WL 2.60 is now inside the alcove); RH unchanged (no photo)
for s, sd in ((1, 'L'), (-1, 'R')):
    h = ray((s*0.95, CONS_LT[sd][0], CONS_LT[sd][1]), (s, 0, 0))
    if h is None: warn.append("console light %s: no sidewall" % sd); continue
    hp, hn, hname = h
    if hn.x*s > 0: hn = -hn                                                          # into the cockpit
    x = Vector((0, 1, 0)); z = hn; y = z.cross(x).normalized(); x = y.cross(z).normalized()
    Mc = M4(hp, x, y, z)
    mc = MB()
    mc.add(pillow(fillet(ccw([(-0.045, -0.016), (0.045, -0.016), (0.045, 0.016), (-0.045, 0.016)]), 0.006, 3), 0.008, 0.003,
                  lambda a, b, c: Mc @ Vector((a, b, 0.0005+c))), M_HOUS, True)
    mc.add(pillow(fillet(ccw([(-0.036, -0.009), (0.036, -0.009), (0.036, 0.009), (-0.036, 0.009)]), 0.004, 3), 0.002, 0.001,
                  lambda a, b, c: Mc @ Vector((a, b, 0.0085+c))), M_LENS, True)
    o = nb("CKPT_ConsLt_%s" % sd, mc, sharp=40)
    o["detail"] = "console light %s (TMJ Lights Fig. 7 %s) in the furnishing panel above the side console - position / size ESTIMATED" % (sd, "7LR" if s > 0 else "8LR")
    ml = MB().add(pillow(fillet(ccw([(-0.035, -0.008), (0.035, -0.008), (0.035, 0.008), (-0.035, 0.008)]), 0.004, 3), 0.0003, 0.0,
                         lambda a, b, c: Mc @ Vector((a, b, 0.0107+c))), M_LITW)
    o = nb("CKPT_ConsLt_%s_Lit" % sd, ml); node(o); o["detail"] = "console light %s lit (L:DO328_LTS_CONS_%s)" % (sd, sd)
    tgt = Vector(CONS_LT[sd][2])
    aim("console_%s" % sd, hp+hn*0.02, tgt, 'LIGHT_ASOBO_CockpitSpotWideShort', 4, 4, 9 if s > 0 else 10)
    checks['console_%s' % sd] = [round(hp.x, 3), round(hp.y, 3), round(hp.z, 3), hname]

# ---------------------------------------------------------------- console light potentiometers 9LR / 10LR (side wall)
# v0.59f (the author: "Theres no rotary knob in front of [the tiller] as far as I can tell"; TMJ Furnishing p25): the dimmer is on the side
# wall just aft of the document alcove at about the height of its arch - a rounded square plate with a white outline and a white arc
# wedge (dim -> bright), black knob with a white pointer.  RH mirrored (INFERRED).  Names / clip / L:var unchanged.
KNOB_POS = (3.850, 2.700)                                                        # v0.66: was 3.740 / 2.695
for s, sd in ((1, 'L'), (-1, 'R')):
    h = ray((s*0.70, KNOB_POS[0], KNOB_POS[1]), (s, 0, 0))
    if h is None: warn.append("console knob %s: no side wall" % sd); continue
    hp, hn, hname = h
    if hn.x*s > 0: hn = -hn                                                          # out of the wall, into the cockpit
    z = hn.normalized(); y = (Vector((0, 0, 1))-z*z.z).normalized(); x = y.cross(z).normalized()   # y up the wall
    Mk = M4(hp, x, y, z)
    W_ = lambda a, b, c, Mk=Mk: Mk @ Vector((a, b, c))
    mp = MB()
    sq = fillet(ccw([(-0.022, -0.022), (0.022, -0.022), (0.022, 0.022), (-0.022, 0.022)]), 0.005, 3)
    mp.add(pillow(sq, 0.0022, 0.0008, lambda a, b, c: W_(a, b, 0.0002+c)), M_HOUS, True)                    # plate
    so = fillet(ccw([(-0.0205, -0.0205), (0.0205, -0.0205), (0.0205, 0.0205), (-0.0205, 0.0205)]), 0.004, 3)
    si = fillet(ccw([(-0.0193, -0.0193), (0.0193, -0.0193), (0.0193, 0.0193), (-0.0193, 0.0193)]), 0.0028, 3)
    nb_ = len(so); Vb = [tuple(W_(a, b, 0.0025)) for a, b in so]+[tuple(W_(a, b, 0.0025)) for a, b in si]
    mp.add((Vb, [(k, (k+1) % nb_, nb_+(k+1) % nb_, nb_+k) for k in range(nb_)]), M_KLINE)                  # white outline
    NA = 24; Va = []; Fa = []
    for k in range(NA+1):                                                          # arc wedge 210 -> -30 deg, widening clockwise
        t = math.radians(210.0-240.0*k/NA); w = 0.0005+0.0022*k/NA; r0 = 0.0150
        Va += [tuple(W_(r0*math.cos(t), r0*math.sin(t), 0.0025)), tuple(W_((r0+w)*math.cos(t), (r0+w)*math.sin(t), 0.0025))]
    for k in range(NA): Fa.append((2*k, 2*k+2, 2*k+3, 2*k+1))
    mp.add((Va, Fa), M_KLINE)
    o = nb("CKPT_ConsKnob_%s_Base" % sd, mp, sharp=40, recalc=False)       # flat outline / wedge strips face +Z by construction
    o["detail"] = "console light %s dimmer plate on the side wall aft of the document alcove (TMJ Furnishing p25): white outline + arc wedge" % sd
    mk = MB()
    mk.add(cyl(Mk @ Vector((0, 0, 0.0022)), Mk @ Vector((0, 0, 0.0048)), 0.0105, 28), M_KNOB)                   # skirt
    mk.add(cyl(Mk @ Vector((0, 0, 0.0048)), Mk @ Vector((0, 0, 0.0180)), 0.0085, 24), M_KNOB)                   # grip
    mk.add(box(Mk @ Vector((0, 0.0045, 0.0181)), x, y, z, 0.0006, 0.0032, 0.0003), M_KLINE)                       # pointer
    o = nb("CKPT_ConsKnob_%s" % sd, mk, sharp=40, origin=Mk)
    node(o, anim_clip="conslt_%s" % sd.lower(), anim_kind="RZ", anim_keys=[135.0, 0.0, -135.0])
    o["detail"] = ("console light %s potentiometer %s (TMJ Lights Fig. 7) on the side wall aft of the document alcove (TMJ Furnishing p25 "
                   "photo; RH mirrored INFERRED) - L:DO328_CONSLT_%s 0..100" % (sd, "9LR" if s > 0 else "10LR", sd))
    mc = MB().add(box(Mk @ Vector((0, 0, 0.011)), x, y, z, 0.016, 0.016, 0.011), M_CLICK)
    o = nb("CKPT_ConsKnob_%s_Click" % sd, mc); node(o)
    checks['console_knob_%s' % sd] = [round(hp.x, 3), round(hp.y, 3), round(hp.z, 3), hname]

# ---------------------------------------------------------------- lit twins of the existing lamp lenses
def lens_twin(src_name, mat_name, out_name, off=0.0003):
    src = bpy.data.objects.get(src_name)
    if src is None: warn.append("no %s" % src_name); return None
    M = src.matrix_world; R = M.to_3x3().inverted().transposed()
    V = []; F = []
    mi = [i for i, m in enumerate(src.data.materials) if m and m.name == mat_name]
    for p in src.data.polygons:
        if p.material_index not in mi: continue
        nw = (R @ p.normal).normalized(); b = len(V)
        for k in p.vertices: V.append(M @ src.data.vertices[k].co + nw*off)
        F.append(tuple(range(b, b+len(p.vertices))))
    if not F: warn.append("%s: no %s faces" % (src_name, mat_name)); return None
    o = nb(out_name, MB().add((V, F), M_LITW), sharp=0); node(o)
    if src.get("msfs_node") or src.animation_data: parent_keep(o, src)
    return o
o = lens_twin("GS_UnderLights", "M_GS_FloodLens", "GS_FloodLens_Lit")
if o: o["detail"] = "glareshield floodlight lenses lit (floodlight 7LF, FLOOD potentiometer; L:DO328_LTS_FLOOD)"
o = lens_twin("OH_PEDFLOOD_PED_FLOOD_LAMP_Lens", "M_OH_FloodLens", "OH_PEDFLOOD_PED_FLOOD_LAMP_Lens_Lit")
if o: o["detail"] = "pedestal light 4LR lens lit (PEDESTAL FLOOD potentiometer; L:DO328_LTS_PEDLT)"

# ---------------------------------------------------------------- light sources at the existing lamps (for positions.py)
gl = bpy.data.objects["GS_UnderLights"]; Mg = gl.matrix_world
isl = {}
for p in gl.data.polygons:
    if gl.data.materials[p.material_index].name != "M_GS_FloodLens": continue
    c = Mg @ p.center; key = (1 if c.x > 0 else -1, abs(c.x) > 0.3)
    isl.setdefault(key, []).append(c)
for key, cs in sorted(isl.items()):
    c = sum(cs, Vector())/len(cs); s = 1 if c.x > 0 else -1; outer = abs(c.x) > 0.3
    tgt = Vector((s*0.56, 3.16, 2.40)) if outer else Vector((s*0.13, 3.17, 2.42))
    nm = "flood_%s%s" % ('L' if s > 0 else 'R', 'o' if outer else 'i')
    aim(nm, c+Vector((0, 0, -0.006)), tgt, 'LIGHT_ASOBO_Glareshield', 4, 1, 5)
lp = bpy.data.objects.get("OH_PEDFLOOD_PED_FLOOD_LAMP_Lens")
if lp:
    P = [lp.matrix_world @ v.co for v in lp.data.vertices]; c = sum(P, Vector())/len(P)
    aim("pedestal", c+Vector((0, 0, -0.01)), (0.0, 3.95, 2.30), 'LIGHT_ASOBO_CockpitSpot', 4, 2, 6)
checks['light_aims'] = aims

# ---------------------------------------------------------------- clash checks (fixtures vs the cockpit around them)
from mathutils.bvhtree import BVHTree
def bvh(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
mine = [o for o in bpy.data.objects if o.get("tag") == TAG and not o.name.endswith(("_Click", "_Lit")) and o.type == 'MESH']
near = [o for o in bpy.data.objects if o.type == 'MESH' and o.get("tag") != TAG and o.name.startswith(("CKPT_", "OH_", "GS_"))
        and not o.name.endswith(("_Click", "_Lit")) and o.visible_get()]
clash = {}
for a in mine:
    ta = bvh(a); A = [a.matrix_world @ Vector(c) for c in a.bound_box]
    lo = Vector((min(p.x for p in A), min(p.y for p in A), min(p.z for p in A))); hi = Vector((max(p.x for p in A), max(p.y for p in A), max(p.z for p in A)))
    for b in near:
        B = [b.matrix_world @ Vector(c) for c in b.bound_box]
        if any(max(p[i] for p in B) < lo[i] or min(p[i] for p in B) > hi[i] for i in range(3)): continue
        k = len(ta.overlap(bvh(b)))
        if k: clash[a.name+'|'+b.name] = k
checks['clash'] = clash
result = {"made": made, "checks": checks, "warn": warn, "t": round(time.time()-T0, 1)}
if globals().get('SAVE', True): bpy.ops.wm.save_mainfile()
