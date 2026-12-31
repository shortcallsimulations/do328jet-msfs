exec(open('/home/claude/do328/tools/pyl/pyl_model.py').read())
from scipy.optimize import least_squares
def lc(fn):
    c=json.load(open(fn)); return (np.array(c['R']),np.array(c['C']),c['f'],c['k'][0],c['pp'])
cam1=lc('/home/claude/do328/tools/pyl/cam_p1_v112.json'); cam2=lc('/home/claude/do328/tools/pyl/cam_p2_v112.json')
P1=np.array([(72,22),(80,45),(95,75),(120,110),(150,140),(190,175),(240,215),(300,255),(360,290),(410,320),(440,340),(455,350)],float)+[600,0]
P2=np.array([(60,10),(65,30),(80,60),(105,95),(140,130),(185,170),(240,210),(300,250),(360,285),(420,315),(470,335),(490,345)],float)+[600,0]
RAYS=[(cam1,pix_ray(cam1,uv)) for uv in P1]+[(cam2,pix_ray(cam2,uv)) for uv in P2]
Z0=ZE+r_oml(STA_EXIT,0.0)-0.012
KX=[10.45,10.65,10.85,11.05,11.25,11.40]; XE=11.50
class Pylon2(Pylon):
    def __init__(s, ws=1.0, **kw): super().__init__(**kw); s.ws=ws
    def w(s,x): return Pylon.w(s,x)*(1.0+(s.ws-1.0)*sstep(10.2,10.8,x))
def make(p, ws=1.0):
    zs=Z0+np.cumsum(p[0:6]); zb=[(x,z) for x,z in zip(KX,zs)]
    return Pylon2(ws=ws, zb_knots=zb, z_end=p[6], x_end=XE, xw0=p[9], wL=p[7], p_aft=p[8],
                  top_knots=[(11.20,3.86),(11.35,3.85),(XE-0.04,3.83),(XE,p[6]+0.01)])
def res(p, ws=1.0):
    pyl=make(p,ws); r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=220); r.append(g*0.15*cam[2]/t)
    zz=np.r_[Z0,Z0+np.cumsum(p[0:6]),p[6]]; sm=np.diff(zz,2)*150
    return np.r_[r, sm, [(p[7]-0.45)*20]]
if __name__=="__main__":
    p0=np.array([0.05,0.06,0.08,0.10,0.10,0.10,3.76,0.44,2.5,11.0])
    lb=[0,0,0,0,0,0,3.70,0.15,1.8,10.6]; ub=[0.3,0.3,0.3,0.3,0.3,0.3,3.84,1.2,3.6,11.4]
    s=least_squares(res,p0,bounds=(lb,ub),diff_step=1e-3); p=s.x; r=res(p)
    print("p",np.round(p,3)); print("zb",[(x,round(z,3)) for x,z in zip(KX,Z0+np.cumsum(p[0:6]))])
    print("p1",np.round(r[:12],1)); print("p2",np.round(r[12:24],1)); print("rms",round(float(np.sqrt(np.mean(r[:24]**2))),1))
    json.dump(dict(p=p.tolist()),open('/home/claude/do328/tools/pyl/fit_v112.json','w'))
