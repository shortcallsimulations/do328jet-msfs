"""DO328JET svc r1 (2026-10-29): galley service door inner lining sized to the cabin-wall opening (squawk #7, photo studio 10-29:
"The inside and outside of service door appear to be two different sizes"; the author: "Go for it").
Measured (frame 0): outer door STA 13.785-14.425 x WL 1.731-3.140; cabin-wall opening CUTC_Door_R2 13.851-14.359 x 1.735-3.040 (R 0.08,
floor level since r20 / v1.13); lining DOOR_Service_R_Lining 13.875-14.315 x 1.837-3.025 (0.44 x 1.19, ESTIMATED in cockpit pass 2, not
moved down with the r20 opening) -> 10 cm of bare door under it, 2.4 / 4.4 cm at the sides.  Photos 20 / 29 (aft galley + service door,
reference only): the lining fills the opening to just above the floor sill with a narrow gap.
Edge-zone warp in cylindrical coordinates about the fuselage axis at the door (BL 0 / WL 2.5 along STA; the door and lining are
concentric to it, rho kept -> everything stays on its own surface):
  board (largest island) + hood (top box): bottom edge 1.837 -> 1.790 (r1b; r1 1.772 cut the CAB_Frames stubs at the sill, top WL 1.783;
  27 mm over the galley floor plate, 1.763), ramp to WL 2.03 (round
  placard at 2.06 untouched); fwd edge 13.875 -> 13.859 (ramp 4 cm); aft edge 14.315 -> 14.351 (ramp 4 cm) EXCEPT a notch round the hinge-arm
  fitting (DOOR_ServiceArmFitting_R, STA 14.323+, WL 2.12-2.29 + the door's 20 mm lift): band WL 2.07-2.34 keeps 14.315, smoothstep 1.5 cm.
  Small parts (placards, arrow, handle, grips, lower box, hood bar) move rigidly with the field at their centre (STA only; ~0 inside).
  Top edge kept (1.5 cm gap).  Gap to the opening: 8 mm at the sides, 27 mm over the plate.
Check (every mode): lining vs neighbours over the door clip frames 0-100 (step 4), BEFORE and AFTER: BVH overlap pairs + min distance.
Usage: blender -b <in.blend> --factory-startup --python fix_svclining.py -- <check|save> [out.blend] <report.json>
"""
import bpy, bmesh, sys, json, math, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
sc = bpy.context.scene; sc.frame_set(0)
R = {'mode': MODE}
LN = 'DOOR_Service_R_Lining'
F0, F1 = 13.875, 13.859          # fwd edge  old -> new
A0, A1 = 14.315, 14.351          # aft edge  old -> new
B0, B1 = 1.837, 1.790            # bottom    old -> new (WL); r1b 1.790: clears the CAB_Frames stubs at the sill (top WL 1.783)
RAMP_S, RAMP_B_TOP = 0.040, 2.03
NOTCH = (2.07, 2.34); NOTCH_SOFT = 0.015     # r1b: 2.10 -> 2.07 (the soft zone met the fitting at frame 12, door lifted 20 mm)
def sstep(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def cyl(p):                      # world -> (sta, phi, rho) about the axis BL 0 / WL 2.5 (RH side: BL < 0)
    return p.y, math.atan2(p.z - 2.5, -p.x), math.hypot(p.x, p.z - 2.5)
def uncyl(s, ph, rho): return Vector((-rho * math.cos(ph), s, 2.5 + rho * math.sin(ph)))
def notch_w(wl):                 # 1 inside the notch band (aft edge stays), 0 outside
    lo, hi = NOTCH
    if wl < lo - NOTCH_SOFT or wl > hi + NOTCH_SOFT: return 0.0
    if lo <= wl <= hi: return 1.0
    return sstep((wl - (lo - NOTCH_SOFT)) / NOTCH_SOFT) if wl < lo else sstep(((hi + NOTCH_SOFT) - wl) / NOTCH_SOFT)
def field(s, wl):
    """(dSTA, target WL for the bottom zone or None) for a board vertex at (s, wl)"""
    ds = 0.0
    if s < F0 + RAMP_S: ds += (F1 - F0) * sstep((F0 + RAMP_S - s) / RAMP_S)
    if s > A0 - RAMP_S: ds += (A1 - A0) * (1 - notch_w(wl)) * sstep((s - (A0 - RAMP_S)) / RAMP_S)
    return ds
def bottom_map(wl):
    if wl >= RAMP_B_TOP: return wl
    t = (RAMP_B_TOP - wl) / (RAMP_B_TOP - B0)          # 0 at ramp top, 1 at the old bottom edge
    return wl + (B1 - B0) * sstep(min(t, 1.0)) * (1.0 if t <= 1.0 else 1.0)
def islands(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen: seen.add(w.index); st.append(w)
        out.append(comp)
    return out
# ------------------------------------------------------------------ clash check
NB = ['DOOR_ServiceArm_R', 'DOOR_ServiceArmFitting_R', 'FUS_Fuselage', 'FUS_DoorSeals', 'CAB_Liner', 'CAB_Frames', 'CAB_Galley',
      'CAB_GalleyFittings', 'CAB_GalleyFloorPlate', 'CAB_Floor', 'CAB_SignExitService', 'DET_RainGutter_SvcR', 'CAB_WinBezels']
BOX = (Vector((-2.4, 13.4, 1.4)), Vector((-0.5, 15.4, 3.5)))
def inbox(p, pad=0.0): return all(BOX[0][i] - pad <= p[i] <= BOX[1][i] + pad for i in range(3))
def world_tree(name, crop=True):
    o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH': return None
    dg = bpy.context.evaluated_depsgraph_get(); me = o.evaluated_get(dg).to_mesh(); mw = o.matrix_world
    V = [mw @ v.co for v in me.vertices]; Fs = []
    for p in me.polygons:
        vs = list(p.vertices)
        if not crop or any(inbox(V[i]) for i in vs): Fs.append(vs)
    o.evaluated_get(dg).to_mesh_clear()
    if not Fs: return None
    return BVHTree.FromPolygons(V, Fs), V, Fs
def check(tag):
    out = {}; frames = list(range(0, 101, 4))
    static = {}
    for n in NB:
        o = bpy.data.objects.get(n)
        if o is None: continue
        animated = bool(o.animation_data and o.animation_data.action) or (o.parent is not None)
        if not animated:
            sc.frame_set(0); static[n] = world_tree(n)
    worst = {}
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        L = world_tree(LN, crop=False)
        if L is None: continue
        Lt, LV, LF = L
        for n in NB:
            T = static.get(n) if n in static else world_tree(n)
            if not T: continue
            ov = Lt.overlap(T[0])
            # min distance from lining verts (subsample) to the neighbour
            dmin = 9.0
            for v in LV[::3]:
                h = T[0].find_nearest(v, 0.05)
                if h[0] is not None and h[3] < dmin: dmin = h[3]
            w = worst.setdefault(n, {'max_overlap': 0, 'at': None, 'min_mm': 9e3, 'min_at': None})
            if len(ov) > w['max_overlap']: w['max_overlap'] = len(ov); w['at'] = f
            if dmin * 1e3 < w['min_mm']: w['min_mm'] = round(dmin * 1e3, 1); w['min_at'] = f
    sc.frame_set(0)
    return worst
R['before'] = check('before')
# ------------------------------------------------------------------ warp
o = bpy.data.objects[LN]; mw = o.matrix_world.copy(); iw = mw.inverted()
bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
mats = [s.material.name if s.material else None for s in o.material_slots]
isl = islands(bm)
isl.sort(key=lambda c: -len(c))
info = []
for k, comp in enumerate(isl):
    P = [mw @ v.co for v in comp]
    s0 = min(p.y for p in P); s1 = max(p.y for p in P); z0 = min(p.z for p in P); z1 = max(p.z for p in P)
    big = k == 0 or (s1 - s0 > 0.38 and z0 > 2.80)       # board + hood deform; everything else rigid
    if big:
        for v, p in zip(comp, P):
            s, ph, rho = cyl(p)
            ds = field(s, p.z)
            wl2 = bottom_map(p.z) if k == 0 else p.z
            ph2 = math.asin(max(-1.0, min(1.0, (wl2 - 2.5) / rho)))
            v.co = iw @ uncyl(s + ds, ph2, rho)
    else:
        c = sum(P, Vector()) / len(P)
        ds = field(c.y, c.z)
        if abs(ds) > 1e-6:
            for v, p in zip(comp, P): v.co = iw @ (p + Vector((0.0, ds, 0.0)))
    info.append({'k': k, 'nv': len(comp), 'big': big, 'sta': [round(s0, 3), round(s1, 3)], 'wl': [round(z0, 3), round(z1, 3)]})
bm.normal_update(); bm.to_mesh(o.data); bm.free(); o.data.update()
P = [mw @ v.co for v in o.data.vertices]
R['islands'] = info[:8]
R['after_extent'] = {'sta': [round(min(p.y for p in P), 4), round(max(p.y for p in P), 4)], 'wl': [round(min(p.z for p in P), 4), round(max(p.z for p in P), 4)]}
# aft edge profile of the board (max STA per 2 cm WL band)
bands = {}
for p in P:
    b = round(p.z / 0.02) * 0.02
    if p.y > bands.get(b, 0): bands[b] = p.y
R['aft_edge'] = {('%.2f' % b): round(s, 4) for b, s in sorted(bands.items()) if 2.0 <= b <= 2.5}
R['after'] = check('after')
if MODE == 'save':
    o['svc_r1'] = 'lining sized to the cabin opening (fwd 13.859 / aft 14.351 notched at the arm fitting / bottom 1.790)'
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
