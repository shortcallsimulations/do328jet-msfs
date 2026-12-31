# DO328JET EFB plan view: trace the top-view silhouettes of our own exterior (paint-kit shell, plan_render.py) into SVG paths.
#   python3 trace_plan.py <render dir> <out.json>
# Frame: render 2400 px = 24 m, centre = Blender (0, 1.1); screen right = aircraft right, screen up = nose.  Model glTF (x + left, z + fwd):
#   px = 1200 - 100 x ; py = 1200 - 100 (z + 1.1)
import sys, json, os
import numpy as np, cv2
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
parts = {'fus': 'DO328JET_Fuselage', 'wing': 'DO328JET_Wings', 'nac': 'DO328JET_Nacelles', 'tail': 'DO328JET_Tail', 'glass': 'DO328JET_Glass_reference', 'gear': 'DO328JET_GearDoors'}
res = {'size': 2400, 'm_per_px': 0.01, 'paths': {}}
def path_of(mask, eps, min_area):
    m = (mask > 127).astype(np.uint8) * 255
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in cs:
        if cv2.contourArea(c) < min_area: continue
        a = cv2.approxPolyDP(c, eps, True).reshape(-1, 2)
        d.append('M' + ' '.join('%d %d' % (x, y) for x, y in a) + 'Z')
    return ' '.join(d)
for k, n in parts.items():
    a = np.array(Image.open(os.path.join(src, 'plan_%s.png' % n)))[:, :, 3]
    res['paths'][k] = path_of(a, 2.0 if k != 'glass' else 1.0, 40 if k != 'glass' else 4)
a = np.array(Image.open(os.path.join(src, 'plan_ALL.png')))[:, :, 3]
res['paths']['all'] = path_of(a, 2.0, 400)
# (mk_plan_ts.py splits the nacelles, wings and fuselage sections)
json.dump(res, open(out, 'w'))
print({k: len(v) for k, v in res['paths'].items()})
