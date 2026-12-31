# Shade vs reveal check (background, read only): for every CAB_Shade_*: radius / angle span about its pivot axis, and where the reveal
# (CAB_WinBezels near the window's centre section) crosses the shade's cylinder at the top and bottom.  -> json
import bpy, sys, json, math, numpy as np
out = sys.argv[sys.argv.index('--') + 1]
bz = bpy.data.objects['CAB_WinBezels']; M = np.array(bz.matrix_world)
co = np.empty(len(bz.data.vertices) * 3); bz.data.vertices.foreach_get('co', co); B = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
res = {}
for o in sorted([o for o in bpy.data.objects if o.name.startswith('CAB_Shade_')], key=lambda o: o.name):
    piv = np.array(o.matrix_world.translation); side = 1 if o.name.startswith('CAB_Shade_L') else -1
    Mo = np.array(o.matrix_world); c2 = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', c2); S = c2.reshape(-1, 3) @ Mo[:3, :3].T + Mo[:3, 3]
    rs = np.hypot(S[:, 0] * side, S[:, 2] - piv[2]); ph = np.degrees(np.arctan2(S[:, 2] - piv[2], S[:, 0] * side))
    yc = float(np.mean(S[:, 1])); R = float(np.median(rs))
    sel = (np.abs(B[:, 1] - yc) < 0.015) & (B[:, 0] * side > 0.8)
    P = B[sel]; rp = np.hypot(P[:, 0] * side, P[:, 2] - piv[2]); pp = np.degrees(np.arctan2(P[:, 2] - piv[2], P[:, 0] * side))
    # reveal points within +-6 mm of the shade radius -> top / bottom crossing angles
    near = np.abs(rp - R) < 0.006
    top = float(pp[near & (pp > 15)].min()) if (near & (pp > 15)).any() else None      # lowest reveal point on the top wall at R
    bot = float(pp[near & (pp < 15)].max()) if (near & (pp < 15)).any() else None
    res[o.name] = dict(y=round(yc, 3), R=round(R, 4), R_rng=[round(float(rs.min()), 4), round(float(rs.max()), 4)], phi=[round(float(ph.min()), 2), round(float(ph.max()), 2)],
                       keys=list(o.get('anim_keys', [])), reveal_top_at_R=None if top is None else round(top, 2), reveal_bot_at_R=None if bot is None else round(bot, 2),
                       reveal_r=[round(float(rp.min()), 4), round(float(rp.max()), 4)])
json.dump(res, open(out, 'w'), indent=1); print('SHADE_CHK_DONE')
