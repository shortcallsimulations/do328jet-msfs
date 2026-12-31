exec(open('/home/claude/do328/tools/tail/hfit.py').read())
from PIL import Image, ImageDraw
def gridov(photo,H,box,s,out,lines=True,step=0.1,lab=0.5,sta=(19.5,23.0),wl=(3.0,8.0)):
    im=Image.open(photo).convert('RGB').crop(box); im=im.resize((int(im.size[0]*s),int(im.size[1]*s)),Image.LANCZOS); d=ImageDraw.Draw(im)
    def P(X): q=proj(H,X); return [((u-box[0])*s,(v-box[1])*s) for u,v in q]
    for y in np.arange(sta[0],sta[1]+1e-6,step):
        big=abs(y/lab-round(y/lab))<1e-6
        pts=P([(y,z) for z in np.linspace(wl[0],wl[1],50)]); d.line(pts,fill=(255,255,255) if big else (150,150,150),width=1)
    for z in np.arange(wl[0],wl[1]+1e-6,step):
        big=abs(z/lab-round(z/lab))<1e-6
        pts=P([(y,z) for y in np.linspace(sta[0],sta[1],50)]); d.line(pts,fill=(255,255,255) if big else (150,150,150),width=1)
    # labels
    for y in np.arange(sta[0],sta[1]+1e-6,lab):
        for z in np.arange(wl[0],wl[1]+1e-6,lab):
            x,yy=P([(y,z)])[0]
            if 0<x<im.size[0] and 0<yy<im.size[1]: d.text((x+2,yy+1),f"{y:.1f}/{z:.1f}",fill=(255,255,0))
    if lines:
        for n,Lp in model_lines().items():
            if n in ('crown','keel'): continue
            d.line(P(Lp),fill=(255,0,255),width=1)
    im.save(out,quality=92)
