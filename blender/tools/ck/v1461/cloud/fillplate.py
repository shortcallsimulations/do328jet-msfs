# v1.46.1 rev E: one fill plate per side behind the frame / panel-wing gap where the stow wall tip was (the author: "we are saving the
# deflector for the detail pass, so that area should just be filled in").  Flat plate in the main panel face plane, 3 mm forward of it
# (wing, panel patch, bezel, frame and stow wall stay in front), |BL| 0.545-0.745, WL 2.655-2.80, split exactly on a boundary line:
#   light lining (M_CkLiner) above, navy (M_CkPanel) below.  Boundary: just above the frame plate's lower edge (_zbr + 2 mm) inboard of
#   |BL| A_BL, then straight down to the panel wing's top edge at |BL| B_BL (where the trimmed stow wall starts), then along the wing.
# So the light frame runs on down to the side wall in one piece (the deflector's place) and the navy panel meets it on that line.
#   fillplate.py <in dump> <out dump> [A_BL=0.63] [B_BL=0.725] [B_WL=2.675]
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq147']
from dumpedit import Dump
from edits_v3 import split
from scipy.interpolate import PchipInterpolator
D = Dump(sys.argv[1]); A_BL = float(sys.argv[3]) if len(sys.argv) > 3 else 0.63; B_BL = float(sys.argv[4]) if len(sys.argv) > 4 else 0.725
B_WL = float(sys.argv[5]) if len(sys.argv) > 5 else 2.675
zbr = PchipInterpolator([0.30, 0.494, 0.50, 0.52, 0.551, 0.558, 0.58, 0.61, 0.66, 0.71, 0.76, 0.80], [2.80, 2.800, 2.786, 2.774, 2.767, 2.766, 2.757, 2.745, 2.726, 2.700, 2.672, 2.650])
A_WL = float(zbr(A_BL))
def bound(bl):
    bl = np.asarray(bl, float); z = zbr(np.minimum(bl, A_BL)) + 0.002
    t = np.clip((bl - A_BL) / (B_BL - A_BL), 0, 1); z = np.where(bl > A_BL, A_WL + 0.002 * (1 - t) + (B_WL - A_WL) * t, z)
    return np.where(bl > B_BL, B_WL - 0.6 * (bl - B_BL), z)
a, b, c = 0.0045, -0.1690, 3.7516; B1, B2, Z0, Z1, OFF, NU, NV = 0.545, 0.745, 2.655, 2.800, -0.003, 40, 30
rep = {}
for s, sg in (('R', -1), ('L', 1)):
    us = np.linspace(B1, B2, NU + 1); vs = np.linspace(Z0, Z1, NV + 1); T = []
    def P(u, v): x = sg * u; return [x, a * (-u) + b * v + c + OFF, v]
    for i in range(NU):
        for j in range(NV):
            T += [[P(us[i], vs[j]), P(us[i + 1], vs[j]), P(us[i], vs[j + 1])], [P(us[i + 1], vs[j]), P(us[i + 1], vs[j + 1]), P(us[i], vs[j + 1])]]
    T = np.array(T); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fl = n[:, 1] < 0; T[fl] = T[fl][:, [0, 2, 1]]
    T2, m2, side = split(T, np.zeros(len(T), np.int16), lambda Q: Q[:, 2] - bound(np.abs(Q[:, 0])))
    m2 = np.where(side, 1, 0).astype(np.int16)                        # 0 navy below, 1 light above
    n = np.cross(T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 0]); ar = np.linalg.norm(n, axis=1) / 2; k = ar > 1e-10; T2, m2 = T2[k], m2[k]
    n = np.cross(T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 0]); fl = n[:, 1] < 0; T2[fl] = T2[fl][:, [0, 2, 1]]
    name = 'CKPT_PanelFill_' + s
    if name in D.M: D.delete(name)
    D.add(name, T2, m2, ['M_CkPanel', 'M_CkLiner']); rep[s] = {'tris': len(T2), 'light': int((m2 == 1).sum())}
D.save(sys.argv[2]); print(json.dumps({'A': [A_BL, round(A_WL, 4)], 'B': [B_BL, B_WL], **rep}))
