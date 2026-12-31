exec(open('/home/claude/do328/tools/pyl/pyl_model.py').read())
from scipy.optimize import least_squares
def lc(fn):
    c=json.load(open(fn)); return (np.array(c['R']),np.array(c['C']),c['f'],c['k'][0],c['pp'])
cam1=lc('/home/claude/do328/tools/pyl/cam_p1_b.json'); cam2=lc('/home/claude/do328/tools/pyl/cam_p2.json')
P1=np.array([(72,22),(80,45),(95,75),(120,110),(150,140),(190,175),(240,215),(300,255),(360,290),(410,320),(440,340),(455,350)],float)+[600,0]
P2=np.array([(60,10),(65,30),(80,60),(105,95),(140,130),(185,170),(240,210),(300,250),(360,285),(420,315),(470,335),(490,345)],float)+[600,0]
RAYS=[(cam1,pix_ray(cam1,uv)) for uv in P1]+[(cam2,pix_ray(cam2,uv)) for uv in P2]
KX=[10.40,10.70,10.95,11.15,11.30,11.40]
Z0=ZE+r_oml(10.099,0.0)-0.012
class Pylon2(Pylon):
    def __init__(s, ws=1.0, **kw):
        super().__init__(**kw); s.ws=ws
    def w(s,x):
        w=Pylon.w(s,x)
        return w*(1.0+(s.ws-1.0)*sstep(10.2,10.8,x))
def make(p):
    inc=p[0:6]; zs=Z0+np.cumsum(inc)
    zb=[(x,z) for x,z in zip(KX,zs)]
    xe=p[7]; ze=p[6]
    return Pylon2(ws=p[10], zb_knots=zb, z_end=ze, x_end=xe, wL=p[8], p_aft=p[9],
                  top_knots=[(min(11.20,xe-0.2),3.86),(min(11.35,xe-0.1),3.85),(xe-0.04,3.83),(xe,ze+0.01)])
def res(p):
    pyl=make(p); r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=220); r.append(g*0.15*cam[2]/t)
    zz=np.r_[Z0,Z0+np.cumsum(p[0:6]),p[6]]; sm=np.diff(zz,2)*150
    return np.r_[r, sm]
if __name__=="__main__":
    p0=np.array([0.02,0.06,0.10,0.10,0.07,0.05,3.79,11.50,0.45,2.4,1.0])
    lb=[0,0,0,0,0,0,3.70,11.40,0.15,1.8,0.6]; ub=[0.3,0.3,0.3,0.3,0.3,0.3,3.84,11.60,1.2,3.5,1.3]
    s=least_squares(res,p0,bounds=(lb,ub),diff_step=1e-3)
    p=s.x; r=res(p)
    print("p",np.round(p,3)); print("zb",np.round(Z0+np.cumsum(p[0:6]),3))
    print("p1 px",np.round(r[:12],1)); print("p2 px",np.round(r[12:24],1))
    json.dump(dict(p=p.tolist()),open('/home/claude/do328/tools/pyl/fit_joint.json','w'))
