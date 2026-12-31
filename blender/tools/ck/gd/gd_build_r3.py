# v1.56 gear doors r3 (REVIEW build; r1 + the hydraulic-door seal fix + hyd door edge band 1.2 mm under the belly skin, background on the main file; main never saved): UV_TEX on the 10 gear doors from gd_uv.json
# (per loop; outer skin = M_Blockout faces placed in the fuselage livery template, other faces on a corner texel) + tex_slots
# ['M_Blockout'] so the exporter gives only the skin the FUSELAGE set material.  Saves a copy.
#   blender -b <main> --python gd_build_r1.py -- <gd_uv.json> <out.blend>
import bpy, sys, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; UVJ, OUT = a[0], a[1]
R = {'src': bpy.data.filepath, 't0': time.strftime('%H:%M:%S'), 'doors': {}}
try:
    U = json.load(open(UVJ))
    for n, loops in U.items():
        o = bpy.data.objects[n]; me = o.data
        if me.users > 1: raise RuntimeError(n + ' mesh shared')
        if len(me.loops) != len(loops): raise RuntimeError('%s loops %d vs %d' % (n, len(me.loops), len(loops)))
        lay = me.uv_layers.get('UV_TEX') or me.uv_layers.new(name='UV_TEX')
        flat = [c for uv in loops for c in uv]; lay.data.foreach_set('uv', flat)
        o['tex_slots'] = ['M_Blockout']; o['gd_uv'] = 'v1.56 r1 2026-11-12: UV_TEX in the FUS livery template (tools\\ck\\gd\\gd_uv.py)'
        skin = sum(1 for p in me.polygons if o.material_slots[p.material_index].material and o.material_slots[p.material_index].material.name == 'M_Blockout')
        R['doors'][n] = {'loops': len(loops), 'skin_faces': skin, 'uv_layers': [l.name for l in me.uv_layers], 'mods': [m.type for m in o.modifiers]}
    # r2 (the author: black artefacts at the hyd access doors): FUS_BellyQuad's M_BaySeal faces form a jagged dark ring round DOOR_HydA_L /
    # DOOR_HydB_R (coarse triangles straddling the door outline, all visible from outside) -> belly skin material (same UV_TEX island,
    # same texel density as the skin round them).
    bq = bpy.data.objects['FUS_BellyQuad']; me = bq.data
    if me.users > 1: raise RuntimeError('FUS_BellyQuad mesh shared')
    si = [i for i, s in enumerate(bq.material_slots) if s.material and s.material.name == 'M_BaySeal']; bi = [i for i, s in enumerate(bq.material_slots) if s.material and s.material.name == 'M_Blockout']
    if len(si) != 1 or len(bi) != 1: raise RuntimeError('BellyQuad slots %s %s' % (si, bi))
    n = 0
    for p in me.polygons:
        if p.material_index == si[0]: p.material_index = bi[0]; n += 1
    if n != 138: raise RuntimeError('BellyQuad seal faces %d (expected 138)' % n)
    bq['gd_seal_fix'] = 'v1.56 r2 2026-11-12: 138 M_BaySeal faces -> M_Blockout (jagged black ring round the hyd doors)'; R['belly_seal_faces'] = n
    # r3: DOOR_HydA_L / DOOR_HydB_R edge band (M_DoorEdge, 0.1-0.2 mm under the belly skin) z-fought the belly's hole rim -> light sawtooth
    # at the aft lower corner. Every edge-band vertex goes 1.2 mm in along the belly normal at its nearest belly point.
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); bqe = bq.evaluated_get(dg); bme = bqe.to_mesh(); BM = bq.matrix_world
    tb = BVHTree.FromPolygons([BM @ v.co for v in bme.vertices], [list(p.vertices) for p in bme.polygons]); bqe.to_mesh_clear()
    R['hyd_edge'] = {}
    for dn in ('DOOR_HydA_L', 'DOOR_HydB_R'):
        o = bpy.data.objects[dn]; dme = o.data
        if dme.users > 1 or o.modifiers: raise RuntimeError(dn + ' shared / modifiers')
        ei = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == 'M_DoorEdge']
        vs = sorted({v for p in dme.polygons if p.material_index in ei for v in p.vertices})
        Mw = o.matrix_world; Mi = Mw.inverted(); dmax = 0.0
        for vi in vs:
            w = Mw @ dme.vertices[vi].co; loc, nrm, idx, d = tb.find_nearest(w)
            if loc is None or d > 0.03: continue
            dme.vertices[vi].co = Mi @ (w - nrm.normalized() * 0.0012); dmax = max(dmax, d)
        dme.update(); o['gd_edge_fix'] = 'v1.56 r3: %d edge-band verts 1.2 mm in (z-fight with the belly rim)' % len(vs); R['hyd_edge'][dn] = len(vs)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=False, relative_remap=False)
    R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2500:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('GD_BUILD', R.get('ok'))
