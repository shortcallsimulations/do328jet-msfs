# livery r3 (v1.57 review): FUS set + 8K raster for the v1.57 export (door UVs r5, radome 3 mm aft, seal / corner faces).  Old triangles
# are matched to the deployed-before-gear-doors set (liv5/set_FUS.npz, 468,129) by (node name, UV to 1e-5) - the radome moved 3 mm, so
# position is not part of the key; old ones keep their order + sliver filter, then new non-door (seal / corner), then the doors (last).
#   -> sets_v157/set_FUS_ord.npz, counts.json, /tmp/claude-0/g5_FUS_*
import numpy as np, subprocess, json
from collections import Counter
b = np.load('/home/claude/do328/gd/sets_v157/set_FUS.npz'); a = np.load('/home/claude/do328/liv5/set_FUS.npz'); bad = np.load('/tmp/claude-0/tl_FUS_bad.npy')
def key(S):
    nm = S['names'].astype(str)[S['PART']]; q = np.round(S['UV'].reshape(len(S['UV']), -1) * 1e5).astype(np.int64)
    return [n + ':' + r.tobytes().hex() for n, r in zip(nm, q)]
ka = {}
for i, k in enumerate(key(a)): ka.setdefault(k, []).append(i)
kb = key(b)
pn = b['names'][b['PART']].astype(str)
door = np.char.startswith(pn, 'MLG_Door') | np.char.startswith(pn, 'NLG_FrontDoor') | np.char.startswith(pn, 'NLG_RearDoor')
# keys shared by several old triangles (same UVs, e.g. collapsed / overlapping ones) are handed out in order
old_idx = np.full(len(kb), -1); matched = np.zeros(len(kb), bool); ptr = {}
for i, k in enumerate(kb):
    if door[i] or k not in ka: continue
    j = ptr.get(k, 0)
    if j < len(ka[k]): old_idx[i] = ka[k][j]; ptr[k] = j + 1; matched[i] = True
newnd = ~matched & ~door
print('new tris', len(kb), 'matched old', int(matched.sum()), 'of', sum(len(v) for v in ka.values()), 'doors', int(door.sum()), 'new non-door', int(newnd.sum()))
print('new non-door parts', Counter(pn[newnd]).most_common(6))
dp = np.abs(b['P'][matched] - a['P'][old_idx[matched]]).max(axis=(1, 2)); print('matched position change > 0.1 mm:', int((dp > 1e-4).sum()), Counter(pn[matched][dp > 1e-4]).most_common(4))
om = np.nonzero(matched)[0]; om = om[np.argsort(old_idx[om])]
order = np.r_[om, np.nonzero(newnd)[0], np.nonzero(door)[0]]
d = {k: b[k][order] for k in ('UV', 'P', 'N', 'PART', 'SS')}
n_old, n_new, n_door = len(om), int(newnd.sum()), int(door.sum())
np.savez_compressed('/home/claude/do328/gd/sets_v157/set_FUS_ord.npz', names=b['names'], **d)
T = np.concatenate([d['UV'], d['P'], d['N']], -1).astype(np.float32)
B = np.zeros(len(T), bool); B[:n_old] = bad[old_idx[om]]; T[B, :, 0:2] = T[B, 0:1, 0:2]
T.tofile('/tmp/claude-0/g5_FUS_tris.f32')
subprocess.run(['/home/claude/do328/liv5/rast', '8192', '/tmp/claude-0/g5_FUS_tris.f32', str(len(T)), '/tmp/claude-0/g5_FUS'], check=True)
tid = np.fromfile('/tmp/claude-0/g5_FUS_tid.i32', np.int32); old = np.fromfile('/tmp/claude-0/tl8_FUS_tid.i32', np.int32)
m_old = (tid >= 0) & (tid < n_old); same = m_old & (old_idx[om][np.clip(tid, 0, n_old - 1)] == old)
nw = tid >= n_old; tk = nw & (old >= 0)
pn0 = a['names'].astype(str)[a['PART']]
print('texels', int((tid >= 0).sum()), 'old-owned', int(m_old.sum()), 'equal to old raster', int(same.sum()), 'old covered', int((old >= 0).sum()),
      'new-owned', int(nw.sum()), 'of which were old-covered', int(tk.sum()), Counter(pn0[old[tk]]).most_common(8))
json.dump({'n_old': n_old, 'n_new': n_new, 'n_door': n_door}, open('/home/claude/do328/gd/sets_v157/counts.json', 'w'))
