# DO328JET  -  TAIL CONE DETAILS (v8, 2026-10-05; v12: + VOR/LOC antennas on the fin, logo lights in the HT): APU exhaust (waste-gas pipe leaving UPWARD through the crown just
# ahead of the end cap), APU air inlet with screen + round port on the RH side, rear white nav light in the end cap,
# red anti-collision beacon on the fin cap.  Pipeline step 9 (after build_nlg.py): adds its own "APUCuts" boolean at the
# END of the FUS_Body stack (Mirror, Skin, Cuts, MLGBay, NLGBay, APUCuts).
# Sources: TMJ Structures 2.2.7 + Fig. 6 (tail cone: waste-gas pipe on top of the rear part, end cap with nav light,
# RH air inlet with screen); FCOM APU p9 ("exhaust is directed upwards"; front ejector at the APU nozzle, rear ejector
# between the exhaust duct and the opening in the tail cone).  Positions and sizes: measured on side-on photos
# (OY-NCM RH, D-BADC LH, BA close-ups) - ESTIMATED +-5 cm, see tail_geom.py.
import bpy, bmesh, math
from mathutils import Vector, Matrix
SCR = r"C:\dev\do328jet\blender"
exec(open(SCR+r"\blender_lib.py", encoding="utf-8").read())
NS = {}
exec(open(SCR+r"\tail_geom.py", encoding="utf-8").read(), NS)
NS['TG'] = NS
exec(open(SCR+r"\emp_mesh.py", encoding="utf-8").read(), NS)
E = NS
SOLVER = 'MANIFOLD'
scn = bpy.context.scene; vl = bpy.context.view_layer
def coll(name, parent):
    c = bpy.data.collections.get(name)
    if c is None: c = bpy.data.collections.new(name)
    if c.name not in [x.name for x in parent.children]: parent.children.link(c)
    return c
def kill(o):
    me = o.data if o.type == 'MESH' else None
    bpy.data.objects.remove(o, do_unlink=True)
    if me and me.users == 0: bpy.data.meshes.remove(me)
C_CUTTERS = coll("CUTTERS", scn.collection)
C_CUTAPU = coll("CUT_APU", C_CUTTERS)
C_FUS = get_coll("EXT_Fuselage")
C_MISC = get_coll("EXT_Misc")
for o in list(C_CUTAPU.objects): kill(o)
for n in ("FUS_APUExhaust", "FUS_APUInlet", "FUS_APUPort", "LIGHT_NavTail", "LIGHT_BeaconTop",
          "ANT_VORLOC_L", "ANT_VORLOC_R", "LIGHT_Logo_L", "LIGHT_Logo_R"):
    o = bpy.data.objects.get(n)
    if o: kill(o)
def mat(name, rgba, metal=0.0, rough=0.5):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = rgba; m.metallic = metal; m.roughness = rough; return m
M_CUT = mat("M_Cutter", (1.0, 0.25, 0.1, 0.35))
M_STEEL = mat("M_ExhaustSteel", (0.52, 0.50, 0.47, 1), 0.9, 0.45)
M_SOOT = mat("M_Soot", (0.05, 0.045, 0.04, 1), 0.2, 0.8)
M_DARK = mat("M_InletDark", (0.03, 0.03, 0.03, 1), 0.0, 0.9)
M_SCREEN = mat("M_Screen", (0.22, 0.22, 0.22, 1), 0.8, 0.5)
M_SCREEN_BLK = mat("M_ScreenBlack", (0.03, 0.03, 0.03, 1), 0.3, 0.6)
M_LENS_W = mat("M_LensClear", (0.95, 0.95, 0.92, 0.6), 0.0, 0.05)
M_LENS_R = mat("M_LensRed", (0.85, 0.05, 0.03, 0.8), 0.0, 0.05)
M_BASE = mat("M_LightBase", (0.15, 0.15, 0.15, 1), 0.6, 0.4)

