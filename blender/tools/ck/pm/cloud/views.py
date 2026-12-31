# build the args json for _pm_rend_bg.py
import json, sys, numpy as np
from cams import load, to_blender
from geo import distort_map
def pin_box(cam, box, margin=6):
    """distorted photo box (x0,y0,x1,y1) -> pinhole box covering it"""
    x0, y0, x1, y1 = box; up, vp = distort_map(cam)
    a = up[y0:y1, x0:x1]; b = vp[y0:y1, x0:x1]
    return [int(max(0, np.floor(a.min()) - margin)), int(max(0, np.floor(b.min()) - margin)), int(min(cam.W, np.ceil(a.max()) + margin)), int(min(cam.H, np.ceil(b.max()) + margin))]
def view(name, cam, regions=None, scale=1.0, hide=None, modes=('ev', 'id'), **kw):
    v = to_blender(cam); v.update(name=name, scale=scale, hide=list(hide or []), modes=list(modes)); v.update(kw)
    v['regions'] = [[t] + pin_box(cam, b) for t, b in (regions or [])]
    return v
if __name__ == '__main__':
    C = load(); out = sys.argv[1]; dev_out = sys.argv[2]
    HIDE = ['CKPT_EFB', 'CKPT_Observer']
    V = []
    for k, sc in (('gsf', 0.62), ('lg', 0.7), ('uhq', 0.28), ('hq', 0.26), ('n821', 0.7), ('p1', 1.0), ('tmj', 1.0)):
        V.append(view(k, C[k][0], scale=sc, hide=HIDE))
    json.dump({'out': dev_out, 'views': V}, open(out, 'w'), indent=0)
    print(len(V))
