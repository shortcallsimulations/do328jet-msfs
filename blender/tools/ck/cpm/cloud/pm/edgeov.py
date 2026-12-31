# model edges (from a flat-shaded cloud render) over the photo: python3 edgeov.py <photo> <render> <out> [thr]
import sys, numpy as np
from PIL import Image
from scipy import ndimage
ph = Image.open(sys.argv[1]).convert('RGB'); r = Image.open(sys.argv[2]).convert('L').resize(ph.size, Image.BILINEAR)
thr = float(sys.argv[4]) if len(sys.argv) > 4 else 18
a = np.asarray(r, np.float32); g = np.hypot(ndimage.sobel(a, 0), ndimage.sobel(a, 1)) / 4
e = g > thr
P = np.asarray(ph, np.float32) * 0.85
P[e] = (255, 40, 40)
Image.fromarray(P.astype(np.uint8)).save(sys.argv[3], quality=88)