class MB:
    def __init__(self): self.v = []; self.f = []; self.m = []; self.mats = []
    def add(self, V, F, material):
        if material not in self.mats: self.mats.append(material)
        mi = self.mats.index(material); o = len(self.v)
        self.v += [tuple(p) for p in V]; self.f += [tuple(o+i for i in f) for f in F]; self.m += [mi]*len(F)
    def build(self, name, colls, smooth=True, sharp=35):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        for mm in self.mats: me.materials.append(mm)
        for p, mi in zip(me.polygons, self.m): p.material_index = mi
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new(name, me)
        for c in colls: c.objects.link(o)
        return o
def oval(a, b, n=48, p=2.0):
    """superellipse loop (semi-axes a along u, b along v)"""
    out = []
    for k in range(n):
        t = 2*math.pi*k/n; c = math.cos(t); s = math.sin(t)
        out.append((a*math.copysign(abs(c)**(2/p), c), b*math.copysign(abs(s)**(2/p), s)))
    return out
def prism(loop2d, to3d, h0, h1):
    """closed prism: loop2d (u, v) mapped by to3d(u, v, h) at heights h0, h1"""
    r0 = [to3d(u, v, h0) for (u, v) in loop2d]; r1 = [to3d(u, v, h1) for (u, v) in loop2d]
    return E['close_loft']([r0, r1])
def cutter(name, VF):
    V, F = VF
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.materials.append(M_CUT)
    o = bpy.data.objects.new(name, me); C_CUTAPU.objects.link(o); o.display_type = 'WIRE'; o.hide_render = True
    return o
def tube(loop_out, loop_in, to3d, h_bot, h_top_fn, inner_floor=True):
    """thin-walled duct: outer + inner walls between h_bot and a rim height h_top_fn(u, v); optional floor"""
    ro0 = [to3d(u, v, h_bot) for (u, v) in loop_out]; ro1 = [to3d(u, v, h_top_fn(u, v)) for (u, v) in loop_out]
    ri0 = [to3d(u, v, h_bot) for (u, v) in loop_in]; ri1 = [to3d(u, v, h_top_fn(u, v)) for (u, v) in loop_in]
    V = []; F = []; n = len(loop_out)
    for r in (ro0, ro1, ri1, ri0): V += r
    O0, O1, I1, I0 = 0, n, 2*n, 3*n
    for k in range(n):
        k2 = (k+1) % n
        F.append((O0+k, O0+k2, O1+k2, O1+k))          # outer wall
        F.append((O1+k, O1+k2, I1+k2, I1+k))          # rim
        F.append((I1+k, I1+k2, I0+k2, I0+k))          # inner wall
        F.append((I0+k, I0+k2, O0+k2, O0+k))          # bottom ring (closes the wall solid)
    return V, F

def cone_x(y, z):
    t, b, w = E['cone_section'](y); zc = 0.5*(t+b); a = 0.5*(t-b); q = (z-zc)/a
    return w*math.sqrt(max(1-q*q, 0.0))
def cone_z_top(y, x):
    t, b, w = E['cone_section'](y); zc = 0.5*(t+b); a = 0.5*(t-b); q = x/w
    return zc+a*math.sqrt(max(1-q*q, 0.0))

made = []
# ---------------------------------------------------------------- APU exhaust (waste-gas pipe) on the crown
X = E['APU_EXH']; yc = 0.5*(X['y0']+X['y1']); ay = 0.5*(X['y1']-X['y0']); ax = X['hw']
cutter("CUTA_APUExhaust", prism(oval(ay, ax, 56, 2.3), lambda u, v, h: (v, yc+u, h), 3.05, 3.60))
z_rim = max(cone_z_top(X['y0'], 0.0)+X['lip_f'], cone_z_top(X['y1'], 0.0)+X['lip_a'])   # level rim (front ~2 cm, aft ~4 cm proud)
CL = 0.012                                       # rear-ejector gap between the duct and the skin opening (FCOM)
lo = oval(ay-CL, ax-CL, 56, 2.3); li = oval(ay-CL-0.004, ax-CL-0.004, 56, 2.3)
mb = MB()
V, F = tube(lo, li, lambda u, v, h: (v, yc+u, h), 3.06, lambda u, v: z_rim)
mb.add(V, F, M_STEEL)
fl = [(v, yc+u, 3.075) for (u, v) in li]                    # sooty floor (APU nozzle / front ejector seen from above)
mb.add(fl+[(0.0, yc, 3.075)], [(len(fl), k, (k+1) % len(fl)) for k in range(len(fl))], M_SOOT)
o = mb.build("FUS_APUExhaust", [C_FUS]); o["detail"] = "APU waste-gas pipe outlet (stainless), level rim ~2-4 cm proud of the crown; ESTIMATED from photos"; made.append(o.name)

