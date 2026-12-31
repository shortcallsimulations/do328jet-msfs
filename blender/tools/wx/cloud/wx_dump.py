# Light weathering (option B) step 1: texel maps of the FUSELAGE / WINGS / TAIL / NACELLES sets from the exterior glTF (rest pose,
# skinned parts posed by their skin) + streak sources (cabin windows from the glass, door bottoms).
#   python3 wx_dump.py <exterior.gltf> <out dir>
import sys, os, json, subprocess, numpy as np
sys.path.insert(0, '/home/claude/do328/msfs/lod')
from gltf_io import Gltf
from dump_scene import skinned
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
GL, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
SETS = {'FUS': ('TEX_FUSELAGE', 4096), 'WNG': ('TEX_WINGS', 2048), 'TAIL': ('TEX_TAIL', 2048), 'NAC': ('TEX_NACELLES', 2048)}
g = Gltf(GL); tris = {k: [] for k in SETS}; glass = []; doors = {}
for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
    name = g.j['materials'][mi]['name'] if mi is not None and mi >= 0 else ''; node = g.j['nodes'][ni].get('name', '')
    if 'skin' in g.j['nodes'][ni]: Pw = skinned(g, ni, pi, Pl)
    T = I.reshape(-1, 3)
    if name.startswith('MX_M_Glass'): glass.append(Pw[T])
    if node.startswith(('DOOR_Main_L', 'DOOR_Service_R', 'DOOR_Baggage_L', 'HATCH_TypeIII')) and node.count('_') <= 2:
        doors.setdefault(node, []).append(Pw[np.unique(I)])
    for k, (tag, N) in SETS.items():
        if tag in name and uv is not None:
            A = np.zeros((len(T), 3, 8), np.float32); A[:, :, 0:2] = uv[T]; A[:, :, 2:5] = Pw[T]; A[:, :, 5:8] = Nw[T]; tris[k].append(A)
rep = {}
for k, (tag, N) in SETS.items():
    A = np.concatenate(tris[k]); pre = os.path.join(OUT, k); A.tofile(pre + '_tris.f32')
    subprocess.run(['/home/claude/do328/liv5/rast', str(N), pre + '_tris.f32', str(len(A)), pre], check=True)
    tid = np.fromfile(pre + '_tid.i32', np.int32); rep[k] = dict(tris=len(A), N=N, covered=int((tid >= 0).sum()))
# cabin windows: glass components on the fuselage sides
G = np.concatenate(glass).reshape(-1, 3); q = np.round(G / 0.002).astype(np.int64); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel()
F = inv.reshape(-1, 3); n = inv.max() + 1
M = coo_matrix((np.ones(len(F) * 3), (np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]])), shape=(n, n))
nc, lab = connected_components(M, directed=False); fl = lab[F[:, 0]]; wins = []
for c in range(nc):
    P = G.reshape(-1, 3, 3)[fl == c].reshape(-1, 3); lo, hi = P.min(0), P.max(0); ctr = (lo + hi) / 2
    sta = 9.887 - ctr[2]; wl = ctr[1] + 2.5
    if abs(ctr[0]) > 0.85 and 4.6 < sta < 17.5 and 2.2 < wl < 3.4 and (hi - lo).max() < 0.6:
        wins.append(dict(STA=round(float(sta), 3), BL=round(float(ctr[0]), 3), WL_bot=round(float(lo[1] + 2.5), 3), w=round(float(hi[2] - lo[2]), 3)))
wins.sort(key=lambda w: (np.sign(w['BL']), w['STA']))
dr = {}
for k, v in doors.items():
    P = np.concatenate(v); lo, hi = P.min(0), P.max(0)
    dr[k] = dict(STA0=round(float(9.887 - hi[2]), 3), STA1=round(float(9.887 - lo[2]), 3), BL=round(float(P[:, 0].mean()), 3), WL_bot=round(float(lo[1] + 2.5), 3), WL_top=round(float(hi[1] + 2.5), 3))
rep['windows'] = wins; rep['doors'] = dr
json.dump(rep, open(os.path.join(OUT, 'wx_dump.json'), 'w'), indent=1)
print({k: v for k, v in rep.items() if k not in ('windows',)}); print('windows', len(wins), wins[:3])
