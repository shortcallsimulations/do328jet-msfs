import json, numpy as np, sys
from PIL import Image, ImageDraw
def groups(nm):
    if nm is None: return 'none'
    for k, g in (('GLASS', 'glass'), ('VisorRail', 'rail'), ('WFWindshield', 'frame'), ('APost', 'frame'), ('Liner', 'liner'), ('CeilPad', 'liner'), ('CentrePost', 'post'),
                 ('OH_', 'oh'), ('Glareshield', 'gs'), ('GS_', 'gs'), ('Seal', 'seal')):
        if k in nm: return g
    return 'other'
def overlay(idf, photo, out, crop=None, sc=1.0):
    J = json.load(open(idf)); G = np.array(J['grid']); x0, x1, y0, y1, st = J['box']; names = J['names']
    grp = np.vectorize(lambda i: groups(names[i]))(G)
    im = Image.open(photo).convert('RGB'); d = ImageDraw.Draw(im)
    col = {'glass': (255, 0, 0), 'rail': (0, 255, 255), 'post': (255, 0, 255), 'oh': (255, 255, 0), 'gs': (0, 255, 0)}
    H, W = grp.shape
    for i in range(H):
        for j in range(W):
            a = grp[i, j]
            for di, dj in ((0, 1), (1, 0)):
                ii, jj = i+di, j+dj
                if ii < H and jj < W and grp[ii, jj] != a:
                    b = grp[ii, jj]; c = col.get(a) or col.get(b) or (255, 255, 255)
                    if 'glass' in (a, b): c = col['glass']
                    elif 'rail' in (a, b): c = col['rail']
                    X = x0 + (j + dj/2)*st; Y = y0 + (i + di/2)*st
                    d.rectangle([X-1, Y-1, X+1, Y+1], fill=c)
    if crop: im = im.crop(crop)
    if sc != 1: im = im.resize((int(im.width*sc), int(im.height*sc)), Image.LANCZOS)
    im.save(out, quality=88)
if __name__ == '__main__':
    overlay(sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4]) if len(sys.argv) > 4 else None, float(sys.argv[5]) if len(sys.argv) > 5 else 1.0)
