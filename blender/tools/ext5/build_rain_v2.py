# DO328JET - rain on the glass + working windshield wipers (v0.39, 2026-10-10).  exec() in Blender after build_cuts.py (glass) and
# build_nose.py (wipers); re-run after either.  the author: 'How about checking the rain on the cockpit windows and pax windows' -> none of the
# glass used the sim's Windshield material, so no rain could show; he chose rain + working wipers, sweep ESTIMATED (no reference).
#
# What this script does (the materials' sim settings are written by msfs_export.py post(), see RAIN_* there):
#   1. GLASS_Cockpit windshield faces (both panes, inner + outer) -> M_WSOut_L / M_WSOut_R (copies of M_Glass); the export splits the
#      inner faces of every glass shell to their inner twins (M_Glass -> M_GlassIn, M_WSOut_<s> -> M_WSIn_<s>).
#   2. UV map 'UVMap' on GLASS_Cockpit: each windshield pane mapped flat in its wiper's frame (hub origin, X along the sill, Y up the
#      glass) into one half of the wiper-mask texture (LH u 0..0.5, RH u 0.5..1; the RH frame is the mirror, so both halves are equal).
#   3. Wiper mask DO328_WIPER_MASK.PNG (+ .PNG.xml, MTL_BITMAP_WIPERMASK) in the package texture folder, encoded as the SDK's Wiper Mask
#      Generator bakes it (C:\MSFS 2024 SDK\Tools\Blender\addons\wipermask_generator_msfs_2024): R = stroke fraction (0 parked -> 1 at
#      the top of the stroke), G = 1 - R, B = position along the blade (0 inner end -> 1 outer end), A = 1 inside the swept area.
#      Computed analytically here: a texel is swept if the blade point at its radius from the hub passes it during the stroke.
#   4. Wiper arms: clip wiper_l / wiper_r = rotation about the hub axis (local Z = windshield normal), 0 -> SWEEP deg over frames
#      0 -> 100 (export custom props anim_clip / anim_kind RZ / anim_keys); the materials' wiper1State runs 0 -> 1 in the same clip
#      (msfs_export post(): ASOBO_property_animation).  Behaviour: ANIM_CODE = L:DO328_LTS_WIPER_<s> x 100 (LightLogic: OFF / S / F).
# SWEEP v2 (2026-10-21): wiper v2 (tools/ext5/_wiper_v2.py) fitted to photos of the parked and stopped-up wipers through solved cameras:
# shaft 6 cm nearer the sill than v1, sweep 79 deg.  (v1: 72 deg ESTIMATED.)
import bpy, bmesh, math, os, json
import numpy as np
from mathutils import Vector, Matrix
SWEEP = 79.0                                     # v2 (2026-10-21): photo fit with the wiper v2 shaft (was 72 ESTIMATED)
TEX_DIR = r"C:\dev\msfs\DO328-Jet\PackageSources\SimObjects\Airplanes\Dornier328Jet\texture"
TEX_DIR = globals().get('RAIN_TEX_DIR', TEX_DIR)  # review runs write the mask elsewhere
TEX_NAME = 'DO328_WIPER_MASK.PNG'; TEX_N = 1024
PANE_BOX = (-0.449, 0.871, 0.159, 0.769)        # windshield pane in the LH wiper frame (X0, X1, Y0, Y1), m - checked below
# (v2: the wiper origin moved to the photo shaft, +0.029 / +0.056 in the old frame -> box shifted by the same amount)
OUT = {}
G = bpy.data.objects['GLASS_Cockpit']; WL = bpy.data.objects['FUS_Wiper_L']; WR = bpy.data.objects['FUS_Wiper_R']
MWL, MWR = WL.matrix_world.copy(), WR.matrix_world.copy()
ZL = Vector(MWL.col[2][:3]).normalized(); ZR = Vector(MWR.col[2][:3]).normalized()

# ------------------------------------------------------------------ 1. materials
mg = bpy.data.materials['M_Glass']
def twin(name):
    m = bpy.data.materials.get(name) or mg.copy(); m.name = name
    m.diffuse_color = mg.diffuse_color; m.metallic = mg.metallic; m.roughness = mg.roughness
    return m
