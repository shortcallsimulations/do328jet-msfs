# v1.99b (2026-11-19, the author: "Yes would like it to use its own"): the RH nacelle drain blade samples its OWN cowl door.
# v1.99 built the blade into NAC_DoorRDetails_L / _R with identical local coords AND identical UVs, so both blades took the paint of one
# texel on the LH inboard cowl door (NAC_CowlDoorR_L, Blender UV 0.84476 / 0.73298; paint-kit r9 finding).  Here only NAC_DoorRDetails_R
# changes: its blade side + root-cap loops (UV == the LH texel, on the M_NacPaint slot) get the UV of NAC_CowlDoorR_R under the RH blade's
# root mid (the LH root point carried into the RH door frame: MR @ ML^-1, the translated copy), found the same way v1.99 found the LH one.
# Geometry, the dark tip and everything else unchanged.  Fingerprints: exactly NAC_DoorRDetails_R changes.
# Background on the main, the main is never saved:  blender -b <main> --python v199b_build.py -- <out.blend> <report.json>
import bpy, bmesh, sys, json, math, hashlib, time, traceback
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
a = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = a[0], a[1]
R = {'main': bpy.data.filepath, 't0': time.strftime('%Y-%m-%d %H:%M:%S'), 'problems': [], 'rev': 'v199b r1'}
BL = {'x': 3.370, 'le': 8.360, 'chord': 0.120}
UV_L = (0.84476, 0.73298)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
def fp(o):
    me = o.data; h = hashlib.md5()
    c = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); h.update(c.tobytes())
    h.update(str([tuple(p.vertices) for p in me.polygons]).encode()); h.update(np.array(o.matrix_world, np.float32).tobytes())
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); h.update(mi.tobytes())
    for l in me.uv_layers:
        u = np.zeros(len(me.loops) * 2, np.float32); l.data.foreach_get('uv', u); h.update(u.tobytes())
    h.update(str([s.material.name if s.material else None for s in o.material_slots]).encode())
    return h.hexdigest()[:12]
def world_bvh(o, dg):
    ev = o.evaluated_get(dg); me = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear(); bm.transform(o.matrix_world)
    bm.faces.ensure_lookup_table(); return bm, BVHTree.FromBMesh(bm), bm.loops.layers.uv['UV_TEX']
def uv_at(bm, uvl, fi, p):
    L = bm.faces[fi].loops; P = [l.vert.co for l in L]; U = [l[uvl].uv.to_3d() for l in L]; best = None
    for k in range(1, len(L) - 1):
        b = barycentric_transform(p, P[0], P[k], P[k + 1], U[0], U[k], U[k + 1])
        w = barycentric_transform(p, P[0], P[k], P[k + 1], Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
        inside = min(w) > -1e-4
        if inside or best is None: best = (b.x, b.y)
        if inside: break
    return best
def dark_uv(o, slot_name):
    si = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == slot_name]
    for p in o.data.polygons:
        if si and p.material_index == si[0]: return tuple(o.data.uv_layers['UV_TEX'].data[p.loop_start].uv), si[0]
    return None, None
