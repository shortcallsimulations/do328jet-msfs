# DO328JET walkaround envelope r3 (2026-11-14).  r2 (add_collision.py) took the convex hull of every skin POINT in a 30 cm slab and put
# it at the slab centre: where the body tapers (nose, tail cone, fin) the slab's widest end stuck out of the skin by up to ~10 cm, and the
# hull bridged concave corners.  r3 builds each station from the EXACT cross-section (skin triangles cut by the station plane) and, along
# k rays from the section centre, takes the farthest skin hit (so concave corners are followed, not bridged), then moves it inside by the
# inset.  Closer stations (FUS 15 cm).  Clickable meshes (the WALK_ nodes) are kept clear: no ring point may lie within 'clear' of a
# clickable point near that station on the same ray, so the invisible collision surface can never sit in front of a door / panel.
#   python3 add_collision_r3.py <deployed exterior dir> <lod dir> <out dir> <Exterior.xml with the WALK_ components>
import json, os, re, sys
import numpy as np
sys.path.insert(0, '/home/claude/do328/msfs/lod'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf
from dump_scene import skinned
from add_collision import add_to

SETS = (('FUS', 'TEX_FUSELAGE'), ('WING', 'TEX_WINGS'), ('TAIL', 'TEX_TAIL'), ('NAC', 'TEX_NACELLES'))


def load(path, walk):
    g = Gltf(path); tris = {k: [] for k, _ in SETS}; clicks = []
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        name = g.j['materials'][mi]['name'] if mi is not None and mi >= 0 else ''
        node = g.j['nodes'][ni].get('name', '')
        if 'skin' in g.j['nodes'][ni]: Pw = skinned(g, ni, pi, Pl)
        if node in walk: u = np.unique(I); clicks.append(np.c_[Pw[u], Nw[u]])
        for key, tag in SETS:
            if tag in name: tris[key].append(Pw[I.reshape(-1, 3)])
    return {k: np.concatenate(v) for k, v in tris.items() if v}, (np.concatenate(clicks) if clicks else np.zeros((0, 6)))


def section(T, axis, u):
    """segments (s,2,2) where the plane axis=u cuts the triangles T (m,3,3); 2D coords = the other two axes"""
    other = [i for i in range(3) if i != axis]
    lo, hi = T[:, :, axis].min(1), T[:, :, axis].max(1); T = T[(lo < u) & (hi > u)]
    if not len(T): return np.zeros((0, 2, 2))
    d = T[:, :, axis] - u; pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        di, dj = d[:, i], d[:, j]; cross = di * dj < 0
        t = np.where(cross, di / np.where(cross, di - dj, 1), 0)
        p = T[:, i] + (T[:, j] - T[:, i]) * t[:, None]
        pts.append((p[:, other], cross))
    P = np.stack([p for p, _ in pts], 1); C = np.stack([c for _, c in pts], 1)   # (m,3,2), (m,3)
    ok = C.sum(1) == 2
    seg = np.array([P[r][C[r]] for r in np.nonzero(ok)[0]]) if ok.any() else np.zeros((0, 2, 2))
    return seg


def ray_ring(seg, c, k, inset, keep=None, clear=0.015, keep_deg=4.0, shell_d=0.08, keepin=None):
    """farthest hit along k rays from c on the segments, moved inward by inset; keep = 2D clickable points: r <= their radius - clear"""
    ang = np.linspace(0, 2 * np.pi, k, endpoint=False); D = np.c_[np.cos(ang), np.sin(ang)]
    A, B = seg[:, 0] - c, seg[:, 1] - c; E = B - A; r = np.full(k, np.nan)
    for i, d in enumerate(D):
        den = d[0] * (-E[:, 1]) - d[1] * (-E[:, 0]); okd = np.abs(den) > 1e-12
        t = np.where(okd, (A[:, 0] * (-E[:, 1]) - A[:, 1] * (-E[:, 0])) / np.where(okd, den, 1), -1)
        s = np.where(okd, (d[0] * A[:, 1] - d[1] * A[:, 0]) / np.where(okd, den, 1), -1)
        hit = okd & (t > 0) & (s >= -1e-9) & (s <= 1 + 1e-9)
        if hit.any(): r[i] = t[hit].max()
    if np.isnan(r).all(): return None
    idx = np.arange(k); good = ~np.isnan(r)
    r = np.interp(idx, idx[good], r[good], period=k)
    rr = np.maximum(r - inset, 0.5 * r)
    nclip = 0
    if keep is not None and len(keep):
        q = keep - c; qa = np.arctan2(q[:, 1], q[:, 0]); qr = np.linalg.norm(q, axis=1)
        near = np.rint(((qa % (2 * np.pi)) / (2 * np.pi)) * k).astype(int) % k
        shell = qr > r[near] - shell_d          # only the clickable's OUTER shell (doors' inner structure, e.g. airstairs, ignored)
        qa, qr = qa[shell], qr[shell]
        for i, a in enumerate(ang):
            da = np.abs((qa - a + np.pi) % (2 * np.pi) - np.pi); m = da < np.radians(keep_deg)
            if m.any():
                lim = qr[m].min() - clear
                if lim < rr[i]: rr[i] = max(lim, 0.3 * r[i]); nclip += 1
    if keepin is not None and len(keepin):   # interior click spots must stay INSIDE (camera side) - wins over the exterior keep-out
        q = keepin - c; qa = np.arctan2(q[:, 1], q[:, 0]); qr = np.linalg.norm(q, axis=1)
        for i, a in enumerate(ang):
            da = np.abs((qa - a + np.pi) % (2 * np.pi) - np.pi); m = da < np.radians(keep_deg)
            if m.any():
                need = min(qr[m].max() + 0.01, r[i] + 0.02)
                if need > rr[i]: rr[i] = need; nclip += 1000
    return c + D * rr[:, None], nclip


def loft_exact(T, axis, u0, u1, n, k, inset, center=None, keep=None, clear=0.015, keepin=None):
    other = [i for i in range(3) if i != axis]; us = np.linspace(u0, u1, n + 1); rings = []; clips = 0; du = us[1] - us[0]
    for u in us:
        seg = section(T, axis, u)
        if len(seg) < 6: continue
        pts = seg.reshape(-1, 2); c = 0.5 * (pts.min(0) + pts.max(0)) if center is None else center(u, pts)
        kp = None
        if keep is not None and len(keep):
            m = np.abs(keep[:, axis] - u) < 1.05 * du; q = keep[m]
            if len(q):
                rad = q[:, other] - c; nrm = q[:, [3 + other[0], 3 + other[1]]]
                cosang = np.einsum('ij,ij->i', rad, nrm) / np.maximum(np.linalg.norm(rad, axis=1) * np.linalg.norm(nrm, axis=1), 1e-9)
                kp = q[cosang > 0.3][:, other]
        ki = None
        if keepin is not None and len(keepin):   # only the camera-side faces of interior click spots (normal towards the axis)
            q = keepin[np.abs(keepin[:, axis] - u) < 1.05 * du]
            if len(q):
                rad = q[:, other] - c; nrm = q[:, [3 + other[0], 3 + other[1]]]
                cosang = np.einsum('ij,ij->i', rad, nrm) / np.maximum(np.linalg.norm(rad, axis=1) * np.linalg.norm(nrm, axis=1), 1e-9)
                ki = q[cosang < -0.3][:, other]
        out = ray_ring(seg, c, k, inset, kp, clear, keepin=ki)
        if out is None: continue
        r2, nc = out; clips += nc
        v = np.zeros((k, 3)); v[:, other[0]] = r2[:, 0]; v[:, other[1]] = r2[:, 1]; v[:, axis] = u; rings.append(v)
    V = np.concatenate(rings); F = []; m = len(rings)
    for r in range(m - 1):
        for i in range(k):
            a, b = r * k + i, r * k + (i + 1) % k; c_, d = a + k, b + k
            F += [(a, c_, b), (b, c_, d)]
    c0 = len(V); c1 = c0 + 1; V = np.vstack([V, rings[0].mean(0), rings[-1].mean(0)])
    for i in range(k):
        F.append((c0, (i + 1) % k, i)); F.append((c1, (m - 1) * k + i, (m - 1) * k + (i + 1) % k))
    F = np.array(F)
    vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6
    if vol < 0: F = F[:, ::-1]
    return V, F, clips


def interior_clicks(path):
    if not path: return None
    g = Gltf(path); mats = g.j['materials']; P = []
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        if mi is not None and 'ASOBO_tags' in mats[mi].get('extensions', {}): u = np.unique(I); P.append(np.c_[Pw[u], Nw[u]])
    return np.concatenate(P)


def envelope_r3(path, walk, interior=None):
    T, K = load(path, walk); KI = interior_clicks(interior); parts = {}; info = {}
    c = T['FUS'].mean(1); F_ = T['FUS'][np.abs(c[:, 0]) < 1.75]; z = F_[:, :, 2]
    V, Fc, n = loft_exact(F_, 2, z.min() + 0.01, z.max() - 0.01, 140, 64, 0.025, keep=K, keepin=KI); parts['FUS'] = (V, Fc); info['FUS'] = n
    W = T['WING']; cw = W.mean(1)
    for side, sg in (('WING_L', 1), ('WING_R', -1)):
        S = W[sg * cw[:, 0] > 1.05].copy(); S[:, :, 0] *= sg; Kc = K.copy(); Kc[:, 0] *= sg; Kc[:, 3] *= sg
        V, Fc, n = loft_exact(S, 0, 1.1, S[:, :, 0].max() - 0.01, 48, 24, 0.012, keep=Kc[Kc[:, 0] > 1.0])
        V[:, 0] *= sg
        if sg < 0: Fc = Fc[:, ::-1]
        parts[side] = (V, Fc); info[side] = n
    Tt = T['TAIL']; ct = Tt.mean(1); ht = Tt[np.abs(ct[:, 0]) > 0.6]; y0, y1 = ht[:, :, 1].min() - 0.05, ht[:, :, 1].max() + 0.05
    H = Tt[(ct[:, 1] >= y0) & (ct[:, 1] <= y1)]
    V, Fc, n = loft_exact(H, 0, H[:, :, 0].min() + 0.01, H[:, :, 0].max() - 0.01, 40, 20, 0.01); parts['HT'] = (V, Fc); info['HT'] = n
    Fn = Tt[(np.abs(ct[:, 0]) < 0.6) & (ct[:, 1] > 1.55) & (ct[:, 1] < y0 + 0.02)]
    V, Fc, n = loft_exact(Fn, 1, Fn[:, :, 1].min() + 0.01, Fn[:, :, 1].max() - 0.01, 30, 20, 0.01); parts['FIN'] = (V, Fc); info['FIN'] = n
    N = T['NAC']; cn = N.mean(1)
    for side, sg in (('NAC_L', 1), ('NAC_R', -1)):
        S = N[np.sign(cn[:, 0]) == sg]; z = S[:, :, 2]
        V, Fc, n = loft_exact(S, 2, z.min() + 0.01, z.max() - 0.01, 40, 32, 0.02, keep=K); parts[side] = (V, Fc); info[side] = n
    return parts, info


if __name__ == '__main__':
    src, lodd, outd, xml = sys.argv[1:5]; os.makedirs(outd, exist_ok=True); interior = sys.argv[5] if len(sys.argv) > 5 else None
    walk = set(re.findall(r'<Component ID="WALK_[^"]+" Node="([^"]+)">', open(xml, encoding='utf-8').read()))
    parts, info = envelope_r3(os.path.join(src, 'DO328JET_Exterior.gltf'), walk, interior)
    rep = {k: dict(verts=len(V), tris=len(F), clipped_rays=info[k], bbox=[V.min(0).round(3).tolist(), V.max(0).round(3).tolist()]) for k, (V, F) in parts.items()}
    np.savez(os.path.join(outd, 'envelope.npz'), **{k + '_V': V for k, (V, F) in parts.items()}, **{k + '_F': F for k, (V, F) in parts.items()})
    json.dump(rep, open(os.path.join(outd, 'envelope_report.json'), 'w'), indent=1)
    for k, v in rep.items(): print(k, v)
    if lodd != '-':
        add_to(os.path.join(src, 'DO328JET_Exterior.gltf'), os.path.join(outd, 'DO328JET_Exterior.gltf'), parts)
        for f in sorted(os.listdir(lodd)):
            if f.startswith('DO328JET_Exterior_LOD') and f.endswith('.gltf'):
                add_to(os.path.join(lodd, f), os.path.join(outd, f), parts)
