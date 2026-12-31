# relative vertical registration of the two photo cameras: the FGP corners (width 0.3904 m, joint fit STA 3.3728 / WL 2.777 / h 0.0708 /
# lean 10.8 deg) must triangulate to themselves.  Unknowns: a vertical principal-point shift in each camera.
import numpy as np, json, math
from scipy.optimize import least_squares
exec(open('gs3/overhang.py').read().split("if __name__ == '__main__':")[0])
exec(open('gs3/overhang.py').read().split('# ---------------------------------------------------------------- triangulation')[1])
def closest(a,u,b,v):
    w0=a-b; A=u@u; B=u@v; C=v@v; D=u@w0; E=v@w0; den=A*C-B*B
    s=(B*E-C*D)/den; t=(A*E-B*D)/den; P=a+s*u; Q=b+t*v; return (P+Q)/2, np.linalg.norm(P-Q)
HW=0.1952; s0,w0,h,ln=3.3728,2.7770,0.0708,math.radians(10.8)
up=np.array([0,-math.sin(ln),math.cos(ln)]); Cc=np.array([0,s0,w0]); X=np.array([1.0,0,0])
K={'TL':Cc+HW*X+h/2*up,'TR':Cc-HW*X+h/2*up,'BL':Cc+HW*X-h/2*up,'BR':Cc-HW*X-h/2*up}
pairs={'TL':((974.3,482.7),(1194.5,610.5)),'TR':((1583.3,484.3),(1702.0,612.0)),'BL':((974.3,594.0),(1194.5,702.0)),'BR':((1583.3,594.3),(1702.0,703.75))}
ppF=CF['pp'].copy(); ppU=CU['pp'].copy()
def res(p):
    CF['pp']=ppF+[0,p[0]]; CU['pp']=ppU+[0,p[1]]; out=[]
    for k,(a_,b_) in pairs.items():
        a,u=ray(CF,a_); b,v=ray(CU,b_); P,m=closest(a,u,b,v); out+=list((P-K[k])[1:])
    return np.array(out)
r=least_squares(res,[0,0]); print('pp shift front %.2f px, uhq %.2f px' % tuple(r.x), 'resid mm', np.round(r.fun*1000,1))
json.dump(dict(dyF=float(r.x[0]), dyU=float(r.x[1])), open('gs3/oh_fix.json','w'))
