# WINGS / TAIL / NACELLES 4K layouts: fixed template positions ('what you see', upright) + 'other' charts packed into the free space.
#   density per set = template density; other faces: visible (from 64 directions at rest, or on / near a moving part) at the same
#   density, hidden at 1/8.  Output: UV per loop (0..1, Blender convention v up) for every polygon of the three sets.
import sys, pickle, json, time, numpy as np
sys.path.insert(0, '.')
from wtn_lib import Geo
import charts
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
N = 4096; AUX = 0.6; CELL = 4; NC = N // CELL; GAP_T = 12; MARG = 1        # px: template gap (dilation), chart margin in cells
MOVING = ('WING_Flap', 'WING_Aileron', 'WING_Spoiler', 'WING_Spl', 'WING_AilFairingAft', 'WING_FlapCanoeAft', 'EMP_Elevator', 'EMP_ElevTab',
          'EMP_Rudder', 'EMP_Tab', 'EMP_HornHeater', 'EMP_StaticWicks', 'EMP_ElevHinge_Lug', 'NAC_CowlDoor', 'NAC_CowlRod', 'NAC_OilDoor',
          'NAC_Door', 'PYL_FlapFairing')
ARR = {   # set: (density fit size in metres (w, h) of the arrangement), list of (template, anchor corner, x, y in metres from the tile's top-left)
    'WINGS': ['WING_UP_L', 'WING_UP_R', 'WING_LO_L', 'WING_LO_R'],
    'TAIL': ['FIN_L', 'HT_UP', 'FIN_R', 'HT_LO'],
    'NACELLES': ['NAC_OUT_L', 'PYL_OUT_L', 'NAC_IN_L', 'PYL_IN_L', 'NAC_IN_R', 'PYL_IN_R', 'NAC_OUT_R', 'PYL_OUT_R']}
def bbox(uv): return uv.min(0), uv.max(0)
def _shelf_put(b, c, BIN):
    if b['x'] + c['cw'] > BIN: b['x'] = 0; b['y'] += b['rowh']; b['rowh'] = 0
    if b['y'] + c['chh'] > BIN: return False
    b['items'].append((c, b['x'], b['y'])); b['x'] += c['cw']; b['rowh'] = max(b['rowh'], c['chh']); return True
