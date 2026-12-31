# DO328JET exterior LODs (2026-11-13; the author: "Yes please" to the exterior LODs).  Pure file step after the exporter chain, like the
# interior LODs: the deployed DO328JET_Exterior.gltf / .bin in, DO328JET_Exterior_LODxx.gltf / .bin out.
#   * Same node tree, node names, skins, animations (incl. the ASOBO_property_animation wiper channels) and materials as LOD00, so the
#     Exterior.xml behaviours drive every LOD and the liveries' textures (same file names, same UVs) apply to every LOD.
#   * Per primitive: small parts dropped (connected pieces whose bounding-box diagonal is under the LOD's min_part), then edge-collapse
#     simplification to the LOD's error (simp.cpp: collapses onto existing vertices, so UVs / normals / skin weights stay exact; UV seams
#     only collapse along themselves).  Coarser LODs first merge vertices that differ only in their normal (merge_deg).
#   * drop: node-name patterns whose meshes are left out of that LOD (the node stays, so animations / XML components still resolve).
# python3 lodx.py <src dir> <out dir> [LOD names ...]
import copy, json, os, re, sys, time
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simp import simplify

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}

OVERLAY = [r'^wboot_', r'^tboot_', r'.*DeiceBoot']   # parts that lie on another skin (de-ice boots)
LODS = {
    'LOD01': dict(err=0.002, min_part=0.012, merge_deg=None, drop=[], islands=True),
    'LOD02': dict(err=0.004, min_part=0.02, merge_deg=None, drop=[r'^undercowl_'], islands=True),
    'LOD03': dict(renormal=True, err=0.008, min_part=0.035, merge_deg=None, drop=[r'^undercowl_'], islands=True),
    'LOD04': dict(renormal=True, err=0.015, min_part=0.08, merge_deg=60, drop=[r'^undercowl_'], islands=True),
    'LOD05': dict(renormal=True, err=0.03, min_part=0.15, merge_deg=180, drop=[r'^undercowl_'], islands=True),
    'LOD06': dict(renormal=True, err=0.06, min_part=0.3, merge_deg=180, drop=[r'^undercowl_'], islands=True),
}


class Src:
    def __init__(self, path):
        self.dir = os.path.dirname(path); self.j = json.load(open(path, encoding='utf-8'))
        self.bin = open(os.path.join(self.dir, self.j['buffers'][0]['uri']), 'rb').read()

    def raw(self, ai):
        """accessor -> (numpy array (count, n), accessor dict)"""
        a = self.j['accessors'][ai]; bv = self.j['bufferViews'][a['bufferView']]
        n = NC[a['type']]; dt = np.dtype(CT[a['componentType']]); isz = dt.itemsize * n
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or isz
        buf = np.frombuffer(self.bin, np.uint8, count=st * (a['count'] - 1) + isz, offset=off)
        if st == isz:
            arr = buf.view(dt).reshape(a['count'], n)
        else:
            arr = np.lib.stride_tricks.as_strided(buf, (a['count'], isz), (st, 1)).copy().view(dt).reshape(a['count'], n)
        return arr, a


class Out:
    def __init__(self):
        self.chunks = []; self.size = 0; self.bvs = []; self.accs = []

    def add(self, arr, a_src=None, kind=None, target=None, minmax=False):
        arr = np.ascontiguousarray(arr); pad = (-self.size) % 4
        if pad: self.chunks.append(b'\0' * pad); self.size += pad
        data = arr.tobytes(); bv = {'buffer': 0, 'byteOffset': self.size, 'byteLength': len(data)}
        if target: bv['target'] = target
        self.chunks.append(data); self.size += len(data); self.bvs.append(bv)
        ct = {v: k for k, v in CT.items()}[arr.dtype.type]
        a = {'bufferView': len(self.bvs) - 1, 'componentType': ct, 'count': int(arr.shape[0]),
             'type': kind or (a_src['type'] if a_src else 'SCALAR')}
        if a_src:
            for k in ('normalized', 'min', 'max', 'name'):
                if k in a_src: a[k] = a_src[k]
        if minmax:
            a['min'] = [float(x) for x in arr.min(axis=0)]; a['max'] = [float(x) for x in arr.max(axis=0)]
        self.accs.append(a); return len(self.accs) - 1

    def write(self, j, path):
        b = os.path.splitext(os.path.basename(path))[0] + '.bin'
        j['buffers'] = [{'byteLength': self.size, 'uri': b}]; j['bufferViews'] = self.bvs; j['accessors'] = self.accs
        with open(os.path.join(os.path.dirname(path), b), 'wb') as f:
            for c in self.chunks: f.write(c)
        with open(path, 'w', encoding='utf-8') as f: json.dump(j, f, separators=(',', ':'))


