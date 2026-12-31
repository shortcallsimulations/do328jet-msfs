"""DO328JET main door from inside - door1 r1d (r1d: the red DO NOT TOUCH HANDLE DURING FLIGHT placard goes on the folded step's
  panel, top forward corner, as on pano21 (on the door face above the step, r1c, the folded step hid it from the cabin); the two main
  placards 5 mm narrower and 2.8 cm lower to make room.
  r1c: r1c: placard lettering in Arial (pano21 placards are a Helvetica-type face; Blender's
  built-in font read thin); red placard offset = 1 mm + the largest bulge of the curved inner face under it (r1b cut it by 7 tris).
  r1b: pivot h -0.726 - the raised hazard nose cleared the T4 tread by -1 mm in r1;
  red placard placed on the tilted upper inner face by a plane test instead of a depth test.  2026-10-29 night, cabin pano audit item 4; built for review, NOT deployed).
Sources: D-CIRJ pano 21 'left' cube face (door closed, seen from the entrance area) + the author's 'air stair.jpg' (328JET, door open).
  pano21: the stowed stair stack ends in the FOLDED FLIP STEP lying over the lowest box step (T4), white underside to the cabin - a
  framed panel with two placards GRIFF ZIEHEN UND TUER DRUECKEN / PULL HANDLE AND PUSH DOOR; a red DO NOT TOUCH HANDLE DURING FLIGHT
  placard above it at the forward side; the riser below (R4) has a rectangular recess aft of its step light (also on the open door in
  'air stair.jpg', 3rd lit riser).
  Ours (build_door v1.2): flip step folded -90 deg against the R5 riser (stow attitude INFERRED in ref.md), dark tread out, so the cabin
  sees the dark T4 tread there.
Open-stair frame (door at rest = closed pose): s = outward / h = up when the door is open, from the sill axis O (BL 0.9204 / WL 1.730):
  w = (cos130, 0, sin130), u = (-sin130, 0, cos130).  T4 tread h -0.648 (s 1.014-1.321), R4 riser s 1.025, R5 riser s 1.31,
  flip step deployed s 1.32-1.64 (top h -0.810, underside -0.834), alu hinge brackets s 1.31-1.37 down to h -0.865.
1. DOOR_MainFlipStep_L: pivot moved to A = (s 1.338, h -0.726) (R5 plane, mid riser); deployed pose unchanged (mesh shifted by old
   origin - A); stowed = 180 deg about A: upside down over T4 (walking face 3 mm above the T4 tread, nose 11 mm off R4), underside to
   the cabin.  door_main keys: same frames and easing (0-93 stowed, 94-100 unfold) scaled 90 -> 180 deg; the sign is the one whose
   sweep clears the stairs / door / open rails (overlap test at 5 % steps).
2. DOOR_MainFlipStepUnder_L (child of the flip step -> merged into its node; own flat paint): white underside plate + 9 mm frame, two
   placards (white, thin black border, black lettering); sizes / offset measured on pano21.
3. (r1d) DO NOT TOUCH / HANDLE / DURING FLIGHT (red border + red lettering) on the folded step's panel, top forward corner -
   part of DOOR_MainFlipStepUnder_L.  (r1b/r1c put it on the door face above the step: hidden behind the folded step.)
4. DOOR_MainStepRecess_L (child of DOOR_MainStairs_L): R4 recess as a tray decal (grey well, white rim) 1.2 mm proud, aft of the light.
Usage: blender -b <in.blend> --factory-startup --python fix_flipstep_r1.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
D = bpy.data; sc = bpy.context.scene; vl = bpy.context.view_layer
sc.frame_set(0); vl.update()
R = {'mode': MODE, 'warn': []}
c130, s130 = math.cos(math.radians(130)), math.sin(math.radians(130))
W = Vector((c130, 0.0, s130)); U = Vector((-s130, 0.0, c130)); YV = Vector((0.0, 1.0, 0.0))
door = D.objects['DOOR_Main_L']; fs = D.objects['DOOR_MainFlipStep_L']; st = D.objects['DOOR_MainStairs_L']
O = door.matrix_world.translation.copy()
dm = door.matrix_world.to_3x3()
R['door_rest_rot_dev'] = max(abs(dm[i][j] - (1.0 if i == j else 0.0)) for i in range(3) for j in range(3))
chk = door.matrix_world @ fs.matrix_parent_inverse
R['fs_chain_dev'] = max(abs(chk[i][j] - (1.0 if i == j else 0.0)) for i in range(4) for j in range(4))
if R['door_rest_rot_dev'] > 1e-5 or R['fs_chain_dev'] > 1e-4: raise RuntimeError('door / flip step not in the expected rest frame: %r' % R)
def P(s, h, y): return Vector((O.x, 0.0, O.z)) + s * W + h * U + Vector((0.0, y, 0.0))
def SH(p):
    q = Vector((p.x - O.x, 0.0, p.z - O.z)); return (W.dot(q), U.dot(q), p.y)
def fcurves(o):
    a = o.animation_data.action; out = []
    try:
        out = list(a.fcurves)
    except Exception:
        out = []
    if not out:
        for L in a.layers:
            for s_ in L.strips:
                for cb in s_.channelbags: out += list(cb.fcurves)
    return out
dg = bpy.context.evaluated_depsgraph_get()
def tree_of(o, M=None):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); M = M if M is not None else o.matrix_world
    t = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); oe.to_mesh_clear(); return t
# ------------------------------------------------------------------ 1. flip step pivot + stow angle
AS, AH = 1.338, -0.726
loc0 = fs.location.copy(); YC = loc0.y; A3 = P(AS, AH, YC)
R['old_origin'] = [round(c, 5) for c in loc0]; R['new_origin'] = [round(c, 5) for c in A3]
if fs.data.users > 1: fs.data = fs.data.copy()
V0 = [loc0 + v.co for v in fs.data.vertices]
fs.data.transform(Matrix.Translation(loc0 - A3)); fs.data.update(); fs.location = A3
VN = [v.co.copy() for v in fs.data.vertices]; FP = [list(p.vertices) for p in fs.data.polygons]
R['deployed_dev'] = max((A3 + VN[i] - V0[i]).length for i in range(len(VN)))
def posed(phi):
    Rm = Matrix.Rotation(phi, 3, 'Y'); return [A3 + Rm @ v for v in VN]
fcy = [f for f in fcurves(fs) if f.data_path == 'rotation_euler' and f.array_index == 1]
if len(fcy) != 1: raise RuntimeError('flip step Y rotation curve not found')
fcy = fcy[0]; S0 = fcy.keyframe_points[0].co[1]
R['old_stow'] = round(math.degrees(S0), 3)
# obstacles in the rest (closed) frame; the open handrails taken at frame 100 relative to the door
OB = {n: tree_of(D.objects[n]) for n in ('DOOR_MainStairs_L', 'DOOR_MainStepLights_L', 'DOOR_MainStructure_L', 'DOOR_Main_L', 'DOOR_MainHandle_L')}
DR = door.matrix_world.copy()
sc.frame_set(100); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
rl = D.objects['DOOR_MainRails_L']
OB['rails_open'] = tree_of(rl, DR @ door.matrix_world.inverted() @ rl.matrix_world)
sc.frame_set(0); vl.update(); dg = bpy.context.evaluated_depsgraph_get()
TS = tree_of(D.objects['DOOR_MainRailsStowed_L'])
base = {n: len(BVHTree.FromPolygons(posed(0.0), FP).overlap(t)) for n, t in OB.items()}
R['deployed_contacts'] = base
sweep = {}
for sgn in (1, -1):
    bad = []
    for k in range(1, 20):
        t = k / 20.0; tr = BVHTree.FromPolygons(posed(sgn * math.pi * t), FP)
        for n, ob in OB.items():
            ov = len(tr.overlap(ob))
            if ov > base.get(n, 0): bad.append((round(t, 2), n, ov))
    sweep[sgn] = bad
R['sweep'] = {str(k): v for k, v in sweep.items()}
SGN = min((1, -1), key=lambda s_: (len(sweep[s_]), sum(x[2] for x in sweep[s_])))
PHI = SGN * math.pi; R['stow_deg'] = math.degrees(PHI)
if sweep[SGN]: R['warn'].append('sweep overlaps for the chosen sign: %r' % sweep[SGN][:10])
PS = posed(PHI)
shs = [SH(p) for p in PS]
R['stowed_s'] = (round(min(x[0] for x in shs), 4), round(max(x[0] for x in shs), 4))
R['stowed_h'] = (round(min(x[1] for x in shs), 4), round(max(x[1] for x in shs), 4))
R['stowed_wl'] = (round(min(p.z for p in PS), 4), round(max(p.z for p in PS), 4)); R['stowed_bl'] = (round(min(p.x for p in PS), 4), round(max(p.x for p in PS), 4))
trS = BVHTree.FromPolygons(PS, FP)
R['stowed_vs_door'] = {n: len(trS.overlap(t)) for n, t in OB.items() if n != 'rails_open'}
R['stowed_vs_rails'] = len(trS.overlap(TS))
for kp in fcy.keyframe_points:
    v = PHI * (kp.co[1] / S0); kp.co[1] = v; kp.handle_left[1] = v; kp.handle_right[1] = v
fcy.update()
fs['stow_deg'] = round(math.degrees(PHI))
fs['open_motion'] = 'Flip step: 180 deg about local Y through its origin (R5 riser plane, mid height); open = 0, stowed = %+d deg: upside down over the T4 tread, underside + placards to the cabin (pano21, door1 r1)' % round(math.degrees(PHI))
sc.frame_set(1); sc.frame_set(0); vl.update()
R['fs_rot_frame0'] = [round(math.degrees(a), 3) for a in fs.rotation_euler]
R['keys'] = [(int(k.co[0]), round(math.degrees(k.co[1]), 2)) for k in fcy.keyframe_points if k.co[0] >= 90]
# ------------------------------------------------------------------ helpers for the new parts
def mat(name, rgb, rough=0.5):
    m = D.materials.get(name)
    if m is None:
        m = D.materials.new(name); m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0); m.roughness = rough; m.metallic = 0.0
        m.use_nodes = True; bs = m.node_tree.nodes.get('Principled BSDF')
        if bs:
            bs.inputs['Base Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0); bs.inputs['Roughness'].default_value = rough
            bs.inputs['Metallic'].default_value = 0.0
    return m
def rgb(m): return [round(c, 3) for c in m.diffuse_color]
M_W = D.materials['M_StairWhite']; M_PW = D.materials.get('M_PlacardWhite') or mat('M_PlacardWhite', (0.92, 0.92, 0.90), 0.45)
M_BK = mat('M_PlacardBlack', (0.025, 0.025, 0.025), 0.55)
M_RD = D.materials.get('M_PlacardRed')
if M_RD is None or not (M_RD.diffuse_color[0] > 0.4 and M_RD.diffuse_color[1] < 0.25): M_RD = mat('M_PlacardRedTxt', (0.72, 0.05, 0.05), 0.5)
M_RG = mat('M_RecessGrey', (0.60, 0.60, 0.60), 0.6); M_RK = mat('M_RecessDark', (0.36, 0.36, 0.36), 0.7)
R['materials'] = {m.name: rgb(m) for m in (M_W, M_PW, M_BK, M_RD, M_RG, M_RK)}
class MB:
    def __init__(s): s.bm = bmesh.new(); s.mats = []
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def poly(s, pts, m, nrm):
        vs = [s.bm.verts.new(p) for p in pts]; f = s.bm.faces.new(vs); f.material_index = s.mi(m); f.normal_update()
        if f.normal.dot(nrm) < 0: f.normal_flip()
        return f
    def box(s, C8, m):   # C8 = 8 corners (i bit0 -> a, bit1 -> b, bit2 -> c)
        cen = sum(C8, Vector()) / 8.0
        for q in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
            pts = [C8[i] for i in q]; fc = sum(pts, Vector()) / 4.0; s.poly(pts, m, fc - cen)
    def tris(s, pts, faces, m, nrm):
        vs = [s.bm.verts.new(p) for p in pts]
        for f_ in faces:
            try:
                f = s.bm.faces.new([vs[i] for i in f_])
            except ValueError: continue
            f.material_index = s.mi(m); f.normal_update()
            if f.normal.dot(nrm) < 0: f.normal_flip()
    def obj(s, name, parent, mpi, coll):
        me = D.meshes.new(name); s.bm.normal_update(); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        o = D.objects.new(name, me); coll.objects.link(o); o.parent = parent; o.matrix_parent_inverse = mpi
        o['single_sided'] = True; o['door1'] = 'r1 2026-10-29: pano21 main door from inside'
        return o
def rrect(cx, cy, w, h, r, n=6):
    pts = []
    for qx, qy, a0 in ((cx + w / 2 - r, cy + h / 2 - r, 0), (cx - w / 2 + r, cy + h / 2 - r, 90), (cx - w / 2 + r, cy - h / 2 + r, 180), (cx + w / 2 - r, cy - h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n); pts.append((qx + r * math.cos(a), qy + r * math.sin(a)))
    return pts
import os as _os
FONT = None
for _fp in (r'C:\Windows\Fonts\arial.ttf', r'C:\Windows\Fonts\Arial.ttf'):
    if _os.path.exists(_fp):
        FONT = D.fonts.load(_fp, check_existing=True); break
R['font'] = FONT.filepath if FONT else 'builtin'
def text_mesh(body, size):
    cu = D.curves.new('tmp_txt', 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'BOTTOM_BASELINE'
    if FONT is not None: cu.font = FONT
    ob = D.objects.new('tmp_txt', cu); sc.collection.objects.link(ob); vl.update()
    oe = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh()
    pts = [(v.co.x, v.co.y) for v in me.vertices]; faces = [list(p.vertices) for p in me.polygons]
    oe.to_mesh_clear(); D.objects.remove(ob); D.curves.remove(cu); return pts, faces
CAPK = None
def cap_of(size):
    global CAPK
    if CAPK is None:
        p, f = text_mesh('H', 1.0); CAPK = max(y for x, y in p)
    return CAPK * size
def placard(mb, frame, cx, cy, w, h, r, ring, fillm, ringm, lines, cap, pitch, txtm, off):
    """frame = (C, X, Y, N): 2D (a, b) -> C + aX + bY + off N"""
    C, X, Y, N = frame
    def q(a, b, o): return C + a * X + b * Y + o * N
    outer = rrect(cx, cy, w, h, r); inner = rrect(cx, cy, w - 2 * ring, h - 2 * ring, max(r - ring, 0.001))
    mb.poly([q(a, b, off) for a, b in inner], fillm, N)
    for i in range(len(outer)):
        j = (i + 1) % len(outer)
        mb.poly([q(*outer[i], off), q(*outer[j], off), q(*inner[j], off), q(*inner[i], off)], ringm, N)
    size = cap / cap_of(1.0)
    n = len(lines); top = cy + ((n - 1) * pitch + cap) / 2.0; widths = []
    for k, ln in enumerate(lines):
        pts, faces = text_mesh(ln, size); base_y = top - cap - k * pitch
        widths.append(round(max(x for x, y in pts) - min(x for x, y in pts), 4) if pts else 0)
        mb.tris([q(cx + x, base_y + y, off + 0.0006) for x, y in pts], faces, txtm, N)
    return widths
coll = fs.users_collection[0]
# ------------------------------------------------------------------ 2. flip step underside (built in the flip step's local frame)
def LOC(s, h, y): return (s - AS) * W + (h - AH) * U + (y - YC) * YV
mb = MB()
S0_, S1_, Y0_, Y1_ = 1.374, 1.636, 5.274, 5.686; HP = -0.8355; HR = -0.8445; BW = 0.020
mb.poly([LOC(S0_, HP, Y0_), LOC(S1_, HP, Y0_), LOC(S1_, HP, Y1_), LOC(S0_, HP, Y1_)], M_W, -U)
def rimbox(s0, s1, y0, y1):
    mb.box([LOC(s0 if i & 1 == 0 else s1, HP if i & 4 == 0 else HR, y0 if i & 2 == 0 else y1) for i in range(8)], M_W)
rimbox(S0_, S0_ + BW, Y0_, Y1_); rimbox(S1_ - BW, S1_, Y0_, Y1_); rimbox(S0_ + BW, S1_ - BW, Y0_, Y0_ + BW); rimbox(S0_ + BW, S1_ - BW, Y1_ - BW, Y1_)
SC_ = (S0_ + S1_) / 2.0
FR = (LOC(SC_, HP, YC), -YV, -W, -U)        # a = image right (forward), b = image up (hinge end), normal = to the cabin when stowed
wg = placard(mb, FR, -0.033, -0.020, 0.120, 0.125, 0.008, 0.0012, M_PW, M_BK, ['GRIFF', 'ZIEHEN', 'UND', 'TÜR', 'DRÜCKEN'], 0.0120, 0.0195, M_BK, 0.0006)
we = placard(mb, FR, 0.093, -0.020, 0.120, 0.125, 0.008, 0.0012, M_PW, M_BK, ['PULL', 'HANDLE', 'AND', 'PUSH', 'DOOR'], 0.0120, 0.0195, M_BK, 0.0006)
wr = placard(mb, FR, 0.090, 0.0855, 0.170, 0.045, 0.005, 0.0020, M_PW, M_RD, ['DO NOT TOUCH', 'HANDLE', 'DURING FLIGHT'], 0.0085, 0.0125, M_RD, 0.0006)
R['text_widths'] = {'de': wg, 'en': we, 'red': wr}
und = mb.obj('DOOR_MainFlipStepUnder_L', fs, Matrix.Identity(4), coll)
# ------------------------------------------------------------------ 4. R4 recess decal (rest-frame coords, parent = stairs)
mb = MB(); SR = 1.025 + 0.0012
def LR(y, h): return P(SR, h, y)
Cr = LR(5.618, -0.571)
FRr = (Cr, YV, U, W)
def qr(a, b): return Cr + a * YV + b * U
outer = rrect(0.0, 0.0, 0.130, 0.051, 0.009); inner = rrect(0.0, 0.0, 0.120, 0.041, 0.005)
mb.poly([qr(a, b) for a, b in inner], M_RG, W)
for i in range(len(outer)):
    j = (i + 1) % len(outer); mb.poly([qr(*outer[i]), qr(*outer[j]), qr(*inner[j]), qr(*inner[i])], M_W, W)
band = [(-0.056, 0.0135), (0.056, 0.0135), (0.056, 0.0195), (-0.056, 0.0195)]
mb.poly([qr(a, b) + 0.0004 * W for a, b in band], M_RK, W)
rec = mb.obj('DOOR_MainStepRecess_L', st, st.matrix_world.inverted(), coll)
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ 3. red placard on the door's inner face (ray cast from the cabin)
names = ['DOOR_Main_L', 'DOOR_MainStructure_L', 'DOOR_MainStairs_L', 'DOOR_MainStepLights_L', 'DOOR_MainHandle_L', 'DOOR_MainRailsStowed_L',
         'DOOR_MainFlipStep_L', 'DOOR_MainFlipStepUnder_L']
TR = {n: tree_of(D.objects[n]) for n in names}
def cast(y, z):
    best = None
    for n, t in TR.items():
        hit = t.ray_cast(Vector((0.0, y, z)), Vector((1.0, 0.0, 0.0)), 2.0)
        if hit[0] is not None and (best is None or hit[3] < best[3]): best = (n, hit[0], hit[1], hit[3])
    return best
PW_, PH_ = 0.19, 0.062; YCP = 5.31
ALLOW = ('DOOR_Main_L', 'DOOR_MainStructure_L')
def cast_dir(o_, d_):
    best = None
    for n, t in TR.items():
        hit = t.ray_cast(o_, d_, 1.0)
        if hit[0] is not None and (best is None or hit[3] < best[3]): best = (n, hit[0], hit[1], hit[3])
    return best
topz = max(p.z for p in posed(PHI)); R['stowed_top_wl'] = round(topz, 4)
scan = []; place = None
z = topz + 0.03
while z < 3.40 and place is None:
    c = cast(YCP, z)
    if c is not None and c[0] in ALLOW:
        Cn = c[1]; Nn = c[2].normalized()
        if Nn.x > 0: Nn = -Nn
        Xn = (-YV - Nn * (-YV).dot(Nn)).normalized(); Yn = Nn.cross(Xn).normalized()
        if Yn.z < 0: Yn = -Yn
        bad = []; devs = []
        for a_ in (-PW_ / 2, -PW_ / 4, 0.0, PW_ / 4, PW_ / 2):
            for b_ in (-PH_ / 2, 0.0, PH_ / 2):
                q_ = Cn + a_ * Xn + b_ * Yn; hh = cast_dir(q_ + 0.05 * Nn, -Nn)
                if hh is not None: devs.append((hh[1] - Cn).dot(Nn))
                if hh is None or hh[0] not in ALLOW or abs((hh[1] - Cn).dot(Nn)) > 0.004: bad.append((round(a_, 3), round(b_, 3), hh[0] if hh else None, round((hh[1] - Cn).dot(Nn), 4) if hh else None))
        scan.append((round(z, 3), c[0], len(bad), bad[:2]))
        if not bad: place = (Cn, Nn, Xn, Yn, c[0], max(devs))
    else: scan.append((round(z, 3), c[0] if c else None))
    z += 0.005
R['placard_scan'] = scan[:30]
RED_ON_DOOR = False                          # r1d: the red placard is on the folded step's panel (see 2.)
if not RED_ON_DOOR: pass
elif place is None:
    R['warn'].append('red placard: no clear flat spot on the door inner face above the stowed step - not added')
else:
    Cn, Nn, Xn, Yn, hitn, bulge = place
    OFFR = max(0.0015, bulge + 0.001)
    mb = MB()
    wr = placard(mb, (Cn, Xn, Yn, Nn), 0.0, 0.0, PW_, PH_, 0.006, 0.0025, M_PW, M_RD, ['DO NOT TOUCH', 'HANDLE', 'DURING FLIGHT'], 0.0105, 0.0165, M_RD, OFFR)
    dmw = door.matrix_world
    red = mb.obj('DOOR_MainPlacardHandle_L', door, dmw.inverted(), coll)
    R['red_placard'] = {'center': [round(c, 4) for c in Cn], 'normal': [round(c, 3) for c in Nn], 'hit': hitn, 'widths': wr, 'bulge_mm': round(bulge * 1000, 2), 'offset_mm': round(OFFR * 1000, 2)}
vl.update(); dg = bpy.context.evaluated_depsgraph_get()
# ------------------------------------------------------------------ checks: new parts vs neighbours at rest (frame 0) and open (100)
def near_objs(o, pad=0.03):
    me = o.evaluated_get(dg).to_mesh(); P_ = [o.matrix_world @ v.co for v in me.vertices]; o.evaluated_get(dg).to_mesh_clear()
    lo = Vector([min(p[i] for p in P_) - pad for i in range(3)]); hi = Vector([max(p[i] for p in P_) + pad for i in range(3)])
    out = []
    for x in D.objects:
        if x.type != 'MESH' or x == o or x.hide_render or not x.visible_get(): continue
        bb = [x.matrix_world @ Vector(c) for c in x.bound_box]
        if all(max(p[i] for p in bb) >= lo[i] and min(p[i] for p in bb) <= hi[i] for i in range(3)): out.append(x)
    return out
newobjs = [D.objects[n] for n in ('DOOR_MainFlipStepUnder_L', 'DOOR_MainStepRecess_L', 'DOOR_MainPlacardHandle_L') if n in D.objects]
for fr in (0, 100):
    sc.frame_set(fr); vl.update(); dg = bpy.context.evaluated_depsgraph_get(); res = {}
    for o in newobjs + [fs]:
        to = tree_of(o); hits = {}
        for x in near_objs(o):
            n_ = len(to.overlap(tree_of(x)))
            if n_: hits[x.name] = n_
        res[o.name] = hits
    R['overlaps_f%d' % fr] = res
sc.frame_set(0); vl.update()
R['new_objects'] = {o.name: (len(o.data.polygons), [m.name for m in o.data.materials], o.parent.name) for o in newobjs}
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:4000])