try:
    R['main_md5'] = md5(bpy.data.filepath)
    sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
    before = {o.name: fp(o) for o in bpy.data.objects if o.type == 'MESH'}
    O = bpy.data.objects; dL, dR = O['NAC_DoorRDetails_L'], O['NAC_DoorRDetails_R']
    if dL.data == dR.data: raise RuntimeError('NAC_DoorRDetails_L / _R share one mesh - cannot change the RH one alone')
    ML, MR = dL.matrix_world.copy(), dR.matrix_world.copy(); T_ = MR @ ML.inverted()
    R['R_from_L'] = [[round(T_[i][j], 5) for j in range(4)] for i in range(3)]
    if max(abs(T_[i][j] - (1.0 if i == j else 0.0)) for i in range(3) for j in range(3)) > 1e-4: R['problems'].append('RH details are not a translated copy of the LH ones')
    lbm, lbv, luv = world_bvh(O['NAC_CowlDoorR_L'], dg); rbm, rbv, rbv_uv = world_bvh(O['NAC_CowlDoorR_R'], dg)
    yb = BL['le'] + 0.5 * BL['chord']
    hL = lbv.ray_cast(Vector((BL['x'], yb, 1.5)), Vector((0, 0, 1)))
    if hL[0] is None: raise RuntimeError('no LH door skin under the blade root')
    uvL = uv_at(lbm, luv, hL[2], hL[0]); R['uv_L_recomputed'] = [round(c, 5) for c in uvL]
    if abs(uvL[0] - UV_L[0]) > 2e-5 or abs(uvL[1] - UV_L[1]) > 2e-5: R['problems'].append('LH texel recomputed %s != %s' % (uvL, UV_L))
    pR = T_ @ hL[0]; R['root_mid_L'] = [round(c, 4) for c in hL[0]]; R['root_mid_R'] = [round(c, 4) for c in pR]
    hR = rbv.ray_cast(Vector((pR.x, pR.y, 1.5)), Vector((0, 0, 1)))
    if hR[0] is None: raise RuntimeError('no RH door skin under the RH blade root')
    R['rh_hit_dev_mm'] = round((hR[0] - pR).length * 1000, 3)
    if R['rh_hit_dev_mm'] > 2.0: R['problems'].append('RH door skin %.2f mm from the carried root point' % R['rh_hit_dev_mm'])
    uvR = uv_at(rbm, rbv_uv, hR[2], hR[0]); R['uv_R'] = [round(c, 6) for c in uvR]
    # the RH root ring sits where the LH one does, carried: check the RH blade's root-cap centroid
    me = dR.data; slots = [s.name if s else None for s in me.materials]; ip = slots.index('M_NacPaint')
    uvl = me.uv_layers['UV_TEX']; n = 0; pol = []
    for p in me.polygons:
        hit = all(abs(uvl.data[li].uv[0] - UV_L[0]) < 2e-5 and abs(uvl.data[li].uv[1] - UV_L[1]) < 2e-5 for li in p.loop_indices)
        if hit:
            if p.material_index != ip: R['problems'].append('blade-UV face on slot %s' % slots[p.material_index])
            pol.append(p.index)
            for li in p.loop_indices: uvl.data[li].uv = uvR; n += 1
    part = sum(1 for p in me.polygons for li in p.loop_indices if p.index not in pol and abs(uvl.data[li].uv[0] - UV_L[0]) < 2e-5 and abs(uvl.data[li].uv[1] - UV_L[1]) < 2e-5)
    R['faces_changed'] = len(pol); R['loops_changed'] = n; R['other_loops_on_texel'] = part
    if len(pol) != 21 or n != 100 or part: R['problems'].append('expected 21 faces / 100 loops (20 sides + root cap), got %d / %d (+%d)' % (len(pol), n, part))
    cen = sum((dR.matrix_world @ me.vertices[v].co for p in pol for v in me.polygons[p].vertices), Vector()) / sum(len(me.polygons[p].vertices) for p in pol)
    R['blade_R_centroid'] = [round(c, 4) for c in cen]
    me.update(); dR['v199b'] = 'RH drain blade samples its own cowl door (NAC_CowlDoorR_R) - the author 2026-11-19'
    lbm.free(); rbm.free()
    after = {o.name: fp(o) for o in bpy.data.objects if o.type == 'MESH'}
    changed = sorted(k for k in before if before[k] != after.get(k)); new = sorted(k for k in after if k not in before)
    R['objects_changed'] = changed; R['objects_new'] = new
    if changed != ['NAC_DoorRDetails_R'] or new: R['problems'].append('unexpected changes %s / new %s' % (changed, new))
    bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True, relative_remap=False)
    R['out_md5'] = md5(OUT); R['ok'] = not R['problems']
except Exception:
    R['ok'] = False; R['err'] = traceback.format_exc()[-3000:]
json.dump(R, open(REP, 'w'), indent=1, default=str); print('V199B_BUILD', R.get('ok'))
