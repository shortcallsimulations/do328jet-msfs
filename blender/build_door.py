# DO328JET  -  MAIN ENTRANCE DOOR detail (v1.2, 2026-10-07: stairs 0.44 wide + folded rails on the side-plate lines per TMJ Fig. 6 /
# FCOM p10 inside views, flip step fits between them, rail fittings stand off the plates, late rail swap).  Pipeline step 13 (after build_cuts.py; re-run after it).
# Data + sources: door_geom.py.  Adds to the baked DOOR_Main_L (skin plate, origin on the sill hinge line):
#   DOOR_MainHandle_L       exterior flush-handle recess, lock dot (static on the door)
#   DOOR_MainHandleLever_L  exterior lever, origin on its PUSH-end pivot, local Z = skin normal (rotates 90 deg to UNLOCKED)
#   DOOR_MainStructure_L    door edge webs, inner face, 12 stops + 4 roller stops, internal handle (red/white)
#   DOOR_MainStairs_L       4 box steps (anti-slip treads, risers, side plates)       } built in the OPEN pose, carried by
#   DOOR_MainStepLights_L   4 riser step lights (emissive later)                       } the door; hidden when the door is
#   DOOR_MainFlipStep_L     bottom flip step, origin on its fold axis                  } closed (the folded stowage is not
#   DOOR_MainRails_L        forward loop handrail + aft rail, post and strut           } documented - not modelled)
#   FUS_DoorFrameMain_L     door-frame lining (jamb), frame stops, sill plate, main-hinge lugs (fuselage-fixed)
# door_pose.py switches the preview between closed and open.
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
DG = {}; exec(open(SCR+r"\door_geom.py", encoding="utf-8").read(), DG)
PALETTE.update({'M_Tread': (0.08, 0.08, 0.09, 1), 'M_StepLight': (1.0, 0.90, 0.65, 1), 'M_StairWhite': (0.90, 0.90, 0.88, 1),
                'M_HandleRed': (0.75, 0.10, 0.08, 1), 'M_HandleGrip': (0.74, 0.84, 0.66, 1), 'M_Hazard': (0.92, 0.76, 0.10, 1),
                'M_Chrome': (0.82, 0.83, 0.85, 1), 'M_Door': (0.76, 0.78, 0.82, 1), 'M_Recess': (0.30, 0.31, 0.33, 1)})
scn = bpy.context.scene; vl = bpy.context.view_layer
D = DG['DOOR']; HWL = DG['HINGE_WL']
door = bpy.data.objects["DOOR_Main_L"]
H = door.matrix_world.translation.copy()
assert door.matrix_world.to_3x3().is_identity or (door.matrix_world.to_3x3()-Matrix.Identity(3)).median_scale < 1e-6, "close the door first (door_pose.py)"
C_DOORS = get_coll("EXT_Doors"); C_FUS = get_coll("EXT_Fuselage")
KILL = ["DOOR_MainHandle_L", "DOOR_MainHandleLever_L", "DOOR_MainStructure_L", "DOOR_MainStairs_L", "DOOR_MainStepLights_L",
        "DOOR_MainFlipStep_L", "DOOR_MainRails_L", "DOOR_MainRailsStowed_L", "FUS_DoorFrameMain_L"]
for n in KILL:
    o = bpy.data.objects.get(n)
    if o:
        me = o.data; bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0: bpy.data.meshes.remove(me)
