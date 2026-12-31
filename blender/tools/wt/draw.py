import numpy as np, json, math, sys
from PIL import Image, ImageDraw
exec(open('/home/claude/do328/tools/wt/overlay.py').read())
def ring(c, r, axis='y', n=48):
    t=np.linspace(0,2*np.pi,n)
    if axis=='y': return np.c_[c[0]+r*np.cos(t), np.full(n,c[1]), c[2]+r*np.sin(t)]
    return np.c_[np.full(n,c[0]), c[1]+r*np.cos(t), c[2]+r*np.sin(t)]
def draw(camfile, out, crop=(440,0,3000,1440), scale=0.5, extra=None):
    c=json.load(open(camfile)); cam=(np.array(c['R']),np.array(c['C']),c['f'],c['pp'],c.get('k',[0,0]))
    im=Image.open('/mnt/user-data/uploads/DO328 Jet/wingtip light static wick.png').convert('RGB'); d=ImageDraw.Draw(im)
    def pl(P,col,w=2,closed=False):
        q,dep=project(cam,P)
        if (dep<=0.05).any(): return
        pts=[tuple(p) for p in q]+([tuple(q[0])] if closed else []); d.line(pts,fill=col,width=w)
    for k,pts in wing_lines().items(): pl(pts,(255,0,255) if k in('LE','TE') else (0,255,255),3)
    for s in [6.608,7.399,8.188,8.979,9.796,10.321,11.218,12.040,12.861]: pl(ring((-1.157,s,2.82),0.0,'x'),(0,0,0))
    for s in [6.608,7.399,8.188,8.979,9.796,10.321,11.218,12.040,12.861,5.450]:
        t=np.linspace(0,2*np.pi,40); pl(np.c_[np.full(40,-1.157), s+0.125*np.cos(t), 2.82+0.20*np.sin(t)],(255,255,0),2,True)
    for (yc,zc,w,h) in [(14.105,2.515,0.64,1.41),(5.45,2.765,0.5,0.87)]:
        P=[]
        for z in np.linspace(zc-h/2,zc+h/2,20): P.append((-math.sqrt(max(1.44-(z-2.5)**2,0)),yc-w/2,z))
        for z in np.linspace(zc+h/2,zc-h/2,20): P.append((-math.sqrt(max(1.44-(z-2.5)**2,0)),yc+w/2,z))
        pl(P,(255,128,0),2,True)
    pl(ring((-3.556,7.146,2.9),0.415),(0,255,0)); pl(ring((-3.556,7.7,2.891),0.605),(0,200,0))
    pl(ring((-3.556,10.099,2.9),0.284),(0,255,0)); pl(ring((-3.556,9.403,2.895),0.477),(0,200,0))
    if extra: extra(cam,d,pl)
    im=im.crop(crop); im=im.resize((int(im.size[0]*scale),int(im.size[1]*scale))); im.save(out,quality=90)
