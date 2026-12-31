# DO328JET interior LODs (v0.69, the author 2026-10-14: 'I'd like the cockpit/cabin to be visible from further away in external view').
# MSFS 2024 drops a model whose vertex count is too high for its size on screen (SDK 'LOD Selection System', Vertex Count Limits:
# 1,000,000 vertices need 141 % (Ultra) / 200 % (High) of the screen height; the last LOD is forced to minSize 0.1 %).  The interior was
# one 1.34 M-vertex LOD, so from outside it vanished a few metres away and the windows showed nothing behind them.
# This builds LOD01-04 from the exported interior LOD00 (pure file step after msfs_export.py, numpy only):
#   * only triangles seen from outside (vis_pass.py: ~1,100 exterior cameras, the exterior skin as occluder) plus one-ring closure;
#     whitelisted moving parts (yokes / columns, cabin shades, cockpit door, bin doors, lavatory door) are kept whole and keep their
#     animation clips in LOD01 so the behaviours still drive them; every other part is baked at its rest pose
#   * vertex clustering (cell size searched to the LOD's vertex budget, 26 normal classes keep hard edges and the two faces of thin sheets)
#   * materials: textures dropped (base colour x the texture's mean colour), '$' gauge screens -> plain black (no VCockpit binding in the
#     LODs), environment occluder / click spots / instrument glass / decals left out (SDK: the occluder is LOD0 only)
#   * v1.00: lit-state nodes (XML Visibility + EmissiveFactor; dump_scene.py 'int_skip_nodes') left out, and every LOD material loses its
#     emissive (no behaviours in a LOD: the panel lighting / annunciators / cabin signs used to glow day and night from outside)
# v1.66 (2026-11-14, the author: 'the cabin and baggage area still disappear too soon with the doors open'): the visible set is the union
#   of the closed-door pass and the door-open pass (vis_doors.py).  What is seen with the doors closed (windows / windshield) keeps the
#   v1.55 cell size of each LOD (same detail as the deployed LODs); what is seen ONLY through an open door gets its own extra vertex
#   budget (cell size searched to it).
# v1.92 (s3 squawk 3b, the author 2026-11-18: 'the frame rate friendly version for the cargo LOD'): what is seen only through the open cargo
#   door (the baggage hold, glTF z < cargo_z = -5.3 = STA > 15.18) gets its own LOD01 budget (cargo 20k vertices, cell searched to it)
#   instead of sharing the 50k door budget with the cockpit / forward cabin seen through the main door (which set one 6 cm cell for both -
#   blotchy cargo nets / walls from ~5 m); the main-door share 50k -> 45k.  LOD01 grows by ~15k vertices (~6 %); LOD00 range unchanged.
# v1.99SQ (the author 2026-11-29 in-sim: 'rear LOD could still go a little farther'): the LOD01 cargo hold was already at the finest cell
#   (1.6 cm, 10k vertices) - what showed was the texture drop (flat base x mean colours).  LOD01 now keeps the hold's seen triangles
#   VERBATIM (cargo_tex): original materials with their textures (CAB_CARGO / CAB_FLOOR albedo + COMP; no normal maps there, so no
#   tangents), UVs and smooth normals, so the LOD00 -> LOD01 switch is not visible on the hold.  ~17k triangles; LOD02-04 unchanged.
# python3 make_lods.py <export dir> <scene dir> <out dir> [texture dir]
import copy, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf, Writer

# v1.92: LOD01 cargo hold on its own budget (cargo / cargo_z, see the header)
LODS = [dict(name='LOD01', cell=0.0163, extra=45000, anim=True, cargo=20000, cargo_z=-5.3, cargo_tex=True), dict(name='LOD02', cell=0.126, extra=20000, anim=False),
        dict(name='LOD03', cell=0.9061, extra=0, anim=False, palette=10), dict(name='LOD04', cell=4.0, extra=0, anim=False, palette=3)]
