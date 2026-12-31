import numpy as np, sys
from PIL import Image, ImageDraw
from cams import CAMS, PHOTO, proj
A = np.array([0.645, 3.376, 2.880]); TIP = np.array([0.465, 3.240, 2.848])
def curves(par):
    s = np.linspace(0, 1, 40)
    lin = A[None]*(1-s[:, None])+TIP[None]*s[:, None]
    out = {'U_lin': (lin, (255, 0, 0))}
    # eased: stays under the face longer, then dives to TIP
    w = s**par
    ez = A[None]*(1-w[:, None])+TIP[None]*w[:, None]; ez[:, 0] = lin[:, 0]
    out['U_ease'] = (ez, (0, 255, 0))
    xs = np.linspace(0.30, 0.65, 30); out['face'] = (np.c_[xs, np.full_like(xs, 3.379), np.full_like(xs, 2.889)], (255, 255, 0))
    return out
def ov(k, box, scale, out, par=2.0):
    c = CAMS[k]; im = Image.open(PHOTO[k]).convert('RGB').resize((c['W'], c['H'])).crop(box)
    im = im.resize((int(im.width*scale), int(im.height*scale)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for nm, (P, col) in curves(par).items():
        uv = (proj(k, P)-box[:2])*scale
        for p in uv: d.ellipse([p[0]-1.5, p[1]-1.5, p[0]+1.5, p[1]+1.5], outline=col)
    t = (proj(k, TIP[None])[0]-box[:2])*scale; d.ellipse([t[0]-5, t[1]-5, t[0]+5, t[1]+5], outline=(255, 0, 255), width=2)
    im.save(out, quality=92)
B = {'gsf': [180, 560, 760, 700], 'lg': [130, 420, 560, 520], 'uhq': [600, 690, 1050, 790], 'p14': [0, 505, 320, 575], 'blue': [180, 270, 420, 350]}
if __name__ == '__main__':
    par = float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
    for k, b in B.items(): ov(k, b, 2.5 if k != 'p14' else 4, 'bd_%s.jpg' % k, par)