# ------------------------------------------------------------------ skin surface (FUS_Body base mesh + mirror)
from mathutils.bvhtree import BVHTree
fb = bpy.data.objects['FUS_Body']
_me = fb.data.copy(); _t = bpy.data.objects.new("_tmpD", _me); scn.collection.objects.link(_t)
_m = _t.modifiers.new("M", 'MIRROR'); _m.use_axis[0] = True; _m.use_mirror_merge = True
vl.update(); SK = bpy.data.meshes.new_from_object(_t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
bpy.data.objects.remove(_t, do_unlink=True); bpy.data.meshes.remove(_me)
BVH = BVHTree.FromPolygons([v.co.copy() for v in SK.vertices], [tuple(p.vertices) for p in SK.polygons])
bpy.data.meshes.remove(SK)
def skin(sta, wl):
    loc, n, i, d = BVH.ray_cast(Vector((1.8, sta, wl)), Vector((-1, 0, 0)), 2.0)
    return loc
def nrm(sta, wl, e=0.01):
    a = skin(sta+e, wl)-skin(sta-e, wl); b = skin(sta, wl+e)-skin(sta, wl-e)
    n = b.cross(a).normalized()
    return n if n.x > 0 else -n
def P(sta, wl, depth=0.0):
    """skin point, moved `depth` inward along the normal (depth < 0 = outward / proud)"""
    return skin(sta, wl)-nrm(sta, wl)*depth
def rrect2d(cs, cw, w, h, r, n=8):
    pts = []
    for (sx, sz, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx = cs+sx*(w/2-r); ccz = cw+sz*(h/2-r)
        for k in range(n+1):
            a = math.radians(a0+90*k/n); pts.append((ccx+r*math.cos(a), ccz+r*math.sin(a)))
    return pts
def ring_solid(rings):
    """closed solid from a cyclic list of rings (same length, closed loops)"""
    V = []; F = []; L = len(rings[0]); idx = []
    for r in rings: idx.append(len(V)); V += [tuple(p) for p in r]
    for a, b in zip(idx, idx[1:]+idx[:1]):
        for k in range(L): F.append((a+k, a+(k+1) % L, b+(k+1) % L, b+k))
    return V, F
def rr_map(u, v, cs, cw, hw, hh, r):
    """(u,v) in [-1,1]^2 -> point inside a rounded rectangle"""
    qx, qz = u*hw, v*hh
    if abs(qx) > hw-r and abs(qz) > hh-r:
        cx = math.copysign(hw-r, qx); cz = math.copysign(hh-r, qz); dx, dz = qx-cx, qz-cz; L = math.hypot(dx, dz)
        if L > r: dx, dz = dx*r/L, dz*r/L
        qx, qz = cx+dx, cz+dz
    return cs+qx, cw+qz
def fr(n_, sgn):
    """orthonormal axes (STA-ish, along-edge, normal) for small parts on a curved skin"""
    a1 = Vector((0, sgn, 0)); a3 = n_.normalized(); a2 = a3.cross(a1).normalized(); return (a1, a2, a3)
def child(ob, parent):
    ob.parent = parent; ob.matrix_parent_inverse = parent.matrix_world.inverted()
made = []
# ================================================================== 1. exterior handle (closed pose)
HD = DG['HANDLE']
mb = MB()
def surf_patch(f2d, n_u, n_v, h_out, h_in):
    """thin plate over the skin: f2d(u,v)->(sta,wl); h_out/h_in = height above the skin of its two faces"""
    us = [i/(n_u-1) for i in range(n_u)]; vs = [j/(n_v-1) for j in range(n_v)]
    return shell_patch(lambda u, v: P(*f2d(u, v), -h_out), lambda u, v: P(*f2d(u, v), -h_in), us, vs)
# recess (dark, 0.2 mm proud - stands in for the flush pocket), lever centred on it
rc = HD['pivot_sta']+HD['length']/2-0.02
def rect_f(c_sta, c_wl, L, W):
    return lambda u, v: (c_sta+(u-0.5)*L, c_wl+(v-0.5)*W)
V, F = surf_patch(rect_f(rc, HD['wl'], HD['recess_l']-HD['recess_w'], HD['recess_w']), 9, 4, 0.0002, -0.001)
mb.add(V, F, 'M_Recess')
for sgn in (-1, 1):                                   # rounded pocket ends
    cx = rc+sgn*(HD['recess_l']-HD['recess_w'])/2
    def endf(u, v, cx=cx, sgn=sgn):
        a = math.radians(-90+180*v); rr = HD['recess_w']/2*u
        return (cx+sgn*rr*math.cos(a), HD['wl']+rr*math.sin(a))
    V, F = surf_patch(endf, 4, 9, 0.0002, -0.001); mb.add(V, F, 'M_Recess')
# black dot above the handle (ADAC D-BADC) - identity unclear (key lock / viewing device?)
dc = (HD['pivot_sta']+HD['dot_dsta'], HD['wl']+HD['dot_dwl'])
def dotf(u, v):
    a = 2*math.pi*v; rr = 0.0075*u
    return (dc[0]+rr*math.cos(a), dc[1]+rr*math.sin(a))
V, F = surf_patch(dotf, 3, 17, 0.0003, -0.001); mb.add(V, F, 'M_Dark')
o = mb.build("DOOR_MainHandle_L", C_DOORS); child(o, door); made.append(o.name)
o["detail"] = ("External handle recess (0.33 x 0.075, rounded ends) + black dot 0.25 above it (ADAC D-BADC photo; identity "
               "UNCLEAR). Position: PUSH end 0.27 aft of the door's forward edge, 0.44 above its bottom (ADAC + TMJ Fig. 4 item 12). "
               "OPEN / LOCKED / UNLOCKED placard + red arrow = decal")
# lever: frame at the pivot, X along the lever (aft), Z = skin normal
pv = P(HD['pivot_sta'], HD['wl']); nz = nrm(HD['pivot_sta'], HD['wl'])
tx = (P(HD['pivot_sta']+0.05, HD['wl'])-pv); tx = (tx-nz*tx.dot(nz)).normalized(); ty = nz.cross(tx)
Mlev = Matrix((tx, ty, nz)).transposed().to_4x4(); Mlev.translation = pv
mb = MB(); L = HD['length']; Wd = HD['width']
v, f = rbox((L/2-0.01, 0, -0.0015), (L/2+0.012, Wd/2-0.006, 0.0035), r=0.0034); mb.add(v, f, 'M_Alu')
v, f = cylinder((0, 0, -0.005), (0, 0, 0.0018), Wd/2, n=24); mb.add(v, f, 'M_Alu')          # PUSH end (round)
v, f = cylinder((0, 0, 0.0018), (0, 0, 0.0024), Wd/2-0.006, n=24); mb.add(v, f, 'M_Recess')  # PUSH pad
lk = L*HD['lock_frac']
v, f = cylinder((lk, 0, 0.0015), (lk, 0, 0.0028), 0.009, n=16); mb.add(v, f, 'M_Dark')       # lock symbol (FCOM p14)
mb.v = [tuple(Mlev @ Vector(p)) for p in mb.v]
o = mb.build("DOOR_MainHandleLever_L", C_DOORS, frame=Mlev); child(o, door); made.append(o.name)
o["open_motion"] = "PUSH the forward end, then rotate the lever about its forward (PUSH) end ~90 deg up to UNLOCKED (FCOM Doors p14): local Z"
# ================================================================== 2. door structure (closed pose)
DD = DG['DOOR_DEPTH']; WT = DG['WEB_T']
mb = MB()
e1 = 0.002
A = rrect2d(D['cs'], D['cw'], D['w']-2*e1, D['h']-2*e1, D['r']-e1)
B = rrect2d(D['cs'], D['cw'], D['w']-2*(e1+WT), D['h']-2*(e1+WT), D['r']-e1-WT)
rings = [[P(s, z, 0.019) for (s, z) in A], [P(s, z, DD) for (s, z) in A], [P(s, z, DD) for (s, z) in B], [P(s, z, 0.019) for (s, z) in B]]
v, f = ring_solid(rings); mb.add(v, f, 'M_Door', smooth=False)
hw, hh, rr = D['w']/2-e1-WT, D['h']/2-e1-WT, D['r']-e1-WT
us = [-1+2*i/12 for i in range(13)]; vs = [-1+2*j/28 for j in range(29)]
v, f = shell_patch(lambda u, w: P(*rr_map(u, w, D['cs'], D['cw'], hw, hh, rr), DD-0.004),
                   lambda u, w: P(*rr_map(u, w, D['cs'], D['cw'], hw, hh, rr), DD), us, vs)
mb.add(v, f, 'M_Door')
# 12 stops + 4 roller stops on the fwd/aft edge webs
bot = D['cw']-D['h']/2
for sgn in (-1, 1):
    s_edge = D['cs']+sgn*(D['w']/2-e1)
    for k in range(DG['STOPS_PER_EDGE']):
        up = 0.22+k*(D['h']-0.44)/(DG['STOPS_PER_EDGE']-1)
        c = P(s_edge+sgn*0.0025, bot+up, 0.040); n_ = nrm(s_edge, bot+up)
        v, f = rbox(c, (0.0025, 0.014, 0.008), axes=fr(n_, sgn), r=0.001); mb.add(v, f, 'M_Alu')
    for up in DG['ROLLERS_WL']:
        c = P(s_edge-sgn*0.022, bot+up, 0.064); n_ = nrm(s_edge, bot+up)
        v, f = cylinder(c-Vector((0, 0.006, 0)), c+Vector((0, 0.006, 0)), 0.015, n=16); mb.add(v, f, 'M_Alu')
        v, f = rbox(c-sgn*Vector((0, 0.010, 0)), (0.004, 0.012, 0.012), axes=fr(n_, sgn), r=0.002); mb.add(v, f, 'M_LinkGrey')
# internal handle (red/white) near the top-forward corner of the inner face
IH = DG['IHANDLE']
dcp = P(IH['disc_sta'], bot+IH['disc_up'], DD); dn = nrm(IH['disc_sta'], bot+IH['disc_up'])
v, f = cylinder(dcp, dcp-dn*0.030, IH['disc_r'], n=32); mb.add(v, f, 'M_StairWhite')
v, f = rbox(dcp-dn*0.031, (0.010, IH['disc_r']*0.9, 0.0015), axes=(fr(dn, 1)[1], fr(dn, 1)[0], fr(dn, 1)[2]), r=0.001)
mb.add(v, f, 'M_HandleRed')
g0 = P(IH['grip_sta0'], bot+IH['grip_up'], DD); g1 = P(IH['grip_sta1'], bot+IH['grip_up'], DD); gn = nrm(IH['grip_sta0'], bot+IH['grip_up'])
a0 = g0-gn*IH['stand']; a1 = g1-gn*IH['stand']
v, f = cylinder(a0+(a1-a0)*0.12, a0+(a1-a0)*0.92, 0.014, n=16); mb.add(v, f, 'M_HandleGrip')
v, f = cylinder(a0, a0+(a1-a0)*0.12, 0.016, n=16); mb.add(v, f, 'M_HandleRed')
v, f = cylinder(a1, g1, 0.010, n=12); mb.add(v, f, 'M_HandleRed')                         # red post to the door
v, f = cylinder(a1+(a0-a1)*0.08, a1, 0.014, n=16); mb.add(v, f, 'M_HandleRed')
v, f = cylinder(a0, g0, 0.008, n=12); mb.add(v, f, 'M_LinkGrey')
VW = DG['VIEWER']
vc = P(D['cs'], bot+VW['up'], DD); vn = nrm(D['cs'], bot+VW['up'])
v, f = rbox(vc-vn*VW['depth']/2, (VW['w']/2, VW['h']/2, VW['depth']/2), axes=(fr(vn, 1)[0], fr(vn, 1)[1], vn), r=0.012); mb.add(v, f, 'M_StairWhite')
v, f = cylinder(vc-vn*(VW['depth']-0.002), vc-vn*(VW['depth']+0.004), 0.016, n=20); mb.add(v, f, 'M_Dark')
o = mb.build("DOOR_MainStructure_L", C_DOORS); child(o, door); made.append(o.name)
o["detail"] = ("Door edge webs (depth 0.09 ESTIMATED), inner face, 12 doorstops + 4 roller stops (TMJ p9 counts; spacing INFERRED), "
               "internal handle at the top-forward corner (TMJ Fig. 4 item 1; red/white grip + white disc from the 'air stair' photo)")
# ================================================================== 3. stairs etc. in the OPEN pose
th = math.radians(DG['OPEN_DEG'])
R_open = Matrix.Translation(H) @ Matrix.Rotation(th, 4, 'Y') @ Matrix.Translation(-H)
R_close = R_open.inverted()
def W(d, z, y):                    # open-pose world point from (outboard distance from the hinge line, WL, STA)
    return Vector((H.x+d, y, z))
# door inner face in the open pose, sampled at a station: list of (d, z)
def door_inner_open(y, n=60):
    pts = []
    for k in range(n+1):
        z = bot+0.01+(D['h']-0.02)*k/n
        p = R_open @ P(y, z, DD); pts.append((p.x-H.x, p.z))
    return pts
ST = DG['STEPS']; FL = DG['FLIP']; y0, y1 = DG['STAIR_Y']; SD = DG['SIDE_T']
mbS = MB(); mbL = MB()
# treads (anti-slip top) + risers; a top riser from the sill down to T1
prev_z = HWL
for k, s in enumerate(ST):
    v, f = rbox(W((s['d0']+s['d1'])/2, s['z']-DG['TREAD_T']/2, (y0+y1)/2), ((s['d1']-s['d0'])/2+0.012, (y1-y0)/2, DG['TREAD_T']/2), r=0.004)
    mbS.add(v, f, 'M_Tread')
    # riser below this tread's nose down to the next level
    nz = ST[k+1]['z'] if k+1 < len(ST) else FL['z']
    v, f = rbox(W(s['d1']-DG['RISER_T']/2, (s['z']-DG['TREAD_T']+nz)/2, (y0+y1)/2), (DG['RISER_T']/2, (y1-y0)/2, (s['z']-DG['TREAD_T']-nz)/2+0.004), r=0.002)
    mbS.add(v, f, 'M_StairWhite')
    # step light centred on the riser (4 lights, photos)
    lz = (s['z']-DG['TREAD_T']+nz)/2+0.01
    v, f = rbox(W(s['d1']+DG['LIGHT']['proud']/2, lz, (y0+y1)/2), (DG['LIGHT']['proud']/2+0.001, DG['LIGHT']['w']/2, DG['LIGHT']['h']/2), r=0.004)
    mbL.add(v, f, 'M_StepLight')
    v, f = rbox(W(s['d1']+0.0008, lz, (y0+y1)/2), (0.0012, DG['LIGHT']['w']/2+0.008, DG['LIGHT']['h']/2+0.006), r=0.003)
    mbS.add(v, f, 'M_Alu')
v, f = rbox(W(ST[0]['d0']+DG['RISER_T']/2, (HWL+ST[0]['z'])/2, (y0+y1)/2), (DG['RISER_T']/2, (y1-y0)/2, (HWL-ST[0]['z'])/2), r=0.002)
mbS.add(v, f, 'M_StairWhite')

# side plates: upper edge = stepped profile (nosings), lower edge = door inner face + 1 cm (photo: white plates down to the door)
def side_plate(yc):
    di = door_inner_open(yc)
    # straight stringer top edge along the nosing line (photo 'air stair': the forward side panel has a straight top edge)
    noses = [(s['d1'], s['z']+0.02) for s in ST]
    k_ = (noses[-1][1]-noses[0][1])/(noses[-1][0]-noses[0][0])
    z_at = lambda d: noses[0][1]+k_*(d-noses[0][0])
    top = [(0.12, HWL+0.03), (ST[0]['d0'], HWL+0.03), (ST[0]['d0']+0.04, max(z_at(ST[0]['d0']+0.04), ST[0]['z']+0.02)),
           (ST[-1]['d1'], z_at(ST[-1]['d1'])), (ST[-1]['d1'], FL['z']+0.02)]
    d_end = ST[-1]['d1']
    low = [(d, z+0.012) for (d, z) in di if 0.12 <= d <= d_end]
    low = sorted(low, key=lambda q: -q[0])
    poly = top+low
    # extrude along STA (plate thickness SD)
    V = [tuple(W(d, z, yc-SD/2)) for (d, z) in poly]+[tuple(W(d, z, yc+SD/2)) for (d, z) in poly]
    n = len(poly); F = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]
    F += [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)]
    return V, F, poly
