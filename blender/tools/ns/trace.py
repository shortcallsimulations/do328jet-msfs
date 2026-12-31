import numpy as np
from PIL import Image
from scipy import ndimage
def lum(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    return ndimage.gaussian_filter(0.3*a[..., 0]+0.59*a[..., 1]+0.11*a[..., 2], 1.0)
def trace_rows(L, rows, x_model, direction=-1, search=(-5, 45), min_jump=15):
    """for each row y: search from x_model+dir*s0 to x_model+dir*s1 for the largest luminance drop going outward"""
    out = []
    for y, xm in zip(rows, x_model):
        xs = np.arange(int(xm + direction*search[0]), int(xm + direction*search[1]), direction)
        xs = xs[(xs > 1) & (xs < L.shape[1]-2)]
        prof = L[int(y), xs]
        g = prof[:-2] - prof[2:]                     # drop going outward
        j = int(np.argmax(g))
        out.append((y, float(xs[j+1]), float(g[j])) if g[j] > min_jump else (y, np.nan, float(g[j])))
    return out
