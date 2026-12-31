exec(open(r"C:\dev\do328jet\blender\tools\ck\pm\_rc_lib.py").read())
import json
edge={450:115,525:150,600:185,675:221,750:256,825:292,900:328,975:363,1050:397,1125:433,1200:468,1275:503,1350:539,1425:574}
def firstx(u,v):
    d=ray(u,v); o=C.copy()
    for _ in range(16):
        h,l,n,i,ob,_m=sc.ray_cast(dg,o,d,distance=6)
        if not h: return None,None
        nm=ob.name
        if nm.startswith(SKIP) or 'Lit' in nm or 'Click' in nm or nm.startswith('CKPT_EFB'): o=l+d*1e-4; continue
        return nm,l
    return None,None
res={}
for y,xe in edge.items():
    gp=glass_pt(xe,y)
    seal=None; glass=None
    for off in range(0,400,4):
        nm,l=firstx(xe-off,y)
        if nm and seal is None and 'Seal' in nm: seal=[off,[round(c,4) for c in l]]
        if nm and nm.startswith('GLASS'): glass=[off,[round(c,4) for c in l],[round(c,4) for c in glass_pt(xe-off,y)]]; break
    res[y]=[xe,[round(c,4) for c in gp] if gp else None,seal,glass]
result=res
