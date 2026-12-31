exec(open('/home/claude/do328/tools/pyl/solve_p1.py').read().split("def unpack")[0])
LE3=np.array([(b,)+le_point(sec(b)) for b in np.r_[np.linspace(4.1,9.2,100),np.linspace(9.2,10.487,60)]])
LEP=np.array([(515,490),(700,480),(850,458)],float)
def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7], p[8], p[9]
def resd(p, free=True):
    R,C,f,k1,sx,ss=unpack(p)
    if not free: sx,ss=10.099,9.40
    q,_=projR(R,C,f,k1,PP,ring(3.556,sx,2.9,0.278)); r1=pl_dist(NOZ,q)
    q,_=projR(R,C,f,k1,PP,ring(3.556,ss,2.895,0.483)); r2=pl_dist(SEAM,q)
    qm,_=projR(R,C,f,k1,PP,MAST3); r3=0.5*(qm[0]-MAST)
    qt,_=projR(R,C,f,k1,PP,TIP3); r4=(qt[0]-TIP)
    q,_=projR(R,C,f,k1,PP,LE3); r5=pl_dist(LEP,q)
    return np.concatenate([r1,r2,r3,r4,r5,[k1*40]])
lb=[-np.pi]*3+[0.80,9.5,2.4,500,-0.4,9.7,9.0]; ub=[np.pi]*3+[1.25,13.5,3.2,4000,0.3,10.6,9.9]
for free in (False, True):
    best=None
    for Cy in (11.22,11.64,11.96):
        C0=np.array([1.0,Cy,2.75])
        for tgt in [(3.556,10.1,2.9),(4.6,9.6,3.6)]:
            R0=look(C0,tgt)
            for f0 in (1300,1500,1800):
                s=least_squares(lambda p: resd(p,free),np.r_[0,0,0,C0,f0,0,10.1,9.4],bounds=(lb,ub),loss='soft_l1',f_scale=4)
                if best is None or s.cost<best[0].cost: best=(s,R0.copy())
    s,R0=best; p=s.x; R,C,f,k1,sx,ss=unpack(p); r=resd(p,free)
    if not free: sx,ss=10.099,9.40
    print("free" if free else "fixed","C",np.round(C,3),"f",round(f,1),"k1",round(k1,3),"exit",round(sx,3),"seam",round(ss,3),"cost",round(s.cost,1))
    print("  noz",np.round(r[:10],1),"\n  seam",np.round(r[10:15],1),"mast",np.round(r[15:17],1),"tip",np.round(r[17:19],1),"LE",np.round(r[19:22],1))
    if not free: json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0]),open('/home/claude/do328/tools/pyl/cam_p1.json','w'))
