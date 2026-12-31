import sys, json, numpy as np
sys.path.insert(0, '/home/claude/do328/ns'); from geo import *; import surf; from bump import apply
from PIL import Image, ImageDraw
def cam_of(n):
    c = json.load(open('/home/claude/do328/ns/cams/%s.json' % n)); return Cam(c['p'], c['W'], c['H'])
def sil_uv(cam, X=None, Z=None, ymax=5.6):
    out = []
    for side in (-1, 1):
        pts = surf.silhouette(cam, side=side, X_=X, Z_=Z, ymax=ymax)
        if pts: out.append(cam.proj(np.array([p[0] for p in pts])))
    return np.vstack(out) if out else np.zeros((0, 2))
def draw(photo, cam, layers, out, crop=None, scale=1):
    im = Image.open(photo).convert('RGB')
    d = ImageDraw.Draw(im)
    for uv, col in layers:
        for u, v in uv: d.ellipse([u-1.2, v-1.2, u+1.2, v+1.2], fill=col)
    if crop:
        im = im.crop(crop); im = im.resize((im.size[0]*scale, im.size[1]*scale), Image.LANCZOS)
    im.save(out, quality=92)
if __name__ == '__main__':
    n, photo, out = sys.argv[1:4]; crop = tuple(map(int, sys.argv[4:8])) if len(sys.argv) > 7 else None; sc = int(sys.argv[8]) if len(sys.argv) > 8 else 1
    cam = cam_of(n); F = json.load(open('/home/claude/do328/ns/bump_fit.json')); Xn, Zn, _ = apply(F['KY'], F['A'], s=F['s'], thb_deg=F['thb'])
    draw(photo, cam, [(sil_uv(cam), (255, 40, 40)), (sil_uv(cam, Xn, Zn), (40, 255, 60))], out, crop, sc)