def part_diag(P, I):
    """bounding-box diagonal of each triangle's connected piece (position-welded)"""
    _, pid = np.unique(P, axis=0, return_inverse=True); pid = pid.ravel(); T = pid[I]; n = int(pid.max()) + 1
    A = coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(n, n))
    k, lab = connected_components(A, directed=False); tl = lab[T[:, 0]]
    V = P[I].reshape(-1, 3).astype(np.float64); L3 = np.repeat(tl, 3)
    lo = np.full((k, 3), np.inf); hi = np.full((k, 3), -np.inf)
    for d in range(3):
        np.minimum.at(lo[:, d], L3, V[:, d]); np.maximum.at(hi[:, d], L3, V[:, d])
    return np.linalg.norm(hi - lo, axis=1)[tl]


def merge_normals(attrs, I, deg):
    """merge vertices that share position + every attribute but NORMAL, when their normals are within deg; returns new I, new NORMAL"""
    keys = [attrs[k].view(np.uint8).reshape(len(attrs['POSITION']), -1) for k in sorted(attrs) if k != 'NORMAL']
    K = np.concatenate(keys, axis=1); _, gid = np.unique(K, axis=0, return_inverse=True); gid = gid.ravel()
    N = attrs['NORMAL'].astype(np.float64); n = len(N)
    order = np.argsort(gid, kind='stable'); gs = gid[order]; starts = np.r_[0, np.nonzero(np.diff(gs))[0] + 1]
    first = np.empty(n, np.int64); first[order] = order[starts[np.searchsorted(starts, np.arange(n), side='right') - 1]]
    cosang = (N * N[first]).sum(1); ok = cosang >= np.cos(np.radians(min(deg, 179.9))) - 1e-9
    rep = np.where(ok, first, np.arange(n))
    Nsum = np.zeros_like(N); np.add.at(Nsum, rep, N); ln = np.linalg.norm(Nsum, axis=1, keepdims=True)
    Nn = np.where(ln > 1e-9, Nsum / np.maximum(ln, 1e-12), N).astype(np.float32)
    return rep[I], Nn


def weld_small_islands(attrs, I, amin):
    """UV islands (pieces of the unwelded mesh) with 3D area under amin give up their own UVs: every vertex is re-pointed to a vertex
    at the same position in the largest neighbouring island, so the island stops pinning the simplifier (its few triangles then sample
    the neighbour's border colour).  Geometry and skin weights are unchanged (only coincident vertices are swapped)."""
    P = attrs['POSITION']; n = len(P)
    A = coo_matrix((np.ones(2 * len(I)), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), shape=(n, n))
    k, lab = connected_components(A, directed=False)
    ta = 0.5 * np.linalg.norm(np.cross(P[I[:, 1]].astype(np.float64) - P[I[:, 0]], P[I[:, 2]].astype(np.float64) - P[I[:, 0]]), axis=1)
    iarea = np.bincount(lab[I[:, 0]], ta, minlength=k)
    small = iarea < amin
    if not small.any():
        return I, 0
    _, pid = np.unique(P, axis=0, return_inverse=True); pid = pid.ravel()
    # for every position: the vertex in the largest island there
    best = {}
    order = np.argsort(-iarea[lab], kind='stable')
    bestv = np.full(pid.max() + 1, -1, np.int64)
    for v in order:                      # largest island first; keep the first vertex seen per position
        if bestv[pid[v]] < 0: bestv[pid[v]] = v
    rep = np.arange(n)
    sv = small[lab]
    cand = bestv[pid]
    ok = sv & (cand >= 0) & ~small[lab[cand]]
    rep[ok] = cand[ok]
    J = rep[I]; keep = (J[:, 0] != J[:, 1]) & (J[:, 1] != J[:, 2]) & (J[:, 0] != J[:, 2])
    return J[keep], int(ok.sum())


def uv_rep(attrs):
    """representative vertex ignoring NORMAL (vertices that differ only in their normal share one)"""
    keys = [attrs[k].view(np.uint8).reshape(len(attrs['POSITION']), -1) for k in sorted(attrs) if k != 'NORMAL']
    K = np.concatenate(keys, axis=1); _, gid = np.unique(K, axis=0, return_inverse=True); gid = gid.ravel()
    first = np.full(gid.max() + 1, -1, np.int64); first[gid[::-1]] = np.arange(len(gid))[::-1]
    return first[gid]


