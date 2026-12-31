import numpy as np, json, sys
sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/photosolve/sw'); sys.path.insert(0, '/home/claude/do328/pst'); sys.path.insert(0, '/home/claude/do328/apost')
import idview, rast
from aframe import to_a
from PIL import Image
R = sys.argv[2]; fd = np.load(R + '/foot_L.npz'); V = fd['V'].astype(float); F = fd['F']
J = json.load(open(R + '/sill_L.json')); TMIN, TMAX = J['col_t']; HP = np.array(J['col_hull_tw'])
T = V[F]; A = to_a(T.mean(1))
cat = np.where((A[:, 1] >= TMIN) & (A[:, 1] <= TMAX) & (A[:, 2] >= 0.004), 0, np.where((A[:, 1] >= TMIN) & (A[:, 1] <= TMAX), 1, 2))
cols = np.array([[0.9, 0.3, 0.3], [0.3, 0.9, 0.3], [0.7, 0.7, 0.9]])[cat]
Z = np.load('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.npz'); JJ = json.load(open('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.json'))
names = JJ['objects']; k = np.isin(Z['oid'], [names.index(n) for n in ('CKPT_APost_L', 'GLASS_Cockpit')])
T2 = np.concatenate([T, Z['tris'][k].astype(float)]); C2 = np.concatenate([cols, np.full((k.sum(), 3), 0.35)]); O2 = np.concatenate([np.zeros(len(T), int), np.ones(k.sum(), int)])
Vw = json.load(open('/home/claude/do328/photosolve/post/pst_views2.json'))
out = []
for v in sys.argv[3].split(','):
    C, Tg, fov = Vw[v]['look']; c = idview.look_cam(C, Tg, fov, 800, 550)
    r = rast.render(c, T2, C2, O2, np.ones(len(T2), bool), supersample=1); E = rast.edges(r, crease_deg=35)
    img = (r['rgb'] * 255).astype(np.uint8); img[E] = (img[E] * 0.5).astype(np.uint8); out.append(Image.fromarray(img))
W, H = out[0].size; o = Image.new('RGB', (W * len(out) + 6 * (len(out) - 1), H))
for i, im in enumerate(out): o.paste(im, (i * (W + 6), 0))
o.save(sys.argv[1]); print('cats', np.bincount(cat))
