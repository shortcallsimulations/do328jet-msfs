# wing surface grid overlays on a solved photo camera (R/C/f json)
import json, math, numpy as np, sys
from PIL import Image, ImageDraw, ImageFont
WG = {}; exec(open('/home/claude/do328/wing_geom.py').read(), WG); WG['init_foil'](open('/home/claude/do328/doa5.dat').read().splitlines())
class RC:
    def __init__(s, path):
        J = json.load(open(path)); s.R = np.array(J['R']); s.C = np.array(J['C']); s.f = J['f']; s.pp = J['pp']; s.W = J['W']; s.H = J['H']
    def proj(s, X):
        Xc = (np.atleast_2d(X)-s.C)@s.R.T; return np.c_[s.pp[0]+s.f*Xc[:, 0]/Xc[:, 2], s.pp[1]+s.f*Xc[:, 1]/Xc[:, 2]]
    def ray(s, u, v):
        d = s.R.T@np.array([(u-s.pp[0])/s.f, (v-s.pp[1])/s.f, 1.0]); return s.C, d/np.linalg.norm(d)
def wpt(bl, u, side=1, sgn=1):
    S = WG['sec'](bl); x, z = WG['sec_pts'](S, [u], side); return (sgn*bl, float(x[0]), float(z[0]))
def wpt_sta(bl, sta, side=1, sgn=1):
    S = WG['sec'](bl); return (sgn*bl, sta, WG['z_surf'](S, sta, side))
def overlay(cam, img, out, box, scale, bls, us=(), stas=(), side=1, sgn=1, bl_range=None, labels=True, extra=()):
    im = Image.open(img).convert('RGB').crop(box); im = im.resize((int(im.width*scale), int(im.height*scale)), Image.LANCZOS); d = ImageDraw.Draw(im)
    P = lambda q: ((q[0]-box[0])*scale, (q[1]-box[1])*scale)
    b0, b1 = bl_range or (min(bls), max(bls))
    for bl in bls:
        S = WG['sec'](bl); uu = np.linspace(0.0, 1.0, 60); x, z = WG['sec_pts'](S, uu, side)
        pts = cam.proj(np.c_[np.full(len(x), sgn*bl), x, z]); d.line([P(q) for q in pts], fill=(255, 0, 0), width=1)
        if labels: q = P(pts[0]); d.text((q[0]+3, q[1]+3), '%.2f' % bl, fill=(255, 0, 0))
    for u in us:
        bb = np.linspace(b0, b1, 80); pts = cam.proj(np.array([wpt(b, u, side, sgn) for b in bb])); d.line([P(q) for q in pts], fill=(0, 200, 255), width=1)
        if labels: q = P(pts[-1]); d.text((q[0]+3, q[1]-10), '%d%%' % round(u*100), fill=(0, 160, 255))
    for sta in stas:
        bb = [b for b in np.linspace(b0, b1, 80) if WG['le_sta'](b)+0.05 < sta < WG['te_sta'](b)-0.01]
        if len(bb) < 2: continue
        pts = cam.proj(np.array([wpt_sta(b, sta, side, sgn) for b in bb])); d.line([P(q) for q in pts], fill=(255, 200, 0), width=1)
        if labels: q = P(pts[0]); d.text((q[0]-30, q[1]-10), '%.3f' % sta, fill=(220, 160, 0))
    for (X, col) in extra:
        pts = cam.proj(np.array(X)); d.line([P(q) for q in pts], fill=col, width=1)
    im.save(out); return im.size