def comps(n, I):
    A = coo_matrix((np.ones(2 * len(I)), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), shape=(n, n))
    return connected_components(A, directed=False)[1]


def simplify_islands(attrs, I, err, seam_w=20.0, crease_deg=40.0, normal_deg=60.0, anchor_k=3.0, lock_border=False, border_amp=25.0):
    """coarse LODs: simplify the position-welded mesh, with UV-island borders and sharp creases held by edge quadrics instead of
    pinning vertices.  Corners then get: their own vertex if they did not move; else the vertex at the new position in the same
    smooth group / UV island; else a new vertex whose UV is extended from the triangle's own island (the move off a seam is bounded
    by the error, so the extension stays in the texture's padding)."""
    from simp import set_groups, set_limits, set_anchor, set_lock_border, set_border_amp
    P = attrs['POSITION'].astype(np.float32); n = len(P)
    Pu, pid = np.unique(P, axis=0, return_inverse=True); pid = pid.ravel()
    lab_full = comps(n, I); rep = uv_rep(attrs); lab_uv = comps(n, rep[I])[rep]
    IW = pid[I]
    ok = (IW[:, 0] != IW[:, 1]) & (IW[:, 1] != IW[:, 2]) & (IW[:, 0] != IW[:, 2]); I = I[ok]; IW = IW[ok]
    if len(I) == 0:
        return attrs, I, 0.0, {}
    set_groups(lab_uv[I[:, 0]], seam_w); set_limits(normal_deg, crease_deg); set_anchor(anchor_k); set_lock_border(lock_border); set_border_amp(border_amp)
    try:
        J, e, st, src = simplify(Pu, IW, 0, err, with_src=True)
    finally:
        set_groups(None); set_limits(0, 0); set_anchor(0); set_lock_border(False); set_border_amp(1.0)
    J = J.astype(np.int64); info = dict(extended=0, ext_max=0.0)
    if len(J) == 0:
        return attrs, J, e, info
    O = I[src.astype(np.int64)]; out = O.copy(); moved = pid[O] != J
    if moved.any():
        kf = {}; ku = {}
        for v in range(n):
            kf.setdefault((int(pid[v]), int(lab_full[v])), v); ku.setdefault((int(pid[v]), int(lab_uv[v])), v)
        newv = {}; extra = {k: [] for k in attrs}; base = n
        uvk = 'TEXCOORD_0' if 'TEXCOORD_0' in attrs else None
        from scipy.spatial import cKDTree
        itrees = {}
        first_at = np.full(len(Pu), -1, np.int64); first_at[pid[::-1]] = np.arange(n)[::-1]
        tt, kk = np.nonzero(moved)
        for t, k in zip(tt, kk):
            p = int(J[t, k]); o = int(O[t, k])
            v = kf.get((p, int(lab_full[o])))
            if v is None:
                # the corner moved onto a position its own smooth group has no vertex at (across a hard edge or a UV seam, by <= the
                # error): new vertex = position there, the corner's own normal, the UV island's UV there (or, off the island, the
                # island's nearest original texel - no extrapolation across the atlas), skin weights of the vertex at that position
                key = (p, int(lab_full[o]))
                if key not in newv:
                    x = Pu[p].astype(np.float64); u = ku.get((p, int(lab_uv[o])))
                    if u is not None:
                        uvsrc, dist = u, 0.0
                    else:
                        isl = int(lab_uv[o])
                        if isl not in itrees:
                            members = np.nonzero(lab_uv == isl)[0]; itrees[isl] = (cKDTree(P[members].astype(np.float64)), members)
                        tr, members = itrees[isl]; dist, ii = tr.query(x); uvsrc = int(members[ii]); dist = float(dist)
                    at_p = int(first_at[p])
                    for kname in attrs:
                        if kname == 'POSITION': extra[kname].append(Pu[p])
                        elif kname == uvk: extra[kname].append(attrs[uvk][uvsrc])
                        elif kname == 'NORMAL': extra[kname].append(attrs[kname][o])
                        else: extra[kname].append(attrs[kname][at_p])
                    newv[key] = base + len(newv); info['ext_max'] = max(info['ext_max'], dist); info.setdefault('dists', []).append(dist)
                v = newv[key]; info['extended'] += 1
            out[t, k] = v
        if newv:
            attrs = {k: np.concatenate([attrs[k], np.array(extra[k], attrs[k].dtype).reshape(-1, attrs[k].shape[1])]) for k in attrs}
    good = (out[:, 0] != out[:, 1]) & (out[:, 1] != out[:, 2]) & (out[:, 0] != out[:, 2])
    return attrs, out[good], e, info


