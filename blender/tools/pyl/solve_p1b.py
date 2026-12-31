exec(open('/home/claude/do328/tools/pyl/solve_p1.py').read().split("def unpack")[0])
def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7], p[8], p[9]
def resb(p, wseam=1.0):
    R,C,f,k1,sx,ss=unpack(p)
    q,_=projR(R,C,f,k1,PP,ring(3.556,sx,2.9,0.278)); r1=pl_dist(NOZ,q)
    q,_=projR(R,C,f,k1,PP,ring(3.556,ss,2.895,0.483)); r2=wseam*pl_dist(SEAM,q)
    qm,_=projR(R,C,f,k1,PP,MAST3); r3=0.5*(qm[0]-MAST)
    qt,_=projR(R,C,f,k1,PP,TIP3); r4=(qt[0]-TIP)
    q,_=projR(R,C,f,k1,PP,TE3); r5=pl_dist(TE,q)
    return np.concatenate([r1,r2,r3,r4,r5,[k1*40]])
lb=[-np.pi]*3+[0.85,9.5,2.55,500,-0.3,9.6,8.8]; ub=[np.pi]*3+[1.15,13.5,3.15,4000,0.3,10.8,10.2]
best=None
for Cy in (10.32,11.22,11.96,12.86):
    C0=np.array([1.0,Cy,2.85])
    for tgt in [(3.556,10.1,2.9),(5,9,3.3)]:
        R0=look(C0,tgt)
        for f0 in (1200,1650,2200):
            x0=np.r_[0,0,0,C0,f0,0,10.1,9.4]
            s=least_squares(resb,x0,bounds=(lb,ub),loss='soft_l1',f_scale=4)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
s,R0=best; p=s.x; R,C,f,k1,sx,ss=unpack(p); r=resb(p)
print("C",np.round(C,3),"f",round(f,1),"k1",round(k1,3),"s_exit",round(sx,3),"s_seam",round(ss,3),"cost",round(s.cost,1))
print(" noz",np.round(r[:10],1)); print(" seam",np.round(r[10:15],1)); print(" mast",np.round(r[15:17],1)," tip",np.round(r[17:19],1)); print(" TE",np.round(r[19:24],1))
json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0],s_exit=sx,s_seam=ss),open('/home/claude/do328/tools/pyl/cam_p1.json','w'))