for yc in (y0-SD/2, y1+SD/2):
    V, F, poly = side_plate(yc)
    # triangulate the n-gon caps via bmesh later (MB keeps n-gons; fine for a closed plate)
    mbS.add(V, F, 'M_StairWhite', smooth=False)
o = mbS.build("DOOR_MainStairs_L", C_DOORS); made.append(o.name)
_bm = bmesh.new(); _bm.from_mesh(o.data); bmesh.ops.triangulate(_bm, faces=[f_ for f_ in _bm.faces if len(f_.verts) > 4]); bmesh.ops.recalc_face_normals(_bm, faces=_bm.faces); _bm.to_mesh(o.data); _bm.free()
oL = mbL.build("DOOR_MainStepLights_L", C_DOORS); made.append(oL.name)
# flip step (fold axis along STA at its inner edge)
mbF = MB()
v, f = rbox(W((FL['d0']+FL['d1'])/2, FL['z']-0.012, (y0+y1)/2), ((FL['d1']-FL['d0'])/2, FL['half_w'], 0.012), r=0.004); mbF.add(v, f, 'M_Tread')
v, f = rbox(W(FL['d1']-0.012, FL['z']-0.004, (y0+y1)/2), (0.012, FL['half_w']+0.002, 0.008), r=0.003); mbF.add(v, f, 'M_Hazard')
for yy in (y0+0.03, y1-0.03):
    v, f = rbox(W(FL['d0']+0.02, FL['z']-0.035, yy), (0.03, 0.008, 0.02), r=0.003); mbF.add(v, f, 'M_Alu')
