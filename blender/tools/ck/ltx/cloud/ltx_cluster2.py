# LTX: cluster lettering faces into labels (per object, per plane): glyph components (shared vertices) merged when their 2D boxes are
# closer than GAP.  Library + quick report.
import json, numpy as np
GAP = 0.0012
MAXDIM = 0.050                     # a label group never grows past 50 mm (atlas tiles stay small)
def load(npz):
    d = np.load(npz); j = json.load(open(npz + '.json')); return d['V'], d['F'], d['FO'], d['FM'], j
def frame_for(normal, ref=np.array([1.0, 0.0, 0.0])):
    n = normal / np.linalg.norm(normal); u = ref - n * (ref @ n)
    if np.linalg.norm(u) < 1e-6: u = np.array([0.0, 1.0, 0.0]) - n * n[1]
    u /= np.linalg.norm(u); v = np.cross(n, u); return u, v, n
def clusters(V, F, FO, FM, gap=GAP):
    out = []
    for k, mk in sorted({(int(a), str(b)) for a, b in zip(FO, FM)}):      # v2: per object AND material (mixed-colour labels kept apart)
        idx = np.where((FO == k) & (FM == mk))[0]; par = {}
        def find(a):
            while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
            return a
        def uni(a, b): par[find(a)] = find(b)
        # components by shared vertex
        vfirst = {}
        for fi in idx:
            q = F[fi][F[fi] >= 0]
            for v in q:
                if v in vfirst: uni(fi, vfirst[v])
                else: vfirst[v] = fi
        comps = {}
        for fi in idx: comps.setdefault(find(fi), []).append(fi)
        comps = list(comps.values())
        # plane per component
        info = []
        for c in comps:
            q = np.unique(np.concatenate([F[f][F[f] >= 0] for f in c])); P = V[q]
            nn = np.zeros(3)
            for f in c:
                p = V[F[f][F[f] >= 0]]; nn += np.cross(p[1] - p[0], p[2] - p[0])
            if np.linalg.norm(nn) < 1e-14: nn = np.array([0.0, 0.0, 1e-14])     # degenerate slivers only: any plane, merged below
            n = nn / np.linalg.norm(nn); u, v, n = frame_for(n)
            d = float(P.mean(0) @ n); x, y = P @ u, P @ v
            info.append(dict(faces=c, n=n, d=d, box=[x.min(), x.max(), y.min(), y.max()]))
        # merge components on the same plane with close boxes
        m = list(range(len(info))); gb = {i: list(info[i]['box']) for i in range(len(info))}     # group boxes (merged size capped)
        def f2(a):
            while m[a] != a: m[a] = m[m[a]]; a = m[a]
            return a
        for i in range(len(info)):
            for j in range(i + 1, len(info)):
                A, B = info[i], info[j]
                if A['n'] @ B['n'] < 0.999 or abs(A['d'] - B['d']) > 0.0002: continue
                gx = max(B['box'][0] - A['box'][1], A['box'][0] - B['box'][1], 0); gy = max(B['box'][2] - A['box'][3], A['box'][2] - B['box'][3], 0)
                if max(gx, gy) >= gap: continue
                a, b = f2(i), f2(j)
                if a == b: continue
                u = [min(gb[a][0], gb[b][0]), max(gb[a][1], gb[b][1]), min(gb[a][2], gb[b][2]), max(gb[a][3], gb[b][3])]
                if max(u[1] - u[0], u[3] - u[2]) > MAXDIM: continue
                m[a] = b; gb[b] = u
        groups = {}
        for i in range(len(info)): groups.setdefault(f2(i), []).append(i)
        for g in groups.values():
            faces = sum((info[i]['faces'] for i in g), []); bx = np.array([info[i]['box'] for i in g])
            out.append(dict(obj=int(k), faces=faces, n=info[g[0]]['n'], d=info[g[0]]['d'], mat=str(FM[faces[0]]),
                            box=[bx[:, 0].min(), bx[:, 1].max(), bx[:, 2].min(), bx[:, 3].max()], ncomp=len(g)))
    return out
if __name__ == '__main__':
    import sys
    V, F, FO, FM, j = load(sys.argv[1]); cl = clusters(V, F, FO, FM)
    print('clusters', len(cl))
    tot = 0
    for c in sorted(cl, key=lambda c: (c['obj'], -c['box'][3])):
        w = (c['box'][1] - c['box'][0]) * 1000; h = (c['box'][3] - c['box'][2]) * 1000; tot += (w + 0.6) * (h + 0.6)
        print('%-22s %-12s faces %4d comps %3d  %6.1f x %5.1f mm  at (%.1f, %.1f) z %.2f' % (j['objects'][c['obj']]['name'][:22], c['mat'], len(c['faces']), c['ncomp'], w, h, (c['box'][0]) * 1000, c['box'][2] * 1000, c['d'] * 1000))
    print('total area mm2', round(tot), '-> px at 20/mm', round(tot * 400))
