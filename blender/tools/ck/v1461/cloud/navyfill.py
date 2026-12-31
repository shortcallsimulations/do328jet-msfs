# v1.46.1 rev D: navy fill behind the frame / panel-wing gap inboard of the trimmed stow wall (both sides).  A flat plate in the main
# panel face plane, 3 mm forward of it (so the panel wing, panel patch, bezel and frame all stay in front), |BL| B1..B0+0.01,
# WL Z0..Z1.  It only shows where the stow wall tip used to be and hides the liner further forward.  New object CKPT_PanelFill_L/R.
#   navyfill.py <in dump> <out dump> [B0=0.70]
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142']
from dumpedit import Dump
D = Dump(sys.argv[1]); B0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.70
a, b, c = 0.0045, -0.1690, 3.7516                       # F/O panel face: STA = a x + b z + c (fit on CKPT_PanelWing_R aft faces)
B1, B2, Z0, Z1, OFF, NU, NV = 0.545, B0 + 0.01, 2.655, 2.800, -0.003, 12, 10
for s, sg in (('R', -1), ('L', 1)):
    us = np.linspace(B1, B2, NU + 1); vs = np.linspace(Z0, Z1, NV + 1); T = []
    def P(u, v): x = sg * u; return [x, a * (-x if sg > 0 else x) + b * v + c + OFF, v]   # mirror the plane for the LH side
    for i in range(NU):
        for j in range(NV):
            p00, p10, p01, p11 = P(us[i], vs[j]), P(us[i + 1], vs[j]), P(us[i], vs[j + 1]), P(us[i + 1], vs[j + 1])
            T += [[p00, p10, p01], [p10, p11, p01]]
    T = np.array(T); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); fl = n[:, 1] < 0; T[fl] = T[fl][:, [0, 2, 1]]   # face aft (+STA)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); assert (n[:, 1] > 0).all(), s
    D.set('CKPT_PanelFill_' + s, T, np.zeros(len(T), np.int16), ['M_CkPanel'], colls=['INT_MainPanel'])
    print(s, len(T), 'STA %.4f..%.4f' % (T[:, :, 1].min(), T[:, :, 1].max()))
D.save(sys.argv[2])
