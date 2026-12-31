# DO328JET ext5 - texture-readiness audit of the exterior (run in background on a review copy; read-only, saves nothing)
#   per exported exterior mesh: transform (non-uniform / negative scale), remaining modifiers, shared mesh data, UV layers,
#   winding consistency (directed-edge duplicates = flipped neighbours), open edges, duplicate faces, signed volume (closed parts)
#   usage: blender -b <review.blend> --python _ext5_texaudit.py -- <out.json>
import bpy, sys, json, math, time
import numpy as np
T = r"C:\dev\do328jet\blender\tools\ext5"
if T not in sys.path: sys.path.insert(0, T)
import _ext5_clean as C
OUT = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else T + r"\_ext5_texaudit.json"
t0 = time.time()
bpy.context.scene.frame_set(0)
obs = C.targets()
users = {}
for o in obs: users.setdefault(o.data.name, []).append(o.name)
rows = {}
tot = {'objects': len(obs), 'tris': 0, 'flip_edges': 0, 'open_edges': 0, 'dup_faces': 0}
for o in obs:
    me = o.data; nv = len(me.vertices); nf = len(me.polygons); nl = len(me.loops)
    r = {'faces': nf, 'verts': nv}
    s = o.matrix_world.to_scale(); det = o.matrix_world.to_3x3().determinant()
    sa = [abs(x) for x in s]
    if max(sa) / max(1e-9, min(sa)) > 1.001: r['nonuniform_scale'] = [round(x, 4) for x in s]
    if det < 0: r['negative_scale'] = True
    mods = [m.type for m in o.modifiers if m.show_render]
    if mods: r['modifiers'] = mods
    if len(users[me.name]) > 1: r['shared_mesh'] = users[me.name]
    r['uv_layers'] = [u.name for u in me.uv_layers]
    r['materials'] = [s.material.name if s.material else None for s in o.material_slots]
    if nf == 0: rows[o.name] = r; continue
    ls = np.zeros(nf, np.int64); lt = np.zeros(nf, np.int64); lv = np.zeros(nl, np.int64)
    me.polygons.foreach_get('loop_start', ls); me.polygons.foreach_get('loop_total', lt); me.loops.foreach_get('vertex_index', lv)
    tot['tris'] += int((lt - 2).sum())
    # directed edges: loop i -> next loop of the same face
    nxt = np.arange(nl) + 1
    last = ls + lt - 1; nxt[last] = ls
    a = lv; b = lv[nxt]
    key = a * nv + b
    u, c = np.unique(key, return_counts=True)
    flip = int((c > 1).sum())                        # same directed edge used twice -> two neighbours wound the same way (one flipped)
    und = np.minimum(a, b) * nv + np.maximum(a, b)
    uu, cu = np.unique(und, return_counts=True)
    open_e = int((cu == 1).sum()); nonman = int((cu > 2).sum())
    # duplicate faces (same vertex set)
    fid = np.repeat(np.arange(nf), lt); c0 = np.repeat(np.cumsum(np.r_[0, lt[:-1]]), lt); inface = np.arange(nl) - c0
    idx = np.repeat(ls, lt) + inface                  # loop indices in face order (robust to any loop ordering)
    fv = lv[idx]
    order = np.lexsort((fv, fid)); sv = fv[order]
    mx = int(lt.max())
    pad = np.full((nf, mx), -1, np.int64)
    pad[fid[order], inface] = sv
    _, cf = np.unique(pad, axis=0, return_counts=True)
    dup = int((cf - 1)[cf > 1].sum())
    # signed volume (meaningful when the mesh is closed)
    co = np.zeros(nv*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); cw = co @ M[:3, :3].T + M[:3, 3]
    vol = 0.0
    # fan-triangulate each face from its first loop
    for k in range(3, mx+1):
        sel = np.where(lt >= k)[0]
        if sel.size == 0: break
        p0 = cw[lv[ls[sel]]]; p1 = cw[lv[ls[sel]+k-2]]; p2 = cw[lv[ls[sel]+k-1]]
        vol += float(np.einsum('ij,ij->i', p0, np.cross(p1, p2)).sum()) / 6.0
    r.update({'flip_edges': flip, 'open_edges': open_e, 'nonmanifold_edges': nonman, 'dup_faces': dup, 'signed_vol_m3': round(vol, 5)})
    if flip or dup:
        # where: faces on a doubly-used directed edge (loop -> face via loop_start ranges)
        lf = np.empty(nl, np.int64); lf[idx] = fid
        bad = np.isin(key, u[c > 1]); fl = np.unique(lf[bad])
        pc = np.zeros(nf*3); me.polygons.foreach_get('center', pc); pc = pc.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        mi = np.zeros(nf, np.int64); me.polygons.foreach_get('material_index', mi)
        r['flip_faces'] = [{'f': int(f), 'c': [round(float(x), 3) for x in pc[f]], 'mat': r['materials'][mi[f]] if mi[f] < len(r['materials']) else None} for f in fl[:40]]
    tot['flip_edges'] += flip; tot['open_edges'] += open_e; tot['dup_faces'] += dup
    rows[o.name] = r
summ = {
    'nonuniform_scale': sorted(n for n, r in rows.items() if 'nonuniform_scale' in r),
    'negative_scale': sorted(n for n, r in rows.items() if r.get('negative_scale')),
    'modifiers': {n: r['modifiers'] for n, r in rows.items() if r.get('modifiers')},
    'shared_mesh': sorted({tuple(r['shared_mesh']) for r in rows.values() if r.get('shared_mesh')}),
    'with_uvs': sorted(n for n, r in rows.items() if r['uv_layers']),
    'flipped': {n: r['flip_edges'] for n, r in rows.items() if r.get('flip_edges')},
    'closed_inverted': sorted(n for n, r in rows.items() if r.get('open_edges') == 0 and r.get('signed_vol_m3', 0) < 0),
    'dup_faces': {n: r['dup_faces'] for n, r in rows.items() if r.get('dup_faces')},
    'nonmanifold': {n: r['nonmanifold_edges'] for n, r in rows.items() if r.get('nonmanifold_edges')},
}
json.dump({'file': bpy.data.filepath, 'sec': round(time.time()-t0, 1), 'totals': tot, 'summary': summ, 'objects': rows},
          open(OUT, 'w'), indent=1, default=str)
print('TEXAUDIT done', OUT, round(time.time()-t0, 1))
