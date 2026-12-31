import numpy as np, cv2, sys
from ucam import *
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg')
def rectify(origin, ex, ey, u0, u1, v0, v1, ppm, out, cam=cam, img=im):
    nu = int(abs(u1-u0)*ppm); nv = int((v1-v0)*ppm)
    us = np.linspace(u0, u1, nu); vs = np.linspace(v1, v0, nv); UU, VV = np.meshgrid(us, vs)
    P = origin[None, None, :]+UU[..., None]*ex[None, None, :]+VV[..., None]*ey[None, None, :]
    R = rot(*cam[3:6]); C = cam[:3]; f = cam[6]; k1 = cam[7]
    q = (P-C) @ R.T; x = q[..., 0]/q[..., 2]; y = q[..., 1]/q[..., 2]; s = 1+k1*(x*x+y*y)
    mx = (pp[0]+f*x*s).astype(np.float32); my = (pp[1]+f*y*s).astype(np.float32)
    o = cv2.remap(img, mx, my, cv2.INTER_LINEAR); cv2.imwrite(out, o); return o
if __name__ == '__main__':
    d = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
    rectify(P0+d*NP, EX, UP, 0.95, -0.95, -0.34, 0.32, 2000, 'rect_uhq_d%03d.png' % int(d*1000))