oF = mbF.build("DOOR_MainFlipStep_L", C_DOORS); made.append(oF.name)
# handrails (Ø32 mm)
RA = DG['RAIL_AFT']; RF = DG['RAIL_FWD']; Rr = DG['RAIL_R']
mbR = MB()
def Wt(t): return W(t[0], t[1], t[2])
top, end = Wt(RA['top']), Wt(RA['end'])
v, f = tube([top, end], Rr, n=14, smooth=False); mbR.add(v, f, 'M_Chrome')
v, f = cylinder(end, end+(end-top).normalized()*0.02, Rr+0.003, n=14); mbR.add(v, f, 'M_Dark')                 # end cap
v, f = tube([top, Wt(RA['post_low'])], Rr*0.9, n=12, smooth=False); mbR.add(v, f, 'M_Chrome')                 # post
sp = top+(end-top)*RA['strut_rail']
v, f = tube([sp, Wt(RA['strut_low'])], Rr*0.75, n=12, smooth=False); mbR.add(v, f, 'M_Chrome')               # strut
fwd_path = [Wt(RF['leg_out']), Wt(RF['leg_out'])*0.55+Wt(RF['top'])*0.45+Vector((0.0, 0, 0.12)), Wt(RF['top']),
            Wt(RF['top'])*0.5+Wt(RF['leg_in'])*0.5+Vector((-0.02, 0, 0.10)), Wt(RF['leg_in'])]
