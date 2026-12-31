"""DO328JET exterior squawk fixes r8 (zf2, 2026-10-29, claude/squawks_photostudio_20261029.md):
 #5 PYL_Pylon_L/R clips into the exhaust.  NAC_Afterbody (7 mm skin) ends at the nozzle exit, STA 10.30 (lip top WL 3.184, lip
    radius 0.284 about BL +-3.556 / WL 2.90).  The pylon's rounded lower surface (WL 3.172 at the exit) pokes up to 4.9 mm into the
    jet pipe at STA 10.24 - 10.30 (below the afterbody's inner skin) and aft of the exit hangs 12 mm below the lip top, so seen from
    behind it covers the top of the nozzle rim and shows inside the pipe.  Photos (flap canoe / engine rear): the pylon runs ABOVE
    the nozzle.
    r5 fix, two parts:
     a) forward of the exit plane (STA < 10.295): any pylon vertex that is inside the jet pipe or in the lower 40 % of the afterbody
        skin (the first afterbody surface straight above it is the inner skin, or the skin above is within 40 % of its thickness)
        moves up to the middle of the afterbody skin - it stays buried, no slot opens above the nacelle top (r3 lifted these rings
        with a falloff and pulled the pylon 4.5 mm out of the nacelle top; r5 moved only the vertices inside the pipe and left a
        hairline of pylon showing through the pipe top between them);
     b) from the exit plane aft (STA 10.295 - 10.45) each section ring is lifted just enough that every vertex clears the lip circle
        (z >= 2.90 + sqrt(0.284^2 - dBL^2) + CL), CL = 3 mm on the exit-plane ring and 8 mm aft of it; the lift is full at the ring's
        lowest vertex and fades out (cos^2) over its lowest H = 80 mm, so the rounded section keeps its shape (r2 clamped single
        vertices flat and left a W-shaped dip).
 #4 APU inlet (FUS_APUInlet, RH tail cone): the inlet is a closed frame ring + screen bars with nothing behind them, so between the bars
    you look into the hollow tail cone (single-sided skin culled from inside -> sky / far side shows through = "gaps in APU grille").
    Photo (apu): a deep rounded duct with a mesh screen.  Fix: a dark back plate (M_InletDark, facing out) 2 mm inboard of the frame's
    inner end, the size of the frame's STA / WL box (inside the tail cone, seen only through the inlet).
    r8: the plate uses its own M_APUBack (M_InletDark colour, ['tex_keep'] = 1): FUS_APUInlet is in the FUSELAGE texture set and the
    new face has no UV_TEX island (would export with atlas UV (0, 0)).  r7 set tex_keep on M_InletDark itself - that also flattened
    the painted vent triangles of the hydraulic doors (stair-step edge), so M_InletDark stays as it was.  Geometry = r6 / r7.
Usage: blender -b <in.blend> --factory-startup --python fix_ext2.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
R = {'mode': MODE, 'pylon': {}, 'apu': {}}
import math
from mathutils.bvhtree import BVHTree
SX, S0, S1, BLC, ZN, RO, H, BLW = 10.295, 10.295, 10.45, 3.556, 2.90, 0.284, 0.08, 0.16
CL = 0.008
def zmin(d):
    return ZN + math.sqrt(RO * RO - d * d) + CL if abs(d) < RO else -1e9
def g(u):   # 1 at the ring bottom -> 0 at H above it
    return math.cos(0.5 * math.pi * min(max(u / H, 0.0), 1.0)) ** 2
DG = bpy.context.evaluated_depsgraph_get()
def bvh(name):
    o = bpy.data.objects[name]; oe = o.evaluated_get(DG); m = oe.to_mesh(); mw = o.matrix_world
    t = BVHTree.FromPolygons([mw @ v.co for v in m.vertices], [p.vertices[:] for p in m.polygons]); oe.to_mesh_clear(); return t
def up_hits(t, p, n=3):
    out = []; o = p.copy()
    for _ in range(n):
        loc, nrm, idx, dist = t.ray_cast(o, Vector((0, 0, 1)), 0.3)
        if loc is None: break
        out.append((loc.z, nrm.z)); o = loc + Vector((0, 0, 1e-5))
    return out
def up_hits_dn(t, p):    # first afterbody surface straight below p
    loc, nrm, idx, dist = t.ray_cast(p, Vector((0, 0, -1)), 0.05)
    return [] if loc is None else [(loc.z, nrm.z)]
for name, sgn, ab in (('PYL_Pylon_L', 1, 'NAC_Afterbody_L'), ('PYL_Pylon_R', -1, 'NAC_Afterbody_R')):
    o = bpy.data.objects[name]; me = o.data; mw = o.matrix_world; inv = mw.inverted(); T = bvh(ab)
    # a) buried part: vertices inside the jet pipe -> middle of the afterbody skin
    fa = []; mxa = 0.0
    for v in me.vertices:
        w = mw @ v.co
        if not (9.8 <= w.y < SX and abs(w.x - sgn * BLC) < BLW): continue
        hh = up_hits(T, w); dn = up_hits_dn(T, w)
        zin = zout = None
        if len(hh) >= 2 and hh[0][1] < 0 and hh[1][1] > 0: zin, zout = hh[0][0], hh[1][0]          # inside the pipe: inner, outer above
        elif hh and hh[0][1] > 0 and dn and dn[0][1] < 0: zin, zout = dn[0][0], hh[0][0]            # inside the skin: inner below, outer above
        if zin is not None and w.z < zin + 0.4 * (zout - zin):
            nz = 0.5 * (zin + zout); mxa = max(mxa, nz - w.z); hh = [(zin, -1), (zout, 1)]
            fa.append((round(w.y, 3), round(sgn * (w.x - sgn * BLC), 3), round(w.z, 4), round(hh[0][0], 4), round(hh[1][0], 4), round(nz, 4)))
            if MODE == 'save': v.co = inv @ Vector((w.x, w.y, nz))
    # b) aft of the exit: ring lift with falloff
    rings = {}
    for v in me.vertices:
        w = mw @ v.co
        if S0 <= w.y <= S1 and abs(w.x - sgn * BLC) < BLW and w.z < 3.35:
            rings.setdefault(round(w.y, 3), []).append((v.index, w))
    rep = {}; nmoved = 0; mx = 0.0; worst = 1e9
    for sta in sorted(rings):
        vs = rings[sta]; zb = min(w.z for _, w in vs)
        CL = 0.003 if sta < 10.31 else 0.008
        L = 0.0
        for _, w in vs:
            dfc = zmin(w.x - sgn * BLC) - w.z
            if dfc > 0: L = max(L, dfc / max(g(w.z - zb), 1e-3))
        prof = []
        for i, w in vs:
            dz = L * g(w.z - zb); nz = w.z + dz
            worst = min(worst, nz - zmin(w.x - sgn * BLC) + CL)
            if dz > 1e-6:
                nmoved += 1; mx = max(mx, dz)
                if MODE == 'save': me.vertices[i].co = inv @ Vector((w.x, w.y, nz))
            prof.append((round(sgn * (w.x - sgn * BLC), 3), round(w.z, 4), round(nz, 4)))
        if L > 0: rep[str(sta)] = {'lift_mm': round(L * 1e3, 1), 'bottom_wl': [round(zb, 4), round(zb + L, 4)], 'profile': sorted(prof)}
    if MODE == 'save': me.update()
    R['pylon'][name] = {'a_buried_moved': len(fa), 'a_max_mm': round(mxa * 1e3, 1), 'a_verts': sorted(fa),
                        'b_verts_raised': nmoved, 'b_max_lift_mm': round(mx * 1e3, 1), 'b_min_clear_to_lip_mm': round(worst * 1e3, 1),
                        'b_rings': rep, 'cl_mm': {'exit_ring': 3, 'aft_rings': 8}}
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
    ab = bpy.data.materials.get('M_APUBack')
    if ab is None:
        src = bpy.data.materials['M_InletDark']; ab = bpy.data.materials.new('M_APUBack')
        ab.diffuse_color = src.diffuse_color; ab.roughness = src.roughness; ab.metallic = src.metallic; ab['tex_keep'] = 1
    o.data.materials.append(ab); di = len(o.material_slots) - 1
    f = bm.faces.new(vv); f.material_index = di; f.smooth = False
    bm.normal_update()
    if (mw.to_3x3() @ f.normal).x * (1 if sum(xs) < 0 else -1) > 0: f.normal_flip()   # face outboard (towards the viewer outside)
    bm.to_mesh(me); bm.free(); me.update()
    R['apu']['plate_added'] = True; R['apu']['plate_material'] = 'M_APUBack'
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
