# v1.46.1 rev D: stow wall tip trimmed back to |BL| >= B0 (exact split on the plane |x| = B0, both sides).  Inboard of that the stow
# wall's upper cove formed a second light spike under the frame's tip, pointing at the PFD corner - the author: "not sure what that second
# protrusion is"; it reads as the light deflector he asked to leave out.  The navy panel patch behind shows there instead.
#   stow_tip.py <in dump> <out dump> [B0=0.70]
import sys, json, numpy as np; sys.path[:0] = ['/home/claude/do328/sq142', '/home/claude/do328/sq147']
from dumpedit import Dump
from edits_v3 import split, area
src, out = sys.argv[1:3]; B0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.70
D = Dump(src); rep = {}
for n in ('CKPT_StowWall_L', 'CKPT_StowWall_R'):
    T, mi = D.tris(n); A0 = area(T).sum()
    T2, m2, k = split(T, mi, lambda P: np.abs(P[:, 0]) - B0); T2, m2 = T2[k], m2[k]; keep = area(T2) > 1e-11
    T2, m2 = T2[keep], m2[keep]; c = T2.mean(1); nn = np.cross(T2[:, 1] - T2[:, 0], T2[:, 2] - T2[:, 0]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-30
    base = (np.abs(c[:, 0]) < B0 + 0.012) & (c[:, 2] < 2.70) & (np.abs(nn[:, 2]) > 0.85)   # flat base row at the cut end (bright speck)
    T2, m2 = T2[~base], m2[~base]; keep = np.ones(len(T2), bool)
    D.set(n, T2[keep], m2[keep], D.mats(n)); rep[n] = {'before': len(T), 'after': int(keep.sum()), 'removed_cm2': round((A0 - area(T2[keep]).sum()) * 1e4, 1), 'base_faces': int(base.sum())}
D.save(out); print(json.dumps(rep))
