# DO328JET  -  EXTERIOR DETAILING, fuselage pass 1: antennas + lights (2026-10-05).  Pipeline step 16 (after step 15).
# Data + sources: extdet_geom.py (ANT_*, lights); toolkit: panel_lib.py.  One object per antenna (ANT_*), in EXT_Details.
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\panel_lib.py", encoding="utf-8").read())
XG = {}; exec(open(SCR+r"\extdet_geom.py", encoding="utf-8").read(), XG)
PALETTE.update({'M_AntWhite': (0.90, 0.90, 0.89, 1), 'M_AntBase': (0.72, 0.73, 0.75, 1), 'M_AntDark': (0.12, 0.12, 0.13, 1),
                'M_PanelBake': (0.74, 0.75, 0.78, 1),
                'M_FastenerBake': (0.55, 0.56, 0.58, 1), 'M_SeamBake': (0.20, 0.20, 0.22, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
C_DET = coll("EXT_Details", scn.collection); C_BAKE = coll("BAKE_Panels", scn.collection)
for o in list(bpy.data.objects):
    if (o.name.startswith("ANT_") and o.name not in ("ANT_VORLOC_L", "ANT_VORLOC_R")) or o.name in ("BAKE_RadAlt", "DET_HFWire"):
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
made = []; checks = {}
sk_top = Skin(["FUS_Body", "FUS_Dorsal"]); sk_bot = Skin(["FUS_Body", "FUS_BellyFairing"]); sk_df = Skin(["EMP_DorsalFin", "FUS_Body"])
def put(name, A, sk, view):
    mb = MB(); k = A['kind']; y, b = A['y'], A['b']
    if k == 'blade':
        hh = sk.proj(view, y, b)
        if hh is None: checks[name] = 'MISS'; return None
        P, N = hh; c0, c1 = A['c']
        x, yv, z = blade(mb, P, N, A['h'], c0, c1, A['sweep'], A['t'], rake_deg=A.get('rake', 0.0),
                         base=(c0*1.25, A['t']*2.6, 0.004), mname='M_AntWhite', mbase='M_AntBase')
        if A.get('tip_ext'):                                   # VHF1 L-shaped tip: short aft-pointing top piece
            top_le = P+z*A['h']-x*(A['h']*math.tan(math.radians(A['sweep'])))+x*(c0*0.35)
            v, f = rbox(top_le-x*(c1/2+A['tip_ext']/2)-z*0.012, (c1/2+A['tip_ext']/2, A['t']*0.45, 0.012), axes=(x, yv, z), r=0.005)
            mb.add(v, f, 'M_AntWhite', smooth=False)
    elif k in ('dome', 'tear'):
        B = shape_pts(dict(kind='ellipse', c=(y, b), w=A['L'], h=A['W']), 40) if k == 'dome' else tear_pts((y, b), A['L'], A['W'])
        if not dome_pts(mb, sk, view, B, (y, b), A['h'], mname='M_AntWhite'): checks[name] = 'MISS'; return None
    o = mb.build("ANT_"+name, C_DET, sharp=55); o["detail"] = A['src']; made.append(o.name); return o
for n, A in XG['ANT_TOP'].items(): put(n, A, sk_top, 'T')
for n, A in XG['ANT_BOT'].items(): put(n, A, sk_bot, 'B')
# ELT: blade on the LH side of the dorsal fin, normal to that surface, raked aft
E = XG['ANT_ELT']; hh = sk_df.proj('L', E['y'], E['z'])
if hh:
    mb = MB(); P, N = hh
    blade(mb, P, N, E['h'], E['c'][0], E['c'][1], E['sweep'], E['t'], base=(E['c'][0]*1.25, E['t']*2.6, 0.004), mname='M_AntWhite', mbase='M_AntBase')
    o = mb.build("ANT_ELT", C_DET, sharp=55); o["detail"] = E['src']; made.append(o.name)
else: checks['ELT'] = 'MISS'
# radio-altimeter antennas: flush plates (bake source)
mb = MB()
for R in XG['ANT_RA']:
    sh = dict(kind='rrect', c=(R['y'], R['b']), w=R['w'], h=R['h'], r=0.010)
    plate(mb, sk_bot, 'B', sh, proud=0.0012); fasteners(mb, sk_bot, 'B', sh, inset=0.012, pitch=0.045)
o = mb.build("BAKE_RadAlt", C_BAKE, sharp=50)
o["detail"] = "Radio-altimeter Tx/Rx antennas (COMM4 RAD ALT 1 at 14.43, AT-300 flat plates) - fore/aft pair INFERRED; flush (bake)"; made.append(o.name)
# HF wire antenna: NOT modelled (the author 2026-10-05: not wanted on the finished model). Any old DET_HFWire is removed above.
# ================================================================== LIGHTS
PALETTE.update({'M_LightLens': (0.92, 0.94, 0.97, 1), 'M_LightRed': (0.85, 0.08, 0.06, 1), 'M_LightBezel': (0.18, 0.18, 0.19, 1)})
for n in ("LIGHT_Landing_L", "LIGHT_Landing_R", "LIGHT_ACLBottom", "LIGHT_Emergency"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
sk_fair = Skin(["FUS_BellyFairing"]); LL = XG['LAND_LIGHTS']
# v2 (2026-10-07): the landing lights are built by build_landing_lights.py (step 16b: clear cover in a hole cut in the fairing,
# well + PAR-46 lamp).  The v1 oval cover below sat 0.5-1.7 mm over the UNCUT fairing and flickered in the sim (the author).
for sd, sg in (() if not globals().get('LANDING_V1') else (('L', 1), ('R', -1))):
    mb = MB(); c = (LL['y'], LL['z']); vw = 'L' if sg > 0 else 'R'
    B = shape_pts(dict(kind='ellipse', c=c, w=LL['L']+2*LL['rim'], h=LL['H']+2*LL['rim']), 48)
    dome_pts(mb, sk_fair, vw, B, c, 0.0015, mname='M_LightBezel', rings=3, power=0.05)
    B = shape_pts(dict(kind='ellipse', c=c, w=LL['L'], h=LL['H']), 48)
    dome_pts(mb, sk_fair, vw, B, c, 0.0015+LL['dome'], mname='M_LightLens', rings=6, power=0.5)
    hc = sk_fair.proj(vw, *c)
    o = mb.build("LIGHT_Landing_"+sd, C_DET, sharp=60)
    o["detail"] = ("Landing light (TMJ Lights Fig. 29: in the MLG-fairing front): flush oval cover on the fairing's forward flank, "
                   "STA 8.52-9.02 / WL 1.51-1.67 (D-BADA side camera); lit lamp at BL 1.10 / WL 1.54 on the head-on photo; 450 W "
                   "PAR-46 sealed beam, 8 deg down / 2.5 deg outward (TMJ). Emissive in MSFS")
    o["beam_down_deg"] = 8.0; o["beam_out_deg"] = 2.5
    if hc: checks['landing_light_'+sd] = [round(v, 3) for v in hc[0]]
    made.append(o.name)
A = XG['LOWER_ACL']; mb = MB()
hh = sk_bot.proj('B', A['y'], A['b'])
if hh:
    P, N = hh
    x_, y_, z_ = frame_at(P, N)                       # x_ = forward: the lens is elongated fore-aft (TMJ LG Fig. 49)
    ell = lambda a_, b_, h_: [P+N*h_+a_*math.cos(2*math.pi*i/32)*x_+b_*math.sin(2*math.pi*i/32)*y_ for i in range(32)]
    rb = [ell(A['base_L']/2, A['base_W']/2, -0.003), ell(A['base_L']/2, A['base_W']/2, 0.008), ell(A['base_L']/2-0.004, A['base_W']/2-0.004, 0.012)]
    V = [tuple(p) for r_ in rb for p in r_]; F = []
    for k in range(2): F += [(k*32+i, k*32+(i+1) % 32, (k+1)*32+(i+1) % 32, (k+1)*32+i) for i in range(32)]
    F.append(tuple(reversed(range(32)))); F.append(tuple(range(64, 96))); mb.add(V, F, 'M_Stainless', smooth=True)   # chrome base
    rows = []
    for k in range(9):
        t = k/8; c_ = math.cos(t*math.pi/2); hgt = 0.012+A['lens_h']*math.sin(t*math.pi/2)*0.9
        rows.append([P+N*hgt+c_*((A['lens_L']/2)*math.cos(2*math.pi*i/24)*x_+(A['lens_W']/2)*math.sin(2*math.pi*i/24)*y_) for i in range(24)])
    V = []; F = []
    for r_ in rows: V += [tuple(p) for p in r_]
    for k in range(8): F += [(k*24+i, k*24+(i+1) % 24, (k+1)*24+(i+1) % 24, (k+1)*24+i) for i in range(24)]
    F.append(tuple(reversed(range(24))))
    mb.add(V, F, 'M_LightRed', smooth=True)
    o = mb.build("LIGHT_ACLBottom", C_DET, sharp=60)
    o["detail"] = ("Lower anti-collision beacon (red, elongated lens on a chrome base) on the belly centreline at STA %.2f, on the skin "
                   "tongue at the forward edge of the brake-system compartment (TMJ Landing Gear Fig. 49 photos; 'bottom gear up' / "
                   "'gear tucked': just aft of the retracted wheels; TMJ Lights Fig. 35). v2 move from 13.55 (FCOM p8 leader)" % A['y'])
    made.append(o.name); checks['acl_bottom'] = [round(v, 3) for v in P]
mb = MB()
for nm, (v_, y, z) in XG['EMERG_LIGHTS'].items():
    hh = sk_bot.proj(v_, y, z)
    if hh is None: checks['emerg_'+nm] = 'MISS'; continue
    P, N = hh
    disc(mb, P, N, XG['EMERG_D'][0]/2, 0.0025, 'M_LightBezel', n=20, bury=0.002)
    x_, y_, z_ = frame_at(P, N); V = []; F = []
    for k in range(5):
        t = k/4; r = (XG['EMERG_D'][1]/2)*math.cos(t*math.pi/2); hgt = 0.0025+0.006*math.sin(t*math.pi/2)
        V += [tuple(P+N*hgt+r*(math.cos(2*math.pi*i/16)*x_+math.sin(2*math.pi*i/16)*y_)) for i in range(16)]
    for k in range(4): F += [(k*16+i, k*16+(i+1) % 16, (k+1)*16+(i+1) % 16, (k+1)*16+i) for i in range(16)]
    F.append(tuple(reversed(range(16)))); mb.add(V, F, 'M_LightLens', smooth=True)
o = mb.build("LIGHT_Emergency", C_DET, sharp=60)
o["detail"] = ("4 external emergency lights (TMJ Lights Fig. 48): 1LD LH aft of the pax door (BADA 6.15/2.21), 3LD LH by the Type III "
               "exit (BADA 12.48/2.32), 2LD RH forward of the RH exit and 4LD RH forward of the service door (plan order, LH height - "
               "INFERRED)"); made.append(o.name)
# clash: antennas vs gear doors / moving parts
from mathutils.bvhtree import BVHTree
def evb(n):
    ob = bpy.data.objects[n]; hv = ob.hide_viewport; ob.hide_viewport = False; vl.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(ob.matrix_world); ob.hide_viewport = hv
    t_ = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); bpy.data.meshes.remove(me); return t_
for a_, b2 in (("LIGHT_Landing_L", "MLG_DoorUpper_L"), ("LIGHT_ACLBottom", "MLG_DoorLower_L"), ("ANT_ATC1", "NLG_RearDoor_L"), ("ANT_ATC2", "NLG_RearDoor_R"), ("ANT_VHF2", "MLG_DoorUpper_L"), ("ANT_VHF1", "FUS_Dorsal")):
    if a_ in bpy.data.objects and b2 in bpy.data.objects:
        checks['overlap %s/%s' % (a_, b2)] = len(evb(a_).overlap(evb(b2)))
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