ML, MR = twin('M_WSOut_L'), twin('M_WSOut_R')
me = G.data
for m in (mg, ML, MR):
    if m.name not in [x.name for x in me.materials if x]: me.materials.append(m)
idx = {m.name: i for i, m in enumerate(me.materials) if m}
Mg = G.matrix_world; Rg = Mg.to_3x3()
nL = nR = 0; ws = {}
for p in me.polygons:
    n = (Rg @ p.normal).normalized(); c = Mg @ p.center
    if c.x >= 0 and abs(n.dot(ZL)) > 0.98: p.material_index = idx['M_WSOut_L']; nL += 1; ws[p.index] = 'L'
    elif c.x < 0 and abs(n.dot(ZR)) > 0.98: p.material_index = idx['M_WSOut_R']; nR += 1; ws[p.index] = 'R'
    elif p.material_index in (idx['M_WSOut_L'], idx['M_WSOut_R']): p.material_index = idx['M_Glass']
OUT['ws_faces'] = [nL, nR]

# ------------------------------------------------------------------ 2. UVs (pane in its wiper frame -> texture half)
X0, X1, Y0, Y1 = PANE_BOX
def uv_of(pw, side):
    if side == 'L': q = MWL.inverted() @ pw; x, y = q.x, q.y; u0 = 0.0
    else: q = MWR.inverted() @ pw; x, y = q.x, -q.y; u0 = 0.5
    return (u0+0.5*(x-X0)/(X1-X0), (y-Y0)/(Y1-Y0))
uvl = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
me.uv_layers.active = uvl
out_of_box = 0
for p in me.polygons:
    s = ws.get(p.index)
    for li in p.loop_indices:
        if s is None: uvl.data[li].uv = (0.001, 0.001); continue
        u, v = uv_of(Mg @ me.vertices[me.loops[li].vertex_index].co, s)
        if not (-0.001 <= (u-(0.0 if s == 'L' else 0.5)) <= 0.501 and -0.001 <= v <= 1.001): out_of_box += 1
        uvl.data[li].uv = (u, v)
OUT['uv_out_of_box'] = out_of_box
me.update()

# ------------------------------------------------------------------ 3. wiper mask
mats = [m.name for m in WL.data.materials]
rub = [WL.data.vertices[i].co for p in WL.data.polygons if mats[p.material_index] == 'M_WiperRubber' for i in p.vertices]
zl = min(v.z for v in rub); lip = [v for v in rub if v.z < zl+0.0004]       # v2: the squeegee lip (blade may be tilted)
vi = min(lip, key=lambda v: v.x); vo = max(lip, key=lambda v: v.x)
PB = np.array([vi.x, vi.y]); PA = np.array([vo.x, vo.y])                    # wiper points B (inner end) and A (outer end)
OUT['blade'] = [round(float(x), 4) for x in (*PB, *PA)]
H, Wd = TEX_N, TEX_N; half = Wd//2
us = (np.arange(half)+0.5)/half; vs = (np.arange(H)+0.5)/H
U, V = np.meshgrid(us, vs)                                                # [row = v, col = u]
X = X0+U*(X1-X0); Y = Y0+V*(Y1-Y0)
r = np.hypot(X, Y); phi = np.arctan2(Y, X)
d = PA-PB; a = d @ d; b = 2*(PB @ d); c0 = PB @ PB
disc = b*b-4*a*(c0-r*r)
s = (-b+np.sqrt(np.maximum(disc, 0.0)))/(2*a)                             # |p(s)| = r, p(s) on the blade (|p| increases with s)
inb = (disc >= 0) & (s >= 0.0) & (s <= 1.0)
px = PB[0]+s*d[0]; py = PB[1]+s*d[1]; th0 = np.arctan2(py, px)
al = np.degrees(np.mod(phi-th0+math.pi, 2*math.pi)-math.pi)
sw = inb & (al >= 0.0) & (al <= SWEEP)
R = np.where(sw, al/SWEEP, 0.0); Gc = np.where(sw, 1.0-al/SWEEP, 0.0); Bc = np.where(sw, s, 0.0); A = sw.astype(float)
img = np.zeros((H, Wd, 4), dtype=np.float32)
for k, ch in enumerate((R, Gc, Bc, A)): img[:, :half, k] = ch; img[:, half:, k] = ch
OUT['mask_cover'] = round(float(A.mean()), 4)
nm = 'DO328_WIPER_MASK'
im = bpy.data.images.get(nm)
if im is not None and (im.size[0] != Wd or im.size[1] != H): bpy.data.images.remove(im); im = None
if im is None: im = bpy.data.images.new(nm, Wd, H, alpha=True, float_buffer=False)
im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'STRAIGHT'
im.pixels.foreach_set(img.ravel())
os.makedirs(TEX_DIR, exist_ok=True)
im.filepath_raw = os.path.join(TEX_DIR, TEX_NAME); im.file_format = 'PNG'; im.save()
open(os.path.join(TEX_DIR, TEX_NAME+'.xml'), 'w').write('<BitmapConfiguration>\n\t<BitmapSlot>MTL_BITMAP_WIPERMASK</BitmapSlot>\n</BitmapConfiguration>\n')
OUT['mask'] = os.path.join(TEX_DIR, TEX_NAME)

