"""DO328JET zf3 r3 (2026-10-29, the author: "hatches look a bit strange" in the white livery) - hatch materials.
The sponson hatches (hydraulic A / B, O2 bottle, O2 service, LP air) and the brake-bay panel are in the FUSELAGE texture set: every
material on them that is not tex_keep exports as the 8K atlas, so their seals, latch bezels / buttons, inner faces and side walls
sample tiny scattered atlas islands (speckle at the outline).  Fix:
  - M_Seal, M_LatchBezel, M_LatchButton, M_DoorInner ['tex_keep'] = 1 -> plain paint (users: the hatches, PANEL_BrakeBay,
    FUS_RadomeDetails latches).  The hatches' M_Dark faces -> new M_HatchDark (M_Dark colour, tex_keep); M_Dark itself unchanged
    (also on DET_TailConeGrilles / main-door parts).  M_InletDark unchanged (r3; v1.49.2 kept it - the hydraulic doors' vent
    triangles are painted over a grid of small faces and need the atlas).
  - M_DoorEdge (zf1, light edge paint, tex_keep): the hatches' M_Blockout side walls (|n . door axis| < 0.5) and the FUS_BellyQuad
    cut walls around each hatch (M_Blockout faces inside the hatch box + 5 mm, |n . axis| < 0.5).  (r1 used a dark M_HatchGap: the
    hydraulic doors' forward wall faces the open MLG bay and showed as a 4 cm dark strip.)
  - the painted vent triangles on the hydraulic doors keep the atlas (M_InletDark unchanged); the map clean-up keeps the door
    texels within 35 mm of them.
The painted joint lines in the maps are cleaned separately (cloud clean_hatch_tex.py).
Usage: blender -b <in.blend> --factory-startup --python fix_hatches.py -- <check|save> [out.blend] <report.json>
"""
import bpy, sys, json, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
R = {'mode': MODE, 'tex_keep': [], 'doors': {}, 'skin': {}}
TK = ['M_Seal', 'M_LatchBezel', 'M_LatchButton', 'M_DoorInner']
HATCH = ['DOOR_HydA_L', 'DOOR_HydB_R', 'DOOR_O2Bottle_R', 'DOOR_O2Service_R', 'DOOR_LPAir_R', 'PANEL_BrakeBay']
for m in TK:
    if MODE == 'save': bpy.data.materials[m]['tex_keep'] = 1
    R['tex_keep'].append(m)
G = bpy.data.materials['M_DoorEdge']
HD = bpy.data.materials.get('M_HatchDark')
if HD is None and MODE == 'save':
    src = bpy.data.materials['M_Dark']; HD = bpy.data.materials.new('M_HatchDark')
    HD.diffuse_color = src.diffuse_color; HD.roughness = src.roughness; HD.metallic = src.metallic; HD['tex_keep'] = 1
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
    dk = []
    if 'M_Dark' in mats:
        di_ = mats.index('M_Dark'); dk = [p.index for p in me.polygons if p.material_index == di_]
        if MODE == 'save' and dk:
            hd_ = slot(o, HD)
            for i in dk: me.polygons[i].material_index = hd_
    R['doors'][hn] = {'axis': [round(c, 3) for c in ax], 'side_faces': len(side), 'dark_faces': len(dk)}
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
