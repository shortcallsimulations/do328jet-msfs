# background: list coincident vertex pairs in the stby bodies after the v3 patch (body-local mm).  Never saves.
import bpy, sys, json
from mathutils import kdtree
A = json.loads(open(sys.argv[sys.argv.index('--')+1], encoding='utf-8').read()); out = {}
g = {'__name__': '__stby_dups__', 'ARGS': {}}; exec(compile(open(A['patch'], encoding='utf-8').read(), A['patch'], 'exec'), g)
for nm in ('CKPT_StbyADI', 'CKPT_StbyAlt'):
    me = bpy.data.objects[nm].data; kd = kdtree.KDTree(len(me.vertices))
    for v in me.vertices: kd.insert(v.co, v.index)
    kd.balance(); pairs = []
    for v in me.vertices:
        for co, i, d in kd.find_range(v.co, 1e-6):
            if i > v.index: pairs.append([round(c*1000, 3) for c in v.co])
    vf = {}
    for p in me.polygons:
        for vi in p.vertices: vf.setdefault(vi, set()).add(me.materials[p.material_index].name)
    out[nm] = {'n': len(pairs), 'sample': pairs[:6], 'z': sorted(set(p[2] for p in pairs))}
json.dump(out, open(A['out'], 'w'), indent=1)
