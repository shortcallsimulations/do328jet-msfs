exec(open('/home/claude/do328/tools/pyl/cam_common.py').read())
PP=(1311.0,603.0)
NOZ=np.array([(42,205),(60,120),(120,62),(180,95),(200,200),(195,290),(125,348),(80,320),(45,270)],float)/0.9+[1240,360]
SEAM=np.array([(440,25),(510,110),(535,200),(525,300),(480,380),(430,420)],float)/0.9+[1240,360]
MAST=np.array([1986.7,856.7]); MAST3=np.array([3.54,8.40,2.24])
TIP=np.array([515.0,513.0]); TIP3=np.array([10.488,11.15,3.80])
LEP=np.array([(515,513),(650,508),(800,495),(950,470)],float)
LE3=np.array([(b,)+le_point(sec(b)) for b in np.r_[np.linspace(4.1,9.2,100),np.linspace(9.2,10.487,60)]])
def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7]
def resd(p):
    R,C,f,k1=unpack(p)
    q,_=projR(R,C,f,k1,PP,ring(3.556,10.099,2.9,0.278)); r1=pl_dist(NOZ,q)
    q,_=projR(R,C,f,k1,PP,ring(3.556,9.40,2.895,0.483)); r2=pl_dist(SEAM,q)
    qm,_=projR(R,C,f,k1,PP,MAST3); r3=0.5*(qm[0]-MAST)
    qt,_=projR(R,C,f,k1,PP,TIP3); r4=(qt[0]-TIP)
    q,_=projR(R,C,f,k1,PP,LE3); r5=pl_dist(LEP,q)
    return np.concatenate([r1,r2,r3,r4,r5])
lb=[-np.pi]*3+[0.80,9.5,2.4,500,-0.4]; ub=[np.pi]*3+[1.12,13.5,3.2,4000,0.3]
best=None
for Cy in (11.22,11.64,11.96,12.4):
    C0=np.array([1.0,Cy,2.75])
    for tgt in [(3.556,10.1,2.9),(4.6,9.6,3.6)]:
        R0=look(C0,tgt)
        for f0 in (1300,1550,1800):
            s=least_squares(resd,np.r_[0,0,0,C0,f0,-0.2],bounds=(lb,ub),loss='soft_l1',f_scale=4)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
s,R0=best; p=s.x; R,C,f,k1=unpack(p); r=resd(p)
print("C",np.round(C,3),"f",round(f,1),"k1",round(k1,3),"cost",round(s.cost,1))
print(" noz",np.round(r[:9],1),"\n seam",np.round(r[9:15],1)," mast",np.round(r[15:17],1)," tip",np.round(r[17:19],1)," LE",np.round(r[19:23],1))
json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0]),open('/home/claude/do328/tools/pyl/cam_p2.json','w'))