def arrange(s, O):
    """template offsets in metres (tile frame: x right, y DOWN from the top-left), plus the density."""
    B = {k: bbox(O[k]['uv']) for k in ARR[s]}; sz = {k: B[k][1] - B[k][0] for k in B}; g_ = 0.04; pos = {}
    if s == 'WINGS':
        y = 0.0
        for k in ARR[s]: pos[k] = (0.0, y); y += sz[k][1] + g_
        W, H = max(sz[k][0] for k in B), y - g_
    elif s == 'TAIL':
        # FIN_L top-left, HT_UP in its empty top-left corner; FIN_R below, HT_LO in its empty top-right corner
        pos['FIN_L'] = (0.0, 0.0); pos['HT_UP'] = (0.0, 0.0)
        y2 = sz['FIN_L'][1] + g_; pos['FIN_R'] = (0.0, y2); pos['HT_LO'] = (sz['FIN_R'][0] - sz['HT_LO'][0], y2)
        W, H = max(sz['FIN_L'][0], sz['FIN_R'][0]), y2 + sz['FIN_R'][1]
    else:
        # blocks: pylon above its nacelle, same station mapping (u aligned); 2 x 2 blocks
        blocks = [('NAC_OUT_L', 'PYL_OUT_L'), ('NAC_IN_L', 'PYL_IN_L'), ('NAC_IN_R', 'PYL_IN_R'), ('NAC_OUT_R', 'PYL_OUT_R')]
        bw = []; bh = []
        for n_, p_ in blocks:
            u0 = min(B[n_][0][0], B[p_][0][0]); u1 = max(B[n_][1][0], B[p_][1][0]); bw.append(u1 - u0); bh.append(sz[n_][1] + g_ + sz[p_][1])
        cw = max(bw); rh = max(bh)
        for i, (n_, p_) in enumerate(blocks):
            cx = (i % 2) * (cw + g_); cy = (i // 2) * (rh + g_)
            u0 = min(B[n_][0][0], B[p_][0][0])
            pos[p_] = (cx + B[p_][0][0] - u0, cy)                                   # pylon on top
            pos[n_] = (cx + B[n_][0][0] - u0, cy + sz[p_][1] + g_)
        W, H = 2 * cw + g_, 2 * rh + g_
    return pos, W, H
def run(s, g, O, vis, dens=None, other_scale=1.0, hid=1 / 8.0):
    pos, W, H = arrange(s, O)
    d = dens or (N - 2 * GAP_T) / max(W, H if s != 'NACELLES' else 0) / N     # uv units per metre
    if s == 'NACELLES': d = (N - 2 * GAP_T) / W / N
    m = 0.5 * GAP_T / N
    UVL = {}                                  # loop -> uv
    occ = np.zeros((NC, NC), bool)
    info = {'density_px_per_m': d * N, 'arr_m': [W, H], 'templates': {}}
    from PIL import Image, ImageDraw
    def tri_occ(TU, dil):
        im = Image.new('L', (NC, NC), 0); dr = ImageDraw.Draw(im)
        for t in TU: dr.polygon([(x * NC, (1 - y) * NC) for x, y in t], fill=255, outline=255)
        a = np.array(im) > 0
        from scipy.ndimage import binary_dilation
        return binary_dilation(a, iterations=dil) if dil else a
    for k in ARR[s]:
        o = O[k]; lo, hi = bbox(o['uv']); ox, oy = pos[k]
        u = m + (o['uv'][:, 0] - lo[0] + ox) * d
        v = 1 - (m + (hi[1] - o['uv'][:, 1] + oy) * d)            # tile y down -> v up
        for L_, uu, vv in zip(o['L'], u, v): pass
        UVL.update(zip(o['L'].tolist(), zip(u.tolist(), v.tolist())))
        info['templates'][k] = dict(polys=int(len(o['inplace'])), area=float(g.PA[o['inplace']].sum()), u=[float(u.min()), float(u.max())], v=[float(v.min()), float(v.max())])
        # occupancy
        sel = np.isin(g.TP, o['inplace']); TT = g.TL[sel]; li = np.searchsorted(o['L'][np.argsort(o['L'])], TT)
        srt = np.argsort(o['L']); U2 = np.stack([u, v], 1)[srt][li]
        from scipy.ndimage import binary_fill_holes
        occ |= binary_fill_holes(tri_occ(U2, max(1, GAP_T // CELL)))      # no charts inside a template's holes (livery sheet stays clean)
    # other faces
    P = np.concatenate([np.arange(g.OP[i], g.OP[i + 1]) for i, mm in enumerate(g.meta) if mm['set'] == s])
    ip = np.concatenate([O[k]['inplace'] for k in ARR[s]]); oth = np.setdiff1d(P, ip)
    mov_obj = np.array([any(n.startswith(p) for p in MOVING) or (g.meta[i]['parent'] or '').startswith(MOVING) for i, n in enumerate(g.names)])
    MV = np.concatenate([g.V[g.OV[i]:g.OV[i + 1]] for i in np.nonzero(mov_obj)[0]]); tree = cKDTree(MV)
    dist, _ = tree.query(g.PC[oth], distance_upper_bound=0.2)
    visible = vis[np.searchsorted(vis['P'], oth)] if False else None
    vP, vV = vis[s + '_P'], vis[s + '_vis']; vmap = np.zeros(len(g.PLS), bool); vmap[vP[vV]] = True
    # template candidates that failed the in-place test: their best visible fraction decides (mostly hidden -> hidden, partly -> aux)
    vf = np.full(len(g.PLS), np.nan)
    for k in ARR[s]:
        o = O[k]; m_ = np.isfinite(o['vfrac']); p_ = o['vfrac_polys'][m_]; vf[p_] = np.fmax(vf[p_], o['vfrac'][m_])
    f_ = vf[oth]; partly = np.isfinite(f_) & (f_ < 0.9)
    full = vmap[oth] & ~partly
    aux = ~full & ((mov_obj[g.POBJ[oth]] | (dist < 0.15)) | (vmap[oth] & partly & (f_ >= 0.15)))
    hidn = ~full & ~aux
    info['other'] = dict(polys=int(len(oth)), area=float(g.PA[oth].sum()), full_area=float(g.PA[oth[full]].sum()), aux_area=float(g.PA[oth[aux]].sum()),
                         hidden_area=float(g.PA[oth[hidn]].sum()))
    CH = [dict(c, w8=1.0) for c in charts.make(g, oth[full])] + [dict(c, w8=AUX) for c in charts.make(g, oth[aux])] + \
         [dict(c, w8=hid) for c in charts.make(g, oth[hidn])]
    # sizes in cells
    for c in CH:
        sc = d * other_scale * c['w8'] * N / CELL      # cells per metre
        c['cw'] = max(1, int(np.ceil(c['w'] * sc + 1e-9))) + 2 * MARG; c['chh'] = max(1, int(np.ceil(c['h'] * sc + 1e-9))) + 2 * MARG; c['sc'] = sc
    # big charts: exact (rasterised, dilated) shape placed by FFT correlation, 4 rotations, first fit; small charts -> shelf bins (bbox)
    from scipy.signal import fftconvolve
    from scipy.ndimage import binary_dilation
    BIN = 24
    def rot_uv(U, W_, H_, r):          # rotate chart coords by r * 90 deg inside its box (not mirrored)
        for _ in range(r): U = np.stack([H_ - U[:, 1], U[:, 0]], 1); W_, H_ = H_, W_
        return U, W_, H_
    def mask_of(c, r):
        U, W_, H_ = rot_uv(c['uv'] * c['sc'], c['w'] * c['sc'], c['h'] * c['sc'], r)
        wc = int(np.ceil(W_ + 1e-9)) + 2 * MARG; hc = int(np.ceil(H_ + 1e-9)) + 2 * MARG
        im = Image.new('L', (wc, hc), 0); dr = ImageDraw.Draw(im)
        if 'tris' not in c:
            c['tris'] = g.TL[np.isin(g.TP, c['polys'])]; c['lpos'] = {int(l): i for i, l in enumerate(c['loops'])}
        lpos = c['lpos']
        for t in c['tris']:
            pts = [(MARG + U[lpos[int(l)], 0], hc - (MARG + U[lpos[int(l)], 1])) for l in t]
            dr.polygon(pts, fill=255, outline=255)
        m = np.array(im) > 0
        if MARG: m = binary_dilation(m, iterations=MARG)
        return m, U, H_
    small = [c for c in CH if c['cw'] * c['chh'] <= 64]; big = [c for c in CH if c['cw'] * c['chh'] > 64]
    small.sort(key=lambda c: (-c['chh'], -c['cw'])); bins = []; cur = None
    for c in small:
        if cur is None or not _shelf_put(cur, c, BIN): cur = dict(items=[], x=0, y=0, rowh=0); bins.append(cur); _shelf_put(cur, c, BIN)
    items = [dict(kind='chart', c=c, area=c['cw'] * c['chh']) for c in big] + [dict(kind='bin', b=b, cw=BIN, chh=max(1, b['y'] + b['rowh']), area=BIN * max(1, b['y'] + b['rowh'])) for b in bins]
    items.sort(key=lambda it: -it['area'])
    need = sum(it['area'] for it in items); info['need_cells'] = need; info['free_cells'] = int((~occ).sum())
    failed = 0; t0 = time.time()
    S = np.zeros((NC + 1, NC + 1), np.int32)
    def sat(): S[1:, 1:] = np.cumsum(np.cumsum(occ, 0), 1)
    sat()
    def put_uv(c, U, H_, x0, y0):
        px = (x0 + MARG + U[:, 0]) * CELL / N; py = (y0 + MARG + H_ - U[:, 1]) * CELL / N
        UVL.update(zip(c['loops'].tolist(), zip(px.tolist(), (1 - py).tolist()))); c['placed'] = True
    occf = None
    for it in items:
        if it['kind'] == 'chart':
            c = it['c']; best = None
            for r in range(4):
                m, U, H_ = mask_of(c, r); h_, w_ = m.shape
                if h_ > NC or w_ > NC: continue
                # quick prefilter: bbox all-occupied positions are impossible; exact test by correlation
                F = fftconvolve(occ.astype(np.float32), m[::-1, ::-1].astype(np.float32), mode='valid')
                ys, xs = np.nonzero(F < 0.5)
                if len(ys):
                    j = np.argmin(ys * NC + xs); cand = (ys[j], xs[j], m, U, H_)
                    if best is None or cand[0] * NC + cand[1] < best[0] * NC + best[1]: best = cand
            if best is None: failed += 1; continue
            y0, x0, m, U, H_ = best; occ[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] |= m; put_uv(c, U, H_, x0, y0)
        else:
            sat(); w_, h_ = it['cw'], it['chh']
            F = S[h_:, w_:] - S[:-h_, w_:] - S[h_:, :-w_] + S[:-h_, :-w_]
            ys, xs = np.nonzero(F == 0)
            if not len(ys): failed += len(it['b']['items']); continue
            j = np.argmin(ys * NC + xs); y0, x0 = ys[j], xs[j]; occ[y0:y0 + h_, x0:x0 + w_] = True
            for c, bx, by in it['b']['items']:
                U = c['uv'] * c['sc']; put_uv(c, U, c['h'] * c['sc'], x0 + bx, y0 + by)
    info['charts'] = len(CH); info['bins'] = len(bins); info['big'] = len(big); info['failed'] = failed; info['pack_s'] = round(time.time() - t0, 1); info['occupancy'] = float(occ.mean())
    return UVL, info, occ
if __name__ == '__main__':
    g = Geo('wtn_geo.npz'); O = pickle.load(open('t_all.pkl', 'rb')); vis = dict(np.load(sys.argv[3] if len(sys.argv) > 3 else 'vis_rest2.npz'))
    sets = sys.argv[1].split(',') if len(sys.argv) > 1 else ['WINGS', 'TAIL', 'NACELLES']
    if len(sys.argv) > 4: AUX = float(sys.argv[4])
    RES = {}
    for s in sets:
        sc = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
        while True:
            UVL, info, occ = run(s, g, O, vis, other_scale=sc)
            print(s, round(sc, 3), json.dumps({k: v for k, v in info.items() if k != 'templates'}), flush=True)
            if info['failed'] == 0: break
            r = info['need_cells'] / max(info['free_cells'], 1)
            sc *= 0.96
        info['other_scale'] = sc; info['aux'] = AUX
        RES[s] = (UVL, info); np.save('occ_%s.npy' % s, occ)
    pickle.dump(RES, open('layout_%s.pkl' % '_'.join(sets), 'wb'))
