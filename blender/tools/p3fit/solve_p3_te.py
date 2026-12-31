# photo 3 (LH side-on ground photo) camera re-solve: fuselage/door/MLG anchors + exit & seam rings (free) +/- wing TE line
exec(open('/home/claude/do328/tools/pyl/solve_p3.py').read().split('def unpack')[0])
TEP=np.array([(1617,2),(1617,10),(1619,18),(1619,26),(1620,34),(1618,42),(1617,50)],float)   # wing TE edge just outboard of the pylon
TE3=np.array([(b,)+te_point(sec(b)) for b in np.linspace(3.60,5.0,60)])
def solve(use_te, wte=1.0, k1w=30, seam_fixed=None):
    global R0
    def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7], p[8], (p[9] if seam_fixed is None else seam_fixed)
    def res(p):
        R,C,f,k1,xe,xs=unpack(p)
        q,_=projR(R,C,f,k1,PP,P3); r1=((q-P2)*W[:,None]).ravel()
        q,_=projR(R,C,f,k1,PP,ring(3.556,xe,2.9,0.284)); r2=pl_dist(EXITP,q)
        q,_=projR(R,C,f,k1,PP,ring(3.556,xs,2.895,0.483)); r3=pl_dist(SEAMP,q)
        rr=[r1,r2,r3,[k1*k1w]]
        if use_te: q,_=projR(R,C,f,k1,PP,TE3); rr.append(wte*pl_dist(TEP,q))
        return np.concatenate(rr)
    lb=[-np.pi]*3+[4.5,7.0,0.3,500,-0.4,9.6,8.9]; ub=[np.pi]*3+[25,16,4.0,8000,0.3,10.8,10.2]
    if seam_fixed is not None: lb=lb[:-1]; ub=ub[:-1]
    best=None
    for C0 in [(7,11.3,2.2),(9,11.5,2.0),(11,11.8,1.8),(13,10.0,1.0),(15,11.0,1.1),(15,12.5,1.1),(18,11.0,1.0)]:
        C0=np.array(C0,float)
        for f0 in (1700,2400,3200,4200):
            R0=look(C0,(1.5,11.0,2.8))
            x0=np.r_[0,0,0,C0,f0,0,10.2,9.4][:10 if seam_fixed is None else 9]
            s=least_squares(res,x0,bounds=(lb,ub),loss='soft_l1',f_scale=3)
            if best is None or s.cost<best[0].cost: best=(s,R0.copy())
    s,R0=best; R,C,f,k1,xe,xs=unpack(s.x); r=res(s.x)
    e=np.linalg.norm(r[:28].reshape(-1,2),axis=1)
    return dict(cost=s.cost,R=R,C=C,f=f,k1=k1,exit=xe,seam=xs,fus=e,ex=r[28:33],se=r[33:38],te=(r[39:] if use_te else None))
if __name__=="__main__":
    import pickle
    out={}
    for tag,kw in (("free",dict(use_te=False)),("te",dict(use_te=True)),("te_s940",dict(use_te=True,seam_fixed=9.40))):
        d=solve(**kw); out[tag]=d
        print(tag,"cost %.1f"%d['cost'],"C",np.round(d['C'],3),"f %.0f k1 %.3f"%(d['f'],d['k1']),"exit %.3f seam %.3f"%(d['exit'],d['seam']))
        print("   fus",np.round(d['fus'],1)); print("   exit",np.round(d['ex'],1),"seam",np.round(d['se'],1)); 
        if d['te'] is not None: print("   te",np.round(d['te'],1))
        R,C,f,k1=d['R'],d['C'],d['f'],d['k1']
        for nm,P in (("TE@3.556",(3.556,11.488,3.819)),("hinge@3.71/3.4",(3.71,10.896,3.40)),("TE@4.0",(4.0,)+te_point(sec(4.0)))):
            q,_=projR(R,C,f,k1,PP,np.array([P])); print("   proj",nm,np.round(q[0],1))
    pickle.dump({k:dict(R=v['R'].tolist(),C=v['C'].tolist(),f=v['f'],k=[v['k1'],0],pp=list(PP),exit=v['exit'],seam=v['seam']) for k,v in out.items()},
                open('/home/claude/do328/tools/p3fit/cams_p3.pkl','wb'))
