import sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns')
import bump as BP, smoothdr as SD
from scipy.ndimage import gaussian_filter
Y, TH, X0, Z0, ZC = BP.Y, BP.TH, BP.X0, BP.Z0, BP.ZCr
R0 = np.hypot(X0, Z0-ZC[:, None])
SWC = BP.SWC
def theta_a_cont():
    """continuous cheek-start angle per ring: where the ring leaves the windshield land (plane distance > 1 mm, interpolated),
    or 3.5 cm below the side-window bottom edge (interpolated); 0 ahead of the windshield"""
    ka = np.zeros(len(Y))
    for i, y in enumerate(Y):
        a = 0.0
        ins = [BP.inside(BP.FLAT, (X0[i, k], Z0[i, k])) and abs(BP.ws_dist(X0[i, k], y, Z0[i, k])) < 0.004 for k in range(60)]
        if any(ins):
            k = max(j for j in range(60) if ins[j])
            lo, hi = 0.0, 1.0
            for _ in range(30):                     # bisection on the straight segment between ring nodes k and k+1
                m = (lo+hi)/2; px = X0[i, k]+m*(X0[i, k+1]-X0[i, k]); pz = Z0[i, k]+m*(Z0[i, k+1]-Z0[i, k])
                if BP.inside(BP.FLAT, (px, pz)): lo = m
                else: hi = m
            a = TH[k]+lo*(TH[k+1]-TH[k])
        if SWC['FB'][1]-0.06 <= y <= SWC['AB'][1]+0.06:
            t = np.clip((y-SWC['FB'][1])/(SWC['AB'][1]-SWC['FB'][1]), 0, 1); zb = SWC['FB'][2]+t*(SWC['AB'][2]-SWC['FB'][2]) - 0.035
            zs = Z0[i, :70]; xs = X0[i, :70]
            for k in range(69):
                if xs[k] > 0.3 and (zs[k]-zb)*(zs[k+1]-zb) <= 0 and zs[k] != zs[k+1]:
                    u = (zb-zs[k])/(zs[k+1]-zs[k]); a = max(a, TH[k]+u*(TH[k+1]-TH[k])); break
        ka[i] = a
    return ka
if __name__ == '__main__':
    ka = theta_a_cont()
    # smooth theta_a along STA where it is non-zero (land edge is a smooth curve); keep the zero region ahead of the windshield
    kas = ka.copy(); nz = ka > 0
    kas[nz] = gaussian_filter(ka, 2.0)[nz]
    F1 = json.load(open('/home/claude/do328/ns/_ns_field.json')); dr1 = np.array(F1['R1'])-R0
    dy = np.median(np.diff(Y)); dth = np.median(np.diff(TH))
    drs = 1.35*dr1
    for _ in range(3): drs = gaussian_filter(drs, sigma=(0.10/dy, math.radians(8)/dth), mode='nearest')
    drs = np.maximum(drs, 0)
    W = np.zeros_like(R0)
    for i in range(len(Y)):
        u = np.clip((TH-kas[i])/math.radians(float(__import__("os").environ.get("TAPER", "12"))), 0, 1); W[i] = u*u*(3-2*u)
    K = float(sys.argv[1]) if len(sys.argv) > 1 else 1.1
    R4 = R0 + K*drs*W; R4[:, 0] = R0[:, 0]; R4[:, -1] = R0[:, -1]
    # rings outside the change range exactly unchanged
    same = np.abs(R4-R0).max(1) < 2e-5; R4[same] = R0[same]
    X, Z = SD.to_xz(R4); X[same] = X0[same]; Z[same] = Z0[same]
    import fitbump as FB, clear
    up = np.array([o[2] for o in FB.obs]); ppc = np.array([o[3] for o in FB.obs]); r = (FB.model_u(X, Z)-up)/ppc
    print('K %.2f rms %.2f cm  max dr %.1f mm' % (K, np.sqrt(np.nanmean(r**2)), (R4-R0).max()*1000), {ph: round(float(np.nanmean(r[np.array([o[0] == ph for o in FB.obs])])), 1) for ph in ('p4', 'p1', 'p2', 'p6')})
    clear.report(X, Z, 'NS4')
    json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), X=X.round(5).tolist(), Z=Z.round(5).tolist(),
                   note='nose-shoulder NS4 (2026-10-17): NS1 change field x1.35, Gaussian-smoothed (8 deg / 0.10 m, 3 passes), x%.2f with a C1 smoothstep taper over TAPERDEG deg from a CONTINUOUS land / side-window-band edge (no node-quantised edge -> no ripples at the sills); silhouettes p4/p2/p6/p1 rms %.1f cm; glazing, crown, side window unchanged' % (K, np.sqrt(np.nanmean(r**2)))),
              open('/home/claude/do328/ns/nose_surface_ns4.json', 'w'), separators=(',', ':'))
    json.dump(dict(Y=Y.tolist(), TH=TH.tolist(), ZC=ZC.tolist(), R0=R0.round(6).tolist(), R1=R4.round(6).tolist()), open('/home/claude/do328/ns/_ns4_field.json', 'w'), separators=(',', ':'))
    print('theta_a sample', [(round(float(Y[i]), 2), round(float(np.degrees(kas[i])), 1)) for i in range(0, len(Y), 20)])
