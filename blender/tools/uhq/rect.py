import numpy as np, json, math, cv2, sys
sys.path.insert(0, '/tmp/claude-0/uhq')
exec(open('/tmp/claude-0/uhq/solve.py').read().split("names = ")[0])     # pt, rot, proj, constants
cam = np.array(json.load(open('/tmp/claude-0/uhq/cam.json'))['cam'])
im = cv2.imread('/mnt/user-data/uploads/DO328 Jet/ultra high qualiry cockpit.jpg')
def rectify(origin, ex, ey, u0, u1, v0, v1, ppm, out):
    """plane origin + u*ex + v*ey; image row 0 = v1 (top), col 0 = u0 (left in the output = +u if u0 > u1)"""
    nu = int(abs(u1-u0)*ppm); nv = int((v1-v0)*ppm)
    us = np.linspace(u0, u1, nu); vs = np.linspace(v1, v0, nv)
    UU, VV = np.meshgrid(us, vs)
    P = origin[None, None, :]+UU[..., None]*ex[None, None, :]+VV[..., None]*ey[None, None, :]
    R = rot(*cam[3:6]); C = cam[:3]; f = cam[6]; k1 = cam[7]
    q = (P-C) @ R.T; x = q[..., 0]/q[..., 2]; y = q[..., 1]/q[..., 2]; r2 = x*x+y*y; s = 1+k1*r2
    mx = (pp[0]+f*x*s).astype(np.float32); my = (pp[1]+f*y*s).astype(np.float32)
    o = cv2.remap(im, mx, my, cv2.INTER_LINEAR); cv2.imwrite(out, o); return o
if __name__ == '__main__':
    # main panel face (d = 0): u +0.70 .. -0.70, v -0.30 .. +0.22, 2.5 px / mm
    rectify(P0, EX, UP, 0.70, -0.70, -0.30, 0.22, 2500, '/tmp/claude-0/uhq/rect_panel.png')