# extra = 0: nothing door-only (LOD03 / LOD04 are a few pixels across a door; they stay as v1.55)
# palette: the coarse LODs merge the materials into k colours (k-means on the base colour), else every one of ~100 materials keeps a
# few vertices of its own and the budget cannot be met
KEEP_ANIM = [r'^CKPT_(Column|Yoke)_[LR]$', r'^CAB_Shade_[LR]\d+$', r'^CAB_FCD_Door$', r'^CAB_BinDoor_', r'^CAB_LavDoor[AB]$',
             r'^CKPT_Visor_[LR](_Mount|_Click)?$']   # v1.06: sun visors (clip visor_<s>, rest = stowed) animate in LOD01
SCREEN_MAT = {'name': 'MX_M_LODScreen', 'pbrMetallicRoughness': {'baseColorFactor': [0.02, 0.02, 0.022, 1.0], 'metallicFactor': 1.0, 'roughnessFactor': 0.35}}
D26 = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)], float)
D26 /= np.linalg.norm(D26, axis=1, keepdims=True)


def cluster(P, N, cell):
    """vertex clustering: P, N (t,3,3) -> V (m,3), VN (m,3), F (k,3)"""
    if len(P) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), np.int64)
    c = P.reshape(-1, 3); n = N.reshape(-1, 3)
    q = np.floor(c / cell).astype(np.int64); cls = np.argmax(n @ D26.T, axis=1)
    key = np.concatenate([q, cls[:, None]], axis=1)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); m = inv.max() + 1
    cnt = np.bincount(inv, minlength=m).astype(float)
    V = np.stack([np.bincount(inv, c[:, k], m) for k in range(3)], 1) / cnt[:, None]
    VN = np.stack([np.bincount(inv, n[:, k], m) for k in range(3)], 1)
    ln = np.linalg.norm(VN, axis=1, keepdims=True); VN = np.where(ln > 1e-9, VN / np.maximum(ln, 1e-12), np.array([0, 1.0, 0]))
    F = inv.reshape(-1, 3)
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    if len(F):
        r = np.argmin(F, axis=1); F = np.stack([F[np.arange(len(F)), (r + k) % 3] for k in range(3)], 1)   # rotation-normalised
        F = np.unique(F, axis=0)
    used = np.unique(F); remap = -np.ones(m, np.int64); remap[used] = np.arange(len(used))
    return V[used], VN[used], remap[F]


def tex_means(g, texdir):
    out = {}
    if not texdir:
        return out
    from PIL import Image
    for ti, t in enumerate(g.j.get('textures', [])):
        uri = g.j['images'][t['source']]['uri']; fn = os.path.join(texdir, os.path.basename(uri))
        if os.path.exists(fn):
            a = np.asarray(Image.open(fn).convert('RGB').resize((256, 256)), float) / 255.0
            out[ti] = list(np.mean(a ** 2.2, axis=(0, 1)) ** (1 / 2.2))   # mean in linear light, back to the factor's (linear) scale ~
            out[('raw', ti)] = list(np.mean(a, axis=(0, 1)))               # v0.86: plain channel means (data textures: COMP R AO / G rough / B metal)
    return out


def lod_material(m, tmean):
    m = copy.deepcopy(m); pbr = m.setdefault('pbrMetallicRoughness', {})
    if m.get('name', '').startswith('$'):
        return copy.deepcopy(SCREEN_MAT)
    bt = pbr.pop('baseColorTexture', None)
    if bt is not None and bt.get('index') in tmean:
        c = pbr.get('baseColorFactor', [1, 1, 1, 1]); tm = tmean[bt['index']]
        pbr['baseColorFactor'] = [round(c[0] * tm[0] ** 2.2, 4), round(c[1] * tm[1] ** 2.2, 4), round(c[2] * tm[2] ** 2.2, 4), c[3]]
    mr = pbr.pop('metallicRoughnessTexture', None)       # v0.86 (DU COMP): the texture's mean G / B scale the factors (1 / 1 in the
    if mr is not None:                                    # source) - without the texture a factor 1 would make the part fully metallic
        raw = tmean.get(('raw', mr.get('index')))
        r_, m_ = (raw[1], raw[2]) if raw else (0.6, 0.0)
        pbr['roughnessFactor'] = round(pbr.get('roughnessFactor', 1.0) * r_, 4); pbr['metallicFactor'] = round(pbr.get('metallicFactor', 1.0) * m_, 4)
    for k in ('normalTexture', 'occlusionTexture', 'emissiveTexture', 'emissiveFactor'):
        m.pop(k, None)
    ex = m.get('extensions', {})
    ex.pop('ASOBO_tags', None); ex.pop('ASOBO_material_emissive', None)
    if not ex:
        m.pop('extensions', None)
    return m


