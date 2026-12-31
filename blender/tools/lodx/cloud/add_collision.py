# DO328JET walkaround (2026-11-13; the author: "not being able to pass through the body of the plane").  MSFS 2024: the walkaround avatar
# collides with geometry whose material has the Collision flag (invisible material + ASOBO_tags Collision, the same material our click
# spots use).  The SDK's airframe "envelope" mesh: one simple closed mesh that loosely follows the aircraft, in EVERY LOD.
# This builds the envelope from the deployed exterior (LOD00) and adds it to LOD00 and every LODxx file:
#   fuselage (FUSELAGE set) lofted along STA, wing (WINGS set) along the span, fin + T-tail (TAIL set), each nacelle (NACELLES set) along
#   STA.  Each section = the 2D convex hull of that slab's skin points, resampled by angle and moved INSIDE the skin (inset), so exterior
#   click spots on the skin (door handles, panels) stay in front of it and the cockpit / cabin (deep inside) never meets it.
#   No gear: a hull round the wheels would touch the ground.
# python3 add_collision.py <deployed exterior dir> <lod dir (LODxx files, edited in place copies)> <out dir>
import copy, json, os, sys
import numpy as np
from scipy.spatial import ConvexHull
sys.path.insert(0, '/home/claude/do328/msfs/lod'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_io import Gltf
from dump_scene import skinned
from lodx import Src, Out, CT

COL_MAT = {'name': 'MX_Collision_Envelope', 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 1},
           'extensions': {'ASOBO_material_invisible': {}, 'ASOBO_tags': {'tags': ['Collision']}}}


def ring(pts2, k, inset):
    """convex hull of 2D points -> k points on rays from the hull centroid, moved inward by inset"""
    h = ConvexHull(pts2); poly = pts2[h.vertices]; c = poly.mean(0); out = []
    for a in np.linspace(0, 2 * np.pi, k, endpoint=False):
        d = np.array([np.cos(a), np.sin(a)]); best = None
        for i in range(len(poly)):
            p0, p1 = poly[i] - c, poly[(i + 1) % len(poly)] - c; e = p1 - p0
            den = d[0] * (-e[1]) - d[1] * (-e[0])
            if abs(den) < 1e-12: continue
            t = (p0[0] * (-e[1]) - p0[1] * (-e[0])) / den; u = (d[0] * p0[1] - d[1] * p0[0]) / den
            if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t < best): best = t
        r = best if best is not None else 0.0
        out.append(c + d * max(r - inset, 0.5 * r))
    return np.array(out)


def loft(P, axis, u0, u1, n, k, inset, min_pts=12):
    """P (m,3) points; slabs along 'axis' (0/1/2) -> closed tube (V, F)"""
    other = [i for i in range(3) if i != axis]; edges = np.linspace(u0, u1, n + 1); rings = []
    for s in range(n):
        sel = (P[:, axis] >= edges[s]) & (P[:, axis] < edges[s + 1])
        if sel.sum() < min_pts: continue
        q = P[sel][:, other]
        try: r2 = ring(q, k, inset)
        except Exception: continue
        v = np.zeros((k, 3)); v[:, other[0]] = r2[:, 0]; v[:, other[1]] = r2[:, 1]; v[:, axis] = 0.5 * (edges[s] + edges[s + 1])
        rings.append(v)
    V = np.concatenate(rings); F = []; m = len(rings)
    for r in range(m - 1):
        for i in range(k):
            a, b = r * k + i, r * k + (i + 1) % k; c, d = a + k, b + k
            F += [(a, c, b), (b, c, d)]
    c0 = len(V); c1 = c0 + 1; V = np.vstack([V, rings[0].mean(0), rings[-1].mean(0)])
    for i in range(k):
        F.append((c0, (i + 1) % k, i)); F.append((c1, (m - 1) * k + i, (m - 1) * k + (i + 1) % k))
    F = np.array(F)
    vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6
    if vol < 0: F = F[:, ::-1]
    return V, F


def skin_points(path):
    g = Gltf(path); groups = {'FUS': [], 'WING': [], 'TAIL': [], 'NAC': []}
    for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
        name = g.j['materials'][mi]['name'] if mi is not None and mi >= 0 else ''
        if 'skin' in g.j['nodes'][ni]: Pw = skinned(g, ni, pi, Pl)
        for key, tag in (('FUS', 'TEX_FUSELAGE'), ('WING', 'TEX_WINGS'), ('TAIL', 'TEX_TAIL'), ('NAC', 'TEX_NACELLES')):
            if tag in name: groups[key].append(Pw[np.unique(I)])
    return {k: np.concatenate(v) for k, v in groups.items() if v}


