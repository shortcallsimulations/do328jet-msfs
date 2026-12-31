# Parking brake handle v5 generator (lever-local frame: +z along the lever from the pivot, +x outboard, +y forward). Pure python/numpy-free core so it can run inside Blender too.
import math
def _cr(p0,p1,p2,p3,t):
    t2=t*t; t3=t2*t
    return tuple(0.5*((2*p1[i])+(-p0[i]+p2[i])*t+(2*p0[i]-5*p1[i]+4*p2[i]-p3[i])*t2+(-p0[i]+3*p1[i]-3*p2[i]+p3[i])*t3) for i in range(3))
def spline(P,n):
    P=[P[0]]+list(P)+[P[-1]]; out=[]
    for k in range(1,len(P)-2):
        for j in range(n):
            out.append(_cr(P[k-1],P[k],P[k+1],P[k+2],j/n))
    out.append(P[-2]); return out
def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def mul(a,s): return (a[0]*s,a[1]*s,a[2]*s)
def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):
    l=math.sqrt(dot(a,a)) or 1.0; return (a[0]/l,a[1]/l,a[2]/l)
def lerp(a,b,t): return a+(b-a)*t
def interp(tab,s):
    for i in range(len(tab)-1):
        if tab[i][0]<=s<=tab[i+1][0]:
            t=(s-tab[i][0])/(tab[i+1][0]-tab[i][0]); return tuple(lerp(tab[i][j],tab[i+1][j],t) for j in range(1,len(tab[i])))
    return tuple(tab[-1][1:]) if s>tab[-1][0] else tuple(tab[0][1:])
def section(a,b,n,N=28):
    # superellipse |u/a|^n+|v/b|^n=1, u along fore-aft (y), v across (thickness)
    pts=[]
    for k in range(N):
        th=2*math.pi*(k+0.5)/N; c,s=math.cos(th),math.sin(th)
        pts.append((a*math.copysign(abs(c)**(2.0/n),c), b*math.copysign(abs(s)**(2.0/n),s)))
    return pts
def build(P=None):
    P=P or {}
    g=P.get
    # centreline control points (x,y,z) of the paddle; y here is the centre of the fore-aft width
    yc=g('yc',0.010)
    C=g('C',[(0.004,yc,0.118),(0.004,yc,0.150),(0.005,yc,0.185),(0.010,yc,0.215),(0.019,yc-0.001,0.236),(0.031,yc-0.003,0.241),(0.040,yc-0.004,0.233)])
    # dims along normalized arc length s: (s, half fore-aft, half thickness, superellipse n)
    D=g('D',[(0.0,0.016,0.0100,3.2),(0.55,0.016,0.0100,3.2),(0.80,0.0150,0.0115,3.0),(1.0,0.0125,0.0105,2.6)])
    pts=spline(C,g('nseg',8))
    # arc length
    L=[0.0]
    for i in range(1,len(pts)): L.append(L[-1]+math.sqrt(dot(sub(pts[i],pts[i-1]),sub(pts[i],pts[i-1]))))
    tot=L[-1]
    V=[];F=[];FM=[]
    N=28; rings=[]
    for i,p in enumerate(pts):
        t=norm(sub(pts[min(i+1,len(pts)-1)],pts[max(i-1,0)]))
        ay=(0,1,0); u=norm(sub(ay,mul(t,dot(ay,t))))   # fore-aft axis
        v=norm(cross(t,u))                               # thickness axis (in x-z plane)
        if v[0]<0 and abs(v[0])>abs(v[2])*0.2: v=mul(v,-1)
        a,b,n=interp(D,L[i]/tot)
        ring=[]
        for (pu,pv) in section(a,b,n,N):
            V.append(add(add(p,mul(u,pu)),mul(v,pv))); ring.append(len(V)-1)
        rings.append((ring,p,t,u,v,a,b,n))
    for r in range(len(rings)-1):
        A=rings[r][0];B=rings[r+1][0]
        for k in range(N):
            F.append([A[k],A[(k+1)%N],B[(k+1)%N],B[k]]); FM.append(0)
    # top / crook end dome
    ring,p,t,u,v,a,b,n=rings[-1]; prev=ring
    for j in range(1,5):
        f=math.cos(j*math.pi/10); d=math.sin(j*math.pi/10)*min(a,b)*0.9
        cur=[]
        for (pu,pv) in section(a*f,b*f,n,N):
            V.append(add(add(add(p,mul(t,d)),mul(u,pu)),mul(v,pv))); cur.append(len(V)-1)
        for k in range(N): F.append([prev[k],prev[(k+1)%N],cur[(k+1)%N],cur[k]]); FM.append(0)
        prev=cur
    V.append(add(p,mul(t,min(a,b)*0.9))); c=len(V)-1
    for k in range(N): F.append([prev[k],prev[(k+1)%N],c]); FM.append(0)
    # bottom: rounded lower edge down to a ferrule
    ring,p,t,u,v,a,b,n=rings[0]; prev=ring
    for j in range(1,4):
        f=math.cos(j*math.pi/8); d=math.sin(j*math.pi/8)*0.006
        cur=[]
        for (pu,pv) in section(a*max(f,0.35),b*max(f,0.45),n,N):
            V.append(add(add(add(p,mul(t,-d)),mul(u,pu)),mul(v,pv))); cur.append(len(V)-1)
        for k in range(N): F.append([cur[k],cur[(k+1)%N],prev[(k+1)%N],prev[k]]); FM.append(0)
        prev=cur
    V.append(add(p,mul(t,-0.0062))); c=len(V)-1
    for k in range(N): F.append([cur[(k+1)%N],cur[k],c]); FM.append(0)
    info={'rings':rings,'pts':pts,'L':L}
    return V,F,FM,info
def cyl(V,F,FM,c0,c1,r0,r1,mat,N=20,cap0=True,cap1=True):
    ax=norm(sub(c1,c0)); tmp=(1,0,0) if abs(ax[0])<0.9 else (0,1,0)
    e1=norm(cross(ax,tmp)); e2=cross(ax,e1); A=[];B=[]
    for k in range(N):
        th=2*math.pi*k/N; d=add(mul(e1,math.cos(th)),mul(e2,math.sin(th)))
        V.append(add(c0,mul(d,r0))); A.append(len(V)-1); V.append(add(c1,mul(d,r1))); B.append(len(V)-1)
    for k in range(N): F.append([A[k],A[(k+1)%N],B[(k+1)%N],B[k]]); FM.append(mat)
    if cap0: F.append(list(reversed(A))); FM.append(mat)
    if cap1: F.append(list(B)); FM.append(mat)