# ---------------------------------------------------------------- APU air inlet (RH = -X) with screen
I = E['APU_INLET']; xs = -cone_x(I['y'], I['z'])
xe = -min(cone_x(I['y'], I['z']+0.5*I['h']), cone_x(I['y'], I['z']-0.5*I['h']))   # skin at the slot ends (cone curves in)
rr = oval(0.5*I['w'], 0.5*I['h'], 40, 5.0)                    # rounded rectangle (u = STA, v = WL)
cutter("CUTA_APUInlet", prism(rr, lambda u, v, h: (h, I['y']+u, I['z']+v), xs+0.20, xs-0.25))
mb = MB()
box = prism(oval(0.5*I['w']+0.004, 0.5*I['h']+0.004, 40, 4.0), lambda u, v, h: (h, I['y']+u, I['z']+v), xe+0.10, xe+0.13)
mb.add(*box, M_DARK)                                           # plenum back wall
for k in range(10):                                            # screen grid (TMJ APU Fig. 4 photo): horizontal bars ...
    zb = I['z']-0.5*I['h']+I['h']*(k+0.5)/10
    bar = prism([(-0.5*I['w']-0.006, -0.003), (0.5*I['w']+0.006, -0.003), (0.5*I['w']+0.006, 0.003), (-0.5*I['w']-0.006, 0.003)],
                lambda u, v, h: (h, I['y']+u, zb+v), xe+0.026, xe+0.032)
    mb.add(*bar, M_SCREEN_BLK)
for k in range(4):                                             # ... and vertical bars
    yb = I['y']-0.5*I['w']+I['w']*(k+0.5)/4
    bar = prism([(-0.003, -0.5*I['h']-0.006), (0.003, -0.5*I['h']-0.006), (0.003, 0.5*I['h']+0.006), (-0.003, 0.5*I['h']+0.006)],
                lambda u, v, h: (h, yb+u, I['z']+v), xe+0.032, xe+0.038)
    mb.add(*bar, M_SCREEN_BLK)
o = mb.build("FUS_APUInlet", [C_FUS], smooth=False); o["detail"] = "APU air inlet (TMJ Structures / TMJ APU Fig. 4: RH side, screen, ducted to the APU via a bellows seal); size/position ESTIMATED from photos"; made.append(o.name)
# round screened intake ~0.30 m ahead of the slot (TMJ APU Fig. 4 "APU Air Intakes"): flush mesh disc, dark behind
P = E['APU_PORT']; xp = -cone_x(P['y'], P['z'])
xpe = -min(cone_x(P['y'], P['z']+0.5*P['d']), cone_x(P['y'], P['z']-0.5*P['d']))
cutter("CUTA_APUPort", prism(oval(0.5*P['d'], 0.5*P['d'], 40), lambda u, v, h: (h, P['y']+u, P['z']+v), xp+0.20, xp-0.25))
mb = MB()
mb.add(*prism(oval(0.5*P['d']+0.004, 0.5*P['d']+0.004, 40), lambda u, v, h: (h, P['y']+u, P['z']+v), xpe+0.008, xpe+0.012), M_SCREEN)
mb.add(*prism(oval(0.5*P['d']+0.004, 0.5*P['d']+0.004, 40), lambda u, v, h: (h, P['y']+u, P['z']+v), xp+0.060, xp+0.075), M_DARK)
o = mb.build("FUS_APUPort", [C_FUS]); o["detail"] = "round screened APU air intake (TMJ APU Fig. 4); size/position ESTIMATED from photos"; made.append(o.name)

