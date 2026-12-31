# background fingerprint of every object (for codiff): blender -b <file> --python _fp.py -- <out.json>
import bpy, sys, json, hashlib
out = sys.argv[sys.argv.index('--')+1]; R = {}
for o in bpy.data.objects:
    d = {'t': o.type, 'p': o.parent.name if o.parent else None, 'hr': o.hide_render, 'm': [round(v, 5) for r in o.matrix_world for v in r]}
    if o.type == 'MESH':
        me = o.data; h = hashlib.md5()
        for v in me.vertices: h.update(('%.5f %.5f %.5f;' % tuple(v.co)).encode())
        for p in me.polygons: h.update((','.join(map(str, p.vertices))+'|%d;' % p.material_index).encode())
        d.update(mesh=me.name, nv=len(me.vertices), nf=len(me.polygons), h=h.hexdigest()[:12], mats=[m.name if m else None for m in me.materials])
    R[o.name] = d
R['__mats__'] = {m.name: [round(m.roughness, 3), round(m.metallic, 3)] + [round(c, 3) for c in m.diffuse_color] for m in bpy.data.materials}
json.dump(R, open(out, 'w'))