def build(src, scn, outd, texdir=None):
    os.makedirs(outd, exist_ok=True)
    g = Gltf(os.path.join(src, 'DO328JET_Interior.gltf')); sc = json.load(open(os.path.join(scn, 'scene.json')))
    vis = np.fromfile(os.path.join(scn, 'vis_count.u32'), np.uint32)
    vis_closed = np.fromfile(os.path.join(scn, 'vis_count_closed.u32'), np.uint32)
    mats = sc['int_mats']; nodes = g.j['nodes']; par = g.parents(); W = g.world()
    anim_nodes = {c['target']['node'] for a in g.j.get('animations', []) for c in a['channels'] if 'node' in c['target']}
    keep = {i for i in anim_nodes if any(re.match(p, nodes[i].get('name', '')) for p in KEEP_ANIM)}
    def owner(ni):
        while ni is not None:
            if ni in keep:
                return ni
            ni = par.get(ni)
        return None
    # ---- the triangle table, same order as dump_scene.py
    TP, TN, TM, TO, TPl, TNl, TUV = [], [], [], [], [], [], []
    from dump_scene import skip_nodes
    sk = skip_nodes(g, sc.get('int_skip_nodes', []))
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims(node_filter=(lambda i, n: i not in sk) if sk else None):
        if mi < 0 or mats[mi]['skip']:
            continue
        o = owner(ni)
        TP.append(Pw[I]); TN.append(Nw[I]); TM.append(np.full(len(I), mi)); TO.append(np.full(len(I), -1 if o is None else o))
        TUV.append(uv[I] if uv is not None else np.zeros((len(I), 3, 2)))                          # v1.99SQ
        if o is not None:                                                    # into the owner's local space
            Mi = np.linalg.inv(W[o]); Ro = Mi[:3, :3]
            lp = Pw[I].reshape(-1, 3) @ Ro.T + Mi[:3, 3]; ln_ = Nw[I].reshape(-1, 3) @ np.linalg.inv(Ro).T
            TPl.append(lp.reshape(-1, 3, 3)); TNl.append((ln_ / np.maximum(np.linalg.norm(ln_, axis=1, keepdims=True), 1e-12)).reshape(-1, 3, 3))
        else:
            TPl.append(np.zeros((len(I), 3, 3))); TNl.append(np.zeros((len(I), 3, 3)))
    TP = np.concatenate(TP); TN = np.concatenate(TN); TM = np.concatenate(TM); TO = np.concatenate(TO); TPl = np.concatenate(TPl); TNl = np.concatenate(TNl)
    TUV = np.concatenate(TUV)
    assert len(TP) == len(vis) == sc['int_tris'], (len(TP), len(vis))
    # ---- visible set + one-ring closure (a triangle whose three corners all touch visible triangles)
    seen = vis > 0
    wq = np.round(TP.reshape(-1, 3) / 0.001).astype(np.int64)
    _, wid = np.unique(wq, axis=0, return_inverse=True); wid = wid.ravel().reshape(-1, 3)
    vv = np.zeros(wid.max() + 1, bool); vv[wid[seen].ravel()] = True
    closed = seen | vv[wid].all(axis=1)
    seen_c = vis_closed > 0; vvc = np.zeros(wid.max() + 1, bool); vvc[wid[seen_c].ravel()] = True
    prio = seen_c | vvc[wid].all(axis=1)              # seen with the doors closed (windows / windshield), + its one-ring closure
    report = dict(tris=int(len(TP)), seen=int(seen.sum()), closed=int(closed.sum()), keep_nodes=sorted(nodes[i]['name'] for i in keep), lods=[],
                  skipped_lit_nodes=len(sc.get('int_skip_nodes', [])))
    tmean = tex_means(g, texdir)
    col = np.array([lod_material(m, tmean).get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])[:3] for m in g.j['materials']], float)
    for L in LODS:
        anim = L['anim']; TMx = TM
        if L.get('palette'):                                             # k-means on the colours of the materials in use (area-weighted)
            used = np.unique(TM[closed]); area = np.array([np.linalg.norm(np.cross(TP[(TM == u) & closed][:, 1] - TP[(TM == u) & closed][:, 0],
                                                      TP[(TM == u) & closed][:, 2] - TP[(TM == u) & closed][:, 0]), axis=1).sum() for u in used])
            X = col[used] ** (1 / 2.2); k = min(L['palette'], len(used)); cen = X[np.argsort(-area)[:k]].copy()
            for _ in range(30):
                lab = np.argmin(((X[:, None] - cen[None]) ** 2).sum(-1), 1)
                for q in range(k):
                    if (lab == q).any(): cen[q] = np.average(X[lab == q], axis=0, weights=area[lab == q] + 1e-9)
            rep = {}
            for q in range(k):
                mem = used[lab == q]
                if len(mem): rep.update({int(u): int(mem[np.argmax(area[lab == q])]) for u in mem})
            lut = np.arange(int(TM.max()) + 1)
            for u_, r_ in rep.items(): lut[u_] = r_
            TMx = lut[TM]
        st = closed & ((TO < 0) | (not anim))          # static: visible only (moving parts baked at rest in LOD02+)
        groups = []                                    # (owner or -1, material, P, N)
        tgroups = []                                   # v1.99SQ: (material, P, N, UV) written verbatim with the material's textures
        for mi in np.unique(TMx[st]):
            s = st & (TMx == mi) & prio; groups.append((-1, int(mi), TP[s], TN[s], 1.0))
            s = st & (TMx == mi) & ~prio
            if L.get('cargo'):                                                     # v1.92: the cargo hold on its own budget (-3)
                cz = TP.mean(1)[:, 2] < L['cargo_z']
                sc3 = s & cz; s = s & ~cz
                if sc3.any() and L.get('cargo_tex'): tgroups.append((int(mi), TP[sc3], TN[sc3], TUV[sc3]))   # v1.99SQ verbatim + textures
                elif sc3.any(): groups.append((-3, int(mi), TP[sc3], TN[sc3], 0.0))
            if s.any() and L['extra'] > 0: groups.append((-2, int(mi), TP[s], TN[s], 0.0))   # -2: static, door-only (cell searched below)
        if anim:
            for o in sorted(keep):
                for mi in np.unique(TM[TO == o]):
                    s = (TO == o) & (TM == mi); groups.append((o, int(mi), TPl[s], TNl[s], 1.0))
        cell = L['cell']
        def search(gid, budget):
            dg = [x for x in groups if x[0] == gid]
            def total(cd):
                return sum(len(cluster(P, N, cd)[0]) for _, _, P, N, _ in dg)
            lo, hi = cell, 8.0
            if not dg or total(lo) <= budget:
                return lo
            for _ in range(14):
                mid = (lo * hi) ** 0.5
                if total(mid) > budget: lo = mid
                else: hi = mid
            return hi
        cd = search(-2, L['extra']); cdc = search(-3, L.get('cargo', 0)) if L.get('cargo') else cd
        out = [(o, mi, *cluster(P, N, cd if o == -2 else cdc if o == -3 else cell)) for o, mi, P, N, _ in groups]
        tout = [(mi, *verbatim(P, N, U)) for mi, P, N, U in tgroups]
        path = write_lod(g, out, keep if anim else set(), par, tmean, os.path.join(outd, 'DO328JET_Interior_%s.gltf' % L['name']), tout)
        nv = sum(len(x[2]) for x in out); nt = sum(len(x[4]) for x in out)
        nvd = sum(len(x[2]) for x in out if x[0] == -2); nvc = sum(len(x[2]) for x in out if x[0] == -3)
        nvt = sum(len(x[1]) for x in tout); ntt = sum(len(x[4]) for x in tout); nv += nvt; nt += ntt
        report['lods'].append(dict(name=L['name'], cell_m=round(cell, 4), door_cell_m=round(cd, 4), cargo_cell_m=round(cdc, 4), verts=int(nv), door_verts=int(nvd), cargo_verts=int(nvc), cargo_tex_verts=int(nvt), cargo_tex_tris=int(ntt), tris=int(nt), file=os.path.basename(path)))
        print(report['lods'][-1], flush=True)
    json.dump(report, open(os.path.join(outd, 'lod_report.json'), 'w'), indent=1)
    return report


