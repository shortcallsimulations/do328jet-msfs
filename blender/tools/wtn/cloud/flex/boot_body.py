    # --- v1.11 boots: wing boots on the flex joints + inflation joints, tail boots on WFX_Root + inflation joints
    T = np.array([f / 24.0 for f in range(101)], dtype='<f4'); tin = _bin_put(g, path, T, 5126, 'SCALAR', True)
    bnodes = [ni for ni in list(roots) if 'mesh' in N[ni] and re.match(r'^(wboot|tboot)_\d\d$', N[ni].get('name', ''))]
    if bnodes:
        bj = list(joints); bjidx = {j: i for i, j in enumerate(bj)}; inf = {}           # (piece, k) -> node
        def inf_joint(piece, k, parent):
            key = (piece, k)
            if key not in inf:
                ni = add_node({'name': 'WFX_BOOT_%s_%02d' % (piece, k)}); N[parent].setdefault('children', []).append(ni)
                inf[key] = ni; bjidx[ni] = len(bj); bj.append(ni)
            return inf[key]
        prim_data = []; PIECE = {}                                                       # piece -> {'grp', 'span', 'thick', 'pts': [...]}
        for ni in bnodes:
            if any(abs(v) > 1e-6 for v in N[ni].get('translation', [])) or N[ni].get('rotation') or N[ni].get('scale'):
                RES['warn'].append('boots: node %s not at identity' % N[ni]['name'])
            wing = N[ni]['name'].startswith('wboot')
            for p in g['meshes'][N[ni]['mesh']]['primitives']:
                P = _pos_read(g, path, p['attributes']['POSITION'])
                if wing:
                    ax = np.abs(P[:, 0]); kk = np.full(len(P), len(BOOT_WING) - 1)
                    for j, (a0, a1, gg) in reversed(list(enumerate(BOOT_WING))): kk[(ax >= a0) & (ax < a1)] = j
                    lab = np.array(['W%s%d' % ('L' if P[i, 0] > 0 else 'R', kk[i] + 1) for i in range(len(P))], dtype=object)
                else:
                    fin = (np.abs(P[:, 0]) < 0.12) & (P[:, 1] < 4.47)
                    lab = np.where(fin, np.where(P[:, 1] < 3.6, 'FL', 'FU'),
                                   np.char.add(np.where(P[:, 0] > 0, 'HL', 'HR'), np.where(np.abs(P[:, 0]) < 1.65, 'I', 'O'))).astype(object)
                prim_data.append((p, P, lab, wing, _idx_read(g, path, p['indices'])))
                for pc in set(lab):
                    PIECE.setdefault(pc, {'pts': []})['pts'].append(P[lab == pc])
        EDGE = _boot_edge_dist([d_[1] for d_ in prim_data], [d_[4] for d_ in prim_data], [d_[2] for d_ in prim_data])      # v1.11b
        GRP = {'FL': 3, 'FU': 2, 'HLI': 2, 'HLO': 3, 'HRI': 3, 'HRO': 2}
        for pc, d in PIECE.items():
            Pp = np.vstack(d['pts'])
            if pc.startswith('W'): d['grp'] = BOOT_WING[int(pc[2]) - 1][2]; d['span'], d['thick'] = 0, 1
            elif pc.startswith('F'): d['grp'] = GRP[pc]; d['span'], d['thick'] = 1, 0
            else: d['grp'] = GRP[pc]; d['span'], d['thick'] = 0, 1
            d['fit'] = _boot_fit(Pp, d['span'], d['thick']); d['n'] = len(Pp)
            d['nt'] = 0 if pc.startswith('W') else max(2, int(np.ceil((d['fit']['p1'] - d['fit']['p0']) / BOOT['tail_dx'])) + 1)
        h_st = L / NS; nb = 0; jw = []
        for (p, P, lab, wing, _I), dist in zip(prim_data, EDGE):
            j4 = np.zeros((len(P), 4), dtype='<u1'); w4 = np.zeros((len(P), 4), dtype='<f4')
            for pc in set(lab):
                m = lab == pc; Q = P[m]; d = PIECE[pc]; F = d['fit']; a = _boot_a(Q, F, d['span'], d['thick'], dist[m]).astype('<f4')
                jj = np.zeros((len(Q), 4), dtype=int); ww = np.zeros((len(Q), 4), dtype='<f4')
                if pc.startswith('W'):
                    side = pc[1]; s_ = np.abs(Q[:, 0]) - FLEX['x_root']
                    u = np.clip(s_ / h_st, 0.0, NS); k0 = np.minimum(np.floor(u).astype(int), NS - 1); uu = (u - k0).astype('<f4')
                    for i in range(len(Q)):
                        k = int(k0[i]); fa = 0 if k == 0 else (k if side == 'L' else NS + k); fb = (k + 1) if side == 'L' else NS + k + 1
                        ia = inf_joint(pc, k, jroot if k == 0 else J[(side, k)]); ib = inf_joint(pc, k + 1, J[(side, k + 1)])
                        jj[i] = (fa, fb, bjidx[ia], bjidx[ib]); ww[i] = ((1 - uu[i]) * (1 - a[i]), uu[i] * (1 - a[i]), (1 - uu[i]) * a[i], uu[i] * a[i])
                else:                                                                    # v1.11b: a joint every <= tail_dx
                    nt = d['nt']; hs = max(1e-6, (F['p1'] - F['p0']) / (nt - 1)); tj = [bjidx[inf_joint(pc, kk, jroot)] for kk in range(nt)]
                    u = np.clip((Q[:, d['span']] - F['p0']) / hs, 0.0, nt - 1); k0 = np.minimum(np.floor(u).astype(int), nt - 2); uu = (u - k0).astype('<f4')
                    jj[:, 1] = np.array(tj)[k0]; jj[:, 2] = np.array(tj)[k0 + 1]; ww[:, 0] = 1 - a; ww[:, 1] = (1 - uu) * a; ww[:, 2] = uu * a
                j4[m] = jj.astype('<u1'); w4[m] = ww
            jw.append((p, j4, w4)); nb += len(P)
        if len(bj) > 255: raise RuntimeError('boots: more than 255 joints')
        for p, j4, w4 in jw:
            p['attributes']['JOINTS_0'] = _bin_put(g, path, j4, 5121, 'VEC4'); p['attributes']['WEIGHTS_0'] = _bin_put(g, path, w4, 5126, 'VEC4')
        ibm3 = _bin_put(g, path, np.tile(np.eye(4, dtype='<f4').reshape(1, 16), (len(bj), 1)), 5126, 'MAT4')
        g['skins'].append({'name': 'WFX_Skin_Boots', 'joints': bj, 'skeleton': jroot, 'inverseBindMatrices': ibm3}); sb = len(g['skins']) - 1
        for ni in bnodes: N[ni]['skin'] = sb
        # clips boot_1 .. boot_5: 0 deflated -> 100 inflated (scale 1 -> 1 + e about the LE centre)
        for grp in range(1, 6):
            an = {'name': 'boot_%d' % grp, 'channels': [], 'samplers': []}
            for (pc, k), ni in sorted(inf.items()):
                d = PIECE[pc]
                if d['grp'] != grp: continue
                F = d['fit']
                if pc.startswith('W'): pv = (1 if pc[1] == 'L' else -1) * (FLEX['x_root'] + k * h_st)
                else: pv = F['p0'] + k * (F['p1'] - F['p0']) / (d['nt'] - 1)
                C, e_c, e_t = _boot_centre(F, pv, d['span'], d['thick'])
                sc = np.ones((101, 3), dtype='<f4'); tr = np.zeros((101, 3), dtype='<f4')
                for f in range(101):
                    s3 = [1.0, 1.0, 1.0]; s3[d['thick']] = 1.0 + e_t * f / 100.0; s3[2] = 1.0 + e_c * f / 100.0
                    sc[f] = s3; tr[f] = [(1 - s3[i]) * C[i] for i in range(3)]
                for path_, arr, ty in (('translation', tr, 'VEC3'), ('scale', sc, 'VEC3')):
                    an['samplers'].append({'input': tin, 'output': _bin_put(g, path, arr, 5126, ty), 'interpolation': 'LINEAR'})
                    an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': ni, 'path': path_}})
            g['animations'].append(an); info['boot_%d' % grp] = len(an['channels']) // 2
        info['boot_pieces'] = {pc: [d['grp'], d['n'], d['nt'], round(float(np.median(d['fit']['yc'])), 3)] for pc, d in sorted(PIECE.items())}
        info['boot_joints'] = len(inf); info['boot_verts'] = nb