# ---------------------------------------------------------------- lights: rear white nav light (end cap), red beacon (fin cap)
NL = E['NAV_LIGHT']; yt, zt = NL['y'], NL['z']; r = NL['r']
mb = MB(); ring = []
V = []; F = []
nseg, nlat = 24, 8
for i in range(nlat+1):                                       # half dome facing aft, sitting on the end-cap tip
    ph = 0.5*math.pi*i/nlat
    for k in range(nseg):
        t = 2*math.pi*k/nseg
        V.append((r*math.cos(ph)*math.cos(t), yt-0.012+r*math.sin(ph)*1.0, zt+r*math.cos(ph)*math.sin(t)))
for i in range(nlat):
    for k in range(nseg):
        a = i*nseg+k; b = i*nseg+(k+1) % nseg; F.append((a, b, b+nseg, a+nseg))
F.append(tuple(reversed(range(nseg))))
mb.add(V, F, M_LENS_W)
o = mb.build("LIGHT_NavTail", [C_MISC]); o["detail"] = "rear white navigation light in the titanium end cap (TMJ Structures 2.2.7.3)"; made.append(o.name)
B = E['BEACON']; yb = B['y']
zb = 7.70
while E['fin_le'](zb) < yb and zb < E['FIN_TOP']-0.002: zb += 0.001     # top surface height at the beacon station
mb = MB(); V = []; F = []
for i in range(nlat+1):                                       # red dome on a short dark base
    ph = 0.5*math.pi*i/nlat
    for k in range(nseg):
        t = 2*math.pi*k/nseg
        V.append((B['r']*math.cos(ph)*math.sin(t), yb+B['r']*math.cos(ph)*math.cos(t), zb+0.012+B['h']*math.sin(ph)))
for i in range(nlat):
    for k in range(nseg):
        a = i*nseg+k; b = i*nseg+(k+1) % nseg; F.append((a, b, b+nseg, a+nseg))
F.append(tuple(reversed(range(nseg))))
mb.add(V, F, M_LENS_R)
mb.add(*prism(oval(B['r']+0.006, B['r']+0.006, 24), lambda u, v, h: (v, yb+u, h), zb-0.03, zb+0.013), M_BASE)
o = mb.build("LIGHT_BeaconTop", [C_MISC]); o["detail"] = "red anti-collision beacon on the fin cap (photos; position ESTIMATED)"; made.append(o.name)

# ---------------------------------------------------------------- v12 VOR/LOC antenna, one element each side of the fin
# TMJ Communication Fig. 4 (VOR/LOC on the fin) + photos (D-BADC, D-BADA, VH-PPJ, BA close-up): silver body STA 20.10-20.27 +
# thin rod to 20.41 at WL 5.29, on a blade stand-off ~5 cm off the skin.  Section sizes ESTIMATED from the photos.
M_ANT = mat("M_Antenna", (0.70, 0.71, 0.72, 1), 0.7, 0.35)
VL = E['VORLOC']; zv = VL['z']
def ring_pts(cx, cz, r, n=16): return [(cx+r*math.cos(2*math.pi*k/n), cz+r*math.sin(2*math.pi*k/n)) for k in range(n)]
for sd, sg in (('L', 1), ('R', -1)):
    skin = lambda y: E['fin_half'](zv, y)
    bl = sg*(skin(0.5*(VL['y0']+VL['y2']))+VL['stand'])
    mb = MB(); rb = VL['body_d']/2; rr = VL['rod_d']/2
    # body: rounded front (hemisphere-ish), cylinder, short taper into the rod
    ys = [VL['y0']+rb*(1-math.cos(0.5*math.pi*k/6)) for k in range(7)]+[VL['y1']-0.02, VL['y1']]
    rs = [rb*math.sin(0.5*math.pi*k/6) for k in range(7)]+[rb, rr]
    ys += [VL['y2']-rr, VL['y2']]; rs += [rr, 0.0]
    rings = []
    for y, r in zip(ys, rs):
        rings.append([(bl+u, y, zv+w) for (u, w) in ring_pts(0.0, 0.0, max(r, 1e-4))])
    V, F = E['close_loft'](rings, cap0=None, cap1=None, pole0=(bl, VL['y0'], zv), pole1=(bl, VL['y2']+0.002, zv))
    mb.add(V, F, M_ANT)
    # blade stand-off from the skin to the body (STA y0+0.02 .. y1-0.03), swept-back leading edge
    t = VL['blade_t']/2; ya, yb_ = VL['y0']+0.03, VL['y1']-0.03
    blade = []
    for y in (ya, yb_):
        x_in = sg*(skin(y)-0.004); x_out = bl
        blade.append([(x_in, y, zv-t), (x_out, y+0.02*(1 if y == ya else 0), zv-t), (x_out, y+0.02*(1 if y == ya else 0), zv+t), (x_in, y, zv+t)])
    Vb, Fb = E['close_loft']([[(p[0], p[1], p[2]) for p in blade[0]], [(p[0], p[1], p[2]) for p in blade[1]]])
    mb.add(Vb, Fb, M_ANT)
    o = mb.build(f"ANT_VORLOC_{sd}", [C_MISC]); o["detail"] = ("VOR/LOC antenna element (TMJ Communication Fig. 4; position from photos: "
        "STA 20.10-20.41, WL 5.29, +-1.5 cm). Body/rod/stand-off sizes ESTIMATED from photos"); made.append(o.name)