def verbatim(P, N, U):
    """v1.99SQ: triangles as they are (shared corners merged on identical position / normal / uv) -> V, VN, UV, F"""
    if len(P) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 2)), np.zeros((0, 3), np.int64)
    X = np.concatenate([P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2)], 1)
    _, first, inv = np.unique(np.round(X, 6), axis=0, return_index=True, return_inverse=True)
    return X[first, :3], X[first, 3:6], X[first, 6:8], inv.ravel().reshape(-1, 3)


def tex_material(m):
    """v1.99SQ: LOD01 cargo material = the LOD00 material with its textures, minus emissive / tags (as lod_material)"""
    m = copy.deepcopy(m)
    for k in ('emissiveTexture', 'emissiveFactor', 'normalTexture'):
        m.pop(k, None)
    ex = m.get('extensions', {}); ex.pop('ASOBO_tags', None); ex.pop('ASOBO_material_emissive', None)
    if not ex:
        m.pop('extensions', None)
    return m


def write_lod(g, groups, keep, par, tmean, path, tgroups=()):
    j0 = g.j; w = Writer(); nodes = []; meshes = []; mats = []; mmap = {}
    texs, imgs, smps, tmap, imap, smap, mtmap = [], [], [], {}, {}, {}, {}
    def tex(ti):                                                     # v1.99SQ: copy a texture (+ its image / sampler) on first use
        if ti not in tmap:
            t = copy.deepcopy(j0['textures'][ti])
            if 'source' in t:
                if t['source'] not in imap: imap[t['source']] = len(imgs); imgs.append(copy.deepcopy(j0['images'][t['source']]))
                t['source'] = imap[t['source']]
            if 'sampler' in t:
                if t['sampler'] not in smap: smap[t['sampler']] = len(smps); smps.append(copy.deepcopy(j0['samplers'][t['sampler']]))
                t['sampler'] = smap[t['sampler']]
            assert not t.get('extensions'), t
            tmap[ti] = len(texs); texs.append(t)
        return tmap[ti]
    def matT(mi):
        if mi not in mtmap:
            m = tex_material(j0['materials'][mi]); m['name'] = m.get('name', 'm') + '_LODT'; pbr = m.get('pbrMetallicRoughness', {})
            for k in ('baseColorTexture', 'metallicRoughnessTexture'):
                if k in pbr: pbr[k]['index'] = tex(pbr[k]['index'])
            if 'occlusionTexture' in m: m['occlusionTexture']['index'] = tex(m['occlusionTexture']['index'])
            mtmap[mi] = len(mats); mats.append(m)
        return mtmap[mi]
    def mat(mi):
        if mi not in mmap:
            mmap[mi] = len(mats); mats.append(lod_material(j0['materials'][mi], tmean))
        return mmap[mi]
    def prims(V, VN, F, mi):
        out = []
        for k in range(0, len(F), 20000):                          # <= 60,000 vertices per primitive -> 16-bit indices
            f = F[k:k + 20000]; u, inv = np.unique(f, return_inverse=True)
            pa = w.add(V[u].astype(np.float32), 'VEC3', 34962, minmax=True); na = w.add(VN[u].astype(np.float32), 'VEC3', 34962)
            ia = w.add(inv.reshape(-1).astype(np.uint16), 'SCALAR', 34963)
            out.append({'attributes': {'POSITION': pa, 'NORMAL': na}, 'indices': ia, 'material': mat(mi), 'mode': 4})
        return out
    root = {'name': 'INT_' + os.path.splitext(os.path.basename(path))[0].split('_')[-1], 'children': []}; nodes.append(root)
    # static: one node per material
    for o, mi, V, VN, F in groups:
        if o in (-1, -2, -3) and len(F):
            nm = 'int_static_%d%s' % (mi, '_d' if o == -2 else '_c' if o == -3 else '')   # v1.92: _c = cargo hold, door-only
            meshes.append({'name': nm, 'primitives': prims(V, VN, F, mi)})
            nodes.append({'name': nm, 'mesh': len(meshes) - 1}); root['children'].append(len(nodes) - 1)
    for mi, V, VN, UV, F in tgroups:                                    # v1.99SQ: textured cargo hold (door-only, like _c)
        if not len(F):
            continue
        pr = []
        for k in range(0, len(F), 20000):
            f = F[k:k + 20000]; u, inv = np.unique(f, return_inverse=True)
            pa = w.add(V[u].astype(np.float32), 'VEC3', 34962, minmax=True); na = w.add(VN[u].astype(np.float32), 'VEC3', 34962)
            ta = w.add(UV[u].astype(np.float32), 'VEC2', 34962); ia = w.add(inv.reshape(-1).astype(np.uint16), 'SCALAR', 34963)
            pr.append({'attributes': {'POSITION': pa, 'NORMAL': na, 'TEXCOORD_0': ta}, 'indices': ia, 'material': matT(mi), 'mode': 4})
        nm = 'int_static_%d_ct' % mi
        meshes.append({'name': nm, 'primitives': pr}); nodes.append({'name': nm, 'mesh': len(meshes) - 1}); root['children'].append(len(nodes) - 1)
    # moving parts with their ancestor chains (names / rest TRS as in LOD00, so the behaviours' clips drive them)
    nmap = {}
    def node_for(i):
        if i in nmap:
            return nmap[i]
        src = j0['nodes'][i]; n = {k: copy.deepcopy(src[k]) for k in ('name', 'translation', 'rotation', 'scale') if k in src}
        nodes.append(n); nmap[i] = len(nodes) - 1
        p = par.get(i)
        if p is None:
            root['children'].append(nmap[i])
        else:
            pn = nodes[node_for(p)]; pn.setdefault('children', []).append(nmap[i])
        return nmap[i]
    for o in sorted(keep):
        pr = []
        for oo, mi, V, VN, F in groups:
            if oo == o and len(F):
                pr += prims(V, VN, F, mi)
        k = node_for(o)
        if pr:
            meshes.append({'name': j0['nodes'][o]['name'], 'primitives': pr}); nodes[k]['mesh'] = len(meshes) - 1
    anims = []
    if keep:
        for a in j0.get('animations', []):
            ch = [c for c in a['channels'] if c['target'].get('node') in nmap and c['target']['node'] in keep]
            if not ch:
                continue
            smp = []; chans = []
            for c in ch:
                s = a['samplers'][c['sampler']]
                inp = g.acc(s['input']).astype(np.float32); outp = g.acc(s['output']).astype(np.float32)
                ia = w.add(inp.reshape(-1), 'SCALAR', minmax=True)
                oa = w.add(outp, j0['accessors'][s['output']]['type'])
                smp.append({'input': ia, 'output': oa, 'interpolation': s.get('interpolation', 'LINEAR')})
                chans.append({'sampler': len(smp) - 1, 'target': {'node': nmap[c['target']['node']], 'path': c['target']['path']}})
            anims.append({'name': a['name'], 'channels': chans, 'samplers': smp})
    ext = sorted({k for m in mats for k in m.get('extensions', {})})
    j = {'asset': copy.deepcopy(j0['asset']), 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': nodes, 'meshes': meshes, 'materials': mats}
    if anims:
        j['animations'] = anims
    if texs:                                                         # v1.99SQ
        j['textures'] = texs; j['images'] = imgs
        if smps: j['samplers'] = smps
    if ext:
        j['extensionsUsed'] = ext
    return w.write(j, path)


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)
