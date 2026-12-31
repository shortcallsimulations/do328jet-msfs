# offline replica of the build_engine pylon (aft part parametrised) + ray-tangency silhouette residuals
import numpy as np, math, json
exec(open('/home/claude/do328/eng_geom.py').read())
exec(open('/home/claude/do328/tools/pyl/cam_common.py').read().split("def te_line")[0])
_SW = sec(BLE)
def wing_low(x):
    if x <= _SW['le']+0.002 or x >= _SW['te']: return te_point(_SW)[1] if x >= _SW['te'] else le_point(_SW)[1]
    return z_surf(_SW, x, -1)
class Pylon:
    def __init__(s, zb_knots=None, z_end=3.79, x_end=11.54, w0=0.155, xw0=11.0, wL=0.5727, p_aft=2.2, top_knots=None):
        def _tx(x): return 11.0+(x-11.0)*(11.54-11.0)/0.66
        s.x_end=x_end
        if zb_knots is None: zb_knots=[(10.40,3.200),(10.70,3.222),(11.00,3.250),(_tx(11.22),3.300),(_tx(11.42),3.420),(_tx(11.58),3.620)]
        xs=[STA_EXIT]+[k[0] for k in zb_knots]+[x_end]; zs=[ZE+r_oml(STA_EXIT,0.0)-0.012]+[k[1] for k in zb_knots]+[z_end]
        s.PB=pchip(xs,zs)
        if top_knots is None: top_knots=[(_tx(11.25),3.86),(_tx(11.45),3.85),(_tx(11.58),3.83),(x_end,3.80)]
        s.tk0=top_knots[0][0]; s.PT=pchip([k[0] for k in top_knots],[k[1] for k in top_knots])
        s.w0=w0; s.xw0=xw0; s.wL=wL; s.p_aft=p_aft
    def bot(s,x): return ZE+r_oml(x,0.0)-0.012 if x<=STA_EXIT else s.PB(x)
    def top(s,x):
        if x>s.tk0: return s.PT(x)
        return wing_low(min(max(x,_SW['le']+0.01),_SW['te']-0.01))+0.035
    def w(s,x):
        t=min(max((x-7.552)/0.07,0.0),1.0); w=s.w0*math.sqrt(max(1.0-(1.0-t)**2,0.0))
        if x>s.xw0: w*=math.sqrt(max(1.0-((x-s.xw0)/s.wL)**2,0.02))
        return max(w,0.004)
    def p(s,x): return 3.2-(3.2-s.p_aft)*sstep(10.3,11.3,x)
    def section(s,x,n=40):
        zb,zt,w=s.bot(x),s.top(x),s.w(x); zc=0.5*(zb+zt); h=max(0.5*(zt-zb),0.002); p=s.p(x); pts=[]
        for k in range(n):
            t=2*math.pi*k/n; c=math.cos(t); s_=math.sin(t)
            pts.append((BLE+w*math.copysign(abs(c)**(2/p),c), x, zc+h*math.copysign(abs(s_)**(2/p),s_)))
        return pts
    def G(s,P):
        """implicit inside function (<0 inside) for points P (N,3), side=+1 LH"""
        out=np.full(len(P),9.0)
        for i,(X,Y,Z) in enumerate(P):
            if Y<9.6 or Y>s.x_end: continue
            zb,zt,w=s.bot(Y),s.top(Y),s.w(Y); zc=0.5*(zb+zt); h=max(0.5*(zt-zb),0.002); p=s.p(Y)
            out[i]=(abs((X-BLE)/w)**p+abs((Z-zc)/h)**p)**(1.0/p)-1.0
        return out
def ray_min_G(pyl, C, d, tmax=6.0, n=400):
    ts=np.linspace(0.3,tmax,n); P=C+ts[:,None]*d; g=pyl.G(P); i=int(np.argmin(g))
    # refine
    lo=ts[max(i-2,0)]; hi=ts[min(i+2,n-1)]
    ts2=np.linspace(lo,hi,60); g2=pyl.G(C+ts2[:,None]*d); j=int(np.argmin(g2))
    return g2[j], ts2[j]
def pix_ray(cam, uv):
    R,C,f,k1,PP=cam
    x=(uv[0]-PP[0])/f; y=(uv[1]-PP[1])/f
    for _ in range(10):   # undistort (k1)
        r2=x*x+y*y; x=((uv[0]-PP[0])/f)/(1+k1*r2); y=((uv[1]-PP[1])/f)/(1+k1*r2)
    d=R.T@np.array([x,y,1.0]); return d/np.linalg.norm(d)
def pyl_mesh(pyl, n=40):
    xs=[7.5525,7.554,7.556,7.559,7.563,7.568,7.575,7.585,7.60,7.62,7.65,7.70,7.78,7.88]+[7.88+0.05*k for k in range(1,int((pyl.x_end-0.01-7.88)/0.05)+1)]
    xs=sorted(set([round(x,4) for x in xs if x<=pyl.x_end-0.008]))
    V=[];F=[]
    for x in xs: V+=pyl.section(x,n)
    for j in range(len(xs)-1):
        for k in range(n):
            a=j*n+k; b=j*n+(k+1)%n; F.append([a,b,b+n,a+n])
    c0=len(V); V.append((BLE,xs[0],0.5*(pyl.bot(xs[0])+pyl.top(xs[0])))); 
    for k in range(n): F.append([c0,(k+1)%n,k])
    c1=len(V); V.append((BLE,pyl.x_end,pyl.top(pyl.x_end-0.01)-0.01)); base=(len(xs)-1)*n
    for k in range(n): F.append([c1,base+k,base+(k+1)%n])
    return dict(V=[list(v) for v in V],F=F)
