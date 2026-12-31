# fit the real FGP position from the straight-on photo (cam_front) and the UHQ photo (camA4_half): centre STA / WL, panel height,
# lean (fixed or free); width 0.3904 m (model / handout), centred on BL 0
import numpy as np, json, math
from scipy.optimize import least_squares
def cam(path):
    c = json.load(open(path)); return dict(R=np.array(c['R']), C=np.array(c['C']), f=c['f'], k1=c.get('k1', 0.0), pp=np.array([c['W']/2, c['H']/2]))
CF = cam('gs3/cam_front.json'); CU = cam('../blender_uhq_camA4_half.json') if False else None
CU = dict(R=np.array([[-0.9997786838896742,-0.02089439897765603,-0.002450985759531319],[-0.0026105060525449834,0.2388192100324606,-0.9710605388839674],[0.020875068813791364,-0.9708392292294508,-0.23882090044882057]]),
          C=np.array([-0.02717624334510012,4.308560106165025,2.773841352854455]), f=1180.9898570094265, k1=0.0, pp=np.array([1455,956.25]))
def proj(c, p):
    q = c['R'] @ (np.array(p)-c['C']); u = c['f']*q[:2]/q[2]; r2 = (u**2).sum(); return c['pp'] + u*(1+c['k1']*r2)
OBS = {'front': (CF, {'TL': (974.3, 482.7), 'TR': (1583.3, 484.3), 'BL': (974.3, 594.0), 'BR': (1583.3, 594.3)}),
       'uhq': (CU, {'TL': (1194.5, 610.5), 'TR': (1702.0, 612.0), 'BL': (1194.5, 702.0), 'BR': (1702.0, 703.75)})}
HW = 0.1952
def corners(s, w, h, lean):
    up = np.array([0, -math.sin(lean), math.cos(lean)]); C = np.array([0.0, s, w])
    return {'TL': C+HW*np.array([1,0,0])+h/2*up, 'TR': C-HW*np.array([1,0,0])+h/2*up, 'BL': C+HW*np.array([1,0,0])-h/2*up, 'BR': C-HW*np.array([1,0,0])-h/2*up}
def res(x, lean=None):
    s, w, h = x[:3]; ln = lean if lean is not None else x[3]
    K = corners(s, w, h, ln); out = []
    for nm, (c, pts) in OBS.items():
        for k, o in pts.items(): out += list(proj(c, K[k])-np.array(o))
    return np.array(out)
print('current model: FGP front-face centre (0, 3.2588+0.0069*0.9656, 2.7935+0.0069*0.2601), h 0.0676, lean 15.1 deg')
for lean_deg in (0, 5, 10, 15.1, 20):
    r = least_squares(lambda x: res(x, math.radians(lean_deg)), [3.3, 2.79, 0.068])
    print('lean %4.1f: STA %.4f WL %.4f h %.4f  rms %.2f px' % (lean_deg, *r.x, math.sqrt((r.fun**2).mean())))
r = least_squares(res, [3.3, 2.79, 0.068, 0.26]); print('free lean: STA %.4f WL %.4f h %.4f lean %.1f deg rms %.2f' % (r.x[0], r.x[1], r.x[2], math.degrees(r.x[3]), math.sqrt((r.fun**2).mean())))
for nm, (c, pts) in OBS.items():
    K = corners(*r.x[:3], r.x[3])
    print(nm, {k: tuple(np.round(proj(c, K[k]) - np.array(o), 1)) for k, o in pts.items()})
# per photo alone (lean 15.1)
for nm in OBS:
    keep = dict(OBS); one = {nm: OBS[nm]}
    OBS.clear(); OBS.update(one)
    rr = least_squares(lambda x: res(x, math.radians(15.1)), [3.3, 2.79, 0.068]); print('only', nm, np.round(rr.x, 4))
    OBS.clear(); OBS.update(keep)
