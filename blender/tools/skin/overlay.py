# overlay.py <photo> <cam.json> <out.png> [scale] : frame-station curves (cyan, labelled) + constant-angle lines (yellow, every 10 deg)
import sys, json, math, numpy as np; sys.path.insert(0, '/home/claude/do328/ns'); sys.path.insert(0, '/home/claude/do328/skin/sv')
from PIL import Image, ImageDraw, ImageFont
from fsurf import section, at, FR, Y, ZC
from geo import Cam
ph, cj, out = sys.argv[1:4]; sc = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
c = json.load(open(cj)); cam = Cam(c['p'], c['W'], c['H']); C = np.array(c['p'][:3])
im = Image.open(ph).convert('RGB'); im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
fn = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', max(10, int(11 * sc)))
def zc_at(y): return float(np.interp(y, Y[~np.isnan(ZC)], ZC[~np.isnan(ZC)]))
def vis(P):
    zc = np.array([zc_at(p[1]) for p in P]); n = np.stack([P[:, 0], np.zeros(len(P)), P[:, 2] - zc], 1); n /= np.linalg.norm(n, axis=1)[:, None]
    return ((C - P) * n).sum(1) > 0
def poly(P, col, w=1):
    v = vis(P); uv = cam.proj(P) * sc
    for k in range(len(P) - 1):
        if v[k] and v[k + 1] and np.linalg.norm(uv[k + 1] - uv[k]) < 60 * sc: d.line([tuple(uv[k]), tuple(uv[k + 1])], fill=col, width=w)
    return uv, v
for k, s in FR.items():
    P, th = section(s / 1000.0)
    if len(P) < 5: continue
    o = np.argsort(th); P = P[o]
    uv, v = poly(P, (0, 255, 255, 150))
    if v.any():
        top = at(s / 1000.0, 20.0)
        if top is not None:
            q = cam.proj(top[None])[0] * sc; d.text((q[0] - 8 * sc, q[1] - 16 * sc), k, fill=(0, 255, 255, 255), font=fn)
for thd in range(20, 180, 10):
    P = [at(y, thd) for y in np.arange(2.06, 18.0, 0.05)]; P = np.array([p for p in P if p is not None])
    uv, v = poly(P, (255, 220, 0, 110))
    vv = np.where(v)[0]
    if len(vv):
        q = uv[vv[-1]]; d.text((q[0] + 3, q[1] - 6 * sc), '%d' % thd, fill=(255, 220, 0, 255), font=fn)
Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB').save(out, quality=92)
print(out, im.size)