# ---------------------------------------------------------------- v12 logo lights in the HT lower surface
# TMJ Lights 21 (two logo lights in the bottom surface of the horizontal stabilizer, lighting the logo on the fin);
# position from the VH-PPJ underside photo (IMG_7439): STA 21.41, BL +-1.00 (+-0.15).  Flush lens d 0.08 in a 0.11 bezel.
LG = E['LOGO_LIGHT']; M_LENS_C = mat("M_LensLogo", (0.90, 0.92, 0.95, 0.5), 0.0, 0.05)
for sd, sg in (('L', 1), ('R', -1)):
    b = LG['b']; y0 = LG['y']
    def zlow(bb, yy): return E['ht_zc'](yy)-E['ht_half'](abs(bb), yy)
    mb = MB()
    for rad, dz, m in ((LG['d_bezel']/2, 0.0025, M_BASE), (LG['d_lens']/2, 0.0035, M_LENS_C)):
        n = 32; top = []; bot = []
        for k in range(n):
            a = 2*math.pi*k/n; bb = sg*b+rad*math.cos(a); yy = y0+rad*math.sin(a); zs = zlow(bb, yy)
            top.append((bb, yy, zs-dz)); bot.append((bb, yy, zs+0.004))
        V, F = E['close_loft']([bot, top]); mb.add(V, F, m)
    o = mb.build(f"LIGHT_Logo_{sd}", [C_MISC]); o["detail"] = ("logo light, flush in the HT lower surface, shining on the fin "
        "(TMJ Lights 21 / Fig. 41); position STA 21.41 / BL 1.00 from the VH-PPJ underside photo (TMJ schematic shows ~BL 1.6)"); made.append(o.name)

# ---------------------------------------------------------------- boolean on FUS_Body (end of stack)
fb = bpy.data.objects.get("FUS_Body")
for m in list(fb.modifiers):
    if m.name == "APUCuts": fb.modifiers.remove(m)
b = fb.modifiers.new("APUCuts", 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.solver = SOLVER
b.operand_type = 'COLLECTION'; b.collection = C_CUTAPU
lc_root = vl.layer_collection
def find_lc(name, root=lc_root):
    if root.name == name: return root
    for ch in root.children:
        r = find_lc(name, ch)
        if r: return r
lc = find_lc("CUT_APU")
if lc: lc.hide_viewport = True
bpy.ops.wm.save_mainfile()
result = {"made": made, "rim_wl": round(z_rim, 3), "inlet_skin_bl": round(xs, 3), "port_skin_bl": round(xp, 3),
          "beacon_z": round(zb, 3), "stack": [m.name for m in fb.modifiers]}
