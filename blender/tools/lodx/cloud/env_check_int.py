# interior click spots (invisible + Collision material) vs the FUS envelope: every one must be INSIDE it (else the envelope is between
# the cockpit / cabin camera and the click spot).  Winding-number test on the camera-side faces (normal towards the fuselage axis).
import sys, numpy as np
sys.path.insert(0, '/home/claude/do328/lodx'); sys.path.insert(0, '/home/claude/do328/msfs/lod')
from env_click_check import winding, load_env
from gltf_io import Gltf
env = load_env(sys.argv[2]); V, F = env['FUS']; gi = Gltf(sys.argv[1]); mats = gi.j['materials']; bad = []; tot = 0
for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in gi.prims():
    if mi is None or 'ASOBO_tags' not in mats[mi].get('extensions', {}): continue
    u = np.unique(I); P = Pw[u]; N = Nw[u]; tot += 1
    rad = P.copy(); rad[:, 2] = 0; rad[:, 1] -= 0.05   # from the fuselage axis (BL 0, WL 2.55)
    cam = np.einsum('ij,ij->i', rad, N) / np.maximum(np.linalg.norm(rad, axis=1) * np.linalg.norm(N, axis=1), 1e-9) < -0.3
    allP = P; P = P[cam]
    if not len(P): continue
    w = winding(P, V, F); out = int((w < 0.5).sum())
    if out: bad.append((out, len(P), gi.j['nodes'][ni].get('name', '')))
bad.sort(reverse=True); print('click prims', tot, 'with vertices outside the envelope:', len(bad)); [print(' ', b) for b in bad[:30]]
