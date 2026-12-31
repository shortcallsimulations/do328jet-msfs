import numpy as np, json
def view(name, C, T, lens, W=1400, H=1000, up=(0, 0, 1), hide=('CKPT_EFB', 'CKPT_Observer'), modes=('ev',)):
    C = np.array(C, float); T = np.array(T, float); F = T - C; F /= np.linalg.norm(F)
    R = np.cross(F, up); R /= np.linalg.norm(R); U = np.cross(R, F)
    M = np.eye(4); M[:3, 0] = R; M[:3, 1] = U; M[:3, 2] = -F; M[:3, 3] = C
    return {'name': name, 'M': M.tolist(), 'lens': float(lens), 'shift': [0.0, 0.0], 'fit': 'HORIZONTAL', 'W': W, 'H': H, 'scale': 1.0, 'regions': [], 'hide': list(hide), 'modes': list(modes)}
VIEWS = [
    view('ped', (0.0, 3.95, 2.95), (-0.02, 3.50, 2.40), 30),
    view('ldg', (0.06, 3.64, 2.64), (-0.038, 3.43, 2.40), 55),
    view('pbrake', (0.0, 3.72, 2.68), (-0.118, 3.45, 2.46), 45),
    view('flap', (0.0, 3.82, 2.64), (-0.11, 3.59, 2.40), 50),
    view('nws', (0.05, 3.76, 2.64), (-0.038, 3.566, 2.40), 70),
    view('toga', (0.22, 3.78, 2.60), (0.07, 3.61, 2.46), 50),
    view('apostL', (0.436, 4.15, 3.13), (0.70, 3.62, 3.05), 28),
    view('ceilL', (0.10, 4.40, 3.05), (0.60, 3.75, 3.30), 18),
    view('headL', (0.436, 4.15, 3.13), (0.45, 3.55, 3.32), 22),
    view('cockpitWide', (0.0, 4.55, 3.15), (0.0, 3.4, 2.85), 14, 1600, 1000),
]
if __name__ == '__main__':
    import sys
    out = sys.argv[1]; tag = sys.argv[2]
    json.dump({'out': out, 'views': VIEWS, 'light_w': 3.0}, open('pm_r15_%s.json' % tag, 'w'))
