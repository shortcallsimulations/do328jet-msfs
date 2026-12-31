# DO328JET v1.99CB - control-column boots bend with the column (the author 2026-11-30: "yoke boot doesn't move with yoke").
# v1.99SK (2026-12-31): the MSFS package builder rejected v1 ("Joints of the skin MUST have a common parent node ... The skeleton property
# MUST be the closest common root"): J0 was a scene root and J1 a child of the column, so the joints had no common parent.  Now both joints
# hang under a static root node CKPT_ColumnBoot_<s>_Root (= skin.skeleton), and J1 carries its own copy of the column motion: in every
# animation that moves CKPT_Column_<s> (clip yoke_pitch_<s>) J1 gets rotation / translation channels = column(t) . L1, resampled densely
# (CHANNEL_SAMPLES) so the linear interpolation stays on the column's arc.  The skeleton subtree holds only the root and the joints.
# Post step on the exported INTERIOR glTF (after gltf_sanitize + unweld; numpy only, plain python):
#   python column_boot_bend.py <in DO328JET_Interior.gltf> <out DO328JET_Interior.gltf>      (the .bin is read beside <in>, written beside <out>)
# The boot (CKPT_ColumnBoot_<s>, a rubber cone from the floor lip up round the column foot) was a static node while the column
# (CKPT_Column_<s>, clip yoke_pitch_<s>, RX -20 .. 0 deg about a pivot at the floor) swings: at the top of the boot the column moved
# ~4 cm inside a collar with 6 mm clearance.  Now the boot is skinned to two joints (as the wing flex / de-icer boots, msfs_export flex_wire):
#   * CKPT_ColumnBoot_<s>_J0  root, identity                      - the floor lip (stays put)
#   * CKPT_ColumnBoot_<s>_J1  (v1: child of CKPT_Column_<s>; v1.99SK: under the root, animated) L1 = R(-REF) . T(-column translation): world = the column's
#                             rotation about its pivot RELATIVE TO REF_DEG (the column angle the boot was built round - column foot
#                             vertical and centred in the boot), so the boot top follows the column and is exactly as modelled at REF_DEG
#   weights by height: w(J1) = smoothstep(WL_LO, WL_HI, WL) - lip 0, top ring 1 (rubber bends in between).
# The visible boot node becomes CKPT_ColumnBoot_<s>_Bend (identity transform, vertices in world space, inverse bind = identity).  The
# node name CKPT_ColumnBoot_<s> - the click spot that hides / shows the column + yoke (Interior.xml ASOBO_GT_MouseRect) - goes to a new
# static invisible box over the boot (material MX_M_OH_Click: invisible + Collision), so picking never depends on a skinned mesh and the
# XML stays as it is.  The interior LOD tools see the rest pose unchanged (positions in world space at identity = the old boot).
import json, os, sys
import numpy as np
WL_LO, WL_HI = 2.000, 2.105                      # boot lip top ... collar top (WL m; glTF y = WL - 2.5)
REF_DEG = -10.7                                  # column angle (clip yoke_pitch, RX deg) the boot was built round: the column foot stands
                                                 # vertical (it leans 10.7 deg forward at 0) and centred in the boot (fit: offsets <= 2 mm)
SIDES = ('L', 'R')
CHANNEL_SAMPLES = 121                            # v1.99SK: J1 keyframes per column animation (uniform in time + the column's own keys)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz])
def qmat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def slerp(a, b, t):
    d = float(np.dot(a, b))
    if d < 0: b = -b; d = -d
    if d > 0.9995: q = a + t * (b - a); return q / np.linalg.norm(q)
    th = np.arccos(d); return (np.sin((1 - t) * th) * a + np.sin(t * th) * b) / np.sin(th)
def sample(times, vals, interp, t, path):
    if t <= times[0]: return vals[0]
    if t >= times[-1]: return vals[-1]
    k = int(np.searchsorted(times, t, side='right')) - 1
    if interp == 'STEP': return vals[k]
    u = (t - times[k]) / (times[k + 1] - times[k])
    return slerp(vals[k], vals[k + 1], u) if path == 'rotation' else vals[k] + u * (vals[k + 1] - vals[k])
