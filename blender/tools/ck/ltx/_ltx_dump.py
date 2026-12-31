# Lettering-to-texture (LTX) step 1, READ-ONLY dump (2026-10-22): every face of the lettering materials under the given root objects
# (object-local coordinates + world matrix), so the cloud tool can cluster the glyphs, rasterise them into an atlas and plan one textured
# quad per label.  blender -b <main.blend> --python _ltx_dump.py -- <out.npz> <roots,comma> <materials,comma>
import bpy, sys, json, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; ROOTS = a[1].split(','); MATS = set(a[2].split(','))
if a[1].startswith('@'): ROOTS = json.load(open(a[1][1:]))['roots']        # long root lists from a json file ({'roots': [...]})
D = bpy.data; bpy.context.scene.frame_set(0)
def kids(o):
    out = [o]
    for c in o.children: out += kids(c)
    return out
objs = []
for r in ROOTS:
    o = D.objects.get(r)
    if o: objs += kids(o)
_seen = set(); objs = [o for o in objs if not (o.name in _seen or _seen.add(o.name))]   # 2026-10-22 (set CK): a child given as a root was dumped twice
V, F, FO, FM, info = [], [], [], [], {'objects': [], 'materials': {}}
voff = 0
for oi, o in enumerate([o for o in objs if o.type == 'MESH']):
    me = o.data; names = [m.name if m else '' for m in me.materials]
    want = {i for i, n in enumerate(names) if n in MATS}
    if not want: continue
    polys = [p for p in me.polygons if p.material_index in want]
    if not polys: continue
    used = sorted({v for p in polys for v in p.vertices}); remap = {v: i for i, v in enumerate(used)}
    co = np.array([tuple(me.vertices[v].co) for v in used], float)
    k = len(info['objects'])
    info['objects'].append({'name': o.name, 'mw': [list(r) for r in o.matrix_world], 'n_faces_total': len(me.polygons), 'mats': names,
                            'uv_tex': 'UV_TEX' in me.uv_layers, 'tex_set': o.get('tex_set'), 'parent': o.parent.name if o.parent else None,
                            'has_anim': bool(o.animation_data and o.animation_data.action), 'msfs_node': bool(o.get('msfs_node'))})
    V.append(co)
    for p in polys:
        q = [remap[v] + voff for v in p.vertices]
        F.append(q + [-1] * (16 - len(q)) if len(q) <= 16 else q[:16]); FO.append(k); FM.append(names[p.material_index])
        if len(q) > 16: info.setdefault('warn', []).append('ngon > 16 in ' + o.name)
    voff += len(used)
for mn in MATS:
    m = D.materials.get(mn)
    if m: info['materials'][mn] = {'diffuse': list(m.diffuse_color), 'users': m.users}
np.savez_compressed(OUT, V=np.vstack(V) if V else np.zeros((0, 3)), F=np.array(F, np.int32), FO=np.array(FO, np.int32), FM=np.array(FM))
json.dump(info, open(OUT + '.json', 'w'), indent=1)
print('LTX_DUMP_DONE', len(F), 'faces', len(info['objects']), 'objects')
