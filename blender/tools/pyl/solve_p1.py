exec(open('/home/claude/do328/tools/pyl/cam_common.py').read())
PP=(1311.0,603.0)
O=np.array([1200,380])
NOZ=np.array([(37,210),(55,120),(110,62),(170,85),(200,150),(205,250),(185,320),(130,355),(70,330),(42,280)])+O
SEAM=np.array([(1665,420),(1743,580),(1720,710),(1670,790),(1630,820)],float)
MAST=np.array([1868.0,865.0]); MAST3=np.array([3.54,8.40,2.24])
TIP=np.array([515.0,490.0]); TIP3=np.array([10.488,11.15,3.80])
TE=np.array([(515,490),(700,480),(850,458),(1000,430),(1140,400)],float)
TE3=te_line(1,4.0,10.488)
def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7], p[8]
def res(p):
    R,C,f,k1,sx=unpack(p)
    q,_=projR(R,C,f,k1,PP,ring(3.556,sx,2.9,0.278)); r1=pl_dist(NOZ,q)
    q,_=projR(R,C,f,k1,PP,ring(3.556,9.40,2.895,0.483)); r2=pl_dist(SEAM,q)
    qm,_=projR(R,C,f,k1,PP,MAST3); r3=0.5*(qm[0]-MAST)
    qt,_=projR(R,C,f,k1,PP,TIP3); r4=(qt[0]-TIP)
    q,_=projR(R,C,f,k1,PP,TE3); r5=pl_dist(TE,q)
    pri=[(C[0]-1.0)/0.15*3,(C[2]-2.85)/0.2*3,(sx-10.1)/0.4*2,k1*10]
    return np.concatenate([r1,r2,r3,r4,r5,pri])
best=None
for Cy in (10.32,11.22,11.96,12.86):
    C0=np.array([1.0,Cy,2.85])
    for tgt in [(6,9,3.5),(5,8,3.2),(7,10,3.8)]:
        R0=look(C0,tgt)
        for f0 in (1000,1400,2000):
            s=least_squares(res,np.r_[0,0,0,C0,f0,0,10.1],loss='soft_l1',f_scale=4)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
s,R0=best; p=s.x; R,C,f,k1,sx=unpack(p)
r=res(p)
print("C",np.round(C,3),"f",round(f,1),"k1",round(k1,3),"s_exit",round(sx,3),"cost",round(s.cost,1))
print(" noz",np.round(r[:10],1)); print(" seam",np.round(r[10:15],1)); print(" mast",np.round(r[15:17],1)," tip",np.round(r[17:19],1)); print(" TE",np.round(r[19:24],1))
json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0],s_exit=sx),open('/home/claude/do328/tools/pyl/cam_p1.json','w'))