def main(IN, OUT):
    g = json.load(open(IN, encoding='utf-8'))
    binin = os.path.join(os.path.dirname(IN), g['buffers'][0]['uri']); B = bytearray(open(binin, 'rb').read())
    assert len(B) == g['buffers'][0]['byteLength'], 'bin length'
    N = g['nodes']; idx = {n.get('name'): i for i, n in enumerate(N)}
    roots = g['scenes'][g.get('scene', 0)]['nodes']
    parent = {c: i for i, n in enumerate(N) for c in n.get('children', [])}
    rep = {'sides': {}}
    def read(ai):
        a = g['accessors'][ai]; bv = g['bufferViews'][a['bufferView']]
        dt, sz = {5126: ('<f4', 4), 5123: ('<u2', 2), 5125: ('<u4', 4), 5121: ('<u1', 1)}[a['componentType']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        assert bv.get('byteStride', sz * n) == sz * n, 'strided accessor'
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.frombuffer(bytes(B[off:off + a['count'] * n * sz]), dt).reshape(a['count'], n).copy()
    def put(arr, ctype, atype, minmax=False):
        data = np.ascontiguousarray(arr).tobytes(); pad = (-len(B)) % 4; B.extend(b'\0' * pad); off = len(B); B.extend(data)
        g['bufferViews'].append({'buffer': 0, 'byteOffset': off, 'byteLength': len(data)})
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[atype]
        a = {'bufferView': len(g['bufferViews']) - 1, 'componentType': ctype, 'count': int(arr.shape[0]), 'type': atype}
        if minmax:
            a2 = arr.reshape(arr.shape[0], n); a['min'] = [float(v) for v in a2.min(0)]; a['max'] = [float(v) for v in a2.max(0)]
        g['accessors'].append(a); return len(g['accessors']) - 1
    def add_node(d): N.append(d); return len(N) - 1
    click = [i for i, m in enumerate(g['materials']) if m.get('name') == 'MX_M_OH_Click']
    assert len(click) == 1, 'MX_M_OH_Click'
    for s in SIDES:
        bi, ci = idx['CKPT_ColumnBoot_' + s], idx['CKPT_Column_' + s]
        b, c = N[bi], N[ci]
        assert bi in roots and ci in roots, 'boot / column not at the root'
        assert not b.get('rotation') and not b.get('scale') and not b.get('children') and 'skin' not in b, 'boot transform'
        assert sum(1 for n in N if n.get('mesh') == b['mesh']) == 1, 'boot mesh shared'
        tb = np.array(b.get('translation', [0, 0, 0]), np.float64); tc = np.array(c.get('translation', [0, 0, 0]), np.float64)
        assert not c.get('scale') or all(abs(v - 1) < 1e-6 for v in c['scale']), 'column scale'
        # joints
        j0 = add_node({'name': 'CKPT_ColumnBoot_%s_J0' % s})
        a = np.radians(-REF_DEG) / 2; qx = [float(np.sin(a)), 0.0, 0.0, float(np.cos(a))]               # rotation R(-ref) about X
        ca, sa = np.cos(np.radians(-REF_DEG)), np.sin(np.radians(-REF_DEG)); Rm = np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
        qc0 = np.array(c.get('rotation', [0, 0, 0, 1]), np.float64); tl1 = Rm @ (-tc)
        def j1_world(qc, tcol):                      # column TRS (world: the column is a scene root) -> J1 world TRS
            q = qmul(qc, np.array(qx)); return q / np.linalg.norm(q), tcol + qmat(qc) @ tl1
        q1s, t1s = j1_world(qc0, tc)
        j1 = add_node({'name': 'CKPT_ColumnBoot_%s_J1' % s, 'rotation': [float(v) for v in q1s], 'translation': [float(v) for v in t1s]})
        jr = add_node({'name': 'CKPT_ColumnBoot_%s_Root' % s, 'children': [j0, j1]}); roots.append(jr)
        # J1 follows the column: its own channels in every animation that moves the column
        nch = 0; maxerr = 0.0
        for an in g.get('animations', []):
            chs = [ch for ch in an['channels'] if ch['target'].get('node') == ci]
            if not chs: continue
            src = {}
            for ch in chs:
                sm = an['samplers'][ch['sampler']]; it = sm.get('interpolation', 'LINEAR')
                assert it in ('LINEAR', 'STEP'), 'column animation interpolation ' + it
                if ch['target']['path'] == 'scale':                     # the exporter writes a constant scale track: must stay 1
                    assert np.allclose(read(sm['output']), 1.0, atol=1e-5), 'column scale is animated'; continue
                assert ch['target']['path'] in ('rotation', 'translation'), 'column animation path ' + ch['target']['path']
                src[ch['target']['path']] = (read(sm['input'])[:, 0].astype(np.float64), read(sm['output']).astype(np.float64), it)
            keys = np.unique(np.concatenate([v[0] for v in src.values()]))
            T = np.unique(np.concatenate([keys, np.linspace(keys[0], keys[-1], CHANNEL_SAMPLES)]).astype('<f4')).astype(np.float64)   # strictly increasing in float32
            Q = []; P_ = []
            for t in T:
                qc = sample(*src['rotation'][:2], src['rotation'][2], t, 'rotation') if 'rotation' in src else qc0
                tcol = sample(*src['translation'][:2], src['translation'][2], t, 'translation') if 'translation' in src else tc
                q, p = j1_world(np.asarray(qc) / np.linalg.norm(qc), tcol)
                if Q and np.dot(Q[-1], q) < 0: q = -q
                Q.append(q); P_.append(p)
            Q = np.array(Q); P_ = np.array(P_)
            # check: J1 interpolated between its keys vs the exact column . L1 at the midpoints
            for k in range(len(T) - 1):
                tm = 0.5 * (T[k] + T[k + 1])
                qc = sample(*src['rotation'][:2], src['rotation'][2], tm, 'rotation') if 'rotation' in src else qc0
                tcol = sample(*src['translation'][:2], src['translation'][2], tm, 'translation') if 'translation' in src else tc
                qe, pe = j1_world(np.asarray(qc) / np.linalg.norm(qc), tcol)
                qi = slerp(Q[k], Q[k + 1], 0.5); pi = 0.5 * (P_[k] + P_[k + 1])
                for v in (np.array([0, 0.105, 0]), np.array([0.05, 0.105, 0.05])):      # points round the boot top, joint space
                    maxerr = max(maxerr, float(np.linalg.norm((qmat(qi) @ v + pi) - (qmat(qe) @ v + pe))))
            ti = put(T.astype('<f4'), 5126, 'SCALAR', True)
            for path, arr, atype in (('rotation', Q, 'VEC4'), ('translation', P_, 'VEC3')):
                oi = put(arr.astype('<f4'), 5126, atype)
                an['samplers'].append({'input': ti, 'output': oi, 'interpolation': 'LINEAR'})
                an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': j1, 'path': path}}); nch += 1
            rep['sides'].setdefault(s, {}).setdefault('anims', []).append((an.get('name'), len(T)))
        assert nch, 'no animation moves CKPT_Column_' + s
        rep['sides'].setdefault(s, {})['j1_channels'] = nch; rep['sides'][s]['j1_mid_err_mm'] = round(maxerr * 1000, 4)
        ibm = put(np.tile(np.eye(4, dtype='<f4').reshape(1, 16), (2, 1)), 5126, 'MAT4')
        g.setdefault('skins', []).append({'name': 'CKPT_ColumnBoot_%s_Skin' % s, 'joints': [j0, j1], 'skeleton': jr, 'inverseBindMatrices': ibm})
        sk = len(g['skins']) - 1
        # skinned boot: world-space positions, joints / weights by height
        nv = 0; lo = np.full(3, 1e9); hi = np.full(3, -1e9)
        for p in g['meshes'][b['mesh']]['primitives']:
            P = read(p['attributes']['POSITION']).astype(np.float64); lo = np.minimum(lo, P.min(0)); hi = np.maximum(hi, P.max(0))
            W = P + tb; wl = W[:, 1] + 2.5
            t = np.clip((wl - WL_LO) / (WL_HI - WL_LO), 0.0, 1.0); w1 = (t * t * (3 - 2 * t)).astype('<f4')
            j4 = np.zeros((len(W), 4), '<u1'); j4[:, 1] = 1
            w4 = np.zeros((len(W), 4), '<f4'); w4[:, 0] = 1.0 - w1; w4[:, 1] = w1
            p['attributes']['POSITION'] = put(W.astype('<f4'), 5126, 'VEC3', True)
            p['attributes']['JOINTS_0'] = put(j4, 5121, 'VEC4'); p['attributes']['WEIGHTS_0'] = put(w4, 5126, 'VEC4')
            nv += len(W)
            rep['sides'].setdefault(s, {})['w_hist'] = np.histogram(w1, bins=[0, 1e-6, 0.25, 0.5, 0.75, 0.999999, 1.0])[0].tolist()
        b['name'] = 'CKPT_ColumnBoot_%s_Bend' % s; b.pop('translation', None); b['skin'] = sk
        # click proxy: invisible box over the boot, same node name as before (Interior.xml NODE_ID)
        bx = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], '<f4')
        nm = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], '<f4') / np.sqrt(3)
        F = np.array([0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3], '<u2')
        pi_ = put(bx, 5126, 'VEC3', True); ni_ = put(nm.astype('<f4'), 5126, 'VEC3'); ii = put(F, 5123, 'SCALAR')
        g['meshes'].append({'name': 'CKPT_ColumnBoot_%s' % s, 'primitives': [{'attributes': {'POSITION': pi_, 'NORMAL': ni_}, 'indices': ii, 'material': click[0], 'mode': 4}]})
        px = add_node({'name': 'CKPT_ColumnBoot_%s' % s, 'mesh': len(g['meshes']) - 1, 'translation': [float(v) for v in tb]})
        roots.insert(roots.index(bi) + 1, px)
        rep['sides'][s].update(boot_node=bi, proxy=px, root=jr, j0=j0, j1=j1, verts=nv, wl=[float(lo[1] + tb[1] + 2.5), float(hi[1] + tb[1] + 2.5)])
    g['buffers'][0]['byteLength'] = len(B)
    os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
    binout = os.path.join(os.path.dirname(os.path.abspath(OUT)), g['buffers'][0]['uri'])
    open(binout, 'wb').write(bytes(B))
    open(OUT, 'w', encoding='utf-8').write(json.dumps(g, separators=(',', ':')))
    rep['nodes'] = len(N); rep['skins'] = len(g['skins']); rep['bin'] = len(B)
    return rep
if __name__ == '__main__':
    r = main(sys.argv[1], sys.argv[2]); print(json.dumps(r))
