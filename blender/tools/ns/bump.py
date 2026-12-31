# Parametric cheek bump on the live nose surface (v0.66): ring point += delta * in-plane normal, delta = A(STA) * B(theta)
import json, math, numpy as np
from scipy.interpolate import CubicSpline
S = json.load(open('/home/claude/do328/ns/nose_surface.json'))
Y = np.array(S['Y']); TH = np.array(S['TH']); X0 = np.array(S['X']); Z0 = np.array(S['Z'])
GL = json.load(open('/home/claude/do328/tools/glazing_v10.json')); KX, KZ = GL['WS_KX'], GL['WS_KZ']
SWC = {k: np.array(v) for k, v in GL['SW_CORNERS'].items()}
def ws_dist(x, y, z):            # signed distance to the windshield plane (STA - plane STA)
    return y - (2.770 + KX*(x-0.06) + KZ*(z-2.836))
# glazing mask: windshield region (inside FLAT polygon on the plane, + 20 mm land) and side-window panel (between its edges)
FLAT = [tuple(p) for p in GL['FLAT_BLWL']]
def inside(poly, p):
    n = len(poly); c = False
    for i in range(n):
        a = poly[i]; b = poly[(i+1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            xi = a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if p[0] < xi: c = not c
    return c
def glazing_mask(X=X0, Z=Z0):
    M = np.zeros(X.shape, bool)
    for i, y in enumerate(Y):
        for k in range(len(TH)):
            x, z = X[i, k], Z[i, k]
            if abs(ws_dist(x, y, z)) < 0.004 and inside(FLAT, (x, z)): M[i, k] = True
    return M
def theta_a():
    """per ring: polar index where the free cheek starts (first index after the last glazing / land node from the crown)"""
    M = glazing_mask(); ka = np.zeros(len(Y))
    for i in range(len(Y)):
        idx = np.where(M[i, :60])[0]
        ka[i] = TH[idx.max()] if len(idx) else 0.0
        y = Y[i]
        if SWC['FB'][1]-0.06 <= y <= SWC['AB'][1]+0.06:          # side window: start below its bottom edge (+ retainer band)
            t = np.clip((y-SWC['FB'][1])/(SWC['AB'][1]-SWC['FB'][1]), 0, 1); zb = SWC['FB'][2]+t*(SWC['AB'][2]-SWC['FB'][2]) - 0.035
            j = int(np.argmin(np.abs(Z0[i, :70]-zb)+np.where(X0[i, :70] > 0.3, 0, 9)))
            ka[i] = max(ka[i], TH[j])
    return ka
def section_normals(X, Z):
    dX = np.gradient(X, axis=1); dZ = np.gradient(Z, axis=1); L = np.hypot(dX, dZ)+1e-12
    return -dZ/L, dX/L                      # outward (tangent crown -> keel rotated +90 deg on the +x side)
KA = None
def apply(A_knots_y, A_vals, s=1.0, thb_deg=95.0, y_side_lo=3.45, ka_override=None):
    global KA
    if KA is None: KA = theta_a()
    ka = KA if ka_override is None else ka_override
    cs = CubicSpline(A_knots_y, A_vals, bc_type='clamped'); A = np.where((Y > A_knots_y[0]) & (Y < A_knots_y[-1]), cs(Y), 0.0)
    nx, nz = section_normals(X0, Z0)
    X = X0.copy(); Z = Z0.copy(); thb = math.radians(thb_deg)
    for i in range(len(Y)):
        if A[i] == 0: continue
        th0 = ka[i] + math.radians(4)                    # start 4 deg clear of the land edge
        u = np.clip((TH-th0)/(thb-th0), 0, 1)
        B = np.sin(np.pi*u**s)**2
        d = A[i]*B
        X[i] += d*nx[i]; Z[i] += d*nz[i]
    return X, Z, A
ZCr = np.load('/tmp/claude-0/nd/fair_ref.npz')['ZC']
def convexify(X, Z, ka=None, extra_deg=12.0, smooth=2):
    """per ring: make the section convex between the cheek start (theta_a + 4 deg) and the max-breadth angle + extra_deg
    (outer hull of that chain together with the ring centre), resampled on the original polar angles; glazing untouched"""
    global KA
    if KA is None: KA = theta_a()
    ka = KA if ka is None else ka
    from scipy.spatial import ConvexHull
    X = X.copy(); Z = Z.copy()
    for i in range(len(Y)):
        if not (1.55 < Y[i] < 4.7): continue
        zc = ZCr[i]; th_r = np.arctan2(X[i], Z[i]-zc); r_r = np.hypot(X[i], Z[i]-zc)
        kmax = int(np.argmax(X[i])); thE = min(TH[kmax]+math.radians(extra_deg), math.radians(150))
        k0 = int(np.searchsorted(TH, ka[i]+math.radians(4))); k1 = int(np.searchsorted(TH, thE))
        if k1-k0 < 3: continue
        P = np.c_[X[i, k0:k1+1], Z[i, k0:k1+1]]; C = np.array([[0.0, zc]])
        try: h = ConvexHull(np.vstack([P, C]))
        except Exception: continue
        H = np.vstack([P, C])[h.vertices]
        # radius of the hull along each original ray in [k0, k1]
        for k in range(k0+1, k1):
            d = np.array([math.sin(TH[k]), math.cos(TH[k])]); best = 0
            for a, b in zip(H, np.roll(H, -1, 0)):
                e = b-a; M = np.array([d, -e]).T
                if abs(np.linalg.det(M)) < 1e-12: continue
                t, s = np.linalg.solve(M, a-C[0])
                if -1e-9 <= s <= 1+1e-9 and t > best: best = t
            rk = math.hypot(X[i, k], Z[i, k]-zc)
            if best > rk: X[i, k] = best*d[0]; Z[i, k] = zc+best*d[1]
        for _ in range(smooth):          # light smoothing of the radius inside the chain (keeps the ends)
            r = np.hypot(X[i], Z[i]-zc); rs = r.copy(); rs[k0+1:k1] = 0.25*r[k0:k1-1]+0.5*r[k0+1:k1]+0.25*r[k0+2:k1+1]
            rs = np.maximum(rs, r) if False else rs
            X[i, k0+1:k1] = rs[k0+1:k1]*np.sin(TH[k0+1:k1]); Z[i, k0+1:k1] = zc+rs[k0+1:k1]*np.cos(TH[k0+1:k1])
    return X, Z