def build(src, outd, names):
    os.makedirs(outd, exist_ok=True)
    S = Src(os.path.join(src, 'DO328JET_Exterior.gltf')); j0 = S.j; report = {}
    mesh_node = {n['mesh']: n.get('name', '') for n in j0['nodes'] if 'mesh' in n}
    for name in names:
        L = LODS[name]; t0 = time.time(); j = copy.deepcopy(j0); O = Out(); amap = {}
        def copy_acc(ai):
            if ai not in amap:
                arr, a = S.raw(ai); amap[ai] = O.add(arr, a)
            return amap[ai]
        for sk in j.get('skins', []):
            if 'inverseBindMatrices' in sk: sk['inverseBindMatrices'] = copy_acc(sk['inverseBindMatrices'])
        for an in j.get('animations', []):
            for s in an['samplers']:
                s['input'] = copy_acc(s['input']); s['output'] = copy_acc(s['output'])
        stats = dict(prims_in=0, prims_out=0, verts_in=0, verts_out=0, tris_in=0, tris_out=0, dropped_nodes=[], max_err=0.0)
        new_meshes = []; mesh_remap = {}
        for mi, m in enumerate(j0['meshes']):
            nm = mesh_node.get(mi, m.get('name', ''))
            prims = []
            for p in m['primitives']:
                stats['prims_in'] += 1
                attrs = {k: S.raw(v)[0] for k, v in p['attributes'].items()}
                I = S.raw(p['indices'])[0].reshape(-1, 3).astype(np.int64)
                stats['verts_in'] += len(attrs['POSITION']); stats['tris_in'] += len(I)
                if any(re.match(r, nm) for r in L['drop']):
                    continue
                mat = j0['materials'][p['material']] if p.get('material') is not None else {}
                if 'ASOBO_material_geometry_decal' in mat.get('extensions', {}):
                    # geometry decals (the sim-painted registration plates, 4 mm off the skin): kept whole and lifted by the LOD's error,
                    # so the simplified skin cannot rise through them
                    P = attrs['POSITION'].astype(np.float64); Nn = attrs['NORMAL'].astype(np.float64)
                    attrs['POSITION'] = (P + Nn * L['err']).astype(np.float32); J = I
                    q = copy.deepcopy(p); q['attributes'] = {}
                    for k, src_ai in p['attributes'].items():
                        q['attributes'][k] = O.add(attrs[k], S.raw(src_ai)[1], target=34962, minmax=(k == 'POSITION'))
                        if k != 'POSITION': O.accs[-1].pop('min', None); O.accs[-1].pop('max', None)
                    q['indices'] = O.add(J.astype(np.uint16 if len(P) <= 65535 else np.uint32).ravel(), None, 'SCALAR', target=34963)
                    prims.append(q); stats['prims_out'] += 1; stats['verts_out'] += len(P); stats['tris_out'] += len(J); stats['decals'] = stats.get('decals', 0) + 1
                    continue
                if L['merge_deg'] and 'NORMAL' in attrs:
                    I, attrs['NORMAL'] = merge_normals(attrs, I, L['merge_deg'])
                if L.get('weld_c') and len(I):
                    I, nw = weld_small_islands(attrs, I, (L['weld_c'] * L['err']) ** 2); stats['welded'] = stats.get('welded', 0) + nw
                P = attrs['POSITION'].astype(np.float32)
                if L['min_part'] > 0 and len(I):
                    I = I[part_diag(P, I) >= L['min_part']]
                if len(I) == 0:
                    continue
                overlay = any(re.match(r, nm) for r in OVERLAY)
                if overlay and L['err'] <= 0.008:
                    J, err = I, 0.0                     # boots stay exact at the fine LODs (lifted below)
                elif L.get('islands'):
                    attrs, J, err, inf = simplify_islands(attrs, I, L['err'], L.get('seam_w', 20.0))
                    stats['extended'] = stats.get('extended', 0) + inf.get('extended', 0); stats['ext_max'] = max(stats.get('ext_max', 0), inf.get('ext_max', 0)); inf.pop('dists', None)
                    P = attrs['POSITION']
                else:
                    J, err, st = simplify(P, I, 0, L['err'])
                stats['max_err'] = max(stats['max_err'], err)
                if len(J) == 0:
                    continue
                if overlay and 'NORMAL' in attrs:   # lift over the simplified skin underneath (its error + this part's own)
                    lift = L['err'] if L['err'] <= 0.008 else min(2.0 * L['err'], 0.03)
                    attrs['POSITION'] = (attrs['POSITION'].astype(np.float64) + attrs['NORMAL'].astype(np.float64) * lift).astype(np.float32)
                    stats['overlays'] = stats.get('overlays', 0) + 1
                P = attrs['POSITION']
                if L.get('renormal') and 'NORMAL' in attrs and len(J):
                    # coarse LODs: vertex normals from the simplified faces, summed over every face at the vertex's POSITION (so UV
                    # seams do not crease) whose normal is within 60 deg of the vertex's own (so hard edges stay hard)
                    Pf = P.astype(np.float64); fn = np.cross(Pf[J[:, 1]] - Pf[J[:, 0]], Pf[J[:, 2]] - Pf[J[:, 0]])
                    fu = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-15)
                    _, pid2 = np.unique(P, axis=0, return_inverse=True); pid2 = pid2.ravel()
                    N0 = attrs['NORMAL'].astype(np.float64); N0u = N0 / np.maximum(np.linalg.norm(N0, axis=1, keepdims=True), 1e-12)
                    cp = np.repeat(np.arange(len(J)), 3); cv = J.ravel(); cpos = pid2[cv]
                    order = np.argsort(cpos, kind='stable'); cps = cpos[order]; cfs = cp[order]
                    starts = np.searchsorted(cps, np.arange(pid2.max() + 2))
                    vv = np.unique(J); Nn = N0.copy()
                    for v in vv:
                        p_ = pid2[v]; fs = np.unique(cfs[starts[p_]:starts[p_ + 1]])
                        ok = (fu[fs] @ N0u[v]) > 0.5
                        if ok.any():
                            sv = fn[fs[ok]].sum(0); l_ = np.linalg.norm(sv)
                            if l_ > 1e-15: Nn[v] = sv / l_
                    # keep the source normal where it agrees with the new faces (smooth shading on curved skins); replace it where the
                    # simplification turned the surface under it by > 25 deg (junction smudges)
                    keep = (Nn * N0u).sum(1) > np.cos(np.radians(25))
                    attrs['NORMAL'] = np.where(keep[:, None], N0, Nn).astype(attrs['NORMAL'].dtype)
                used = np.unique(J); remap = np.full(len(P), -1, np.int64); remap[used] = np.arange(len(used))
                J2 = remap[J]
                q = copy.deepcopy(p); q['attributes'] = {}
                for k, src_ai in p['attributes'].items():
                    arr = attrs[k][used]; a_src = S.raw(src_ai)[1]
                    q['attributes'][k] = O.add(arr, a_src, target=34962, minmax=(k == 'POSITION'))
                    if k == 'POSITION':
                        pass
                    elif 'min' in O.accs[-1]:
                        O.accs[-1].pop('min', None); O.accs[-1].pop('max', None)
                idt = np.uint16 if len(used) <= 65535 else np.uint32
                q['indices'] = O.add(J2.astype(idt).ravel(), None, 'SCALAR', target=34963)
                prims.append(q); stats['prims_out'] += 1; stats['verts_out'] += len(used); stats['tris_out'] += len(J2)
            if prims:
                mm = copy.deepcopy(m); mm['primitives'] = prims; mesh_remap[mi] = len(new_meshes); new_meshes.append(mm)
        j['meshes'] = new_meshes
        for n in j['nodes']:
            if 'mesh' in n:
                if n['mesh'] in mesh_remap:
                    n['mesh'] = mesh_remap[n['mesh']]
                else:
                    stats['dropped_nodes'].append(n.get('name', '')); n.pop('mesh'); n.pop('skin', None)
        j['asset'] = dict(j0['asset']); j['asset']['generator'] = j0['asset'].get('generator', '') + ' / lodx.py ' + name
        O.write(j, os.path.join(outd, 'DO328JET_Exterior_%s.gltf' % name))
        stats['seconds'] = round(time.time() - t0, 1); stats['cfg'] = L; report[name] = stats
        print(name, {k: v for k, v in stats.items() if k != 'dropped_nodes'}, 'meshless nodes', len(stats['dropped_nodes']), flush=True)
    json.dump(report, open(os.path.join(outd, 'lodx_report.json'), 'w'), indent=1)
    return report


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], sys.argv[3:] or list(LODS))
