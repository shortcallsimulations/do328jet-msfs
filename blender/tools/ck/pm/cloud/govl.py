# group-coloured object outlines (exact object ids) on the photo, through the solved camera
import json, numpy as np, sys
from PIL import Image
from scipy.ndimage import map_coordinates
from cams import load, photo
from rovl import local_map
B3 = '/mnt/user-data/uploads/do328jet/blender/review/pm/b3/'
NAMES = {int(k): v for k, v in json.load(open(B3 + '_oid_names.json')).items()}
GROUPS = [('frame', ('CKPT_WFWindshield', 'CKPT_WFSideWin', 'CKPT_WFAPost', 'CKPT_APost', 'CKPT_Reveal', 'CKPT_PostFlange'), (255, 230, 0)),
          ('rail', ('CKPT_VisorRail',), (0, 255, 255)), ('pad', ('CKPT_CeilPad',), (0, 255, 60)), ('liner', ('CKPT_Liner',), (120, 255, 160)),
          ('post', ('CKPT_CentrePost', 'CKPT_PostPlacards', 'CKPT_StbyCompass'), (255, 140, 0)), ('oh', ('OH_',), (255, 0, 255)),
          ('gs', ('CKPT_Glareshield', 'GS_', 'CKPT_GS', 'CKPT_WSFrame'), (60, 120, 255)), ('lamp', ('CKPT_ReadLt', 'CKPT_DomeLt'), (255, 40, 40))]
def group_of(name):
    for g, pre, col in GROUPS:
        if name.startswith(pre): return g, col
    return 'other', (230, 230, 230)
def decode(img):
    a = np.asarray(img.convert('RGB')).astype(int); return a[..., 0] * 256 + a[..., 1]
def overlay(name, tag, dbox, pbox, s, C, ph, only=None, thick=1):
    cam = C[name][0]; up, vp = local_map(cam, s, dbox); ox, oy = pbox[0] * s, pbox[1] * s
    k = decode(Image.open(B3 + '%s_%s_oid.png' % (name, tag)))
    kw = map_coordinates(k.astype(float), [vp - oy, up - ox], order=0, mode='nearest').astype(int)
    x0, y0 = dbox[0], dbox[1]
    P = ph.resize((int(round(cam.W * s)), int(round(cam.H * s))), Image.LANCZOS).crop((int(x0 * s), int(y0 * s), int(x0 * s) + kw.shape[1], int(y0 * s) + kw.shape[0]))
    A = np.asarray(P).copy(); e = np.zeros(kw.shape, bool)
    e[:, 1:] |= kw[:, 1:] != kw[:, :-1]; e[1:, :] |= kw[1:, :] != kw[:-1, :]
    if thick > 1:
        from scipy.ndimage import binary_dilation; e = binary_dilation(e, iterations=thick - 1)
    cols = {}
    for kk in np.unique(kw[e]):
        g, col = group_of(NAMES.get(int(kk), ''))
        cols[int(kk)] = (g, col)
    # colour each edge pixel by the object on either side that belongs to a named group (prefer non-other)
    kn = np.roll(kw, 1, 1)
    for yy, xx in zip(*np.nonzero(e)):
        a, b = int(kw[yy, xx]), int(kn[yy, xx])
        ga = group_of(NAMES.get(a, '')); gb = group_of(NAMES.get(b, ''))
        g, col = ga if ga[0] != 'other' else gb
        if only and g not in only: continue
        A[yy, xx] = col
    return Image.fromarray(A), kw
