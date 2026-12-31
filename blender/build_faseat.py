# DO328JET  -  FLIGHT ATTENDANT SEAT (v1.1, 2026-10-07: narrower + shallower, checked against the closed door's stair stack).  Pipeline step 12b (after build_cabin.py).  Data + sources: cabin_geom.py
# FA_SEAT.  Objects in INT_Cabin:
#   CAB_FASeatUnit      unit on the forward partition (back frame, stowage box, top housing clipped by the lining, hinge brackets)
#   CAB_FASeatCushions  back cushion, headrest, shoulder harness + buckle (retracted)
#   CAB_FASeatPan       folding seat pan with the lap belt; origin on the hinge axis (rotate about local X; +90 deg = folded,
#                       the default - the seat returns to folded automatically; 0 = deployed).  Custom prop stow_deg.
#   CAB_FASeatPanel     attendant panel face + O2 drop-out door on the top housing, placard frame on the partition
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
CG = {}; exec(open(SCR+r"\cabin_geom.py", encoding="utf-8").read(), CG)
PALETTE.update({'M_FALeather': (0.78, 0.74, 0.64, 1), 'M_FAUnit': (0.82, 0.80, 0.74, 1), 'M_FAStrap': (0.72, 0.71, 0.66, 1),
                'M_FAMetal': (0.70, 0.71, 0.73, 1), 'M_FAPanel': (0.16, 0.16, 0.17, 1), 'M_FAPlacard': (0.92, 0.90, 0.84, 1),
                'M_FASeam': (0.35, 0.34, 0.31, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
C_INT = coll("INT_Cabin", scn.collection)
for n in ("CAB_FASeatUnit", "CAB_FASeatCushions", "CAB_FASeatPan", "CAB_FASeatPanel"):
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
FS = CG['FA_SEAT']; FL = CG['FLOOR_WL']; Y0 = CG['FWD_PARTITION']           # partition aft face
A = CG['AISLE']; ZB = FL-A['depth']                                        # unit stands at the aisle-trough level
made = []; checks = {}
def bvh(n):
    o = bpy.data.objects[n]; hv = o.hide_viewport; o.hide_viewport = False; vl.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world); o.hide_viewport = hv
    t = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); bpy.data.meshes.remove(me); return t
LIN = bvh("CAB_Liner")
def lining_x(z, y=Y0+0.02):
    h = LIN.ray_cast(Vector((0.0, y, z)), Vector((1, 0, 0))); return h[0].x if h[0] else None
def lining_z(x, y=Y0+0.02):
    h = LIN.ray_cast(Vector((x, y, 2.6)), Vector((0, 0, 1))); return h[0].z if h[0] else None
EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
def rb(mb, c0, c1, m, r=0.006, seg=1):
    c = (Vector(c0)+Vector(c1))/2; h = (Vector(c1)-Vector(c0))/2
    v, f = rbox(c, (abs(h.x), abs(h.y), abs(h.z)), r=r, seg=seg); mb.add(v, f, m, smooth=(seg > 1))
def prism_y(poly_xz, y0, y1):
    """closed prism of an (x, z) loop between STA y0 and y1 (verts, faces)"""
    n = len(poly_xz); V = [(x, y0, z) for x, z in poly_xz]+[(x, y1, z) for x, z in poly_xz]
    F = [tuple(reversed(range(n))), tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
    return V, F
b0, b1 = FS['bl0'], FS['bl1']; bc = 0.5*(b0+b1); YF = Y0+FS['depth']
Z = lambda h: FL+h                                                         # height above carpet -> WL
# ================================================================== unit (static)
mb = MB()
zH = Z(FS['housing'][0])
rb(mb, (b0, Y0-0.002, ZB), (b1, YF, zH), 'M_FAUnit', r=0.008)                              # back frame
rb(mb, (b0, Y0-0.002, ZB), (b1, Y0+FS['box_depth'], Z(FS['box_h'])), 'M_FAUnit', r=0.010)  # stowage box
# top housing: prism clipped 12 mm inside the lining arc
pts = [(b0, zH), (b1, zH)]
zz = zH
while zz < 3.70:
    zz += 0.01; xl = lining_x(zz)
    if xl is None or xl-0.012 < b0+0.02: break
    if xl-0.012 < b1: pts.append((xl-0.012, zz))
ztop = lining_z(b0+0.01) or 3.5
pts.append((b0, ztop-0.012))
V, F = prism_y(pts, Y0-0.002, Y0+FS['housing'][1]); mb.add(V, F, 'M_FAUnit', smooth=False)
checks['housing_top_at_inboard'] = round(ztop-0.012-FL, 3)
# pan hinge brackets on both sides of the pan
P = FS['pan']; yh = YF+FS['back'][3]+P['hinge_dy']; zh = Z(P['hinge_z'])
for s in (-1, 1):
    xb = bc+P.get('dx', 0.0)+s*(P['width']/2+0.010)                       # brackets either side of the (offset) pan
    rb(mb, (xb-0.006, YF-0.01, zh-0.035), (xb+0.006, yh+0.012, zh+0.035), 'M_FAMetal', r=0.004)
o = mb.build("CAB_FASeatUnit", C_INT, sharp=40)
o["detail"] = ("Flight attendant seat unit on the forward partition aft face, LH of the cockpit doorway (TMJ Furnishing Fig. 9, FCOM E&F "
               "p13, photo): back frame BL %.2f-%.2f, %.2f deep; stowage box under the seat (flashlight, life vest); top housing for the "
               "attendant panel / O2 drop-out unit following the lining arc; pan hinge brackets. Dimensions ESTIMATED" % (b0, b1, FS['depth']))
made.append(o.name)
# ================================================================== cushions + harness
mb = MB(); z0, z1, w, t = FS['back']
rb(mb, (bc-w/2, YF-0.004, Z(z0)), (bc+w/2, YF+t, Z(z1)), 'M_FALeather', r=0.022, seg=2)
z0h, z1h, wh, th = FS['head']
rb(mb, (bc-wh/2, YF-0.004, Z(z0h)), (bc+wh/2, YF+th, Z(z1h)), 'M_FALeather', r=0.025, seg=2)
sw = FS['strap_w']
for s in (-1, 1):                                                          # shoulder straps out of the headrest, retracted
    xs = bc+s*0.075
    rb(mb, (xs-sw/2, YF+t+0.001, Z(0.80)), (xs+sw/2, YF+t+0.004, Z(z1)+0.02), 'M_FAStrap', r=0.0015)
rb(mb, (bc-0.045, YF+t+0.002, Z(0.75)), (bc+0.045, YF+t+0.016, Z(0.83)), 'M_FAMetal', r=0.004)   # rotary buckle
o = mb.build("CAB_FASeatCushions", C_INT, sharp=50)
o["detail"] = ("Back cushion %.2f-%.2f above the carpet, headrest pad %.2f-%.2f, retractable shoulder harness + rotary buckle "
               "(stowed). ESTIMATED" % (z0, z1, z0h, z1h))
made.append(o.name)
# ================================================================== seat pan (deployed geometry, origin on the hinge, folded by default)
mb = MB(); W_ = P['width']; bcp = bc+P.get('dx', 0.0)            # pan centre (v1.1: 10 mm inboard of the unit centre)
TP = P.get('taper', dict(inset=0.0, len=0.10))
def pan_outline(inset_all=0.0, n=10):
    # deployed pan outline (x, y): rectangle with rounded front corners; the OUTBOARD edge is set in by TP['inset'] at the hinge
    # end, running out to full width over TP['len'] (v1.1: clears the closed door's forward folded handrail)
    y0p, y1p = yh-P['t']+inset_all, yh+P['depth']-P['t']-inset_all; xi, xo = bcp-W_/2+inset_all, bcp+W_/2-inset_all
    out = lambda y: xo-TP['inset']*max(0.0, 1.0-(y-y0p)/TP['len'])
    pts = [(xi, y0p)]
    for k in range(n+1): yy = y0p+TP['len']*k/n; pts.append((out(yy), yy))
    rc = 0.03
    for k in range(n+1):
        a = math.radians(0+90*k/n); pts.append((xo-rc+rc*math.cos(a), y1p-rc+rc*math.sin(a)))
    for k in range(n+1):
        a = math.radians(90+90*k/n); pts.append((xi+rc+rc*math.cos(a), y1p-rc+rc*math.sin(a)))
    return pts
def slab(pts, z0, z1, ch):
    # prism over the outline with a chamfered top edge
    n = len(pts); cx = sum(p[0] for p in pts)/n; cy = sum(p[1] for p in pts)/n
    shrink = lambda p, d: (p[0]+(cx-p[0])*d/max(1e-6, math.hypot(cx-p[0], cy-p[1])), p[1]+(cy-p[1])*d/max(1e-6, math.hypot(cx-p[0], cy-p[1])))
    rings = [[(x, y, z0) for x, y in pts], [(x, y, z1-ch) for x, y in pts], [(sx, sy, z1) for sx, sy in [shrink(p, ch) for p in pts]]]
    V = [v for r in rings for v in r]; F = [tuple(reversed(range(n))), tuple(range(2*n, 3*n))]
    for j in range(2):
        for k in range(n): F.append((j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k))
    return V, F
v_, f_ = slab(pan_outline(), zh, zh+P['t'], 0.012); mb.add(v_, f_, 'M_FALeather', smooth=False)
v_, f_ = slab(pan_outline(0.01), zh-0.012, zh+0.002, 0.003); mb.add(v_, f_, 'M_FAUnit', smooth=False)      # shell
for s in (-1, 1):                                                          # lap belt halves to the centre buckle
    xo_b = bcp+W_/2-0.012-TP['inset']*max(0.0, 1.0-(0.12+P['t'])/TP['len'])   # belt end inside the tapered outboard edge
    rb(mb, (bcp+s*0.03 if s > 0 else bcp-W_/2+0.012, yh+0.12, zh+P['t']+0.001),
           (xo_b if s > 0 else bcp-0.03, yh+0.12+sw, zh+P['t']+0.004), 'M_FAStrap', r=0.0015)
rb(mb, (bcp-0.032, yh+0.115, zh+P['t']+0.002), (bcp+0.032, yh+0.17, zh+P['t']+0.012), 'M_FAMetal', r=0.003)
pan = mb.build("CAB_FASeatPan", C_INT, origin=(bc, yh, zh), sharp=50)
pan["detail"] = ("Folding seat pan %.2f x %.2f with the lap belt; hinge axis along BL at STA %.3f / %.2f above the carpet; deployed top "
                 "%.2f above the carpet; rotation X +%.0f deg = folded (default, auto-return)" % (W_, P['depth'], yh, P['hinge_z'], P['hinge_z']+P['t'], P['stow_deg']))
pan["stow_deg"] = P['stow_deg']
pan.rotation_mode = 'XYZ'; pan.rotation_euler = (math.radians(P['stow_deg']), 0, 0)
made.append(pan.name)
# ================================================================== attendant panel / O2 door / placard frame
mb = MB(); yH = Y0+FS['housing'][1]
rb(mb, (bc-0.17, yH-0.004, Z(1.44)), (bc+0.15, yH+0.003, Z(1.60)), 'M_FAPanel', r=0.004)         # attendant panel / handset
rb(mb, (bc-0.15, yH-0.004, Z(1.63)), (min(bc+0.10, b1-0.10), yH+0.002, Z(1.69)), 'M_FASeam', r=0.003)  # O2 drop-out door
for i, (xa, xb_) in enumerate(((b0+0.02, b0+0.07), (b0+0.09, b1-0.03))):                    # stowage doors (Fig. 9)
    rb(mb, (xa, Y0+FS['box_depth']-0.002, Z(0.03)), (xb_, Y0+FS['box_depth']+0.002, Z(FS['box_h']-0.03)), 'M_FASeam', r=0.003)
x0p, x1p, z0p, z1p = FS['placard']
rb(mb, (x0p, Y0-0.001, Z(z0p)), (x1p, Y0+0.006, Z(z1p)), 'M_FAPlacard', r=0.004)
o = mb.build("CAB_FASeatPanel", C_INT, sharp=50)
o["detail"] = ("Attendant panel / handset and O2 drop-out door on the top housing (TMJ 7.2.12: single-mask drop-out unit in the upper "
               "area of the attendant seat), stowage doors, placard frame on the partition (Fig. 9 rectangle, identity UNCLEAR)")
made.append(o.name)
# ================================================================== checks (folded and deployed)
vl.update()
def evb(n):
    return bvh(n)
pairs = [("CAB_FASeatUnit", "CAB_Liner"), ("CAB_FASeatPan", "CAB_FASeatCushions"), ("CAB_FASeatPan", "CAB_FASeatUnit"),
         ("CAB_FASeatPan", "FUS_DoorFrameMain_L"), ("CAB_FASeatUnit", "FUS_DoorFrameMain_L"), ("CAB_FASeatPan", "CAB_Liner"),
         ("CAB_FASeatCushions", "CAB_Liner")]
# v1.1: the closed door's stair stack (door at frame 0 = closed; stowed rails visible) against every seat part
scn.frame_set(0)
for a in ("CAB_FASeatUnit", "CAB_FASeatCushions", "CAB_FASeatPan", "CAB_FASeatPanel"):
    for b in ("DOOR_MainStairs_L", "DOOR_MainRailsStowed_L", "DOOR_MainFlipStep_L", "DOOR_MainStepLights_L", "DOOR_MainStructure_L", "DOOR_Main_L"):
        pairs.append((a, b))
_cache = {}
def tb(n):           # BVH cache: only the pan changes between the poses (v1.1: the uncached version took ~15 min)
    if n not in _cache: _cache[n] = evb(n)
    return _cache[n]
for pose, ang in (('folded', P['stow_deg']), ('deployed', 0.0)):
    pan.rotation_euler = (math.radians(ang), 0, 0); vl.update(); _cache.pop("CAB_FASeatPan", None)
    for a, b in pairs:
        if b in bpy.data.objects:
            k = len(tb(a).overlap(tb(b)))
            if k or not b.startswith("DOOR"): checks['%s %s/%s' % (pose, a[4:], b)] = k
pan.rotation_euler = (math.radians(P['stow_deg']), 0, 0); vl.update()
checks['pan_top_deployed_above_carpet'] = round(P['hinge_z']+P['t'], 3)
checks['pan_front_deployed_sta'] = round(yh+P['depth']-P['t'], 3)
checks['doorway_post_width'] = round(b0-(CG['FWD_DOOR']['cbl']+CG['FWD_DOOR']['w']/2), 3)
bpy.ops.wm.save_mainfile()
result = {"made": made, "checks": checks}
