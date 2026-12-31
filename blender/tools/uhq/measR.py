import cv2, numpy as np, json, sys
sys.path.insert(0, '/tmp/claude-0/uhq'); from edge import *
im = cv2.imread('/tmp/claude-0/uhq/rect_panel.png'); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
PPM = 2500.0
def box_fit(name, x0, x1, y0, y1, hw=8, inset=0.2, pol=-1):
    L = {}
    segs = {'T': ((x0+(x1-x0)*inset, y0), (x1-(x1-x0)*inset, y0)), 'R': ((x1, y0+(y1-y0)*inset), (x1, y1-(y1-y0)*inset)),
            'B': ((x1-(x1-x0)*inset, y1), (x0+(x1-x0)*inset, y1)), 'L': ((x0, y1-(y1-y0)*inset), (x0, y0+(y1-y0)*inset))}
    rms = {}
    for s, (a, b) in segs.items():
        m, d, pts, e = edge_line(g, a, b, hw=hw, pol=pol, trim=0.0, n=40, smooth=1.0); L[s] = (m, d)
        k = np.abs(e) < 3*max(np.median(np.abs(e))*1.5, 0.3); rms[s] = round(float(np.sqrt(np.mean(e[k]**2))), 2)
    C = [isect(L['L'], L['T']), isect(L['T'], L['R']), isect(L['R'], L['B']), isect(L['B'], L['L'])]
    w = (C[1][0]-C[0][0]+C[2][0]-C[3][0])/2; h = (C[3][1]-C[0][1]+C[2][1]-C[1][1])/2
    cx = np.mean([c[0] for c in C]); cy = np.mean([c[1] for c in C])
    return dict(name=name, w=w, h=h, cx=cx, cy=cy, rms=rms, C=[c.tolist() for c in C])
R = {}
for args in [('EICAS', 1490, 2008, 205, 890), ('MFD_L', 672, 1186, 203, 890), ('MFD_R', 2314, 2826, 203, 890),
             ('ADI', 1213, 1462, 205, 448), ('ALT', 1213, 1463, 470, 715)]:
    r = box_fit(*args); R[r['name']] = r
    print('%-6s w %.1f h %.1f px  = %.1f x %.1f mm (A-scale)  centre (%.1f, %.1f)  rms %s' % (r['name'], r['w'], r['h'], r['w']/2.5, r['h']/2.5, r['cx'], r['cy'], r['rms']))
json.dump(R, open('/tmp/claude-0/uhq/measR.json', 'w'))
e = R['EICAS']['w']
for k in ('ADI', 'ALT', 'MFD_L', 'MFD_R'): print(k, 'w/EICAS w = %.4f' % (R[k]['w']/e), 'h/EICAS h = %.4f' % (R[k]['h']/R['EICAS']['h']))
print('MFD spacing / EICAS w: L %.4f R %.4f' % ((R['EICAS']['cx']-R['MFD_L']['cx'])/e, (R['MFD_R']['cx']-R['EICAS']['cx'])/e))
