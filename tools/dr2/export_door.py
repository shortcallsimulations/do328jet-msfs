# Door-surround pass prep (2026-11-18, the author: "For the door" + photos IMG_9502-9507): READ-ONLY background export of the main-door area
# at frame 0 (closed) and frame 100 (open) - evaluated world-space meshes of every object whose bbox meets the door region, + object facts.
#   blender -b <main> --python export_door.py -- <out dir>
import bpy, sys, os, json, hashlib, numpy as np
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(OUT, exist_ok=True)
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for ch in iter(lambda: f.read(1 << 22), b''): h.update(ch)
    return h.hexdigest()
R = {'main': bpy.data.filepath, 'main_md5': md5(bpy.data.filepath), 'frames': {}}
BOX = {0: ((0.35, 4.55, 1.40), (1.40, 6.45, 3.75)), 100: ((0.35, 4.55, 0.40), (3.60, 6.45, 3.75))}
sc = bpy.context.scene
for fr in (0, 100):
    sc.frame_set(fr); dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector(BOX[fr][0]), Vector(BOX[fr][1])
    Vs, Fs, Os, Ms, names, facts = [], [], [], [], [], {}
    nv = 0
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render: continue
        ev = o.evaluated_get(dg)
        bb = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
        mn = Vector([min(b[i] for b in bb) for i in range(3)]); mx = Vector([max(b[i] for b in bb) for i in range(3)])
        if any(mx[i] < lo[i] or mn[i] > hi[i] for i in range(3)): continue
        me = ev.to_mesh()
        if me is None or not len(me.polygons): ev.to_mesh_clear(); continue
        me.calc_loop_triangles()
        co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(ev.matrix_world, np.float64); W = co @ M[:3, :3].T + M[:3, 3]
        t = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
        mi = np.zeros(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('material_index', mi)
        # keep only triangles near the box (big shells like FUS_Fuselage)
        c = W[t].mean(1); k = np.all((c > np.array(lo) - 0.05) & (c < np.array(hi) + 0.05), 1)
        if not k.any(): ev.to_mesh_clear(); continue
        idx = len(names); names.append(o.name)
        Vs.append(W.astype(np.float32)); Fs.append(t[k] + nv); Os.append(np.full(int(k.sum()), idx, np.int32)); Ms.append(mi[k]); nv += len(W)
        if fr == 0:
            facts[o.name] = {'mats': [s.material.name if s.material else None for s in o.material_slots], 'parent': o.parent.name if o.parent else None,
                             'col': [c_.name for c_ in o.users_collection], 'mods': [(m.type, m.name, m.show_render) for m in o.modifiers],
                             'props': {k_: str(o[k_])[:80] for k_ in o.keys() if not k_.startswith('_')}, 'nt_full': len(me.loop_triangles),
                             'uv': [u.name for u in o.data.uv_layers], 'anim': bool(o.animation_data and o.animation_data.action)}
        ev.to_mesh_clear()
    np.savez_compressed(os.path.join(OUT, 'door_f%d.npz' % fr), V=np.concatenate(Vs), F=np.concatenate(Fs), O=np.concatenate(Os), MI=np.concatenate(Ms))
    R['frames'][fr] = {'names': names, 'tris': int(sum(len(f) for f in Fs))}
    if fr == 0: R['facts'] = facts
sc.frame_set(0)
json.dump(R, open(os.path.join(OUT, 'door_export.json'), 'w'), indent=1); print('DOOR_EXPORT ok')
