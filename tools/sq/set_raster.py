# UV raster of one texture set from the deployed exterior glTF (rest pose, skinned parts posed by their skin):
#   python3 set_raster.py <exterior dir> <material indices comma> <N> <out prefix>
import sys, json, subprocess, numpy as np
sys.path.insert(0, '/home/claude/do328/lodi')
from gltf_io import Gltf
from dump_scene import skinned
EXT, MATS, N, PRE = sys.argv[1], [int(x) for x in sys.argv[2].split(',')], int(sys.argv[3]), sys.argv[4]
g = Gltf(EXT + '/DO328JET_Exterior.gltf'); T = []; NODE = []
for ni, pi, mi, Pw, Nw, I, uv, Pl, Nl in g.prims():
    if mi not in MATS or uv is None: continue
    if 'skin' in g.j['nodes'][ni]: Pw = skinned(g, ni, pi, Pl)
    t = np.zeros((len(I), 3, 8), np.float32); t[:, :, 0:2] = uv[I]; t[:, :, 2:5] = Pw[I]; t[:, :, 5:8] = Nw[I]
    T.append(t); NODE.append(np.full(len(I), ni, np.int32))
T = np.concatenate(T); NODE = np.concatenate(NODE)
T.tofile(PRE + '_tris.f32'); np.save(PRE + '_node.npy', NODE)
subprocess.run(['/home/claude/do328/liv5/rast', str(N), PRE + '_tris.f32', str(len(T)), PRE], check=True)
tid = np.fromfile(PRE + '_tid.i32', np.int32); print('tris', len(T), 'covered', int((tid >= 0).sum()), 'conflict', int(np.fromfile(PRE + '_cfl.u8', np.uint8).sum()))
