# DO328JET interior LODs - step 1: dump the rest-pose triangles of the interior (and the exterior's opaque skin as the occluder) for
# the WebGL visibility / preview renderer.  python3 dump_scene.py <export dir> <out dir>
#   int_pos.f32   interior triangles, world (glTF axes), 9 floats each, in the order of int_tris.json 'runs'
#   int_mat.u16   per interior triangle: material index (glTF)      ext_pos.f32 / ext_mat.u16: same for the exterior occluders
#   scene.json    runs (node, prim, first triangle, count), material colours, skipped materials
# v1.00: optional 3rd argument = the Interior XML's Visibility / EmissiveFactor node lists (tools/ck/lod/xml_vis_emis.json): nodes that
#   have BOTH (lit states: annunciator / lamp twins, FGP bar lights, cabin signs ...) are left out with their descendants - their default
#   is hidden, but a LOD has no behaviours, so they would always show and glow.  Names go to scene.json 'int_skip_nodes' for make_lods.
# v1.14: SKINNED meshes are posed by their skin (glTF: sum of weight x joint world x inverse bind; the node's own transform ignored).
#   gltf_io places them by the node transform only, which put the exterior WING_Flap_L/R and WING_SpoilerGnd* (local hinge frames)
#   inside the cabin (BL 0..+-5.8, STA 9.77-10.48) where they wrongly occluded cabin triangles in the visibility pass.
# v1.17: the JSON's optional 'lod_skip' list (tools/ck/seatcfg/xml_vis_emis.py) is left out too, with descendants: the seat-layout groups that
#   are hidden in the default 31-seat layout (CAB_LayB / CAB_LayD, LH placards CAB_RowPlac_L30 / L32) - LODs show the default layout.
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf

def mat_info(g):
    out = []
    for m in g.j.get('materials', []):
        pbr = m.get('pbrMetallicRoughness', {}); ex = m.get('extensions', {})
        c = pbr.get('baseColorFactor', [1, 1, 1, 1])
        skip = ('ASOBO_material_invisible' in ex or 'ASOBO_material_environment_occluder' in ex or 'ASOBO_material_kitty_glass' in ex
                or 'ASOBO_material_geometry_decal' in ex or m.get('alphaMode') == 'BLEND')
        em = m.get('emissiveFactor', [0, 0, 0])
        out.append(dict(name=m.get('name', ''), ds=bool(m.get('doubleSided', False)), c=[round(float(x), 4) for x in c], skip=bool(skip), em=[round(float(x), 3) for x in em],
                        gauge=m.get('name', '').startswith('$')))
    return out

def skip_nodes(g, names):
    idx = {n.get('name', ''): i for i, n in enumerate(g.j['nodes'])}; out = set()
    def rec(i):
        out.add(i)
        for c in g.j['nodes'][i].get('children', []): rec(c)
    for nm in names:
        if nm in idx: rec(idx[nm])
    return out

def _norm_w(a, acc):
    ct = acc['componentType']; w = a.astype(np.float64)
    if ct == 5121: w = w / 255.0
    elif ct == 5123: w = w / 65535.0
    return w

def skinned(g, ni, pi, Pl):
    """world positions of a skinned primitive at the rest pose (the joints' world matrices x their inverse binds)"""
    n = g.j['nodes'][ni]; sk = g.j['skins'][n['skin']]; W = g.world()
    p = g.j['meshes'][n['mesh']]['primitives'][pi]; at = p['attributes']
    J = g.acc(at['JOINTS_0']).astype(np.int64); Wt = _norm_w(g.acc(at['WEIGHTS_0']), g.j['accessors'][at['WEIGHTS_0']])
    IB = g.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1) if 'inverseBindMatrices' in sk else np.tile(np.eye(4), (len(sk['joints']), 1, 1))
    JM = np.stack([W[j] @ IB[k] for k, j in enumerate(sk['joints'])])         # (nj, 4, 4)
    Ph = np.concatenate([Pl, np.ones((len(Pl), 1))], 1)
    out = np.zeros((len(Pl), 3))
    for c in range(J.shape[1]):
        M = JM[J[:, c]]                                                        # (n, 4, 4)
        out += Wt[:, c:c + 1] * np.einsum('nij,nj->ni', M, Ph)[:, :3]
    s = Wt.sum(1, keepdims=True); return out / np.where(s > 1e-9, s, 1.0)

def dump(g, mats, tag, outd, skip=None):
    runs = []; P = []; Mt = []; t0 = 0; skip = skip or set(); nsk = 0
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims(node_filter=(lambda i, n: i not in skip) if skip else None):
        if mi < 0 or mats[mi]['skip']:
            continue
        if 'skin' in g.j['nodes'][ni]:
            Pw = skinned(g, ni, pi, Pl); nsk += 1
        tri = Pw[I].reshape(-1, 9).astype(np.float32)
        runs.append([ni, pi, mi, t0, len(tri)]); P.append(tri); Mt.append(np.full(len(tri), mi, np.uint16)); t0 += len(tri)
    P = np.concatenate(P); Mt = np.concatenate(Mt)
    P.tofile(os.path.join(outd, tag + '_pos.f32')); Mt.tofile(os.path.join(outd, tag + '_mat.u16'))
    print(tag, 'skinned primitives posed by their skin:', nsk)
    return runs, int(t0)

if __name__ == '__main__':
    src, outd = sys.argv[1], sys.argv[2]; os.makedirs(outd, exist_ok=True)
    gi = Gltf(os.path.join(src, 'DO328JET_Interior.gltf')); ge = Gltf(os.path.join(src, 'DO328JET_Exterior.gltf'))
    mi = mat_info(gi); me = mat_info(ge)
    sk_names = []
    if len(sys.argv) > 3:
        X = json.load(open(sys.argv[3])); sk_names = sorted(k for k in X['visibility'] if k in X['emissive'])
        sk_names += sorted(set(X.get('lod_skip', [])) - set(sk_names))       # v1.17: non-default seat-layout groups (hidden by default)
    sk = skip_nodes(gi, sk_names)
    ri, ni_ = dump(gi, mi, 'int', outd, sk); re_, ne_ = dump(ge, me, 'ext', outd)
    names_i = [n.get('name', '') for n in gi.j['nodes']]
    json.dump(dict(int_runs=ri, int_tris=ni_, ext_runs=re_, ext_tris=ne_, int_mats=mi, ext_mats=me, int_names=names_i, int_skip_nodes=sk_names),
              open(os.path.join(outd, 'scene.json'), 'w'))
    print('interior tris', ni_, 'exterior tris', ne_, 'lit-state nodes left out', len(sk_names), '(%d with descendants)' % len(sk))
