# DO328JET r19 (small exterior items, review build) - BACKGROUND on the main file, saves a COPY (never the main file):
#   A. NLG_ActuatorCyl: the two braided hoses (M_Braid) over the eye end are lowered up to 36 mm in local z (smoothstep from local z
#      0.04 to 0.10, rigid above; the v0.90 plan's 0.04-0.085 ramp folded the hose - slope > 1) so the gear-up top (WL 2.072) drops
#      under the cockpit floor slab (2.048).
#   C. LIGHT_NavTail gets its own lens material M_LensClearTail (neutral silver-white, alpha 0.45 in the exporter).
#   B. PROBE_PitotRing_L / _R / _STBY (black ring placeholders, 2 mm off the skin) deleted - the rings go into the FUSELAGE albedo.
#      Before deleting: dump the skin triangles (evaluated, world, UV_TEX) within 0.12 m of each ring centre + the ring geometry
#      (centre, plane normal, radii) -> ring_tris.json for the texture raster.
#   usage: blender -b <main.blend> --python _r19_build.py -- <out_copy.blend> <ring_tris.json> <result.json>
import bpy, bmesh, sys, json, math, hashlib, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUTB, RJ, RES = a[0], a[1], a[2]
R = {'main': bpy.data.filepath}
try:
    if os.path.abspath(OUTB).lower() == os.path.abspath(bpy.data.filepath).lower(): raise SystemExit('refusing to overwrite the main file')
    def sstep(e0, e1, x):
        t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
    # ---- B (dump first)
    dg = bpy.context.evaluated_depsgraph_get()
    rings = {}
    for nm in ('PROBE_PitotRing_L', 'PROBE_PitotRing_R', 'PROBE_PitotRing_STBY'):
        o = bpy.data.objects.get(nm)
        if not o: continue
        M = o.matrix_world; V = [M @ v.co for v in o.data.vertices]; c = sum(V, Vector()) / len(V)
        n = sum(((M.to_3x3() @ p.normal).normalized() for p in o.data.polygons), Vector()).normalized()
        rr = sorted(((v - c) - n * (v - c).dot(n)).length for v in V)
        rings[nm] = {'c': list(c), 'n': list(n), 'r_in': rr[0], 'r_out': rr[-1]}
    skin = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('FUS_') and not o.hide_render]
    for nm, rg in rings.items():
        c = Vector(rg['c']); tris = []
        for o in skin:
            ob = o.evaluated_get(dg); me = ob.to_mesh(); M = ob.matrix_world
            uv = me.uv_layers.get('UV_TEX')
            if uv is None: ob.to_mesh_clear(); continue
            me.calc_loop_triangles()
            for t in me.loop_triangles:
                P = [M @ me.vertices[vi].co for vi in t.vertices]
                if min((p - c).length for p in P) > 0.12: continue
                tris.append({'o': o.name, 'p': [list(p) for p in P], 'uv': [list(uv.data[li].uv) for li in t.loops]})
            ob.to_mesh_clear()
        rg['tris'] = tris; rg['objs'] = sorted(set(t['o'] for t in tris))
    json.dump(rings, open(RJ, 'w'))
    R['rings'] = {k: {'r': [round(v['r_in'], 4), round(v['r_out'], 4)], 'tris': len(v['tris']), 'objs': v['objs']} for k, v in rings.items()}
    for nm in rings: bpy.data.objects.remove(bpy.data.objects[nm], do_unlink=True)
    R['deleted'] = sorted(rings)
    # ---- A
    o = bpy.data.objects['NLG_ActuatorCyl']; me = o.data
    mi = {i for i, s in enumerate(o.material_slots) if s.material and s.material.name == 'M_Braid'}
    vs = set()
    for p in me.polygons:
        if p.material_index in mi: vs.update(p.vertices)
    moved = 0; zmax0 = max(me.vertices[i].co.z for i in vs)
    for i in vs:
        v = me.vertices[i]; dz = 0.036 * sstep(0.04, 0.10, v.co.z)
        if dz > 0: v.co.z -= dz; moved += 1
    me.update()
    R['hose'] = {'verts': len(vs), 'moved': moved, 'zmax': [round(zmax0, 4), round(max(me.vertices[i].co.z for i in vs), 4)]}
    o['r19'] = 'hose lowered 36 mm (smoothstep 0.04-0.10 local z)'
    # ---- C: tail position light: its own lens material M_LensClearTail (there is no lamp model under it and the lens wraps the tail-cone
    #      tip, so the fully clear v1.12 M_LensClear showed bare skin - the light seemed gone): neutral silver-white, alpha 0.45 (exporter
    #      GLASS_OVR); the wingtip / inspection lights keep M_LensClear (clear, reflectors visible behind)
    lens = bpy.data.objects['LIGHT_NavTail']; src = bpy.data.materials['M_LensClear']
    mt = bpy.data.materials.get('M_LensClearTail') or src.copy(); mt.name = 'M_LensClearTail'; mt.diffuse_color = (0.92, 0.93, 0.95, 0.45)
    n_sl = 0
    for sl in lens.material_slots:
        if sl.material == src: sl.material = mt; n_sl += 1
    R['tail_lens'] = {'slots': n_sl, 'material': mt.name}
    bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True, compress=False)
    R['saved'] = OUTB; R['md5'] = hashlib.md5(open(OUTB, 'rb').read()).hexdigest()
    json.dump(R, open(RES, 'w'), indent=1)
    print('R19_BUILD_DONE')

except Exception:
    import traceback; R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]; json.dump(R, open(RES, 'w'), indent=1); raise
