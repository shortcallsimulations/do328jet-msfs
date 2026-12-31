exec(open('/home/claude/do328/tools/pyl/nac_test.py').read().split('if __name__')[0])
import json
def solve_nm(D, sx=10.30, ss=9.42, ws=0.5):
    global R0
    def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7]
    def res(p):
        R,C,f,k1=unpack(p)
        q,_=projR(R,C,f,k1,PP,ring(3.556,sx,2.9,0.278)); r1=pl_dist(D['NOZ'],q)
        q,_=projR(R,C,f,k1,PP,ring(3.556,ss,2.895,0.483)); r2=ws*pl_dist(D['SEAM'],q)
        qt,_=projR(R,C,f,k1,PP,TIP3); r4=(qt[0]-D['TIP'])
        q,_=projR(R,C,f,k1,PP,LE3); r5=pl_dist(D['LEP'],q)
        return np.concatenate([r1,r2,r4,r5])
    lb=[-np.pi]*3+[0.80,9.5,2.4,500,-0.45]; ub=[np.pi]*3+[1.12,13.5,3.2,4000,0.3]
    best=None
    for Cy in (11.6,12.0,12.4):
        C0=np.array([1.0,Cy,2.75])
        for tgt in [(3.556,10.1,2.9),(4.6,9.6,3.6)]:
            R0=look(C0,tgt)
            for f0 in (1400,1700):
                s=least_squares(res,np.r_[0,0,0,C0,f0,-0.2],bounds=(lb,ub),loss='soft_l1',f_scale=4)
                if best is None or s.cost<best[0].cost: best=(s,R0.copy())
    s,R0=best; R,C,f,k1=unpack(s.x); r=res(s.x)
    return s.cost,R,C,f,k1,r
for name,D in (("p1",P1),("p2",P2)):
    cost,R,C,f,k1,r=solve_nm(D)
    print(name,"cost",round(cost,1),"C",np.round(C,3),"f",round(f),"k1",round(k1,3)); print("   ",np.round(r,1))
    json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0]),open(f'/home/claude/do328/tools/pyl/cam_{name}_v112.json','w'))
