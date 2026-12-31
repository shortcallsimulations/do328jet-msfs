import sys, json, numpy as np
sys.path.insert(0, 'jn'); from cams import PHOTO
from PIL import Image
from scipy import ndimage
def navy_tip(k, u, v, hw, side=+1, mode='navy'):
    im = np.asarray(Image.open(PHOTO[k]).convert('RGB')).astype(float)
    hh = int(hw*0.8); box = [int(u-hw), int(v-hh), int(u+hw), int(v+hh)]
    c = im[box[1]:box[3], box[0]:box[2]]; R, G, B = c[..., 0], c[..., 1], c[..., 2]
    if mode == 'navy': m = (B > R+25) & (B > G+10) & (B < 210) & (R < 120)
    elif mode == 'beige': m = (R > B+8) & (R > 70)
    elif mode == 'navy2': m = (B > R+8) & (c.mean(2) < 130)
    else: m = c.max(2) < 45
    m = ndimage.binary_opening(m, iterations=1)
    lab, n = ndimage.label(m)
    # component nearest to the right side of the window (the face continues inboard)
    best = None
    for i in range(1, n+1):
        ys, xs = np.where(lab == i)
        if len(xs) < 30: continue
        score = xs.max() if side > 0 else -xs.min()
        if best is None or score > best[0]: best = (score, i)
    ys, xs = np.where(lab == best[1])
    j = np.argmin(xs) if side > 0 else np.argmax(xs)
    # tip = mean of the 5 most extreme pixels
    o = np.argsort(xs if side > 0 else -xs)[:6]
    return [float(xs[o].mean()+box[0]), float(ys[o].mean()+box[1])], int(len(xs))
if __name__ == '__main__':
    F = json.loads(sys.argv[1]); side = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    out = {}
    for k, (u, v, hw, mode) in F.items():
        out[k] = navy_tip(k, u, v, hw, side, mode); print(k, np.round(out[k][0], 1), out[k][1])
    json.dump(out, open('jn/tips.json', 'w'))
