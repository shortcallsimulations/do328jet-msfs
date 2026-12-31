# v1.56 DEPLOY build (the author: "deploy" on gear_doors_livery_r2, 2026-11-12) = tools\ck\gd\gd_build_r4.py on the main file, saved COMPRESSED with
# base_md5 / new_md5 for tools\ck\v112\_v112_swap.py.  Gear-door UV_TEX + tex_slots, 138 belly seal faces -> skin, 68 / 70 hyd-door corner faces -> skin.
# (per loop; outer skin = M_Blockout faces placed in the fuselage livery template, other faces on a corner texel) + tex_slots
# ['M_Blockout'] so the exporter gives only the skin the FUSELAGE set material.  Saves a copy.
#   blender -b <main> --python v156_build.py -- <gd_uv.json> <out.blend> <gd_hydcorner.json>
import bpy, sys, json, hashlib, time, traceback
a = sys.argv[sys.argv.index('--') + 1:]; UVJ, OUT = a[0], a[1]
R = {'src': bpy.data.filepath, 't0': time.strftime('%H:%M:%S'), 'doors': {}}
def _md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 20), b''): h.update(ch)
    return h.hexdigest()
R['base_md5'] = _md5(bpy.data.filepath)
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
    # r4 (light sawtooth left at the aft-lower corner of each hyd door after r2): DOOR_HydA_L / DOOR_HydB_R have 68 / 70 OUTER-skin faces
    # (flush with the belly, facing out) on the M_DoorEdge slot = the light teeth. -> M_Blockout (= FUSELAGE texture) with UV_TEX from
    # gd_hydcorner.json (shared skin verts keep their UV, the rest from a local affine fit of the door's own skin UVs, max residual 8e-5).
    HC = json.load(open(a[2])); R['hyd_corner'] = {}
    for dn, h in HC.items():
        o = bpy.data.objects[dn]; me = o.data
        if me.users > 1: raise RuntimeError(dn + ' mesh shared')
        if len(me.polygons) != h['n_polys'] or len(me.loops) != h['n_loops']: raise RuntimeError(dn + ' topology changed')
        sl = [s.material.name if s.material else None for s in o.material_slots]
        if sl[h['edge_slot']] != 'M_DoorEdge' or sl[h['skin_slot']] != 'M_Blockout': raise RuntimeError(dn + ' slots %s' % sl)
        lay = me.uv_layers['UV_TEX']; nf = 0
        for ps, uvs in h['faces'].items():
            p = me.polygons[int(ps)]
            if p.material_index != h['edge_slot'] or len(uvs) != p.loop_total: raise RuntimeError('%s face %s' % (dn, ps))
            p.material_index = h['skin_slot']
            for li, uv in zip(p.loop_indices, uvs): lay.data[li].uv = uv
            nf += 1
        o['gd_corner_fix'] = 'v1.56 r4 2026-11-12: %d outer-skin faces M_DoorEdge -> M_Blockout (light sawtooth at the aft-lower corner)' % nf
        R['hyd_corner'][dn] = nf
    if R['hyd_corner'] != {'DOOR_HydA_L': 68, 'DOOR_HydB_R': 70}: raise RuntimeError('corner faces %s' % R['hyd_corner'])
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['new_md5'] = _md5(OUT); R['ok'] = True
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-2500:]
json.dump(R, open(OUT + '.json', 'w'), indent=1); print('GD_BUILD', R.get('ok'))
