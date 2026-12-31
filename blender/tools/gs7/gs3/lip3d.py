# triangulate the glareshield lip (lower edge of the black rubber edge) from gs_front + UHQ; face top (overhang root) on the face plane
import numpy as np, json
from PIL import Image
F=np.array(Image.open('gs3/gs_front.jpg').convert('RGB')).astype(int)
U=np.array(Image.open('uhq2/uhq_undist_half.jpg').convert('RGB')).astype(int)
def fcol(x):
    col=F[360:720,x]; R,G,B=col[:,0],col[:,1],col[:,2]; L=col.mean(1); i=0
    while i<len(L) and L[i]>170: i+=1
    top=i
    while i<len(L) and not (B[i]-R[i]>8 and B[i]-R[i+1 if i+1<len(L) else i]>8 and L[i]<120): i+=1
    bot=i
    while i<len(L) and not (B[i]-R[i]>45): i+=1
    return 360+top, 360+bot, 360+i
def ucol(x):
    col=U[500:720,x]; R,B=col[:,0],col[:,2]; L=col.mean(1); i=0
    while i<len(L) and not (R[i]-B[i]>8 and L[i]>110): i+=1
    return 500+i
fr=[(x,)+fcol(x) for x in range(60,1200,20)]
uq=[(x,ucol(x)) for x in range(300,1460,10)]
json.dump({'front':fr,'uhq':uq},open('gs3/lip_px.json','w'))
CF=json.load(open('gs3/cam_front.json')); CF={'R':np.array(CF['R']),'C':np.array(CF['C']),'f':CF['f'],'pp':np.array([1288,966.0])}
CU=dict(R=np.array([[-0.9997786838896742,-0.02089439897765603,-0.002450985759531319],[-0.0026105060525449834,0.2388192100324606,-0.9710605388839674],[0.020875068813791364,-0.9708392292294508,-0.23882090044882057]]),
        C=np.array([-0.02717624334510012,4.308560106165025,2.773841352854455]),f=1180.99,pp=np.array([1455,956.25]))
def ray(c,px):
    d=np.array([(px[0]-c['pp'][0])/c['f'],(px[1]-c['pp'][1])/c['f'],1.0]); w=c['R'].T@d; return c['C'], w/np.linalg.norm(w)
def closest(a,u,b,v):
    w0=a-b; A=u@u; B=u@v; C=v@v; D=u@w0; E=v@w0; den=A*C-B*B
    s=(B*E-C*D)/den; t=(A*E-B*D)/den; P=a+s*u; Q=b+t*v; return (P+Q)/2, np.linalg.norm(P-Q)
# dense UHQ curve (interpolate)
ux=np.array([p[0] for p in uq],float); uy=np.array([p[1] for p in uq],float)
ok=(uy>520)&(uy<700)
ux,uy=ux[ok],uy[ok]
dense=[(x,np.interp(x,ux,uy)) for x in np.arange(ux.min(),ux.max(),1.0)]
UR=[ray(CU,p) for p in dense]
res=[]
for x,top,bot,face in fr:
    if not (380<bot<700): continue
    a,u=ray(CF,(x,bot))
    best=min(((closest(a,u,b,v),p) for (b,v),p in zip(UR,dense)), key=lambda t:t[0][1])
    (P,miss),p=best
    # face top (overhang root): front ray through (x, face) hits the face plane STA = 3.3661 + 0.269*(2.7753 - z)? use a vertical face at STA 3.37
    a2,u2=ray(CF,(x,face)); s=(3.37-a2[1])/u2[1]; A=a2+s*u2
    res.append(dict(x=x,top=top,bot=bot,face=face,uhq=round(p[0]),L=[round(float(c),4) for c in P],miss=round(float(miss),4),A=[round(float(c),4) for c in A]))
for r in res: print(r)
json.dump(res,open('gs3/lip3d.json','w'),indent=0)
