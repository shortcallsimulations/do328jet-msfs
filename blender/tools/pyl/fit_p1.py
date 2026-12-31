exec(open('/home/claude/do328/tools/pyl/pyl_model.py').read())
from scipy.optimize import least_squares
c=json.load(open('/home/claude/do328/tools/pyl/cam_p1_b.json')); cam1=(np.array(c['R']),np.array(c['C']),c['f'],c['k'][0],c['pp'])
P1=np.array([(72,22),(80,45),(95,75),(120,110),(150,140),(190,175),(240,215),(300,255),(360,290),(410,320),(440,340),(455,350)],float)+[600,0]
RAYS=[(cam1, pix_ray(cam1,uv)) for uv in P1]
KX=[10.40,10.70,10.95,11.15,11.30,11.40]
def make(p):
    zb=[(x,z) for x,z in zip(KX,p[0:6])]
    return Pylon(zb_knots=zb, z_end=p[6], x_end=p[7], wL=p[8], p_aft=p[9],
                 top_knots=[(11.20,3.86),(11.35,3.85),(p[7]-0.06,3.83),(p[7],p[6]+0.01)])
def res(p):
    pyl=make(p); r=[]
    for (cam,d) in RAYS:
        g,t=ray_min_G(pyl,cam[1],d,n=250); r.append(g*0.15*cam[2]/t)
    zz=np.r_[3.183,p[0:6],p[6]]; sm=np.diff(zz,2)*200
    return np.r_[r, sm]
p0=np.array([3.20,3.222,3.25,3.30,3.42,3.60,3.79,11.54,0.5727,2.2])
lb=[3.15,3.15,3.15,3.15,3.2,3.3,3.70,11.40,0.2,1.8]; ub=[3.6,3.7,3.75,3.8,3.85,3.86,3.84,11.60,1.2,3.5]
s=least_squares(res,p0,bounds=(lb,ub),diff_step=1e-3)
print("p",np.round(s.x,3)); r=res(s.x); print("sil px",np.round(r[:len(RAYS)],1))
json.dump(dict(p=s.x.tolist()),open('/home/claude/do328/tools/pyl/fit_p1.json','w'))
