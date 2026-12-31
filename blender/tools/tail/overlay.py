exec(open('/home/claude/do328/tools/tail/hfit.py').read())
from PIL import Image, ImageDraw
COL={'fin LE':(0,255,255),'rudder TE':(0,255,255),'hinge':(255,0,255),'horn':(255,0,255),'tab':(0,120,255),'tab top':(0,120,255),
     'tab split':(0,120,255),'slot':(255,255,255),'crown':(0,255,0),'keel':(0,255,0),'ht fair':(255,128,0)}
def overlay(photo,Hfile,crop,scale,out,extra=None):
    H=np.load(Hfile); im=Image.open(photo).convert('RGB'); d=ImageDraw.Draw(im)
    for n,Lp in model_lines().items():
        q=proj(H,Lp); d.line([tuple(p) for p in q],fill=COL.get(n,(255,255,255)),width=1)
    for (n,Lp,c) in (extra or []):
        q=proj(H,Lp); d.line([tuple(p) for p in q],fill=c,width=1)
    c=im.crop(crop); c=c.resize((int(c.size[0]*scale),int(c.size[1]*scale)),Image.LANCZOS); c.save(out,quality=92)
if __name__=="__main__":
    import sys
    S='/tmp/claude-0/-home-claude/9a9a11ca-cdee-517c-b2bc-673d66746a0b/scratchpad/'
    overlay('/mnt/user-data/uploads/DO328 Jet/7134611.jpg','H_badc.npy',(1250,150,1600,540),2.4,S+'ov_badc.jpg')
