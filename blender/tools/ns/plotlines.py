import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
exec(open('/home/claude/do328/ns/ns5_eval.py').read().split("if __name__")[0])
cand=sys.argv[1]; out=sys.argv[2]
L={'/mnt/user-data/uploads/do328jet/blender/nose_surface_v066.json':('#2a6fdb','v0.66'),'/home/claude/do328/ns/nose_surface_ns4b.json':('#e8710a','NS4b now'),cand:('#1a9e5a',cand.split('_')[-1].split('.')[0])}
F={p:field(p) for p in L}
fig,axs=plt.subplots(2,6,figsize=(26,8),dpi=70)
for c,bl in enumerate([0.1,0.2,0.3,0.45,0.6,0.8]):
    for p,(col,lab) in L.items():
        Y,xs,H=F[p]; j=int(round(bl/0.01)); z=H[:,j]; ys=sill_sta(bl); sl=np.degrees(np.arctan(np.gradient(z,Y)))
        m=(Y>ys-0.7)&(Y<ys); axs[0,c].plot((ys-Y[m])*100,sl[m],color=col,lw=1.6,label=lab)
    Y,xs,H4=F['/home/claude/do328/ns/nose_surface_ns4b.json']; _,_,H5=F[cand]; j=int(round(bl/0.01)); ys=sill_sta(bl); m=(Y>ys-0.7)&(Y<ys)
    axs[1,c].plot((ys-Y[m])*100,(H5[m,j]-H4[m,j])*1000,color='#1a9e5a'); axs[1,c].axhline(0,color='k',lw=.5)
    for r in range(2): axs[r,c].set_xlim(70,0); axs[r,c].grid(alpha=.3)
    axs[0,c].set_title(f'BL {bl} slope (deg) vs cm ahead of glass'); axs[1,c].set_title('change vs NS4b (mm)')
axs[0,0].legend(); fig.tight_layout(); fig.savefig(out)
