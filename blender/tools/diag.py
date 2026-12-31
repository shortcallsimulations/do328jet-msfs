import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, sys, json
D=np.load('/tmp/claude-0/nd/fair_last.npz'); ys,TH,X,Z,base,ZC,fixed,flat=D['ys'],D['TH'],D['X'],D['Z'],D['base'],D['ZC'],D['fixed'],D['flat']
XB=base*np.sin(TH)[None,:]; ZB=ZC[:,None]+base*np.cos(TH)[None,:]
fig,ax=plt.subplots(1,3,figsize=(21,8))
for y in [2.4,2.6,2.8,3.0,3.2,3.4,3.6,3.8,4.0,4.2,4.4,4.6,4.8,5.0,5.3]:
    i=int(np.argmin(abs(ys-y)))
    ax[0].plot(XB[i,:70],ZB[i,:70],'--',lw=0.6,color='grey'); l,=ax[0].plot(X[i,:70],Z[i,:70],lw=1,label=f'{ys[i]:.2f}')
    ax[0].plot(X[i,:70][flat[i,:70]],Z[i,:70][flat[i,:70]],'.',ms=2,color=l.get_color())
ax[0].set_aspect('equal'); ax[0].legend(fontsize=6); ax[0].set_title('sections (dashed = base egg)')
# section curvature (signed, in xz plane), convex positive
def curv(x,z):
    dx=np.gradient(x); dz=np.gradient(z); ddx=np.gradient(dx); ddz=np.gradient(dz)
    return (dx*ddz-dz*ddx)/np.power(dx*dx+dz*dz,1.5)
K=np.array([curv(X[i,:75],Z[i,:75]) for i in range(len(ys))])
im=ax[1].pcolormesh(ys,np.degrees(TH[:75]),-K.T,cmap='RdBu',vmin=-6,vmax=6,shading='auto'); plt.colorbar(im,ax=ax[1])
ax[1].contour(ys,np.degrees(TH[:75]),flat[:,:75].T.astype(float),[0.5],colors='k',linewidths=0.8)
ax[1].set_title('section curvature (blue = convex, red = concave)'); ax[1].set_xlabel('STA'); ax[1].set_ylabel('polar angle deg'); ax[1].invert_yaxis()
# longitudinal curvature along constant phi lines (r(y))
Y3=np.repeat(ys[:,None],X.shape[1],1)
KL=np.zeros_like(X)
for k in range(75):
    # curvature of the 3D line (y, x, z) projected: use normal component ~ second derivative of radial distance
    r=np.hypot(X[:,k],Z[:,k]-ZC); KL[:,k]=-np.gradient(np.gradient(r,ys),ys)
im=ax[2].pcolormesh(ys,np.degrees(TH[:75]),KL[:,:75].T,cmap='RdBu',vmin=-3,vmax=3,shading='auto'); plt.colorbar(im,ax=ax[2])
ax[2].contour(ys,np.degrees(TH[:75]),flat[:,:75].T.astype(float),[0.5],colors='k',linewidths=0.8)
ax[2].set_title('longitudinal -d2r/dy2 (blue convex)'); ax[2].invert_yaxis()
plt.tight_layout(); plt.savefig(sys.argv[1] if len(sys.argv)>1 else '/tmp/claude-0/nd/diag.png',dpi=70)
