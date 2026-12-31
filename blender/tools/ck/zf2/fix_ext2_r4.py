"""DO328JET exterior squawk fixes r4 (zf2, 2026-10-29, claude/squawks_photostudio_20261029.md):
 #5 PYL_Pylon_L/R dips into the nozzle: at the nozzle exit plane (STA 10.30, top of the exit lip WL 3.184, lip radius 0.284 about
    BL +-3.556 / WL 2.90) the pylon's lowest line is at WL 3.172 - 12 mm below the lip, so seen from behind its rounded lower edge sits
    inside the exhaust circle.  Photos (flap canoe / engine rear): the pylon fairing runs ABOVE the nozzle.
    r4 fix: each pylon section ring from the exit plane aft (STA 10.295 - 10.45) is lifted just enough that every vertex clears the lip
    circle (z >= 2.90 + sqrt(0.284^2 - dBL^2) + CL), CL = 4 mm on the exit-plane ring and 8 mm aft of it; the lift is full at the
    ring's lowest vertex and fades out (cos^2) over the lowest H = 80 mm of the ring, so the rounded section keeps its shape
    (r2 clamped single vertices flat and left a W-shaped dip).  Rings forward of the exit plane stay as they are: there the pylon's
    lower surface is buried in NAC_Afterbody (r3 lifted STA 10.28 too and pulled it 4.5 mm out of the nacelle top = a slot).
 #4 APU inlet (FUS_APUInlet, RH tail cone): the inlet is a closed frame ring + screen bars with nothing behind them, so between the bars
    you look into the hollow tail cone (single-sided skin culled from inside -> sky / far side shows through = "gaps in APU grille").
    Photo (apu): a deep rounded duct with a mesh screen.  Fix: a dark back plate (M_InletDark, facing out) 2 mm inboard of the frame's
    inner end, the size of the frame's STA / WL box (inside the tail cone, seen only through the inlet).
Usage: blender -b <in.blend> --factory-startup --python fix_ext2.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
R = {'mode': MODE, 'pylon': {}, 'apu': {}}
import math
S0, S1, BLC, ZN, RO, H, BLW = 10.295, 10.45, 3.556, 2.90, 0.284, 0.08, 0.16
CL = 0.008
def zmin(d):
    return ZN + math.sqrt(RO * RO - d * d) + CL if abs(d) < RO else -1e9
def g(u):   # 1 at the ring bottom -> 0 at H above it
    return math.cos(0.5 * math.pi * min(max(u / H, 0.0), 1.0)) ** 2
for name, sgn in (('PYL_Pylon_L', 1), ('PYL_Pylon_R', -1)):
    o = bpy.data.objects[name]; me = o.data; mw = o.matrix_world; inv = mw.inverted()
    rings = {}
    for v in me.vertices:
        w = mw @ v.co
        if S0 <= w.y <= S1 and abs(w.x - sgn * BLC) < BLW and w.z < 3.35:
            rings.setdefault(round(w.y, 3), []).append((v.index, w))
    rep = {}; nmoved = 0; mx = 0.0; worst = 1e9
    for sta in sorted(rings):
        vs = rings[sta]; zb = min(w.z for _, w in vs)
        CL = 0.004 if sta < 10.31 else 0.008
        L = 0.0
        for _, w in vs:
            dfc = zmin(w.x - sgn * BLC) - w.z
            gg = g(w.z - zb)
            if dfc > 0: L = max(L, dfc / max(gg, 1e-3))
        prof = []
        for i, w in vs:
            dz = L * g(w.z - zb)
            nz = w.z + dz
            worst = min(worst, nz - zmin(w.x - sgn * BLC) + CL)
            if dz > 1e-6:
                nmoved += 1; mx = max(mx, dz)
                if MODE == 'save': me.vertices[i].co = inv @ Vector((w.x, w.y, nz))
            prof.append((round(sgn * (w.x - sgn * BLC), 3), round(w.z, 4), round(nz, 4)))
        if L > 0: rep[str(sta)] = {'lift_mm': round(L * 1e3, 1), 'bottom_wl': [round(zb, 4), round(zb + L, 4)], 'profile': sorted(prof)}
    if MODE == 'save': me.update()
    R['pylon'][name] = {'verts_raised': nmoved, 'max_lift_mm': round(mx * 1e3, 1), 'min_clear_to_lip_mm': round(worst * 1e3, 1), 'rings': rep, 'cl_mm': {'exit_ring': 4, 'aft_rings': 8}}
o = bpy.data.objects['FUS_APUInlet']; me = o.data; mw = o.matrix_world; inv = mw.inverted()
mats = [s.material.name if s.material else None for s in o.material_slots]; di = mats.index('M_InletDark')
W = [mw @ v.co for v in me.vertices]
xs = [p.x for p in W]; ys = [p.y for p in W]; zs = [p.z for p in W]
# the frame is a closed ring (no open boundary): the hole through it shows the hollow tail cone.  Back plate 2 mm inboard of the
# frame's inner end, the size of the frame's (STA, WL) box -> only the part behind the hole is ever seen.
xin = max(xs) if sum(xs) < 0 else min(xs); xp = xin + (0.002 if sum(xs) < 0 else -0.002)
y0, y1, z0, z1 = min(ys), max(ys), min(zs), max(zs)
R['apu'] = {'frame_x': [round(min(xs), 4), round(max(xs), 4)], 'plate_x': round(xp, 4), 'plate_sta': [round(y0, 3), round(y1, 3)], 'plate_wl': [round(z0, 3), round(z1, 3)]}
if MODE == 'save':
    bm = bmesh.new(); bm.from_mesh(me)
    pts = [Vector((xp, y0, z0)), Vector((xp, y1, z0)), Vector((xp, y1, z1)), Vector((xp, y0, z1))]
    vv = [bm.verts.new(inv @ p) for p in pts]
    f = bm.faces.new(vv); f.material_index = di; f.smooth = False
    bm.normal_update()
    if (mw.to_3x3() @ f.normal).x * (1 if sum(xs) < 0 else -1) > 0: f.normal_flip()   # face outboard (towards the viewer outside)
    bm.to_mesh(me); bm.free(); me.update()
    R['apu']['plate_added'] = True
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