def envelope(path):
    G = skin_points(path); parts = {}
    F = G['FUS']; F = F[np.abs(F[:, 0]) < 1.75]                      # FUSELAGE-set parts away from the body (RH wing refuel door) out
    parts['FUS'] = loft(F, 2, F[:, 2].min() + 0.02, F[:, 2].max() - 0.02, 70, 24, 0.025)
    W = G['WING']
    for side, sg in (('WING_L', 1), ('WING_R', -1)):              # from the fuselage side outward (the body tube covers the root)
        S = W[sg * W[:, 0] > 1.1]; u = sg * S[:, 0]
        V, Fc = loft(np.c_[u, S[:, 1], S[:, 2]], 0, 1.1, u.max() - 0.02, 40, 16, 0.012); V[:, 0] *= sg
        if sg < 0: Fc = Fc[:, ::-1]
        parts[side] = (V, Fc)
    T = G['TAIL']; ht = T[np.abs(T[:, 0]) > 0.6]; y0, y1 = ht[:, 1].min() - 0.05, ht[:, 1].max() + 0.05
    H = T[(T[:, 1] >= y0) & (T[:, 1] <= y1)]; parts['HT'] = loft(H, 0, H[:, 0].min() + 0.02, H[:, 0].max() - 0.02, 32, 16, 0.01)
    Fn = T[(np.abs(T[:, 0]) < 0.6) & (T[:, 1] > 1.55) & (T[:, 1] < y0 + 0.02)]   # fin above the fuselage crown only
    parts['FIN'] = loft(Fn, 1, Fn[:, 1].min(), Fn[:, 1].max(), 24, 16, 0.01)
    N = G['NAC']
    for side, sg in (('NAC_L', 1), ('NAC_R', -1)):
        S = N[np.sign(N[:, 0]) == sg]; parts[side] = loft(S, 2, S[:, 2].min() + 0.02, S[:, 2].max() - 0.02, 24, 18, 0.02)
    return parts


def add_to(src_gltf, out_gltf, parts):
    S = Src(src_gltf); j = copy.deepcopy(S.j); O = Out()
    # copy every existing accessor (identity order), then append the envelope
    for ai in range(len(S.j['accessors'])):
        arr, a = S.raw(ai); O.add(arr, a)
    for k, a in enumerate(S.j['accessors']):
        tgt = S.j['bufferViews'][a['bufferView']].get('target')
        if tgt: O.bvs[O.accs[k]['bufferView']]['target'] = tgt
    j['materials'].append(copy.deepcopy(COL_MAT)); mi = len(j['materials']) - 1
    for name, (V, F) in parts.items():
        V = V.astype(np.float32); Nn = np.zeros_like(V)
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        for c in range(3): np.add.at(Nn, F[:, c], fn)
        Nn /= np.maximum(np.linalg.norm(Nn, axis=1, keepdims=True), 1e-9)
        pa = O.add(V, None, 'VEC3', target=34962, minmax=True); na = O.add(Nn.astype(np.float32), None, 'VEC3', target=34962)
        ia = O.add(F.astype(np.uint16).ravel(), None, 'SCALAR', target=34963)
        j['meshes'].append({'name': 'COLLISION_ENV_' + name, 'primitives': [{'attributes': {'POSITION': pa, 'NORMAL': na}, 'indices': ia, 'material': mi}]})
        j['nodes'].append({'name': 'COLLISION_ENV_' + name, 'mesh': len(j['meshes']) - 1})
        j['scenes'][j.get('scene', 0)]['nodes'].append(len(j['nodes']) - 1)
    for e in ('ASOBO_material_invisible', 'ASOBO_tags'):
        if e not in j.get('extensionsUsed', []): j.setdefault('extensionsUsed', []).append(e)
    O.write(j, out_gltf)


if __name__ == '__main__':
    src, lodd, outd = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(outd, exist_ok=True)
    parts = envelope(os.path.join(src, 'DO328JET_Exterior.gltf'))
    rep = {k: dict(verts=len(V), tris=len(F), bbox=[V.min(0).round(3).tolist(), V.max(0).round(3).tolist()]) for k, (V, F) in parts.items()}
    np.savez(os.path.join(outd, 'envelope.npz'), **{k + '_V': V for k, (V, F) in parts.items()}, **{k + '_F': F for k, (V, F) in parts.items()})
    add_to(os.path.join(src, 'DO328JET_Exterior.gltf'), os.path.join(outd, 'DO328JET_Exterior.gltf'), parts)
    for f in sorted(os.listdir(lodd)):
        if f.startswith('DO328JET_Exterior_LOD') and f.endswith('.gltf'):
            add_to(os.path.join(lodd, f), os.path.join(outd, f), parts)
    json.dump(rep, open(os.path.join(outd, 'envelope_report.json'), 'w'), indent=1)
    for k, v in rep.items(): print(k, v)
