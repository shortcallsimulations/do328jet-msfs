# v1.11 de-ice boots: true-scale sections through the exported boots, deflated vs inflated (each group at 100), with the wing / tail
# skin for context.  numpy + matplotlib, reads the export only.
#   python3 boot_sections.py <gltf> <out.png> <out.json>
import json, sys, os
import numpy as np
GL, PNG, OJ = sys.argv[1], sys.argv[2], sys.argv[3]
sys.argv = [sys.argv[0], GL, '/dev/null']
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boot_verify.py')
exec(open(__file__).read().split("R = {'verts'")[0])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
# boot triangles (global vertex index into P) in the same order as P was stacked
T = []; off = 0
for ni in bn:
    for p in g['meshes'][N[ni]['mesh']]['primitives']:
        n = len(acc(p['attributes']['POSITION'])); I = acc(p['indices']).reshape(-1, 3).astype(int) + off; T.append(I); off += n
T = np.vstack(T)
def node_tris(name):
    ni = [i for i, n in enumerate(N) if n.get('name') == name][0]; out = []
    M = trs(N[ni]) if 'skin' not in N[ni] else np.eye(4)
    for p in g['meshes'][N[ni]['mesh']]['primitives']:
        V = acc(p['attributes']['POSITION']).astype(np.float64); V = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]
        out.append(V[acc(p['indices']).reshape(-1, 3).astype(int)])
    return np.vstack(out)
SKIN = {'wing': node_tris('wing_00'), 'tail': node_tris('empennage_00')}
def slice_tris(TR, ax, c):
    """TR (n,3,3) triangles -> list of 2-point segments where plane coord[ax] == c"""
    d = TR[:, :, ax] - c; s = np.sign(d); m = (s.max(1) > 0) & (s.min(1) < 0); TR, d = TR[m], d[m]; segs = []
    for t, dd in zip(TR, d):
        pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (dd[i] > 0) != (dd[j] > 0):
                u = dd[i] / (dd[i] - dd[j]); pts.append(t[i] + u * (t[j] - t[i]))
        if len(pts) == 2: segs.append(pts)
    return np.array(segs).reshape(-1, 2, 3)
def to2d(S, fin):     # -> (STA, WL) for wing / stab sections, (STA, BL) for fin sections
    sta = 9.887 - S[..., 2]
    return np.stack([sta, S[..., 0] if fin else S[..., 1] + 2.50], -1)
CUTS = [('Outer wing (group 1, OSW)  BL 8.00', 'WL5', 0, 8.00, 1, 'wing'), ('Middle wing (group 4, MSW)  BL 5.40', 'WL4', 0, 5.40, 4, 'wing'),
        ('Inner wing (group 5, ISW)  BL 2.10', 'WL1', 0, 2.10, 5, 'wing'), ('LH stab inner (group 2, OSS)  BL 1.00', 'HLI', 0, 1.00, 2, 'tail'),
        ('LH stab outer (group 3, ISS)  BL 2.60', 'HLO', 0, 2.60, 3, 'tail'), ('Fin upper (group 2, OSS)  WL 6.50', 'FU', 1, 6.50 - 2.50, 2, 'tail'),
        ('Fin lower (group 3, ISS)  WL 5.60', 'FL', 1, 5.60 - 2.50, 3, 'tail')]
Qg = {gi: lbs(mats({'wing_flex_l': 50, 'wing_flex_r': 50, 'boot_%d' % gi: 100})) for gi in range(1, 6)}
fig, axs = plt.subplots(2, 4, figsize=(20, 10.5)); axs = axs.ravel(); R = {}
for k, (title, pc, ax, c, gi, sk) in enumerate(CUTS):
    a_ = axs[k]; fin = pc.startswith('F')
    tm = np.all(lab[T] == pc, axis=1)                       # triangles of this piece
    S0 = slice_tris(P[T[tm]], ax, c); S1 = slice_tris(Qg[gi][T[tm]], ax, c); SS = slice_tris(SKIN[sk], ax, c)
    if len(S0) == 0: a_.set_title(title + ' - no cut'); continue
    A0 = to2d(S0, fin); A1 = to2d(S1, fin); AS = to2d(SS, fin)
    nose = A0[..., 0].min(); lo = nose - 0.04; hi = nose + 0.36
    if len(AS):
        keep = (AS[..., 0].min(1) < hi + 0.1)
        for s in AS[keep]: a_.plot(s[:, 0], s[:, 1], color='#9aa0a6', lw=0.8)
    for s in A0: a_.plot(s[:, 0], s[:, 1], color='#202124', lw=1.6)
    for s in A1: a_.plot(s[:, 0], s[:, 1], color='#1a73e8', lw=1.6)
    cy = np.median(A0[..., 1]); a_.set_xlim(lo, hi); a_.set_ylim(cy - 0.20, cy + 0.20); a_.set_aspect('equal')
    a_.set_title(title, fontsize=11); a_.grid(alpha=0.25); a_.set_xlabel('STA (m)'); a_.set_ylabel('BL (m)' if fin else 'WL (m)')
    # numbers: forward growth of the nose and thickness growth at 5 cm aft of the nose
    n0 = A0[..., 0].min(); n1 = A1[..., 0].min()
    def thick(A, x):
        ys = []
        for s in A:
            if (s[0, 0] - x) * (s[1, 0] - x) <= 0 and s[0, 0] != s[1, 0]:
                u = (x - s[0, 0]) / (s[1, 0] - s[0, 0]); ys.append(s[0, 1] + u * (s[1, 1] - s[0, 1]))
        return (max(ys) - min(ys)) if len(ys) >= 2 else float('nan')
    t0 = thick(A0, n0 + 0.05); t1 = thick(A1, n0 + 0.05)
    R[pc] = {'nose_forward_mm': round((n0 - n1) * 1000, 1), 'thickness_5cm_mm': [round(t0 * 1000, 1), round(t1 * 1000, 1)]}
    a_.text(0.02, 0.03, 'nose +%.1f mm forward\nthickness 5 cm aft of the nose %.0f -> %.0f mm' % ((n0 - n1) * 1000, t0 * 1000, t1 * 1000),
            transform=a_.transAxes, fontsize=9.5, va='bottom', bbox=dict(fc='white', ec='#dadce0'))
a_ = axs[7]; a_.axis('off'); a_.set_xlim(0, 1); a_.set_ylim(0, 1)
a_.plot([0.05, 0.2], [0.80, 0.80], color='#202124', lw=1.6); a_.text(0.24, 0.80, 'boot deflated (as modelled)', va='center', fontsize=12)
a_.plot([0.05, 0.2], [0.68, 0.68], color='#1a73e8', lw=1.6); a_.text(0.24, 0.68, 'boot inflated (its group at 100)', va='center', fontsize=12)
a_.plot([0.05, 0.2], [0.56, 0.56], color='#9aa0a6', lw=0.8); a_.text(0.24, 0.56, 'wing / tail skin (context)', va='center', fontsize=12)
a_.text(0.05, 0.38, 'True scale, sections through the v1.11 test export.\nNose 7 mm forward, surface at the boot\'s half\nchord 7 mm out, fading to nothing within 5 cm\nof the bonded edges.  Driven by L:DO328_ICE_STEP.', fontsize=11, va='top')
fig.suptitle('DO328JET v1.11 de-ice boots - sections deflated vs inflated', fontsize=15)
fig.tight_layout(rect=(0, 0, 1, 0.96)); fig.savefig(PNG, dpi=90)
json.dump(R, open(OJ, 'w'), indent=1); print(json.dumps(R, indent=1))
