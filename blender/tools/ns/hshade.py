import sys, json, numpy as np
from PIL import Image
exec(open('/home/claude/do328/ns/ns5_eval.py').read().split("if __name__")[0])
def shade(path, L=(0.35,-0.75,0.55), xs=np.arange(-0.95,0.951,0.0025)):
    Y,xh,H=field(path, xs=np.arange(0,0.96,0.0025))
    Hf=np.concatenate([H[:,:0:-1],H],1); X=np.concatenate([-xh[:0:-1],xh])
    m=(Y>=2.0)&(Y<=3.75); Y=Y[m]; Hf=Hf[m]
    # resample Y to 2.5 mm
    Yd=np.arange(Y[0],Y[-1],0.0025); Hd=np.array([np.interp(Yd,Y,Hf[:,j]) for j in range(Hf.shape[1])]).T
    gy,gx=np.gradient(Hd,0.0025,0.0025)
    n=np.stack([-gx,-gy,np.ones_like(gx)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    l=np.array(L,float); l/=np.linalg.norm(l)
    v=np.array([0,-0.4,1.0]); v/=np.linalg.norm(v); h=(l+v); h/=np.linalg.norm(h)
    I=0.15+0.65*np.clip((n*l).sum(-1),0,1)+0.35*np.clip((n*h).sum(-1),0,1)**40
    I=np.where(np.isnan(Hd),0.0,I)
    img=(np.clip(I,0,1)*255).astype(np.uint8)[::-1]   # nose at the bottom
    return Image.fromarray(img).convert('RGB'), Hd
if __name__=='__main__':
    ims=[shade(p)[0] for p in sys.argv[2:]]
    w=sum(i.width for i in ims)+10*(len(ims)-1); o=Image.new('RGB',(w,ims[0].height),'white'); x=0
    for i in ims: o.paste(i,(x,0)); x+=i.width+10
    o.save(sys.argv[1])
