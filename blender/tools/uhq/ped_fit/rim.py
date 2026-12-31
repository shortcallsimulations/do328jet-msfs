from PIL import Image, ImageDraw
import numpy as np, json
def track(path, rows, xl0, xr0, thr=165, win=60, out=None):
    I = np.array(Image.open(path).convert('RGB')).astype(float); L = I.mean(-1)
    res = []; xl, xr = xl0, xr0
    for y in rows:
        r = L[y-1:y+2].mean(0)
        def find(x_guess, direction):
            # scan from outside (x_guess - direction*win) inward for first bright run >= 4
            xs = range(int(x_guess-direction*win), int(x_guess+direction*win), direction)
            run = 0
            for x in xs:
                if r[x] > thr: run += 1
                else: run = 0
                if run >= 4: return x-direction*3
            return None
        a = find(xl, 1); b = find(xr, -1)
        if a: xl = a
        if b: xr = b
        res.append((y, a, b))
    if out:
        im = Image.open(path).convert('RGB'); d = ImageDraw.Draw(im)
        for y, a, b in res:
            if a: d.ellipse([a-2, y-2, a+2, y+2], outline=(255, 0, 0))
            if b: d.ellipse([b-2, y-2, b+2, y+2], outline=(0, 255, 0))
        x0 = min(r[1] or 9999 for r in res)-60; x1 = max(r[2] or 0 for r in res)+60
        im.crop((x0, rows[0]-20, x1, rows[-1]+20)).save(out)
    return res
B = track('/tmp/claude-0/uhq/B_undist_half.jpg', list(range(870, 1611, 15)), 827, 1317, out='rimB.jpg')
A = track('/tmp/claude-0/uhq/A_undist_half.jpg', list(range(1055, 1700, 15)), 1212, 1688, out='rimA.jpg')
json.dump({'B': B, 'A': A}, open('rim.json', 'w'))
for k, R in (('B', B), ('A', A)):
    print(k, [(y, a, b, (b-a) if a and b else None) for y, a, b in R])
