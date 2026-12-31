import numpy as np, json, sys
from scipy.optimize import least_squares
exec(open('/home/claude/do328/cockpit_geom.py').read())
PP=(640.0,375.5)
def sw(y,z): return (-skin_x(y,z), y, z)
X=-1.155
L=[("w12861",598.3,438.8,X,12.861,2.82,1),("w12040",641.3,425.0,X,12.040,2.82,1),("w11218",683.8,412.0,X,11.218,2.82,1),
   ("w10321",730.0,397.5,X,10.321,2.82,1),("w9796",760.0,388.0,X,9.796,2.82,1),("w8979",801.7,375.0,X,8.979,2.82,1),
   ("w8188",845.0,361.7,X,8.188,2.82,1),("w7399",886.7,348.3,X,7.399,2.82,1),("w6608",930.0,336.7,X,6.608,2.82,1),
   ("hatchwin",996.7,315.0,-1.152,5.450,2.82,1),
   ("hatch_aft",981.7,320.0,-1.17,5.70,2.765,0.6),("hatch_fwd",1011.7,318.0,-1.1695,5.20,2.765,0.6),
   ("hatch_top",996.0,293.3,-0.975,5.45,3.20,0.6),("hatch_bot",996.0,345.0,-1.188,5.45,2.33,0.6),
   ("door_aft",524.4,485.6,-1.198,14.425,2.515,0.6),("door_fwd",555.6,478.75,-1.1997,13.785,2.515,0.6),
   ("door_top",535.0,442.5,-0.957,14.105,3.225,0.6),("door_bot",545.0,521.9,-0.982,14.105,1.81,0.6),
   ("cwAT",1060.0,273.0,*sw(4.2844,3.3033),0.5),("cwAB",1054.0,295.0,*sw(4.3600,2.7768),0.5),
   ("cwFT",1099.0,271.4,*sw(3.7791,3.2687),0.5),("cwFB",1106.0,281.0,*sw(3.5277,2.8745),0.5),
   ("nacR",832.0,284.0,-3.556,7.146,2.9,0.7),("nacL",1027.0,448.0,3.556,7.146,2.9,0.4),
   ("tipR",411.3,141.7,-10.49,11.07,3.80,0.8),("htR",58.8,311.8,-3.35,21.9,7.1,0.4),
   ("tailcone",137.5,590.0,0.0,22.42,3.165,0.4),("nose",1245.0,325.0,0.0,1.50,1.824,0.4)]
P3=np.array([l[3:6] for l in L],float); P2=np.array([l[1:3] for l in L],float); W=np.array([l[6] for l in L])
def rotm(r):
    th=np.linalg.norm(r)
    if th<1e-12: return np.eye(3)
    k=r/th; K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+np.sin(th)*K+(1-np.cos(th))*K@K
def look(cam,tgt,up=(0,0,1)):
    f=np.array(tgt,float)-cam; f/=np.linalg.norm(f); r=np.cross(f,up); r/=np.linalg.norm(r); u=np.cross(r,f); return np.array([r,-u,f])
def proj(p,X):
    R=rotm(p[0:3])@R0; Xc=(X-p[3:6])@R.T
    return np.c_[PP[0]+p[6]*Xc[:,0]/Xc[:,2], PP[1]+p[6]*Xc[:,1]/Xc[:,2]], Xc[:,2]
def res(p): q,_=proj(p,P3); return ((q-P2)*W[:,None]).ravel()
best=None
for C0 in [(-60,0,-40),(-80,-20,-50),(-50,20,-30),(-40,-10,-60),(-100,0,-30),(-30,10,-20)]:
    for up in [(0,0,1),(0,0,-1),(0,1,0),(0,-1,0)]:
        try: R0=look(np.array(C0,float),(0,11,3),up)
        except Exception: continue
        for f0 in (1500,3000,6000):
            s=least_squares(res,np.r_[0,0,0,C0,f0],loss='soft_l1',f_scale=3)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
s,R0=best; p=s.x; q,dep=proj(p,P3); e=np.linalg.norm(q-P2,axis=1)
print("cam",np.round(p[3:6],2),"f",round(p[6],1),"rms",round(np.sqrt(np.mean(e**2)),2))
for l,ei in zip(L,e): print(f"  {l[0]:10s} {ei:5.1f}")
R=rotm(p[0:3])@R0
json.dump(dict(R=R.tolist(),C=p[3:6].tolist(),f=p[6],pp=PP,k=[0,0]),open('/home/claude/do328/tools/adac/cam_adac.json','w'))
