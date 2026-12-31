import numpy as np, json, sys
sys.path.insert(0, '/home/claude/do328/pst'); from rays import proj, cam_uhq, cam_wf
def model_lines(path='/home/claude/do328/pst/r7/sill_profile_L.json'):
    P = json.load(open(path)); R = np.array(P['rows']); y = R[:, 0]
    G = np.c_[R[:, 5], y, R[:, 6]]; N = np.c_[R[:, 4], y, R[:, 2]]; C = np.c_[R[:, 3], y, R[:, 1]]
    return {'glass': G, 'nose': N, 'crease': C}, y
PICKS = {'uhq': {'glass': [(0, 1677), (100, 1645), (300, 1585)], 'nose': [(0, 1890), (200, 1825), (450, 1750)], 'crease': [(0, 1975), (200, 1925), (325, 1900)]},
         'capt': {'glass': [(112, 147), (60, 150)], 'crease': [(112, 176), (60, 180)]},
         'blue': {'crease': [(117.5, 382.5)]}}
CAMS = {'uhq': cam_uhq(), 'capt': cam_wf('capt'), 'blue': cam_wf('blue')}
def compare(path='/home/claude/do328/pst/r7/sill_profile_L.json', verbose=True):
    L, y = model_lines(path); out = []
    for cn, d in PICKS.items():
        cam = CAMS[cn]
        for ln, pts in d.items():
            uv = proj(cam, L[ln][(y >= 3.53)])
            for u, v in pts:
                i = np.argsort(np.abs(uv[:, 0] - u))[:2]
                if np.abs(uv[i[0], 0] - u) > 30: out.append((cn, ln, u, v, None)); continue
                vm = np.interp(u, uv[i, 0][np.argsort(uv[i, 0])], uv[i, 1][np.argsort(uv[i, 0])]) if uv[i[0], 0] != uv[i[1], 0] else uv[i[0], 1]
                out.append((cn, ln, u, v, round(float(vm - v), 1)))
    if verbose:
        for r in out: print('%-5s %-7s photo (%6.1f,%6.1f)  model-photo dv %s' % r)
    return out
if __name__ == '__main__': compare(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/do328/pst/r7/sill_profile_L.json')
