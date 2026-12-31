"""DO328JET exterior squawk fixes r1 (2026-10-29, claude/squawks_photostudio_20261029.md), on top of fix_jambs.py:
 #2 PYL_FlapFairing_L/R aft tip (the author: "the very end of that fairing, near the trailing edge of the flap" looks pinched): the plan
    half-width was clamped at 21.9 mm from STA 11.47 to 11.513 -> a narrow neck + stub.  Rings aft of STA 11.38 are rescaled about their
    own centre so both the plan half-width and the half-height follow f(t) = (1 - 0.5 t) sqrt(1 - t^2), t = (STA - 11.38) / 0.145:
    same value and slope at 11.38, monotone, a rounded blunt end at 11.525 (photos: blunt rounded end at the flap TE).  The ring centre
    line is kept, so the top stays on the flap's lower skin.
 #8 baggage / service door insides showing the fuselage texture smeared (grid streaks): DOOR_BaggageLiner_L leaves the FUSELAGE texture
    set (tools/ext5/texsets_draft.json, separate step), M_BagDoorLiner gets ['tex_keep'] = 1, and the side walls + inward faces of the
    DOOR_Service_R / DOOR_Baggage_L shells (the airstair main door is a separate question) get a new plain paint material M_DoorEdge (['tex_keep'] = 1); only the outer
    skin faces keep M_Door -> M_TEX_FUSELAGE.  Needs msfs_export.py tex_keep() to honour the 'tex_keep' key (exporter step).
Usage: blender -b <in.blend> --factory-startup --python fix_tips_doors.py -- <check|save> [out.blend] <report.json>
"""
import bpy, sys, json, math, hashlib
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
MODE = argv[0]; OUT = argv[1] if MODE == 'save' else None; REP = argv[-1]
R = {'mode': MODE, 'tips': {}, 'doors': {}}
S0, S1 = 11.38, 11.525
def f(t): return (1 - 0.5 * t) * math.sqrt(max(0.0, 1 - t * t))
for name in ('PYL_FlapFairing_L', 'PYL_FlapFairing_R'):
    o = bpy.data.objects[name]; me = o.data; mw = o.matrix_world; inv = mw.inverted()
    W = [mw @ v.co for v in me.vertices]
    rings = {}
    for i, p in enumerate(W): rings.setdefault(round(p.y, 4), []).append(i)
    ys = sorted(rings)
    r0 = rings[min(ys, key=lambda y: abs(y - S0))]
    hx0 = (max(W[i].x for i in r0) - min(W[i].x for i in r0)) / 2; hz0 = (max(W[i].z for i in r0) - min(W[i].z for i in r0)) / 2
    rep = []
    for y in ys:
        if y <= S0 + 1e-6 or len(rings[y]) < 3: continue
        idx = rings[y]; xs = [W[i].x for i in idx]; zs = [W[i].z for i in idx]
        xc, zc = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2; hx, hz = (max(xs) - min(xs)) / 2, (max(zs) - min(zs)) / 2
        t = (y - S0) / (S1 - S0); hx1, hz1 = hx0 * f(t), hz0 * f(t)
        rep.append((y, round(hx * 1e3, 1), round(hx1 * 1e3, 1), round(hz * 1e3, 1), round(hz1 * 1e3, 1)))
        if MODE == 'save':
            for i in idx:
                p = W[i]; q = Vector((xc + (p.x - xc) * (hx1 / hx if hx > 1e-6 else 1), p.y, zc + (p.z - zc) * (hz1 / hz if hz > 1e-6 else 1)))
                me.vertices[i].co = inv @ q
    if MODE == 'save': me.update()
    R['tips'][name] = {'hx0_mm': round(hx0 * 1e3, 1), 'hz0_mm': round(hz0 * 1e3, 1), 'rings (STA, hx, hx_new, hz, hz_new) mm': rep}
# materials
edge = bpy.data.materials.get('M_DoorEdge')
if MODE == 'save':
    if edge is None:
        edge = bpy.data.materials.new('M_DoorEdge'); edge.diffuse_color = (0.86, 0.87, 0.88, 1.0); edge.roughness = 0.4; edge.metallic = 0.0
    edge['tex_keep'] = 1
    bl = bpy.data.materials.get('M_BagDoorLiner')
    if bl is not None: bl['tex_keep'] = 1
for name in ('DOOR_Service_R', 'DOOR_Baggage_L'):
    o = bpy.data.objects.get(name)
    if o is None: continue
    me = o.data; mats = [s.material.name if s.material else None for s in o.material_slots]
    if 'M_Door' not in mats and 'M_TEX_FUSELAGE' not in mats: R['doors'][name] = 'no M_Door slot: %s' % mats; continue
    md = mats.index('M_Door') if 'M_Door' in mats else mats.index('M_TEX_FUSELAGE')
    faces = [p for p in me.polygons if p.material_index == md]
    # outward axis = area-weighted normal of the M_Door faces (the outer skin dominates)
    ax = sum((p.normal * p.area for p in faces), Vector()).normalized()
    side = [p.index for p in faces if p.normal.dot(ax) < 0.5]
    R['doors'][name] = {'mdoor_faces': len(faces), 'to_edge': len(side), 'axis_local': [round(c, 3) for c in ax]}
    if MODE == 'save' and side:
        if 'M_DoorEdge' not in mats:
            o.data.materials.append(edge); mats.append('M_DoorEdge')
        ei = mats.index('M_DoorEdge')
        for i in side: me.polygons[i].material_index = ei
        me.update()
if MODE == 'save':
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False); R['out_md5'] = hashlib.md5(open(OUT, 'rb').read()).hexdigest()
json.dump(R, open(REP, 'w'), indent=1); print(json.dumps(R, indent=1)[:3000])
