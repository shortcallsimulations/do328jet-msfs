# v1.11 (2026-10-24, plan step 2c): DE-ICER BOOT INFLATION.  Boot groups (F-IR p15 de-ice timing chart, as the MFD ICE PROTECT page and
# IceLogic's L:DO328_ICE_STEP 1..5): 1 OSW outer wing (both), 2 OSS fin upper + HT LH inner + HT RH outer, 3 ISS fin lower + HT LH outer
# + HT RH inner, 4 MSW middle wing, 5 ISW inner wing.  Wing boot = 5 segments per side (TMJ Structures 5.2.3; joints rib 8 / pylon /
# rib 12 / rib 18): inner = the two inboard of the pylon, middle = the next two, outer = the last (INFERRED from LVars 'MSW + pylon',
# 'ISW + pylon').  Each boot piece gets inflation joints that scale its cross-section (thickness + fore-aft axes, not the span) by 1 + e
# about the LE centre line (nose point moved aft by the local LE half-thickness h; linear fits along the piece), e = BOOT['bulge'] / h:
# the nose bulges BOOT['bulge'], tapering to 0 at the bonded aft edges (a = 1 - smoothstep(0.5, 1, chordwise fraction)) and at the
# segment ends (BOOT['end'] m).
# v1.11b (section review: the v1 single e = bulge / h over-inflated the thicker aft part of the boot - up to 12 mm a side - and the
# linear fits left 2-5 mm lips at some aft edges): slab tables along each piece (every 3 cm, np.interp) instead of linear fits, so the
# chordwise taper ends exactly at the local bonded edges; two scale factors per joint about the boot's half-chord centre - chordwise
# e_c = bulge / (nose - centre) moves the nose BOOT['bulge'] forward, thickness e_t = bulge / (half-thickness at the half chord) moves
# the surface there BOOT['bulge'] out (an elliptical offset of the LE); tail pieces get a joint every <= BOOT['tail_dx'] m (was 2).
# Slab rows whose boot chord is under 0.4 x the piece median (rows that only caught a cut-out rim) or over 1.8 x (the wrap round the
# stabiliser tip) are dropped; the half-thickness at the half chord comes from the vertices nearest that station on each side.
# The inflation share also fades to 0 within BOOT['edge'] m of the boot's rim (edges sharper than BOOT['sharp'] deg on the solidified
# shell: bonded aft edges, segment ends and the cut-out round the RH refuel coupling, which the slab taper did not see - 15 mm there).  Wing pieces: one joint per flex station the piece spans, child of that station joint (weights:
# flex k / k+1 x (1 - a), inflation k / k+1 x a) - inflated or not, the boot bends with the wing.  Tail pieces: one joint at each end,
# children of WFX_Root.  All joints rest at identity; clip boot_g animates its joints' scale / translation (0 deflated, 100 inflated).
BOOT = {'bulge': 0.007, 'edge': 0.05, 'sharp': 50.0, 'slab': 0.03, 'step': 0.03, 'taper0': 0.6, 'tail_dx': 0.15}
BOOT_WING = [(1.35, 2.82, 5), (2.82, 3.55, 5), (3.55, 4.29, 4), (4.29, 6.795, 4), (6.795, 9.20, 1)]     # |x| ranges -> group
def _sstep(e0, e1, x):
    import numpy as np
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0); return t * t * (3 - 2 * t)
def _boot_fit(P, span, thick):
    """slab table along a boot piece (every BOOT['step'] m, +- BOOT['slab']): nose fore-aft zn and thickness coord tn, aft edges z_up /
    z_lo, the boot's half-chord station zc with the section mid-line tc and half-thickness yc there"""
    import numpy as np
    p = P[:, span]; p0, p1 = float(p.min()), float(p.max()); rows = []
    for c in np.linspace(p0, p1, max(2, int(round((p1 - p0) / BOOT['step'])) + 1)):
        sel = np.abs(p - c) < BOOT['slab']
        if sel.sum() < 6: continue
        Q = P[sel]; i = int(np.argmax(Q[:, 2])); zn, tn = float(Q[i, 2]), float(Q[i, thick])
        up = Q[Q[:, thick] >= tn]; lo = Q[Q[:, thick] < tn]
        zup = float(up[:, 2].min()) if len(up) else zn - 0.1; zlo = float(lo[:, 2].min()) if len(lo) else zn - 0.1
        if not len(up) or not len(lo): continue
        zc = zn - 0.25 * ((zn - zup) + (zn - zlo))
        iu = int(np.argmin(np.abs(up[:, 2] - zc) - 1e-3 * up[:, thick])); il = int(np.argmin(np.abs(lo[:, 2] - zc) + 1e-3 * lo[:, thick]))
        tu, tl = float(up[iu, thick]), float(lo[il, thick]); tc, yc = (tu + tl) / 2, (tu - tl) / 2
        rows.append((c, zn, tn, zup, zlo, zc, tc, yc))
    R = np.array(rows)
    ch = np.minimum(R[:, 1] - R[:, 3], R[:, 1] - R[:, 4]); cx = np.maximum(R[:, 1] - R[:, 3], R[:, 1] - R[:, 4]); md = float(np.median(ch))
    good = (ch >= 0.4 * md) & (cx <= 1.8 * md)
    if good.sum() >= 2: R = R[good]
    F = {'p': R[:, 0]}
    for j, k in enumerate(('zn', 'tn', 'zup', 'zlo', 'zc', 'tc', 'yc'), 1): F[k] = R[:, j]
    F['p0'], F['p1'] = p0, p1; return F