v, f = tube(fwd_path, Rr, n=14, smooth=True, seg=8); mbR.add(v, f, 'M_Chrome')
SO = DG['RAIL_STANDOFF']
for t_, sg in ((RA['post_low'], -1), (RA['strut_low'], -1), (RF['leg_out'], 1)):   # side-plate fittings: from 1 mm off the plate face to the tube
    v, f = rbox(W(t_[0], t_[1], t_[2]+sg*(SO-0.0095)), (0.03, 0.0085, 0.03), r=0.003); mbR.add(v, f, 'M_Alu')
oR = mbR.build("DOOR_MainRails_L", C_DOORS); made.append(oR.name)
# move the open-pose parts into the closed pose and hang them on the door
for ob in (o, oL, oF, oR):
    ob.data.transform(R_close)
    ob.data.update()
    child(ob, door)
    ob["pose"] = "rigid with the door (rot Y +%.0f deg to open)" % DG['OPEN_DEG']
fold_axis_pt = R_close @ W(FL['pivot_d'], FL['z']-0.012, (y0+y1)/2)
# origin of the flip step on its fold axis
mw = oF.matrix_world.copy(); loc_w = fold_axis_pt
oF.data.transform(Matrix.Translation(-(oF.matrix_world.inverted() @ loc_w)))
oF.matrix_world = Matrix.Translation(loc_w) @ Matrix.Identity(4)
child(oF, door)
oF["open_motion"] = "Flip step: folds about local Y; open = 0, stowed = %.0f deg (INFERRED: folded up against the T4 riser)" % FL['stow_deg']
oF["stow_deg"] = FL['stow_deg']
door["rail_swap_deg"] = DG['RAIL_SWAP_DEG']
o["detail"] = ("Entrance stairs, OPEN pose: 4 box steps + flip step (photos 'Door open', 'air stair'; FCOM p10), risers %.3f (sill 1.73 -> "
               "flip step 0.35 above the ground, TMJ Fig. 6), treads 0.285 deep, 0.46 wide (ESTIMATED), white side plates with a straight top edge along the nosings (photo), down to the door" % DG['RISER'])
