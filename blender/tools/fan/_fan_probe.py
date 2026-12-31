# Fan-blade unwrap r1, step 0: what ENG_Fan_L / _R are made of (background, main file read only; nothing saved).
#   blender -b <main.blend> --python _fan_probe.py -- <out.json>
import bpy, bmesh, sys, json, math
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
R = {}
for name in ('ENG_Fan_L', 'ENG_Fan_R'):
    o = bpy.data.objects.get(name)
    if o is None: R[name] = None; continue
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    # loose parts
    seen = set(); parts = []
    for f in bm.faces:
        if f.index in seen: continue
        stack = [f]; comp = []
        seen.add(f.index)
        while stack:
            g = stack.pop(); comp.append(g.index)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); stack.append(h)
        parts.append(comp)
    info = []
    for comp in parts:
        vs = {v.index for i in comp for v in bm.faces[i].verts}; P = [bm.verts[i].co for i in vs] if False else None
        bm.verts.ensure_lookup_table(); co = [bm.verts[i].co for i in vs]
        lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co))); hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
        ctr = (lo + hi) / 2; mats = sorted({bm.faces[i].material_index for i in comp})
        info.append(dict(faces=len(comp), verts=len(vs), ctr=[round(x, 4) for x in ctr], size=[round(x, 4) for x in (hi - lo)], mats=mats))
    info.sort(key=lambda d: -d['faces'])
    from collections import Counter
    R[name] = dict(faces=len(me.polygons), verts=len(me.vertices), uv_layers=[u.name for u in me.uv_layers], active_uv=me.uv_layers.active.name if me.uv_layers.active else None,
                   materials=[m.name if m else None for m in me.materials], modifiers=[(m.name, m.type) for m in o.modifiers],
                   parent=o.parent.name if o.parent else None, loc=[round(x, 4) for x in o.matrix_world.translation], n_parts=len(parts),
                   part_face_hist=Counter(d['faces'] for d in info).most_common(12), parts_top=info[:6], mesh_users=me.users, data_name=me.name,
                   props={k: str(o[k])[:200] for k in o.keys()})
    bm.free()
json.dump(R, open(OUT, 'w'), indent=1)
print('FAN_PROBE_DONE')
