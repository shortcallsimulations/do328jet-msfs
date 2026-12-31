# two-view triangulation after registering both photos on the FGP: each photo's y gets a + b*(x - pp_x) so that the FGP corners
# (joint fit, width 0.3904 m) project onto their observed pixels in BOTH photos (removes the 4-6 px vertical disagreement + roll)
import numpy as np, json, math
from scipy.optimize import least_squares
exec(open('gs3/oh_rel.py').read().split('obs = {')[0])
HW=0.1952; s0,w0,h,ln=3.3728,2.7770,0.0708,math.radians(10.8)
up=np.array([0,-math.sin(ln),math.cos(ln)]); Cc=np.array([0,s0,w0]); X=np.array([1.0,0,0])
K={'TL':Cc+HW*X+h/2*up,'TR':Cc-HW*X+h/2*up,'BL':Cc+HW*X-h/2*up,'BR':Cc-HW*X-h/2*up}
OB={'F':{'TL':(974.3,482.7),'TR':(1583.3,484.3),'BL':(974.3,594.0),'BR':(1583.3,594.3)},'U':{'TL':(1194.5,610.5),'TR':(1702.0,612.0),'BL':(1194.5,702.0),'BR':(1702.0,703.75)}}
corr={}
for c,cam in (('F',CF),('U',CU)):
    xs=np.array([OB[c][k][0] for k in K]); dy=np.array([proj(cam,K[k])[1]-OB[c][k][1] for k in K])
    A=np.stack([np.ones(4),xs-cam['pp'][0]],1); ab=np.linalg.lstsq(A,dy,rcond=None)[0]; corr[c]=ab
    print(c,'y shift a=%.2f px, b=%.4f px/px (roll %.2f deg); residual' % (ab[0],ab[1],math.degrees(math.atan(ab[1]))), np.round(dy-A@ab,2))
def fix(c,cam,x,y): return (x, y+corr[c][0]+corr[c][1]*(x-cam['pp'][0]))
d=json.load(open('gs3/overhang_px.json')); fr=d['front']; uq=d['uhq']
ux=np.array([r['x'] for r in uq],float); fx=np.array([r['x'] for r in fr],float)
out={}
for kf,ku in (('top','b0'),('bb','bb'),('cr','cr')):
    uy=medf([r[ku] for r in uq],4); fy=medf([r[kf] for r in fr],2)
    uyc=np.array([fix('U',CU,x,y)[1] for x,y in zip(ux,uy)])
    pts=[]
    for x,y in zip(fx,fy):
        b=tri(fix('F',CF,x,y),ux,uyc)
        if b is None: continue
        P,s,ang,xi=b; pts.append((-P[0],P[1],P[2],ang))
    out[kf]=np.array(pts)
# check: FGP corners
def closest(a,u,b,v):
    w0=a-b; A=u@u; B=u@v; C=v@v; D=u@w0; E=v@w0; den=A*C-B*B
    s=(B*E-C*D)/den; t=(A*E-B*D)/den; P=a+s*u; Q=b+t*v; return (P+Q)/2
for k in K:
    a,u=ray(CF,fix('F',CF,*OB['F'][k])); b,v=ray(CU,fix('U',CU,*OB['U'][k])); print(k,'tri',np.round(closest(a,u,b,v),4),'true',np.round(K[k],4))
# bin by BL
bins=np.arange(0.0,0.90,0.05)
res=[]
for lo in bins:
    row=[round(lo+0.025,3)]
    for k in ('top','bb','cr'):
        p=out[k]; m=(p[:,0]>=lo)&(p[:,0]<lo+0.05)
        row+= [np.round(np.median(p[m,1]),3) if m.any() else None, np.round(np.median(p[m,2]),4) if m.any() else None, int(np.median(p[m,3])) if m.any() else None]
    res.append(row)
print('BL   | top STA WL ang | bead-bottom STA WL ang | crease STA WL ang')
for r in res: print(r)
json.dump(dict(corr={k:list(map(float,v)) for k,v in corr.items()},rows=[[None if v is None else float(v) for v in r] for r in res]),open('gs3/oh_tri2.json','w'))
