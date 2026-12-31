# photo 3 camera v11.3: fuselage anchors + wing LE & TE silhouettes (FC p27-4 planform) + nozzle exit ring (STA free, radius free)
exec(open('/home/claude/do328/tools/pyl/solve_p3.py').read().split('def unpack')[0])
TEP=np.array([(1617,2),(1617,10),(1619,18),(1619,26),(1620,34),(1618,42),(1617,50)],float)
LEP=np.array([(776,2),(780,10),(786,18),(789,26),(793,34),(798,42),(802,50),(809,58),(813,66)],float)
TE3=np.array([(b,)+te_point(sec(b)) for b in np.linspace(3.72,5.2,80)])
def le_sil(b):  # lowest point of the LE nose (seen from below the silhouette sits on the lower nose) - use the LE point
    return (b,)+le_point(sec(b))
LE3=np.array([le_sil(b) for b in np.linspace(3.72,5.2,80)])
def solve(wf=0.5, fix_exit=None):
    global R0
    def unpack(p):
        R=rotm(p[0:3])@R0; C=p[3:6]; f=p[6]; k1=p[7]; re=p[8]; xe=(p[9] if fix_exit is None else fix_exit); return R,C,f,k1,re,xe
    def res(p):
        R,C,f,k1,re,xe=unpack(p)
        q,_=projR(R,C,f,k1,PP,P3); r1=wf*((q-P2)*W[:,None]).ravel()
        q,_=projR(R,C,f,k1,PP,ring(3.556,xe,2.9,re)); r2=pl_dist(EXITP,q)
        q,_=projR(R,C,f,k1,PP,TE3); r3=pl_dist(TEP,q)
        q,_=projR(R,C,f,k1,PP,LE3); r4=pl_dist(LEP,q)
        return np.concatenate([r1,r2,r3,r4,[k1*30]])
    lb=[-np.pi]*3+[4.5,7.0,0.3,500,-0.4,0.20]+([9.6] if fix_exit is None else []); ub=[np.pi]*3+[25,16,4.0,8000,0.4,0.34]+([10.8] if fix_exit is None else [])
    best=None
    for C0 in [(9,11.5,2.0),(11,11.8,1.8),(13,10.5,1.2),(15,11.0,1.1),(12,11.0,1.5)]:
        C0=np.array(C0,float)
        for f0 in (1800,2600,3400,4200):
            R0=look(C0,(1.5,11.0,2.8))
            x0=np.r_[0,0,0,C0,f0,0,0.28]; 
            if fix_exit is None: x0=np.r_[x0,10.25]
            s=least_squares(res,x0,bounds=(lb,ub),loss='soft_l1',f_scale=3)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
    s,R0=best; R,C,f,k1,re,xe=unpack(s.x); r=res(s.x)
    n=len(P3)*2
    return dict(cost=s.cost,R=R,C=C,f=f,k1=k1,re=re,exit=xe,fus=np.linalg.norm((r[:n]/wf).reshape(-1,2),axis=1),ex=r[n:n+5],te=r[n+5:n+12],le=r[n+12:n+21])
if __name__=="__main__":
    for kw in (dict(),dict(fix_exit=10.30)):
        d=solve(**kw)
        print(kw,"cost %.1f"%d['cost'],"C",np.round(d['C'],3),"f %.0f k1 %.3f re %.3f exit %.3f"%(d['f'],d['k1'],d['re'],d['exit']))
        print("  fus",np.round(d['fus'],1)); print("  exit",np.round(d['ex'],1)," te",np.round(d['te'],1)," le",np.round(d['le'],1))
        json.dump(dict(R=d['R'].tolist(),C=d['C'].tolist(),f=d['f'],pp=PP,k=[d['k1'],0],re=d['re'],exit=d['exit']),
                  open('/home/claude/do328/tools/p3fit/cam_p3_wing%s.json'%('' if not kw else '_x1030'),'w'))
