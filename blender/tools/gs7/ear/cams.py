# shared photo cameras for the ear pass (panel frame; registered on the FGP corners, gs3/oh_tri2.json)
import numpy as np, json
CF = json.load(open('gs3/cam_front.json')); CF = dict(R=np.array(CF['R']), C=np.array(CF['C']), f=CF['f'], k1=CF['k1'], pp=np.array([1288, 966.0]))
CU = dict(R=np.array([[-0.9997786838896742, -0.02089439897765603, -0.002450985759531319], [-0.0026105060525449834, 0.2388192100324606, -0.9710605388839674],
                      [0.020875068813791364, -0.9708392292294508, -0.23882090044882057]]),
          C=np.array([-0.02717624334510012, 4.308560106165025, 2.773841352854455]), f=1180.99, k1=0.0, pp=np.array([1455, 956.25]))
CORR = json.load(open('gs3/oh_tri2.json'))['corr']
CAM = {'F': CF, 'U': CU}
def proj(c, P):
    q = c['R']@(np.asarray(P, float)-c['C']); u = c['f']*q[:2]/q[2]; return c['pp']+u*(1+c['k1']*(u@u))
def to_px(k, P):
    """model point (panel frame) -> observed photo pixel"""
    c = CAM[k]; x, y = proj(c, P); a, b = CORR[k]; return np.array([x, y-a-b*(x-c['pp'][0])])
def ray(k, px):
    """observed photo pixel -> ray (origin, unit dir) in the panel frame"""
    c = CAM[k]; a, b = CORR[k]; x, y = px; y = y+a+b*(x-c['pp'][0])
    d = np.array([x, y], float)-c['pp']; u = d.copy()
    for _ in range(5): u = d/(1+c['k1']*(u@u))
    w = c['R'].T@np.array([u[0]/c['f'], u[1]/c['f'], 1.0]); return c['C'], w/np.linalg.norm(w)
def closest(a, u, b, v):
    w0 = a-b; A = u@u; B = u@v; C = v@v; D = u@w0; E = v@w0; den = A*C-B*B
    s = (B*E-C*D)/den; t = (A*E-B*D)/den; P = a+s*u; Q = b+t*v; return (P+Q)/2, np.linalg.norm(P-Q)
def tri(pf, pu):
    a, u = ray('F', pf); b, v = ray('U', pu); return closest(a, u, b, v)
def on_plane(k, px, n, d):
    """intersect the ray with the plane n.P = d"""
    a, u = ray(k, px); s = (d-n@a)/(n@u); return a+s*u
IMG = {'F': 'gs3/gs_front.jpg', 'U': 'uhq2/uhq_undist_half.jpg'}
