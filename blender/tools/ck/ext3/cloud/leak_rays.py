import numpy as np, json, math, sys
D='/mnt/user-data/uploads/do328jet/_stage/ext3/%s/' % sys.argv[1]
a=json.load(open(D+'audit.json')); t=np.load(D+'tris.npz'); V=t['V'].astype(float); T=t['T']; TO=t['TO']
OBJ=a['OBJ']; W=a['W']; H=a['H']
si=OBJ.index('FUS_DoorSeals'); ST=T[TO==si]; v0, v1 = ST.min(), ST.max() + 1
SV=V[v0:v1]; A=SV[0::2]; B=SV[1::2]
def dirs(vn):
    eye,tgt,fov=a['views'][vn]; eye=np.array(eye); d=np.array(tgt)-eye; d/=np.linalg.norm(d); r=np.cross(d,[0,0,1]); r/=np.linalg.norm(r); u=np.cross(r,d)
    tn=math.tan(math.radians(fov)/2); xs=(2*(np.arange(W)+0.5)/W-1)*tn; ys=(1-2*(np.arange(H)+0.5)/H)*tn*H/W
    Dd=d[None,None,:]+xs[None,:,None]*r[None,None,:]+ys[:,None,None]*u[None,None,:]; Dd/=np.linalg.norm(Dd,axis=2,keepdims=True); return eye,Dd
for vn in sys.argv[2].split(','):
    r=np.load(D+'ray_%s.npz'%vn); cls=r['cls']; tri=r['tri']; dist=r['dist']; eye,Dd=dirs(vn)
    ys,xs=np.nonzero(cls==4); out=[]
    for y,x in zip(ys,xs):
        d=Dd[y,x]; hit=eye+d*dist[y,x]; obj=OBJ[TO[tri[y,x]]]
        # nearest band station to the ray (closest approach of ray to midpoints)
        M=(A+B)/2; w=M-eye; tt=w@d; cp=eye+np.outer(tt,d); dm=np.linalg.norm(cp-M,axis=1); i=int(np.argmin(dm))
        ab=B[i]-A[i]; nrm=np.cross(ab, (A[(i+1)%len(A)]-A[i-1])); nrm/=np.linalg.norm(nrm)
        den=d@nrm
        if abs(den)<1e-6: continue
        s_=((A[i]-eye)@nrm)/den; X=eye+d*s_; s=(X-A[i])@ab/(ab@ab); along=np.linalg.norm(X - (A[i]+ab*s))
        out.append((x,y,obj,i,round(float(s),2),round(float(along)*1e3,1),round(float(dm[i])*1e3,1), np.round(X,4).tolist()))
    print('==',vn,len(out))
    import collections
    print(' objs',collections.Counter(o[2] for o in out).most_common(5))
    print(' s<0 (past door-side edge):',sum(1 for o in out if o[4]<0),' s>1 (past fuselage-side edge):',sum(1 for o in out if o[4]>1),' inside 0..1:',sum(1 for o in out if 0<=o[4]<=1))
    for o in out[::max(1,len(out)//25)]: print('  ',o)
