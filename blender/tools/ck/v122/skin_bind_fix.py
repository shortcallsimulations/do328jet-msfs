"""DO328JET v1.22 - exterior glTF post-export fix: put skinned meshes into their bind (world) space.

Why: in the sim (first build with the v1.10 skins, 2026-10-25) the flaps, flap-track fairings and ground spoilers draw about 1 m low,
cutting through the cabin windows, and the spoiler wells on the wing are empty.  Their skins (WFX_Skin_WING_Flap_L/R,
WFX_Skin_WING_SpoilerGndIn/Out_L/R) store the vertices in the hinge object's local space and fold the hinge transform H into the
inverse bind matrices (J_rest x IBM = H for every joint), which glTF allows.  MSFS draws them as if J_rest x IBM were the identity, i.e.
at the model origin (WL 2.5 / STA 9.887 = window level).  WFX_Skin (wing, nacelles, boots) already has J_rest x IBM = I and draws right.
Fix, per skin whose joints share one H != I: vertices -> H x v (normals by the inverse transpose, tangents by R), IBM -> IBM x H^-1.
The spec result is unchanged (J x IBM' x v' = J x IBM x v for every pose); at rest J x IBM' = I, the form MSFS handles.
Accessors are rewritten in place (same type / count) and their min / max updated; refuses if an accessor is shared outside the skin.
Run after EVERY exterior export, after boot_skin_fix.py (tools/ck/v121):
    python skin_bind_fix.py <in.gltf> <out.gltf>      (writes <out>.gltf and the .bin named by its buffer uri next to it)
"""
import json, os, sys
import numpy as np


def q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def fix(src_gltf, dst_gltf, tol=1e-5):
    g = json.load(open(src_gltf, encoding='utf-8'))
    sdir, ddir = os.path.dirname(os.path.abspath(src_gltf)), os.path.dirname(os.path.abspath(dst_gltf))
    uri = g['buffers'][0]['uri']
    assert len(g['buffers']) == 1
    buf = bytearray(open(os.path.join(sdir, uri), 'rb').read())

    def span(ai, ncomp):
        a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
        assert a['componentType'] == 5126 and bv.get('byteStride', ncomp * 4) == ncomp * 4 and bv.get('buffer', 0) == 0
        return bv.get('byteOffset', 0) + a.get('byteOffset', 0), a['count']

    def read(ai, ncomp):
        o, c = span(ai, ncomp)
        return np.frombuffer(bytes(buf[o:o + c * ncomp * 4]), np.float32).reshape(c, ncomp).astype(np.float64)

    def write(ai, ncomp, arr):
        o, c = span(ai, ncomp); assert arr.shape == (c, ncomp)
        buf[o:o + c * ncomp * 4] = arr.astype(np.float32).tobytes()

    parent = {c: i for i, n in enumerate(g['nodes']) for c in n.get('children', [])}
    W = {}

    def world(i):
        if i not in W:
            n = g['nodes'][i]
            if 'matrix' in n:
                m = np.array(n['matrix'], float).reshape(4, 4).T
            else:
                m = np.eye(4); m[:3, :3] = q2m(n.get('rotation', [0, 0, 0, 1])) @ np.diag(n.get('scale', [1, 1, 1]))
                m[:3, 3] = n.get('translation', [0, 0, 0])
            W[i] = world(parent[i]) @ m if i in parent else m
        return W[i]

    # accessor users, to refuse shared data
    users = {}
    for mi, m in enumerate(g['meshes']):
        for pi, p in enumerate(m['primitives']):
            for k, ai in p['attributes'].items():
                users.setdefault(ai, set()).add((mi, pi, k))
            if 'indices' in p:
                users.setdefault(p['indices'], set()).add((mi, pi, 'indices'))
    skin_meshes = {}
    for i, n in enumerate(g['nodes']):
        if 'skin' in n:
            skin_meshes.setdefault(n['skin'], set()).add(n['mesh'])
    mesh_skins = {}
    for s, ms in skin_meshes.items():
        for m in ms:
            mesh_skins.setdefault(m, set()).add(s)
    rep = {}
    for si, s in enumerate(g.get('skins', [])):
        ibm = read(s['inverseBindMatrices'], 16).reshape(-1, 4, 4).transpose(0, 2, 1)
        Hs = [world(j) @ ibm[k] for k, j in enumerate(s['joints'])]
        H = Hs[0]
        if max(float(np.abs(h - H).max()) for h in Hs) > tol:
            rep[s.get('name')] = 'joints disagree - left alone'; continue
        if float(np.abs(H - np.eye(4)).max()) < 1e-6:
            continue
        Hi = np.linalg.inv(H); R = H[:3, :3]; Nm = np.linalg.inv(R).T
        done = []
        for mi in sorted(skin_meshes.get(si, ())):
            if len(mesh_skins[mi]) != 1:
                raise SystemExit('mesh %d is used by several skins' % mi)
            for pi, p in enumerate(g['meshes'][mi]['primitives']):
                at = p['attributes']
                for k in ('POSITION', 'NORMAL', 'TANGENT'):
                    if k in at and any(u[0] != mi for u in users[at[k]]):
                        raise SystemExit('%s of mesh %d shared with another mesh' % (k, mi))
                P = read(at['POSITION'], 3); P2 = P @ R.T + H[:3, 3]; write(at['POSITION'], 3, P2)
                a = g['accessors'][at['POSITION']]
                a['min'] = [float(x) for x in P2.min(0).astype(np.float32)]; a['max'] = [float(x) for x in P2.max(0).astype(np.float32)]
                if 'NORMAL' in at:
                    N = read(at['NORMAL'], 3) @ Nm.T; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
                    write(at['NORMAL'], 3, N)
                if 'TANGENT' in at:
                    T = read(at['TANGENT'], 4); t = T[:, :3] @ R.T; t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
                    T[:, :3] = t; write(at['TANGENT'], 4, T)
                done.append((g['meshes'][mi].get('name'), pi, len(P)))
        new = np.stack([b @ Hi for b in ibm]).transpose(0, 2, 1).reshape(-1, 16)
        write(s['inverseBindMatrices'], 16, new)
        rep[s.get('name')] = {'H_T': [round(float(x), 4) for x in H[:3, 3]], 'prims': done}
    os.makedirs(ddir, exist_ok=True)
    json.dump(g, open(dst_gltf, 'w', encoding='utf-8'), separators=(',', ':'))
    open(os.path.join(ddir, uri), 'wb').write(bytes(buf))
    return rep


if __name__ == '__main__':
    print(json.dumps(fix(sys.argv[1], sys.argv[2]), indent=1))
