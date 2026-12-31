import json, numpy as np, sys
from PIL import Image
from scipy.ndimage import map_coordinates, binary_opening, label
from cams import load, photo
from rovl import local_map
from govl import decode, B3
C = load(); ph = photo('uhq', C); cam = C['uhq'][0]; s = 0.6
A = json.load(open('/mnt/user-data/outputs/_stage/b285/pm_b3.json')); v = A['views'][0]
D = [('top', (0, 0, 5820, 1300)), ('wL', (0, 0, 2100, 2300)), ('wR', (3720, 0, 5820, 2300))]
for (t, db), (t2, *pb) in zip(D, v['regions']):
    up, vp = local_map(cam, s, db); ox, oy = pb[0] * s, pb[1] * s
    k = decode(Image.open(B3 + 'uhq_%s_oid.png' % t))
    kw = map_coordinates(k.astype(float), [vp - oy, up - ox], order=0, mode='nearest').astype(int)
    P = ph.resize((int(round(cam.W * s)), int(round(cam.H * s))), Image.LANCZOS).crop((int(db[0] * s), int(db[1] * s), int(db[0] * s) + kw.shape[1], int(db[1] * s) + kw.shape[0]))
    a = np.asarray(P).astype(int); dark = a.max(-1) < 34
    dark = binary_opening(dark, iterations=2)
    lab, n = label(dark); sizes = np.bincount(lab.ravel()); keep = np.zeros_like(dark)
    for i in range(1, n + 1):
        if sizes[i] > 20000: keep |= lab == i
    m = kw == 0
    O = (a * 0.55).astype(np.uint8)
    O[m & keep] = (60, 160, 60); O[m & ~keep] = (255, 40, 40); O[~m & keep] = (40, 120, 255)
    Image.fromarray(O).save('/tmp/claude-0/pm/go/uhq_%s_glass.jpg' % t, quality=90)
    print(t, 'model-only', int((m & ~keep).sum()), 'photo-only', int((~m & keep).sum()))
