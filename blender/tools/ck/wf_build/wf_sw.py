# side window surround: inner boundary + local frames + lining depth measurement
exec(open('geo.py').read())
def resample(P, step, closed=True):
    Q=np.vstack([P,P[:1]]) if closed else P
    seg=np.linalg.norm(np.diff(Q,axis=0),axis=1); cum=np.concatenate([[0],np.cumsum(seg)]); L=cum[-1]
    n=int(round(L/step)); s=np.linspace(0,L,n,endpoint=not closed)
    return np.array([np.interp(s,cum,Q[:,k]) for k in range(3)]).T
def smooth(P, it=10, lam=0.5, closed=True):
    P=P.copy()
    for _ in range(it):
        A=np.roll(P,1,0); B=np.roll(P,-1,0)
        Pn=P+lam*((A+B)/2-P)
        if not closed: Pn[0]=P[0]; Pn[-1]=P[-1]
        P=Pn
    return P
def glass_proj(P):
    Q,idx=closest_on_tris(T_SW,P); return Q, N_SW[idx]
def frames(P, N, closed=True):
    T=unit(np.roll(P,-1,0)-np.roll(P,1,0))
    N=unit(N - (N*T).sum(1,keepdims=True)*T)
    B=unit(np.cross(T,N))
    # outward = away from the window centroid
    c=P.mean(0); sgn=np.sign(((P-c)*B).sum(1)).mean()
    return T,N,B*np.sign(sgn)
L0=resample(SWL,0.004)
Q0,N0=glass_proj(L0)
# robust normals: average over neighbours, drop outliers vs smoothed
Ns=N0.copy()
for _ in range(6): Ns=unit(np.roll(Ns,1,0)+Ns+np.roll(Ns,-1,0))
bad=(N0*Ns).sum(1)<0.9; N0[bad]=Ns[bad]
for _ in range(3): N0=unit(np.roll(N0,1,0)+N0+np.roll(N0,-1,0))
T0,N0f,B0=frames(L0,N0)
np.save('sw_L0.npy',L0); np.save('sw_N0.npy',N0f); np.save('sw_B0.npy',B0); np.save('sw_T0.npy',T0)
print('loop pts',len(L0))
# lining depth: for b in (0.02..0.07) find liner surface along -n from n=+0.12
res=[]
for i in range(0,len(L0),5):
    row=[]
    for bb in (0.0,0.02,0.04,0.06,0.08):
        o=L0[i]+B0[i]*bb+N0f[i]*0.15
        t,k=ray_mesh(T_LIN,o,-N0f[i])
        row.append(0.15-t if np.isfinite(t) else np.nan)
    res.append((i,L0[i],row))
np.save('sw_lindepth.npy',np.array([[r[0]]+list(r[2]) for r in res]))
for i,p,row in res[::3]: print(i,p.round(3),np.round(row,3))
