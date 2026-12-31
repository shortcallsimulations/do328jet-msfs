exec(open('/home/claude/do328/tools/pyl/solve_p1.py').read().split("def unpack")[0])
def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7]
SX=10.099
def resc(p):
    R,C,f,k1=unpack(p)
    q,_=projR(R,C,f,k1,PP,ring(3.556,SX,2.9,0.278)); r1=pl_dist(NOZ,q)
    qm,_=projR(R,C,f,k1,PP,MAST3); r3=0.5*(qm[0]-MAST)
    qt,_=projR(R,C,f,k1,PP,TIP3); r4=(qt[0]-TIP)
    q,_=projR(R,C,f,k1,PP,TE3); r5=pl_dist(TE,q)
    return np.concatenate([r1,r3,r4,r5,[k1*40]])
lb=[-np.pi]*3+[0.80,9.5,2.4,500,-0.3]; ub=[np.pi]*3+[1.20,13.5,3.2,4000,0.3]
best=None
for Cy in (10.32,11.22,11.96,12.86):
    C0=np.array([1.0,Cy,2.85])
    for tgt in [(3.556,10.1,2.9),(5,9,3.3),(4.6,9.6,3.6)]:
        R0=look(C0,tgt)
        for f0 in (1200,1650,2200):
            s=least_squares(resc,np.r_[0,0,0,C0,f0,0],bounds=(lb,ub),loss='soft_l1',f_scale=4)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
s,R0=best; p=s.x; R,C,f,k1=unpack(p); r=resc(p)
print("C",np.round(C,3),"f",round(f,1),"k1",round(k1,3),"cost",round(s.cost,1))
print(" noz",np.round(r[:10],1)); print(" mast",np.round(r[10:12],1)," tip",np.round(r[12:14],1)); print(" TE",np.round(r[14:19],1))
json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0]),open('/home/claude/do328/tools/pyl/cam_p1.json','w'))
# seam check: where does a 0.483 ring at various STA project vs SEAM picks
for ss in (9.2,9.4,9.6,9.8):
    q,_=projR(R,C,f,k1,PP,ring(3.556,ss,2.895,0.483)); print(" seam@",ss,np.round(pl_dist(SEAM,q),1))
