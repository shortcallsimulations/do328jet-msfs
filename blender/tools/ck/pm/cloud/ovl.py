# overlays: render (pinhole, scale s) -> warp to the photo's distortion -> id-edges on the photo; side by side
import sys, numpy as np, os
from PIL import Image, ImageFilter
from cams import load, photo
from geo import Cam, warp
R = '/mnt/user-data/uploads/do328jet/blender/review/pm/'
def scaled(cam, s):
    p = cam.p.copy(); p[6] *= s; p[7] *= s; p[8] *= s
    return Cam(p, int(round(cam.W * s)), int(round(cam.H * s)))
def id_edges(idimg):
    a = np.asarray(idimg.convert('RGB')).astype(int)
    e = np.zeros(a.shape[:2], bool)
    e[:, 1:] |= np.abs(a[:, 1:] - a[:, :-1]).max(-1) > 14; e[1:, :] |= np.abs(a[1:, :] - a[:-1, :]).max(-1) > 14
    return e
def make(name, s, sub='full', tag='full', C=None):
    C = C or load(); cam = C[name][0]; cs = scaled(cam, s)
    ev = Image.open(R + '%s/%s_%s_ev.png' % (sub, name, tag)).convert('RGB'); idm = Image.open(R + '%s/%s_%s_id.png' % (sub, name, tag)).convert('RGB')
    evw = Image.fromarray(warp(np.asarray(ev), cs).astype(np.uint8)); idw = Image.fromarray(warp(np.asarray(idm), cs).astype(np.uint8))
    ph = photo(name, C).resize((cs.W, cs.H), Image.LANCZOS)
    e = id_edges(idw); P = np.asarray(ph).copy(); P[e] = (255, 0, 255)
    return ph, evw, Image.fromarray(P)
if __name__ == '__main__':
    C = load(); os.makedirs('/tmp/claude-0/pm/ov', exist_ok=True)
    for name, s in (('gsf', 0.62), ('lg', 0.7), ('uhq', 0.28), ('hq', 0.26), ('n821', 0.7), ('p1', 1.0), ('tmj', 1.0)):
        ph, ev, ov = make(name, s, C=C)
        ph.save('/tmp/claude-0/pm/ov/%s_photo.jpg' % name, quality=90); ev.save('/tmp/claude-0/pm/ov/%s_rend.jpg' % name, quality=90); ov.save('/tmp/claude-0/pm/ov/%s_ovl.jpg' % name, quality=90)
        w = 900; a = ph.resize((w, int(ph.height * w / ph.width))); b = ev.resize(a.size); c = ov.resize(a.size)
        S = Image.new('RGB', (w * 3 + 16, a.height), 'white'); S.paste(a, (0, 0)); S.paste(b, (w + 8, 0)); S.paste(c, (2 * w + 16, 0)); S.save('/tmp/claude-0/pm/ov/%s_sbs.jpg' % name, quality=85)
        print(name, ph.size)
