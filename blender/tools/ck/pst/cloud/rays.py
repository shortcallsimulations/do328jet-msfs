# rays from solved photo cameras + intersection with the r6 dump triangles
import numpy as np, json
Z = np.load('/home/claude/do328/pst/r6_dump.npz'); J = json.load(open('/home/claude/do328/pst/r6_dump.json'))
T = Z['tris'].astype(float); OID = Z['oid']; NAMES = J['objects']
def cam_uhq():
    c = json.load(open('/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/uhq/camA_blender.json'))
    return dict(M=np.array(c['M']), f=c['f'], k1=c['k1'], pp=c['pp'])
def cam_tmj():
    import sys; sys.path.insert(0, '/home/claude/do328/ns'); import geo
    p = json.load(open('/home/claude/do328/photosolve/sw/cam2b.json'))['p']; F, R, U = geo.axes(*p[3:6])
    M = np.eye(4); M[:3, 0] = R; M[:3, 1] = U; M[:3, 2] = -F; M[:3, 3] = p[:3]
    return dict(M=M, f=p[6], k1=p[9], pp=[1086 / 2 + p[7], 755 / 2 + p[8]])
def cam_lg():
    c = json.load(open('/home/claude/do328/wc/lg/cams_lg.json'))['lg1900']; R = np.array(c['R'])
    M = np.eye(4); M[:3, 0] = R[0]; M[:3, 1] = -R[1]; M[:3, 2] = -R[2]; M[:3, 3] = np.array(c['C']) + [0, 0, 0.048]
    return dict(M=M, f=c['f'], k1=0.0, pp=[1152.0, 768.0])
def ray(cam, u, v):
    xd = (u - cam['pp'][0]) / cam['f']; yd = (v - cam['pp'][1]) / cam['f']; xn, yn = xd, yd
    for _ in range(10):
        s = 1 + cam['k1'] * (xn * xn + yn * yn); xn, yn = xd / s, yd / s
    M = cam['M']; d = M[:3, 0] * xn - M[:3, 1] * yn - M[:3, 2]
    return M[:3, 3].copy(), d / np.linalg.norm(d)
def proj(cam, X):
    M = cam['M']; d = np.atleast_2d(X) - M[:3, 3]; R = M[:3, :3]
    q = d @ R; xn = q[:, 0] / -q[:, 2]; yn = -q[:, 1] / -q[:, 2]; s = 1 + cam['k1'] * (xn * xn + yn * yn)
    return np.stack([cam['pp'][0] + cam['f'] * xn * s, cam['pp'][1] + cam['f'] * yn * s], 1)
def hit(o, d, names=None, side=None):
    """first hit of ray with dump triangles of the named objects -> (t, point, name)"""
    k = np.ones(len(T), bool)
    if names is not None: k = np.isin(np.array(NAMES)[OID], names)
    A, B, C = T[k, 0], T[k, 1], T[k, 2]; e1 = B - A; e2 = C - A; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - A
    uu = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); vv = (qv * d).sum(1) * inv; t = (e2 * qv).sum(1) * inv
    good = ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > 1e-4)
    if not good.any(): return None
    i = np.where(good)[0][np.argmin(t[good])]
    return t[i], o + d * t[i], NAMES[OID[np.where(k)[0][i]]]
def plane_hit(o, d, axis, val):
    t = (val - o[axis]) / d[axis]; return o + d * t
def cam_wf(name, dz=0.048):
    c = json.load(open('/home/claude/do328/wc/_wf_finalcams.json'))['cams'][name]; R = np.array(c['R'])
    M = np.eye(4); M[:3, 0] = R[0]; M[:3, 1] = -R[1]; M[:3, 2] = -R[2]; M[:3, 3] = np.array(c['C']) + [0, 0, dz]
    return dict(M=M, f=c['f'], k1=0.0, pp=[c['W'] / 2 + c.get('cx', 0), c['H'] / 2 + c.get('cy', 0)])