oR["detail"] = ("Handrails, OPEN pose: forward inverted-U loop, aft long diagonal rail with post and strut (FCOM p10 + photos); "
                "end points from TMJ Fig. 6 (290 px/m) - positions INFERRED")
door["open_axis"] = "local Y (along STA) through the origin on the sill line"
door["open_angle_deg"] = DG['OPEN_DEG']
door["open_angle_note"] = "INFERRED: puts the door rocker 0.17 m / far end 0.20 m above the ground as in TMJ Fig. 6"
# ================================================================== 4. door frame (fuselage-fixed)
mb = MB()
cut = rrect2d(D['cs'], D['cw'], D['w']+2*DG['GAP'], D['h']+2*DG['GAP'], D['r']+DG['GAP'])
cut2 = rrect2d(D['cs'], D['cw'], D['w']+2*DG['GAP']+0.012, D['h']+2*DG['GAP']+0.012, D['r']+DG['GAP']+0.006)
clr = rrect2d(D['cs'], D['cw'], 0.70, 1.70, 0.10)                         # TCDS clear opening = cabin-lining door opening
v, f = ring_solid([[P(s_, z, 0.024) for (s_, z) in cut], [P(s_, z, 0.100) for (s_, z) in cut],
                   [P(s_, z, 0.100) for (s_, z) in cut2], [P(s_, z, 0.024) for (s_, z) in cut2]]); mb.add(v, f, 'M_StairWhite', smooth=False)
