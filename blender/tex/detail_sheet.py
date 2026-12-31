# DO328JET texture plan, phase 1: detail-candidate sheet (photo vs model zooms, front-photo camera).  python detail_sheet.py items.json out.jpg
# photo vs model zooms of detail candidates from the front photo camera (pilot set), for the author's sign-off
from PIL import Image, ImageDraw, ImageFont
import json, sys, numpy as np
def und(img,k1):
    a=np.asarray(img).astype(np.float32);H,W=a.shape[:2];cx,cy=W/2,H/2
    yy,xx=np.mgrid[0:H,0:W].astype(np.float32);ux,uy=xx-cx,yy-cy;s=1+k1*(ux*ux+uy*uy);sx,sy=cx+ux*s,cy+uy*s
    x0=np.clip(np.floor(sx).astype(int),0,W-2);y0=np.clip(np.floor(sy).astype(int),0,H-2);fx=(sx-x0)[...,None];fy=(sy-y0)[...,None]
    o=a[y0,x0]*(1-fx)*(1-fy)+a[y0,x0+1]*fx*(1-fy)+a[y0+1,x0]*(1-fx)*fy+a[y0+1,x0+1]*fx*fy
    return Image.fromarray(np.clip(o,0,255).astype(np.uint8))
k1=json.load(open('../photosolve/gs3/cam_front.json'))['k1']
ph=und(Image.open('../photosolve/gs3/gs_front.jpg').convert('RGB'),k1); rd=Image.open('pa_rnd/_cr_pa_front.png').convert('RGB')
F=ImageFont.truetype('DejaVuSans.ttf',22); FB=ImageFont.truetype('DejaVuSans-Bold.ttf',26)
items=json.load(open(sys.argv[1])); rows=[]
for tag,title,box in items:
    a=ph.crop(tuple(box)); b=rd.crop(tuple(box)); s=min(700/a.width, 380/a.height)
    a=a.resize((int(a.width*s),int(a.height*s)),Image.LANCZOS); b=b.resize(a.size,Image.LANCZOS)
    r=Image.new('RGB',(a.width*2+30, a.height+44),'white'); d=ImageDraw.Draw(r)
    d.text((6,6),'%s  %s'%(tag,title),fill=(0,0,0),font=FB); r.paste(a,(0,40)); r.paste(b,(a.width+30,40))
    d.rectangle((4,42,80,70),fill=(0,0,0)); d.text((8,44),'photo',fill=(255,255,0),font=F)
    d.rectangle((a.width+34,42,a.width+112,70),fill=(0,0,0)); d.text((a.width+38,44),'model',fill=(255,255,0),font=F)
    rows.append(r)
W=max(r.width for r in rows); H=sum(r.height+16 for r in rows)
out=Image.new('RGB',(W,H),'white'); y=0
for r in rows: out.paste(r,(0,y)); y+=r.height+16
out.save(sys.argv[2],quality=90); print(out.size)
