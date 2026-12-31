import os, sys, json, math, numpy as np
sys.path.insert(0, '/home/claude/do328/ns')
F = json.load(open('/home/claude/do328/ns/_ns4b_field.json')); Y = np.array(F['Y']); TH = np.array(F['TH']); ZC = np.array(F['ZC']); R1b = np.array(F['R1'])
def depth(P, R):
    x, y, z = abs(P[0]), P[1], P[2]
    i = int(np.clip(np.searchsorted(Y, y)-1, 0, len(Y)-2)); t = (y-Y[i])/(Y[i+1]-Y[i])
    zc = ZC[i]*(1-t)+ZC[i+1]*t; th = np.arctan2(x, z-zc); r = np.hypot(x, z-zc)
    j = int(np.clip(np.searchsorted(TH, th)-1, 0, len(TH)-2)); u = (th-TH[j])/(TH[j+1]-TH[j])
    rs = (R[i, j]*(1-u)+R[i, j+1]*u)*(1-t)+(R[i+1, j]*(1-u)+R[i+1, j+1]*u)*t
    return (r-rs)*100
PTS = {'bezel TL front': (0.5507, 3.153, 2.8166), 'bezel top x0.52': (0.52, 3.153, 2.8166), 'bezel side z2.80': (0.5507, 3.150, 2.80),
       'wing top 0.58': (0.58, 3.150, 2.812), 'wing top 0.60': (0.60, 3.152, 2.800), 'wing top 0.62': (0.62, 3.154, 2.790), 'wing top 0.65': (0.65, 3.156, 2.773)}
def report(R, lab):
    print(lab + '  ' + '  '.join('%s %+.1f' % (k, depth(P, R)) for k, P in PTS.items()))
if __name__ == '__main__':
    import ns4c
    report(R1b, 'NS4b      ')
    for tmin, sy, kl in [(10, 0.09, 1.0), (6, 0.09, 1.0), (4, 0.09, 1.0), (6, 0.12, 1.0), (6, 0.09, 1.3), (8, 0.10, 1.4)]:
        ns4c.TMIN, ns4c.SY, ns4c.KLOC = tmin, sy, kl
        R, kas, drs, tap, same = ns4c.build()
        report(R, 'T%2d S%.2f K%.1f' % (tmin, sy, kl))
        d = (R-R1b)*1000; print('            max change vs NS4b %.1f mm at STA %.2f th %.0f' % (d.max(), Y[np.unravel_index(d.argmax(), d.shape)[0]], np.degrees(TH[np.unravel_index(d.argmax(), d.shape)[1]])))
