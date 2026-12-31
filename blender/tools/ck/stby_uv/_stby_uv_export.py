# texture set 'STBY': dump the approved UV_TEX of every tex_set 'STBY' object from the REVIEW COPY (background, nothing saved)
#   blender -b <review copy> --python _stby_uv_export.py -- <out.json>
import bpy, sys, json, hashlib
out = sys.argv[sys.argv.index('--') + 1]; R = {}
for o in bpy.data.objects:
    if o.type != 'MESH' or o.get('tex_set') != 'STBY': continue
    me = o.data; h = hashlib.md5(); h.update(str([len(p.vertices) for p in me.polygons]).encode()); h.update(str([l.vertex_index for l in me.loops]).encode())
    lay = me.uv_layers['UV_TEX']
    R[o.name] = {'sig': h.hexdigest(), 'loops': len(me.loops), 'master': o.get('tex_master'), 'uv': [round(c, 6) for d in lay.data for c in d.uv]}
json.dump(R, open(out, 'w'))
print('STBYUV_EXPORT_DONE', len(R))
