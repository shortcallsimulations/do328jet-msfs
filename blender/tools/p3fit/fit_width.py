# v11.3 pylon aft fairing: side profile (bottom line + tail) measured in photo 3 (side-on), scaled by the wing chord
# (LE u~810 -> STA 9.170, TE u 1617 -> 11.488 at BL ~3.8; WL from the exit-ring centre v 365 = WL 2.90 at ~341 px/m);
# plan width / taper / section exponent re-fitted to the two cabin photos (old v11.2 cameras) with that bottom fixed.
exec(open('/home/claude/do328/tools/pyl/pyl_model.py').read())
from scipy.optimize import least_squares
def lc(fn):
    c=json.load(open(fn)); return (np.array(c['R']),np.array(c['C']),c['f'],c['k'][0],c['pp'])
U_LE,U_TE,V_C,PXM=810.0,1617.0,365.0,341.0
def u2x(u): return LE_ROOT+(u-U_LE)*(TE_ROOT-LE_ROOT)/(U_TE-U_LE)
def v2z(v): return 2.90+(V_C-v)/PXM
EDGE=[(1210,265),(1250,259),(1290,249),(1350,239),(1390,230),(1430,217),(1470,202),(1510,186),(1550,165),(1570,148),(1585,130),
      (1600,114),(1614,95),(1626,74),(1630,68)]
PROF=[(u2x(u),v2z(v)) for u,v in EDGE]
XE,ZEND=PROF[-1]
cam1=lc('/home/claude/do328/tools/pyl/cam_p1_b.json'); cam2=lc('/home/claude/do328/tools/pyl/cam_p2.json')
P1=np.array([(72,22),(80,45),(95,75),(120,110),(150,140),(190,175),(240,215),(300,255),(360,290),(410,320),(440,340),(455,350)],float)+[600,0]
P2=np.array([(60,10),(65,30),(80,60),(105,95),(140,130),(185,170),(240,210),(300,250),(360,285),(420,315),(470,335),(490,345)],float)+[600,0]
RAYS=[(cam1,pix_ray(cam1,uv)) for uv in P1]+[(cam2,pix_ray(cam2,uv)) for uv in P2]
ZB_KN=[(10.45,None),(10.65,None),(10.85,None),(11.05,None),(11.25,None),(11.40,None)]
_pp=pchip([p[0] for p in PROF],[p[1] for p in PROF])
ZB=[(x,float(_pp(x))) for x,_ in ZB_KN]
class PylonW(Pylon):
    def __init__(s, ws=1.0, **kw): super().__init__(**kw); s.ws=ws
    def w(s,x): return Pylon.w(s,x)*(1.0+(s.ws-1.0)*sstep(10.2,10.8,x))
def make(p):
    return PylonW(ws=p[0], zb_knots=ZB, z_end=ZEND, x_end=XE, xw0=p[1], wL=p[2], p_aft=p[3],
                  top_knots=[(11.20,3.86),(11.35,3.85),(XE-0.04,3.83),(XE,ZEND+0.01)])
def res(p):
    pyl=make(p); r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=220); r.append(g*0.15*cam[2]/t)
    return np.r_[r,[(p[0]-1.0)*10]]
if __name__=="__main__":
    print("profile:",[(round(x,3),round(z,3)) for x,z in PROF]); print("ZB",[(x,round(z,3)) for x,z in ZB],"tail",round(XE,3),round(ZEND,3))
    p_old=np.array([1.0,11.011,0.438,2.545]); r=res(p_old)
    print("v11.2 width law with new bottom: p1",np.round(r[:12],1),"p2",np.round(r[12:24],1),"rms",round(float(np.sqrt(np.mean(r[:24]**2))),1))
    lb=[0.6,10.5,0.15,1.8]; ub=[1.3,11.45,1.2,3.6]
    best=None
    for x0 in ([1.0,11.0,0.44,2.5],[0.85,10.8,0.6,2.2],[0.9,11.2,0.3,3.0]):
        s=least_squares(res,x0,bounds=(lb,ub),diff_step=1e-3)
        if best is None or s.cost<best.cost: best=s
    p=best.x; r=res(p)
    print("fit p",np.round(p,3)); print(" p1",np.round(r[:12],1)); print(" p2",np.round(r[12:24],1)); print(" rms",round(float(np.sqrt(np.mean(r[:24]**2))),1))
    json.dump(dict(p=p.tolist(),zb=ZB,xe=XE,zend=ZEND,prof=PROF),open('/home/claude/do328/tools/p3fit/fit_width.json','w'))