v, f = ring_solid([[P(s_, z, 0.100) for (s_, z) in cut2], [P(s_, z, 0.100) for (s_, z) in clr],
                   [P(s_, z, 0.108) for (s_, z) in clr], [P(s_, z, 0.108) for (s_, z) in cut2]]); mb.add(v, f, 'M_StairWhite', smooth=False)
for sgn in (-1, 1):                                                        # frame stops facing the door stops (deeper)
    s_edge = D['cs']+sgn*(D['w']/2+DG['GAP'])
    for k in range(DG['STOPS_PER_EDGE']):
        up = 0.22+k*(D['h']-0.44)/(DG['STOPS_PER_EDGE']-1)
        c = P(s_edge-sgn*0.0035, bot+up, 0.060); n_ = nrm(s_edge, bot+up)
        v, f = rbox(c, (0.003, 0.014, 0.008), axes=fr(n_, sgn), r=0.001); mb.add(v, f, 'M_Alu')
o = mb.build("FUS_DoorFrameMain_L", C_FUS); made.append(o.name)
o["detail"] = ("Entrance door frame: jamb lining along the skin cut-out (0.77 x 1.73) down to the cabin-lining plane, flange in "
               "to the TCDS clear opening 0.70 x 1.70; 12 frame stops facing the door stops (spacing INFERRED)")
