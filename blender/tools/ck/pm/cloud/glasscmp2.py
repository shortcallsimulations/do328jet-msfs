import json, numpy as np, sys
from PIL import Image
from scipy.ndimage import map_coordinates, binary_opening, label
from cams import load, photo
from rovl import local_map
from govl import decode, B3
C = load(); A = json.load(open('/mnt/user-data/outputs/_stage/b285/pm_b3.json'))
DD = {'uhq': [('top', (0, 0, 5820, 1300)), ('wL', (0, 0, 2100, 2300)), ('wR', (3720, 0, 5820, 2300))],
      'gsf': [('top', (0, 0, 2576, 760)), ('wL', (0, 0, 950, 1250)), ('wR', (1626, 0, 2576, 1250))],
      'lg': [('top', (0, 0, 2304, 520)), ('wL', (0, 0, 760, 950)), ('wR', (1544, 0, 2304, 950))]}
for v in A['views'][:3]:
    nm = v['name']; cam = C[nm][0]; s = v['scale']; ph = photo(nm, C)
    for (t, db), (t2, *pb) in zip(DD[nm], v['regions']):
        up, vp = local_map(cam, s, db); ox, oy = pb[0] * s, pb[1] * s
        k = decode(Image.open(B3 + '%s_%s_oid.png' % (nm, t)))
        kw = map_coordinates(k.astype(float), [vp - oy, up - ox], order=0, mode='nearest').astype(int)
        P = ph.resize((int(round(cam.W * s)), int(round(cam.H * s))), Image.LANCZOS).crop((int(db[0] * s), int(db[1] * s), int(db[0] * s) + kw.shape[1], int(db[1] * s) + kw.shape[0]))
        a = np.asarray(P).astype(int)
        win = (a.max(-1) < 34) if nm == 'uhq' else (a.min(-1) > 236)
        win = binary_opening(win, iterations=2); lab, n = label(win); sz = np.bincount(lab.ravel()); keep = np.zeros_like(win)
        for i in range(1, n + 1):
            if sz[i] > 8000: keep |= lab == i
        m = kw == 0; O = (a * 0.55).astype(np.uint8)
        O[m & keep] = (60, 160, 60); O[m & ~keep] = (255, 40, 40); O[~m & keep] = (40, 120, 255)
        Image.fromarray(O).save('/tmp/claude-0/pm/go/%s_%s_glass.jpg' % (nm, t), quality=88)