def _bi(F, k, p):
    import numpy as np
    return np.interp(p, F['p'], F[k])
def _boot_a(P, F, span, thick, dist):
    """inflation share per vertex: 1 over the front of the boot, smoothstep to 0 towards the local bonded aft edge (chordwise fraction)
    and within BOOT['edge'] of the rim (dist = distance to the nearest rim vertex)"""
    import numpy as np
    p = P[:, span]; zn = _bi(F, 'zn', p); tn = _bi(F, 'tn', p)
    ze = np.where(P[:, thick] >= tn, _bi(F, 'zup', p), _bi(F, 'zlo', p))
    sc = np.clip((zn - P[:, 2]) / np.maximum(zn - ze, 1e-3), 0.0, 2.0)
    return (1.0 - _sstep(BOOT['taper0'], 1.0, sc)) * _sstep(0.0, BOOT['edge'], dist)
def _idx_read(g, path, ai):
    import numpy as np
    a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]; dt = np.dtype({5121: '<u1', 5123: '<u2', 5125: '<u4'}[a['componentType']])
    bp = os.path.join(os.path.dirname(path), g['buffers'][bv.get('buffer', 0)]['uri'])
    with open(bp, 'rb') as f:
        f.seek(bv.get('byteOffset', 0) + a.get('byteOffset', 0)); raw = f.read(dt.itemsize * a['count'])
    return np.frombuffer(raw, dtype=dt).astype(np.int64)
def _boot_edge_dist(Ps, Is, Ls):
    """per primitive: distance of each vertex to the nearest rim vertex of the same piece (rim = edges whose faces meet at more than
    BOOT['sharp'] deg, found on the position-welded boot meshes)"""
    import numpy as np
    P = np.vstack(Ps); L = np.concatenate(Ls); offs = np.cumsum([0] + [len(x) for x in Ps])
    T = np.vstack([I.reshape(-1, 3) + o for I, o in zip(Is, offs[:-1])])
    _, wid = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True); wid = wid.reshape(-1)
    V = np.zeros((int(wid.max()) + 1, 3)); V[wid] = P; TW = wid[T]
    fn = np.cross(V[TW[:, 1]] - V[TW[:, 0]], V[TW[:, 2]] - V[TW[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    e = np.sort(np.stack([TW[:, [0, 1]], TW[:, [1, 2]], TW[:, [2, 0]]], 1).reshape(-1, 2), axis=1); fi = np.repeat(np.arange(len(TW)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, fi = e[o], fi[o]
    k = np.nonzero(np.all(e[1:] == e[:-1], axis=1))[0]
    sh = e[k][np.einsum('ij,ij->i', fn[fi[k]], fn[fi[k + 1]]) < np.cos(np.radians(BOOT['sharp']))]
    sv = np.zeros(len(V), bool); sv[sh.reshape(-1)] = True; vs = sv[wid]
    D = np.full(len(P), 9.0)
    for pc in set(L.tolist()):
        m = np.nonzero(L == pc)[0]; S = P[m[vs[m]]]
        if not len(S): continue
        for c in range(0, len(m), 400):
            D[m[c:c + 400]] = np.sqrt(((P[m[c:c + 400], None, :] - S[None, :, :]) ** 2).sum(-1)).min(1)
    return [D[offs[i]:offs[i + 1]] for i in range(len(Ps))]
def _boot_centre(F, pv, span, thick):
    """scale centre (glTF xyz) at span position pv and the two factors (e_chord, e_thick) at full inflation"""
    zn = float(_bi(F, 'zn', pv)); zc = float(_bi(F, 'zc', pv)); yc = max(0.01, float(_bi(F, 'yc', pv)))
    C = [0.0, 0.0, 0.0]; C[span] = float(pv); C[thick] = float(_bi(F, 'tc', pv)); C[2] = zc
    return C, BOOT['bulge'] / max(0.02, zn - zc), BOOT['bulge'] / yc
