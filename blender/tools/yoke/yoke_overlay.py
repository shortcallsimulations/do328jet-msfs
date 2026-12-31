#!/usr/bin/env python3
"""Outline of the yoke mask render (yoke_mask_render.py, pinhole) warped with the photo's radial distortion k1 and drawn over
'ultra high qualiry cockpit.jpg' (scaled to the half-res camera).  usage: yoke_overlay.py <mask.png> <photo.jpg> <out prefix>"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage
mask, photo, pre = sys.argv[1:4]
F, PPX, PPY, K1 = 1180.9898570094265, 1455.0, 956.25, -0.06617367841820901
m = Image.open(mask); A = np.array(m)[:, :, 3].astype(float) / 255.0; H, W = A.shape
yy, xx = np.mgrid[0:H, 0:W].astype(float)
xd, yd = (xx - PPX) / F, (yy - PPY) / F                    # distorted (photo) normalised coords -> undistorted (2 fixed-point steps)
xu, yu = xd.copy(), yd.copy()
for _ in range(4):
    r2 = xu * xu + yu * yu; xu = xd / (1 + K1 * r2); yu = yd / (1 + K1 * r2)
Ad = ndimage.map_coordinates(A, [yu * F + PPY, xu * F + PPX], order=1) > 0.5
edge = Ad & ~ndimage.binary_erosion(Ad, iterations=2)
P = np.array(Image.open(photo).convert('RGB').resize((W, H), Image.LANCZOS)); P[edge] = [255, 40, 40]
out = Image.fromarray(P)
for nm, box in (('capt', (600, 780, 1180, 1180)), ('fo', (1740, 780, 2320, 1180))):
    out.crop(box).resize((1160, 800)).save('%s_%s.jpg' % (pre, nm), quality=90)
