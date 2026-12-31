import numpy as np, sys, json
sys.path.insert(0,'/home/claude/do328/zf3'); from zf3tex import *
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
D=np.load('/mnt/user-data/uploads/do328jet/_stage/zf3/hatch_dump.npz')
N=np.asarray(Image.open('/mnt/user-data/uploads/do328jet/_stage/zf3/pkg_tex/DO328_FUS_NORM.PNG').convert('RGB'))
H,W,_=N.shape; Nf=N.reshape(-1,3).astype(np.float32)/127.5-1
hatches=sorted(set(k.split('|')[0] for k in D.files))
res={}
for h in hatches:
    bnd=D[h+'|bnd']; r={}
    regs=[('door',D[h+'|dT'],D[h+'|dX'])]+[('skin:'+k.split('|')[-1],D[k],D[k.replace('|sT|','|sX|')]) for k in D.files if k.startswith(h+'|sT|')]
    for nm,T,X in regs:
        idx,xyz=raster_tris(T,X,W,H); u,d=texel_dist(idx,xyz,bnd)
        n=Nf[u]; z=n[:,2]; dev=np.degrees(np.arccos(np.clip(n/np.linalg.norm(n,axis=1,keepdims=True)@np.array([0,0,1.0]),-1,1)))
        bins=[0,3,6,9,12,15,18,21,25,30,40,60,1000]
        row=[]
        for a,b in zip(bins[:-1],bins[1:]):
            m=(d*1000>=a)&(d*1000<b)
            row.append([a,int(m.sum()),round(float(np.percentile(dev[m],95)) if m.sum() else -1,1),round(float((dev[m]>8).mean()*100) if m.sum() else -1,1)])
        r[nm]=row
    res[h]=r
for h,r in res.items():
    print(h)
    for nm,row in r.items():
        print('  ',nm,' | '.join(f'{a}mm n{n} p95 {p}d >8d {f}%' for a,n,p,f in row))
