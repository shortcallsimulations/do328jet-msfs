# merge a seat preview npz (from build_crewseat4 preview) into the cockpit dump -> /tmp/claude-0/seat2/d_<tag>.npz
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from dumpedit import Dump
prev, tag = sys.argv[1], sys.argv[2]
D = Dump('/mnt/user-data/uploads/do328jet/_stage/v1462/ck_objs_v1462.npz')
Z = np.load(prev); M = json.load(open(prev + '.json'))
for n in ['CKPT_Seat_L', 'CKPT_Seat_R', 'CKPT_SeatArm_L_In', 'CKPT_SeatArm_L_Out', 'CKPT_SeatArm_R_In', 'CKPT_SeatArm_R_Out']: D.delete(n)
for n, m in M.items():
    D.set(n, Z[n + '__T'], Z[n + '__mi'], m['mats'], colls=m['colls'])
import os, math
FOLD = float(os.environ.get('FOLD', '0'))
if FOLD:
    PIV = {'L_In': (0.204, 4.16, 2.422), 'L_Out': (0.728, 4.16, 2.422), 'R_In': (-0.204, 4.16, 2.422), 'R_Out': (-0.728, 4.16, 2.422)}
    for k, p in PIV.items():
        n = 'CKPT_SeatArm_' + k; T, mi = D.tris(n); p = np.array(p); a = math.radians(FOLD)
        R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        D.set(n, (T - p) @ R.T + p, mi, D.mats(n))
D.save('/tmp/claude-0/seat2/d_%s.npz' % tag)
print({n: m['n'] for n, m in M.items()})
