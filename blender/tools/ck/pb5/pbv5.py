# full v5 handle: paddle + stripes + screw plate + ferrule + stem. Materials: 0 grip, 1 yellow, 2 chrome/metal, 3 stem(lever black), 4 plate
import math
from pbgen import *
def face_point(info,s_z,side_u,frac_v):
    pass
def build_all(P=None):
    P=P or {}
    V,F,FM,info=build(P)
    rings=info['rings']
    # helper: find ring nearest a given z (lower paddle is straight)
    def ring_at_z(z):
        best=min(rings,key=lambda r:abs(r[1][2]-z)); return best
    # stripes: 5 bands on the aft face (u = -a side), slanted (outboard end lower)
    z0,z1=P.get('sz',(0.1315,0.1730)); nb=5; pitch=(z1-z0)/nb; h=pitch*P.get('sfill',0.58)
    slant=P.get('slant',math.radians(8)); half_w=P.get('sw',0.008); proud=0.0004
    for k in range(nb):
        zc=z1-pitch*(k+0.5)
        r=ring_at_z(zc); p=r[1]; a,b,n=r[5],r[6],r[7]
        NS=10; top=[]; bot=[]
        for j in range(NS+1):
            vv=-half_w+2*half_w*j/NS
            uu=a*(max(0.0,1-abs(vv/b)**n))**(1.0/n)
            yy=p[1]-uu-proud; xx=p[0]+vv
            zt=zc+h/2-vv*math.tan(slant); zb=zc-h/2-vv*math.tan(slant)
            V.append((xx,yy,zt)); top.append(len(V)-1); V.append((xx,yy,zb)); bot.append(len(V)-1)
        for j in range(NS):
            F.append([bot[j],bot[j+1],top[j+1],top[j]]); FM.append(1)
    # screw plate on the inboard face (v=-b side -> local -x): stadium outline conformed to the face, two cross-head screws
    pz0,pz1=P.get('pz',(0.1185,0.1625)); py=P.get('py',0.0125); pw=P.get('pw',0.0095)
    rc=ring_at_z((pz0+pz1)/2); p=rc[1]; a,b,n=rc[5],rc[6],rc[7]
    def xface(yy,off):
        uu=min(abs(yy-p[1])/a,0.999); vv=b*(1-uu**n)**(1.0/n); return p[0]-vv-off
    outline=[]
    for k in range(9):
        th=math.pi*k/8; outline.append((py+pw*math.cos(th), pz1-pw+pw*math.sin(th)))
    for k in range(9):
        th=math.pi+math.pi*k/8; outline.append((py+pw*math.cos(th), pz0+pw+pw*math.sin(th)))
    idx=[]
    for (yy,zz) in outline:
        V.append((xface(yy,0.0003),yy,zz)); idx.append(len(V)-1)
    F.append(idx); FM.append(4)
    for zs in P.get('screws',(0.1265,0.1515)):
        xb=xface(py,0.0003)
        cyl(V,F,FM,(xb+0.0002,py,zs),(xb-0.0007,py,zs),0.0029,0.0026,2,N=14)
        for ang in (0.0,math.pi/2):
            c,s=math.cos(ang),math.sin(ang); w=0.0005; l=0.0021; xx=xb-0.00075
            q=[(xx,py+c*l-s*w,zs+s*l+c*w),(xx,py+c*l+s*w,zs+s*l-c*w),(xx,py-c*l+s*w,zs-s*l-c*w),(xx,py-c*l-s*w,zs-s*l+c*w)]
            i0=len(V); V.extend(q); F.append([i0,i0+1,i0+2,i0+3]); FM.append(3)
    # ferrule under the paddle and stem down into the slot
    zb=rings[0][1][2]-0.0062
    cyl(V,F,FM,(0.0,0.0,zb-0.007),(0.0,0.0,zb+0.001),0.0062,0.0058,2,N=20)
    cyl(V,F,FM,(0.0,0.0,0.0855),(0.0,0.0,zb-0.007),0.0040,0.0040,2,N=16,cap1=False)
    return V,F,FM,info
