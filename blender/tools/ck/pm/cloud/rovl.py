# region overlays: distorted photo region <- pinhole region render (Blender border crop), id edges in magenta
import json, sys, os, numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from cams import load, photo
from ovl import id_edges
RD = '/mnt/user-data/uploads/do328jet/blender/review/pm/'
def local_map(cam, s, box):
    x0, y0, x1, y1 = box; p = cam.p; f = p[6] * s; k1 = p[9]
    W, H = cam.W * s, cam.H * s
    v, u = np.mgrid[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)].astype(float)
    xd = (u - W / 2 - p[7] * s) / f; yd = (v - H / 2 - p[8] * s) / f; xn, yn = xd.copy(), yd.copy()
    for _ in range(8):
        q = 1 + k1 * (xn * xn + yn * yn); xn, yn = xd / q, yd / q
    return W / 2 + p[7] * s + f * xn, H / 2 + p[8] * s + f * yn
def region(name, tag, dbox, pbox, s, sub='reg', C=None, ph=None):
    C = C or load(); cam = C[name][0]
    up, vp = local_map(cam, s, dbox)
    ox, oy = pbox[0] * s, pbox[1] * s
    out = []
    for mode in ('ev', 'id'):
        im = np.asarray(Image.open(RD + '%s/%s_%s_%s.png' % (sub, name, tag, mode)).convert('RGB')).astype(float)
        order = 1 if mode == 'ev' else 0
        w = np.stack([map_coordinates(im[..., k], [vp - oy, up - ox], order=order, mode='nearest') for k in range(3)], -1)
        out.append(Image.fromarray(np.clip(w, 0, 255).astype(np.uint8)))
    ev, idw = out
    ph = ph or photo(name, C)
    x0, y0, x1, y1 = dbox; P = ph.resize((int(round(cam.W * s)), int(round(cam.H * s))), Image.LANCZOS).crop((int(x0 * s), int(y0 * s), int(x0 * s) + ev.width, int(y0 * s) + ev.height))
    e = id_edges(idw); A = np.asarray(P).copy(); A[e] = (255, 0, 255)
    return P, ev, Image.fromarray(A)
if __name__ == '__main__':
    from regions import R, R2