# ================================================================== 5. stowed handrails (closed pose)
RS = DG['RAIL_STOW']
# stringer line offset inboard of the door chord (closed pose) -> the folded rails sit just inboard of it
stair_me = bpy.data.objects["DOOR_MainStairs_L"].data
mbRS = MB(); off_info = {}
for yy in RS['sta']:
    pb = P(yy, bot); pt = P(yy, bot+D['h']); c = (pt-pb).normalized(); nin = Vector((-c.z, 0, c.x))
    if nin.x > 0: nin = -nin
    # deepest stair point inboard of this chord (closed pose)
    dmax = max((Vector(v.co)-pb).dot(nin) for v in stair_me.vertices)
    off = dmax+RS['extra_in']+DG['RAIL_R']; off_info[round(yy, 3)] = round(off, 3)
    a = pb+c*RS['s0']+nin*off; e = pb+c*RS['s1']+nin*off
    v, f = tube([a, e], DG['RAIL_R'], n=14, smooth=False); mbRS.add(v, f, 'M_Chrome')
    for q in (a, e):
        v, f = rbox(q, (0.02, 0.012, 0.02), r=0.004); mbRS.add(v, f, 'M_Alu')
oRS = mbRS.build("DOOR_MainRailsStowed_L", C_DOORS); child(oRS, door); made.append(oRS.name)
oRS["detail"] = ("Handrails folded flat (door closed): two straight tubes 0.46 apart on the stair side-plate lines, parallel to the door "
                 "chord, inboard of the stair stack (TMJ Fig. 6 / FCOM p10 inside views + closed section). Sim: visibility swap with "
                 "DOOR_MainRails_L (the fold linkage is not documented)")
# ================================================================== closed (stowed) pose by default
bpy.data.objects["DOOR_MainRails_L"].hide_viewport = True; bpy.data.objects["DOOR_MainRails_L"].hide_render = True
oF.rotation_mode = 'XYZ'; oF.rotation_euler = (0, math.radians(FL['stow_deg']), 0)
# ------------------------------------------------------------------ checks (both poses)
def set_pose(open_):
    door.rotation_mode = 'XYZ'; door.rotation_euler = (0, th if open_ else 0, 0)
    oF.rotation_euler = (0, 0 if open_ else math.radians(FL['stow_deg']), 0)
    for n, vis in (("DOOR_MainRails_L", open_), ("DOOR_MainRailsStowed_L", not open_)):
        bpy.data.objects[n].hide_viewport = not vis; bpy.data.objects[n].hide_render = not vis
    vl.update()
def wd(n):
    dgp = bpy.context.evaluated_depsgraph_get()
    ob = bpy.data.objects[n]; ev = ob.evaluated_get(dgp); me = ev.to_mesh(); mw = ob.matrix_world
    V = [mw @ v.co for v in me.vertices]; F = [tuple(p.vertices) for p in me.polygons]; ev.to_mesh_clear(); return V, F
G = DG['GROUND_WL']; chk = {"stowed_rail_offset_from_chord": off_info}
MOV = ("DOOR_MainStairs_L", "DOOR_MainStepLights_L", "DOOR_MainFlipStep_L")
FIX = ["DOOR_Main_L", "DOOR_MainStructure_L", "FUS_Body", "FUS_DoorFrameMain_L"]
for open_ in (True, False):
    set_pose(open_); tag = "open" if open_ else "closed"
    rails = "DOOR_MainRails_L" if open_ else "DOOR_MainRailsStowed_L"
    fix = FIX+([] if open_ else [n for n in ("CAB_Floor", "CAB_Liner", "CAB_PartitionFwd", "CAB_Frames") if bpy.data.objects.get(n)])
    TB = {}
    for n in set(MOV+(rails,)+tuple(fix)):
        V, F = wd(n); TB[n] = BVHTree.FromPolygons(V, F)
        if open_ and n.startswith("DOOR"): chk[n+"_z_above_ground"] = [round(min(p.z for p in V)-G, 3), round(max(p.z for p in V)-G, 3)]
    for a in MOV+(rails,):
        for c in fix+[m for m in MOV if m != a]:
            k = len(TB[a].overlap(TB[c]))
            if k: chk["X_%s_%s|%s" % (tag, a, c)] = k
set_pose(False)
bpy.ops.wm.save_mainfile()
result = {"made": made, "H": [round(c, 4) for c in H], "checks": chk,
          "faces": {n: len(bpy.data.objects[n].data.polygons) for n in made}}
