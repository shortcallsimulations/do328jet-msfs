import bpy, bmesh, sys, numpy as np, json
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
sc = bpy.context.scene; sc.frame_set(0); dg = bpy.context.evaluated_depsgraph_get()
out = {}
for n in ('WING_FlapCanoeFwd_In_R', 'WING_FlapCanoeAft_In_R', 'WING_FlapCanoeFwd_In_L'):
    o = bpy.data.objects[n]; me = o.data; mw = o.matrix_world
    out[n + '|co'] = np.array([(mw @ v.co)[:] for v in me.vertices])
    out[n + '|faces'] = np.array([list(p.vertices) + [-1] * (8 - len(p.vertices)) for p in me.polygons])
    uv = me.uv_layers.get('UV_TEX')
    if uv:
        U = np.zeros((len(me.loops), 2)); uv.data.foreach_get('uv', U.ravel()); out[n + '|uv'] = U
        out[n + '|loopvert'] = np.array([l.vertex_index for l in me.loops]); out[n + '|polyloop'] = np.array([[p.loop_start, p.loop_total] for p in me.polygons])
    out[n + '|mats'] = np.array([s.material.name if s.material else '' for s in o.material_slots])
    out[n + '|matidx'] = np.array([p.material_index for p in me.polygons])
    out[n + '|info'] = np.array([o.parent.name if o.parent else '', str(len(o.modifiers)), str([m.type for m in o.modifiers]), str(bool(o.animation_data and o.animation_data.action))])
# wing lower surface above the canoe line: ray up from WL 3.0 at several BL / STA, excluding canoes
hits = []
canoe = {bpy.data.objects[n] for n in ('WING_FlapCanoeFwd_In_R', 'WING_FlapCanoeAft_In_R')}
for bl in (-1.69, -1.64, -1.59):
    for s in np.arange(10.20, 11.50, 0.02):
        org = Vector((bl, s, 3.0)); d = Vector((0, 0, 1)); hit = None
        for _ in range(4):
            ok, loc, nrm, idx, ob, mx = sc.ray_cast(dg, org, d, distance=1.5)
            if not ok: break
            if ob in canoe: org = loc + d * 1e-4; continue
            hit = (ob.name, loc.z); break
        hits.append([bl, float(s), hit[1] if hit else -1, hit[0] if hit else ''])
out['wing_hits'] = np.array(hits, dtype=object)
np.savez_compressed(OUT, **out)
print('CANOE', {k: getattr(v, 'shape', None) for k, v in out.items()})