# ------------------------------------------------------------------ 4. wiper clips (export custom props)
for o, sg, clip in ((WL, 1.0, 'wiper_l'), (WR, -1.0, 'wiper_r')):
    o['anim_clip'] = clip; o['anim_kind'] = 'RZ'; o['anim_keys'] = (0.0, sg*SWEEP/2, sg*SWEEP)
    o['detail'] = (o.get('detail', '').split(' | v0.39')[0]+' | v0.39: clip %s = 0 -> %+.0f deg about the hub axis (photo-fitted sweep, wiper v2), driven by L:DO328_LTS_WIPER_%s' % (clip, sg*SWEEP, clip[-1].upper()))

# ------------------------------------------------------------------ checks: blade path stays on the glass and clear of the skin
dg = bpy.context.evaluated_depsgraph_get()
tests = [bpy.data.objects[n] for n in ('FUS_Fuselage', 'FUS_WinRetainer_L', 'FUS_WinScrews_L') if bpy.data.objects.get(n)]   # FUS_Body = hidden pre-rebuild skin
evs = [(o, o.evaluated_get(dg), o.matrix_world.copy(), o.matrix_world.inverted()) for o in tests]
pen = {}
for ang in range(0, int(SWEEP)+1, 6):
    Rm = Matrix.Rotation(math.radians(ang), 4, 'Z')
    for v in WL.data.vertices:
        if math.hypot(v.co.x, v.co.y) < 0.025 and v.co.z < 0.045: continue      # arm-head base: seated in the skin by design
        p = MWL @ (Rm @ v.co)
        for o, oe, M, Mi in evs:
            ok, loc, n_, fi = oe.ray_cast(Mi @ (p+ZL*0.25), (Mi.to_3x3() @ (-ZL)).normalized(), distance=0.25)
            if ok:
                dd = 0.25-((M @ loc)-(p+ZL*0.25)).length
                if dd > 0.0005 and dd > pen.get(o.name, [0.0])[0]: pen[o.name] = [round(dd, 4), ang, [round(x, 4) for x in v.co]]
OUT['sweep_penetration'] = pen
# glass under the blade at the end of the stroke (ray down from the blade's ends)
Ge = G.evaluated_get(dg); Mgi = Mg.inverted(); onglass = []
for ang in (0.0, SWEEP/2, SWEEP):
    Rm = Matrix.Rotation(math.radians(ang), 4, 'Z'); row = []
    for P_ in (PB, PA):
        p = MWL @ (Rm @ Vector((float(P_[0]), float(P_[1]), -0.050)))
        ok, loc, n_, fi = Ge.ray_cast(Mgi @ (p+ZL*0.1), (Mgi.to_3x3() @ (-ZL)).normalized(), distance=0.2)
        row.append(bool(ok and me.polygons[fi].material_index == idx['M_WSOut_L']))
    onglass.append(row)
OUT['blade_ends_on_ws_glass'] = onglass
result = OUT
