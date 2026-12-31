import numpy as np, json
from PIL import Image, ImageDraw, ImageFilter, ImageChops
exec(open('/home/claude/do328/tools/pyl/cam_common.py').read().split("def te_line")[0])
EXP=json.load(open('/mnt/user-data/uploads/DO328 Jet/Model/scripts/_pyl_export.json'))
def load_cam(fn):
    c=json.load(open(fn)); return np.array(c['R']),np.array(c['C']),c['f'],c['k'][0],c['pp']
def mask_of(V,F,cam,size):
    R,C,f,k1,PP=cam; q,dep=projR(R,C,f,k1,PP,np.array(V))
    m=Image.new('L',size,0); d=ImageDraw.Draw(m)
    for fc in F:
        if all(dep[i]>0.05 for i in fc): d.polygon([tuple(q[i]) for i in fc],fill=255)
    return m
def outline(m):
    e=m.filter(ImageFilter.MaxFilter(3)); return ImageChops.difference(e,m)
def overlay(photo, camfile, out, objs, crop=None, scale=1.0, extra=None):
    cam=load_cam(camfile); im=Image.open(photo).convert('RGB')
    cols={'PYL':(255,0,0),'WING_Main':(0,120,255),'NAC':(0,255,0),'Canoe':(255,255,0),'WING_Flap':(0,255,255)}
    for n in objs:
        o=EXP[n]; m=mask_of(o['V'],o['F'],cam,im.size); e=outline(m)
        col=[v for k,v in cols.items() if k in n][0]
        im.paste(Image.new('RGB',im.size,col),(0,0),e)
    if extra: extra(im, cam)
    if crop: im=im.crop(crop)
    if scale!=1.0: im=im.resize((int(im.size[0]*scale),int(im.size[1]*scale)),Image.LANCZOS)
    im.save(out,quality=90)
