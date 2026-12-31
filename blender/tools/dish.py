import numpy as np
D=np.load('/tmp/claude-0/nd/fair_last.npz'); ys,TH,X,Z,flat,r,base,ZC=D['ys'],D['TH'],D['X'],D['Z'],D['flat'],D['r'],D['base'],D['ZC']
for k in range(0,40,6):
    ii=np.where(flat[:,k])[0]
    if len(ii)==0: continue
    i1=ii.min(); i0=int(np.argmin(abs(ys-2.15)))
    P=np.c_[ys[i0:i1+1],X[i0:i1+1,k],Z[i0:i1+1,k]]
    a,b=P[0],P[-1]; d=b-a; d/=np.linalg.norm(d); v=P-a; perp=v-np.outer(v@d,d)
    out=np.c_[np.zeros(len(P)),X[i0:i1+1,k],Z[i0:i1+1,k]-2.2]; out=out/np.linalg.norm(out,axis=1)[:,None]
    s=np.sum(perp*out,axis=1); print(f'phi {np.degrees(TH[k]):4.0f} sill {ys[i1]:.3f} below-chord {1000*s.min():+.1f} mm')
for y in (2.5,2.7,2.9,3.1):
    i=int(np.argmin(abs(ys-y))); print(f'crown {ys[i]:.2f} d vs GA {100*(Z[i,0]-ZC[i]-base[i,0]):+.1f} cm')
