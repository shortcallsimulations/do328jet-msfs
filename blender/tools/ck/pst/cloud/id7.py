# object-id views of the r7c review dump (cloud) - which object makes each artifact
import numpy as np, json, sys, math
sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/photosolve/sw'); sys.path.insert(0, '/home/claude/do328/pst')
import idview, rays
Z = np.load('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.npz'); J = json.load(open('/mnt/user-data/uploads/do328jet/blender/review/pst_r7c/dump_r7c.json'))
idview.T = Z['tris'].astype(float); idview.OID = Z['oid']; idview.NAMES = J['objects']
V = json.load(open('/home/claude/do328/photosolve/post/pst_views2.json'))
out = sys.argv[1]; views = sys.argv[2].split(',')
for k in views:
    C, Tg, fov = V[k]['look']; W, H = V[k].get('W', 1600), V[k].get('H', 1100)
    idview.idview(C, Tg, fov, '%s/id7_%s.png' % (out, k), W=W // 2, H=H // 2)
    print(k)
