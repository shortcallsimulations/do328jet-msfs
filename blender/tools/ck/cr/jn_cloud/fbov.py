import numpy as np, sys
from PIL import Image, ImageDraw
from cams import CAMS, PHOTO, proj
ZS = [(2.872, (0, 255, 0)), (2.878, (0, 255, 255)), (2.884, (255, 255, 0)), (2.890, (255, 0, 0))]
def ov(k, xr=(0.28, 0.68), y=3.379, scale=3, pad=60, out=None, render=None):
    c = CAMS[k]; src = render or PHOTO[k]
    im = Image.open(src).convert('RGB').resize((c['W'], c['H']))
    xs = np.linspace(xr[0], xr[1], 41)
    allp = np.vstack([proj(k, np.c_[xs, np.full_like(xs, y), np.full_like(xs, z)]) for z, _ in ZS])
    u0, v0 = allp.min(0) - pad; u1, v1 = allp.max(0) + pad
    box = [int(max(u0, 0)), int(max(v0, 0)), int(min(u1, c['W'])), int(min(v1, c['H']))]
    im = im.crop(box).resize((int((box[2]-box[0])*scale), int((box[3]-box[1])*scale)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for z, col in ZS:
        uv = (proj(k, np.c_[xs, np.full_like(xs, y), np.full_like(xs, z)]) - box[:2])*scale
        for p in uv: d.point((p[0], p[1]), fill=col); d.ellipse([p[0]-1.5, p[1]-1.5, p[0]+1.5, p[1]+1.5], outline=col)
    for x in [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.64]:
        uv = (proj(k, np.array([[x, y, 2.80], [x, y, 2.83]])) - box[:2])*scale; d.line([tuple(p) for p in uv], fill=(255, 0, 255), width=2)
    im.save(out or 'fbov_%s.jpg' % k, quality=92); return box
if __name__ == '__main__':
    for k in sys.argv[1].split(','): print(k, ov(k, scale=float(sys.argv[2]) if len(sys.argv) > 2 else 3))
