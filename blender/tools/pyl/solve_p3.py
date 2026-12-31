exec(open('/home/claude/do328/tools/pyl/cam_common.py').read())
PP=(1311.0,603.0)
X=1.155
L=[("w10321",1262.5,480.0,X,10.321,2.82,1),("w11218",1485.8,473.8,X,11.218,2.82,1),("hwin",1674.0,467.8,1.152,11.962,2.82,1),
   ("w12861",1910.0,461.0,X,12.861,2.82,1),("w13982",2217.0,453.0,X,13.982,2.82,1),
   ("h_fwd",1599.0,485.5,1.17,11.712,2.765,0.6),("h_aft",1747.0,485.5,1.17,12.212,2.765,0.6),
   ("h_top",1673.0,361.0,0.975,11.962,3.20,0.6),("h_bot",1673.0,610.0,1.188,11.962,2.33,0.6),
   ("mlg",1360.0,994.7,1.89,10.7295,0.8505,0.5),
   ("dr_ft",1167.0,827.0,1.539,10.024,1.532,0.6),("dr_at",1439.0,827.0,1.539,11.116,1.532,0.6),
   ("dr_fb",1167.0,919.0,2.17,10.024,1.16,0.6),("dr_ab",1442.0,916.0,2.17,11.116,1.16,0.6)]
P3=np.array([l[3:6] for l in L],float); P2=np.array([l[1:3] for l in L],float); W=np.array([l[6] for l in L])
EXITP=np.array([(1200,275),(1201,320),(1202,370),(1201,420),(1199,455)],float)
SEAMP=np.array([(930,245),(932,320),(933,400),(931,470),(928,520)],float)
def unpack(p): return rotm(p[0:3])@R0, p[3:6], p[6], p[7]
def res(p):
    R,C,f,k1=unpack(p)
    q,_=projR(R,C,f,k1,PP,P3); r1=((q-P2)*W[:,None]).ravel()
    q,_=projR(R,C,f,k1,PP,ring(3.556,10.099,2.9,0.284)); r2=pl_dist(EXITP,q)
    q,_=projR(R,C,f,k1,PP,ring(3.556,9.40,2.895,0.483)); r3=pl_dist(SEAMP,q)
    return np.concatenate([r1,r2,r3,[k1*30]])
lb=[-np.pi]*3+[4.5,9.0,0.8,500,-0.4]; ub=[np.pi]*3+[20,15,4.0,6000,0.3]
best=None
for C0 in [(7,11.3,2.2),(9,11.5,2.0),(6,11.0,2.5),(11,11.8,1.8),(8,12.0,2.6)]:
    C0=np.array(C0,float)
    for f0 in (1200,1700,2400,3200):
        R0=look(C0,(1.5,11.0,2.8))
        s=least_squares(res,np.r_[0,0,0,C0,f0,0],bounds=(lb,ub),loss='soft_l1',f_scale=3)
        if best is None or s.cost<best[0].cost: best=(s,R0.copy())
s,R0=best; p=s.x; R,C,f,k1=unpack(p); r=res(p)
print("C",np.round(C,3),"f",round(f,1),"k1",round(k1,3),"cost",round(s.cost,1))
e=np.linalg.norm(r[:28].reshape(-1,2),axis=1); 
for l,ei in zip(L,e): print(f"  {l[0]:8s} {ei:5.1f}")
print(" exit",np.round(r[28:33],1)," seam",np.round(r[33:38],1))
json.dump(dict(R=R.tolist(),C=C.tolist(),f=f,pp=PP,k=[k1,0]),open('/home/claude/do328/tools/pyl/cam_p3.json','w'))
