import numpy as np, json
from PIL import Image, ImageDraw, ImageFilter, ImageChops
exec(open('/home/claude/do328/tools/pyl/overlay_mesh.py').read())
IDS={'WING_Main':1,'WING_Flap_L':2,'PYL_Pylon_L':3,'NAC_Afterbody_L':4,'NAC_CowlDoorL_L':4,'NAC_CowlDoorR_L':4,
     'WING_FlapCanoeFwd_Out_L':5,'WING_FlapCanoeAft_Out_L':5,'WING_FlapCanoeFwd_End_L':6,'WING_FlapCanoeAft_End_L':6}
def id_render(cam, size, objs=None, override=None):
    R,C,f,k1,PP=cam; faces=[]
    for n,i in IDS.items():
        if objs and n not in objs: continue
        o=override[n] if override and n in override else EXP[n]
        V=np.array(o['V']); q,dep=projR(R,C,f,k1,PP,V)
        for fc in o['F']:
            d=dep[fc]
            if (d<0.1).any(): continue
            faces.append((d.mean(), i, [tuple(q[j]) for j in fc]))
    faces.sort(key=lambda t:-t[0])
    im=Image.new('L',size,0); dr=ImageDraw.Draw(im)
    for _,i,poly in faces: dr.polygon(poly,fill=i*20)
    return im
def id_edges(idim):
    a=np.asarray(idim).astype(int); e=np.zeros_like(a,bool)
    e[:-1,:]|=a[:-1,:]!=a[1:,:]; e[:,:-1]|=a[:,:-1]!=a[:,1:]
    return e, a
def draw_edges(photo, e, a, out, crop=None, scale=1.0):
    im=Image.open(photo).convert('RGB'); px=np.asarray(im).copy()
    cols={20:(0,120,255),40:(0,255,255),60:(255,0,0),80:(0,255,0),100:(255,255,0),120:(255,160,0),0:(255,255,255)}
    ys,xs=np.nonzero(e)
    for y,x in zip(ys,xs):
        v=max(a[y,x], a[min(y+1,a.shape[0]-1),x], a[y,min(x+1,a.shape[1]-1)])
        px[y,x]=cols.get(v,(255,0,255))
    im=Image.fromarray(px)
    if crop: im=im.crop(crop)
    if scale!=1.0: im=im.resize((int(im.size[0]*scale),int(im.size[1]*scale)),Image.LANCZOS)
    im.save(out,quality=90)
