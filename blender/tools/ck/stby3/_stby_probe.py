# background probe: apply the stby v3 patch, report materials / faces / normals of the new meshes.  Never saves.
import bpy, sys, json
A = json.loads(sys.argv[sys.argv.index('--')+1]); out = {}
if A.get('patch'):
    g = {'__name__': '__stby_probe__', 'ARGS': {}}; exec(open(A['patch'], encoding='utf-8').read(), g); out['patch'] = g.get('RESULT')
for nm in ('CKPT_StbyADI', 'CKPT_StbyADI_Dial', 'CKPT_StbyAlt'):
    o = bpy.data.objects[nm]; me = o.data; cnt = {}
    for p in me.polygons:
        mn = me.materials[p.material_index].name if me.materials[p.material_index] else None
        c = cnt.setdefault(mn, [0, 0.0, 0.0]); c[0] += 1; c[1] += p.normal.z * p.area; c[2] += p.area
    out[nm] = {k: [v[0], round(v[1] / max(v[2], 1e-12), 3)] for k, v in cnt.items()}
m = bpy.data.materials['M_IN_Glass']
out['glass'] = {'diffuse': list(m.diffuse_color), 'blend': getattr(m, 'blend_method', None), 'surface_render_method': getattr(m, 'surface_render_method', None), 'use_nodes': m.use_nodes}
json.dump(out, open(A['out'], 'w'), indent=1)
