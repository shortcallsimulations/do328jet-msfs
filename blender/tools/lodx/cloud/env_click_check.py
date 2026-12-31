# v1.67 walkaround check: (a) every WALK_ click mesh vs the envelope (vertices INSIDE an envelope part = the invisible collision surface
# is in front of the clickable from outside -> may block the click); (b) how far the envelope sticks OUT of the skin (signed distance of
# envelope vertices to the nearest skin point along that point's normal; + = outside).
import sys, json, numpy as np, re
sys.path.insert(0, '/home/claude/do328/lodx'); sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
from dump_scene import skinned
from scipy.spatial import cKDTree


def winding(P, V, F, chunk=300):
    """generalized winding number of points P wrt closed mesh (V, F); ~1 inside, ~0 outside"""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; w = np.zeros(len(P))
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk, None, :]; a, b, c = A[None] - p, B[None] - p, C[None] - p
        la, lb, lc = np.linalg.norm(a, axis=2), np.linalg.norm(b, axis=2), np.linalg.norm(c, axis=2)
        det = np.einsum('ijk,ijk->ij', a, np.cross(b, c))
        den = la * lb * lc + np.einsum('ijk,ijk->ij', a, b) * lc + np.einsum('ijk,ijk->ij', b, c) * la + np.einsum('ijk,ijk->ij', c, a) * lb
        w[s:s + chunk] = (2 * np.arctan2(det, den)).sum(1) / (4 * np.pi)
    return w


def load_env(npz):
    z = np.load(npz); names = sorted(set(k[:-2] for k in z.files))
    return {n: (z[n + '_V'].astype(float), z[n + '_F']) for n in names}


def node_points(g, want):
    out = {}
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        nm = g.j['nodes'][ni].get('name', '')
        if nm in want:
            if 'skin' in g.j['nodes'][ni]: Pw = skinned(g, ni, pi, Pl)
            u = np.unique(I); out.setdefault(nm, []).append(np.c_[Pw[u], Nw[u]])
    return {k: np.concatenate(v) for k, v in out.items()}


def skin(g):
    P, N = [], []
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        name = g.j['materials'][mi]['name'] if mi is not None and mi >= 0 else ''
        if any(t in name for t in ('TEX_FUSELAGE', 'TEX_WINGS', 'TEX_TAIL', 'TEX_NACELLES')):
            if 'skin' in g.j['nodes'][ni]: Pw = skinned(g, ni, pi, Pl)
            u = np.unique(I); P.append(Pw[u]); N.append(Nw[u])
    return np.concatenate(P), np.concatenate(N)


if __name__ == '__main__':
    gl, npz, xml = sys.argv[1], sys.argv[2], sys.argv[3]
    env = load_env(npz); g = Gltf(gl)
    walk = re.findall(r'<Component ID="WALK_[^"]+" Node="([^"]+)">', open(xml, encoding='utf-8').read())
    pts = node_points(g, set(walk)); res = {'click': {}, 'protrude': {}}
    for nm in walk:
        P = pts.get(nm)
        if P is None: res['click'][nm] = 'no mesh'; continue
        Pn = P[:, 3:]; P = P[:, :3]
        ax = np.array([0.0, 0.05, 0.0]); mu = P.mean(0)
        for kk in ('NAC_L', 'NAC_R'):
            V_ = env[kk][0]; lo_, hi_ = V_.min(0) - 0.1, V_.max(0) + 0.1
            if (mu > lo_).all() and (mu < hi_).all(): ax = np.array([(lo_[0] + hi_[0]) / 2, (lo_[1] + hi_[1]) / 2, 0.0])
        rad = P - ax; rad[:, 2] = 0; out_f = np.einsum('ij,ij->i', rad, Pn) / np.maximum(np.linalg.norm(rad, axis=1), 1e-9) > 0.3
        P = P[out_f]
        if len(P) > 600: P = P[np.random.default_rng(0).choice(len(P), 600, replace=False)]
        ins = np.zeros(len(P), bool)
        for k, (V, F) in env.items(): ins |= winding(P, V, F) > 0.5
        res['click'][nm] = dict(n=len(P), inside=int(ins.sum()), frac=round(float(ins.mean()), 3))
    SP, SN = skin(g); T = cKDTree(SP)
    for k, (V, F) in env.items():
        d, i = T.query(V, k=8); sd = np.einsum('ijk,ijk->ij', V[:, None, :] - SP[i], SN[i])
        s = np.median(sd, axis=1)   # robust signed offset (+ outside)
        res['protrude'][k] = dict(n=len(V), out_gt1cm=int((s > 0.01).sum()), out_gt3cm=int((s > 0.03).sum()), out_gt6cm=int((s > 0.06).sum()),
                                  max=round(float(s.max()), 3), p95=round(float(np.percentile(s, 95)), 3))
    json.dump(res, open(sys.argv[4], 'w'), indent=1)
    for k, v in res['click'].items(): print('click', k, v)
    for k, v in res['protrude'].items(): print('env', k, v)
