"""DO328JET zf3 r2 (2026-10-29, the author: "hatches look a bit strange" in the white livery) - hatch materials.
The sponson hatches (hydraulic A / B, O2 bottle, O2 service, LP air) and the brake-bay panel are in the FUSELAGE texture set: every
material on them that is not tex_keep exports as the 8K atlas, so their seals, latch bezels / buttons, inner faces and side walls
sample tiny scattered atlas islands (speckle at the outline).  Fix:
  - M_Seal, M_LatchBezel, M_LatchButton, M_DoorInner, M_Dark ['tex_keep'] = 1 -> plain paint (M_InletDark already in zf2 r7; set here too)
  - M_DoorEdge (zf1, light edge paint, tex_keep): the hatches' M_Blockout side walls (|n . door axis| < 0.5) and the FUS_BellyQuad
    cut walls around each hatch (M_Blockout faces inside the hatch box + 5 mm, |n . axis| < 0.5).  (r1 used a dark M_HatchGap: the
    hydraulic doors' forward wall faces the open MLG bay and showed as a 4 cm dark strip.)
  - the painted vent triangles on the hydraulic doors (M_InletDark faces, a grid of small quads) -> new M_HydVent (same colour, NOT
    tex_keep) so they keep the atlas paint; flat M_InletDark gave them a stair-step edge.
The painted joint lines in the maps are cleaned separately (cloud clean_hatch_tex.py).
Usage: blender -b <in.blend> --factory-startup --python fix_hatches.py -- <check|save> [out.blend] <report.json>
"""
import bpy, sys, json, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
R = {'mode': MODE, 'tex_keep': [], 'doors': {}, 'skin': {}}
TK = ['M_Seal', 'M_LatchBezel', 'M_LatchButton', 'M_DoorInner', 'M_Dark', 'M_InletDark']
HATCH = ['DOOR_HydA_L', 'DOOR_HydB_R', 'DOOR_O2Bottle_R', 'DOOR_O2Service_R', 'DOOR_LPAir_R', 'PANEL_BrakeBay']
for m in TK:
    if MODE == 'save': bpy.data.materials[m]['tex_keep'] = 1
    R['tex_keep'].append(m)
G = bpy.data.materials['M_DoorEdge']
HV = bpy.data.materials.get('M_HydVent')
if HV is None and MODE == 'save':
    src = bpy.data.materials['M_InletDark']; HV = bpy.data.materials.new('M_HydVent')
    HV.diffuse_color = src.diffuse_color; HV.roughness = src.roughness; HV.metallic = src.metallic
def slot(o, mat):
    for i, s in enumerate(o.material_slots):
        if s.material == mat: return i
    o.data.materials.append(mat); return len(o.material_slots) - 1
BQ = bpy.data.objects['FUS_BellyQuad']; bqm = [s.material.name if s.material else None for s in BQ.material_slots]
for hn in HATCH:
    o = bpy.data.objects[hn]; me = o.data; n3 = o.matrix_world.to_3x3()
    mats = [s.material.name if s.material else None for s in o.material_slots]
    acc = Vector()
    for p in me.polygons:
        if p.material_index == 0: acc += (n3 @ p.normal) * p.area
    ax = acc.normalized(); bi = mats.index('M_Blockout') if 'M_Blockout' in mats else 0
    side = [p.index for p in me.polygons if p.material_index == bi and abs((n3 @ p.normal).normalized().dot(ax)) < 0.5]
    if MODE == 'save' and side:
        gi = slot(o, G)
        for i in side: me.polygons[i].material_index = gi
    vent = []
    if hn in ('DOOR_HydA_L', 'DOOR_HydB_R') and 'M_InletDark' in mats:
        vi = mats.index('M_InletDark'); vent = [p.index for p in me.polygons if p.material_index == vi]
        if MODE == 'save' and vent:
            hi_ = slot(o, HV)
            for i in vent: me.polygons[i].material_index = hi_
    R['doors'][hn] = {'axis': [round(c, 3) for c in ax], 'side_faces': len(side), 'vent_faces': len(vent)}
    # skin cut walls around this hatch
    pts = [o.matrix_world @ Vector(b) for b in o.bound_box]
    lo = [min(p[i] for p in pts) - 0.005 for i in range(3)]; hi = [max(p[i] for p in pts) + 0.005 for i in range(3)]
    mw = BQ.matrix_world; b3 = mw.to_3x3(); bbi = bqm.index('M_Blockout')
    walls = []
    for p in BQ.data.polygons:
        if p.material_index != bbi: continue
        c = mw @ p.center
        if all(lo[i] <= c[i] <= hi[i] for i in range(3)) and abs((b3 @ p.normal).normalized().dot(ax)) < 0.5: walls.append(p.index)
    if MODE == 'save' and walls:
        gi = slot(BQ, G)
        for i in walls: BQ.data.polygons[i].material_index = gi
    R['skin'][hn] = {'FUS_BellyQuad_walls': len(walls)}
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1))
