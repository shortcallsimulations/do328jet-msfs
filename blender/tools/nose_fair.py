# OFFLINE tool (Python 3 + numpy/scipy, NOT Blender). Paths below point at the session workspace; edit them to run locally.
# offline: fair nose surface (STA 1.5-5.6) with flat windshields + A-post and curved side windows through the measured corners
import sys, math, json, numpy as np
sys.path.insert(0,'/home/claude/do328/tools'); import base_nose as B
from scipy.sparse import lil_matrix, csr_matrix
from scipy.sparse.linalg import spsolve
G=B.load()
TH=np.array(G['TH'])
GL=json.load(open('/home/claude/do328/tools/glazing_v10.json'))
KX,KZ=GL['WS_KX'],GL['WS_KZ']
def ws_y(x,z): return 2.770+KX*(x-0.06)+KZ*(z-2.836)
FLAT=[tuple(p) for p in GL['FLAT_BLWL']]           # flat windshield region (BL, WL), convex, BL>=0
def _fillet(C, R, n=8):
    out=[]; N=len(C)
    for i in range(N):
        p0,p1,p2=C[i-1],C[i],C[(i+1)%N]; r=R[i]
        if r<=0: out.append(p1); continue
        a=np.array(p0)-p1; b=np.array(p2)-p1; a/=np.linalg.norm(a); b/=np.linalg.norm(b)
        g=math.acos(max(-1,min(1,a@b))); t=r/math.tan(g/2)
        s0=np.array(p1)+a*t; s1=np.array(p1)+b*t; bis=(a+b)/np.linalg.norm(a+b); c=np.array(p1)+bis*r/math.sin(g/2)
        a0=math.atan2(*(s0-c)[::-1]); a1=math.atan2(*(s1-c)[::-1]); da=(a1-a0+math.pi)%(2*math.pi)-math.pi
        for k in range(n+1):
            ang=a0+da*k/n; out.append((c[0]+r*math.cos(ang), c[1]+r*math.sin(ang)))
    return out
FLAT=_fillet(FLAT,[0.01,0.06,0.05,0.01])
CORN={k:tuple(v) for k,v in GL['SW_CORNERS'].items()}
def inside(poly,p):
    n=len(poly); c=False
    for i in range(n):
        a=poly[i]; b=poly[(i+1)%n]
        if (a[1]>p[1])!=(b[1]>p[1]):
            xi=a[0]+(p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if p[0]<xi: c=not c
    return c
def edge_dist(poly,p):
    best=1e9; n=len(poly)
    for i in range(n):
        a=np.array(poly[i]); b=np.array(poly[(i+1)%n]); d=b-a; t=min(max(np.dot(np.array(p)-a,d)/np.dot(d,d),0),1)
        best=min(best, np.linalg.norm(np.array(p)-(a+t*d)))
    return best
def build(Y0=2.30, Y1=5.60, DY=0.025, PHI_MAX=125, lam_c=3.0, lam_b=0.5, w_pt=200.0, y_tipkeep=2.30, crease=True, convex_iters=0, kmin=0.05, w_cvx=3.0, long_cvx=False, lmax=0.0, w_lcv=0.3, gem=False, lam_all=0.0, lam_low=0.0, PHI_SOFT=118, band=2, soft_d=0.0, w_soft=200.0, lcv_phi0=0.0, verbose=True, extra_pts=None, pin=None):
    Rold=np.array(G['R']['y'])
    ys=sorted(set([round(v,5) for v in Rold if v<Y0-1e-6]+[round(Y0+DY*i,5) for i in range(int(round((Y1-Y0)/DY))+1)]))
    ys=np.array(ys); NI=len(ys); NK=len(TH)
    base=np.zeros((NI,NK)); ZC=np.zeros(NI)
    for i,y in enumerate(ys): base[i],ZC[i]=B.egg_r(G,y,TH)
    egg=base.copy()
    if gem:
        for i,y in enumerate(ys):
            for k,ph in enumerate(TH):
                den=KX*math.sin(ph)+KZ*math.cos(ph)
                if den<=1e-6: continue
                rp=(y-2.770+0.06*KX-KZ*(ZC[i]-2.836))/den
                if 0<rp<base[i,k]: base[i,k]=rp
    fixed=np.ones((NI,NK),bool); val=base.copy(); flat=np.zeros((NI,NK),bool); soft={}
    for i,y in enumerate(ys):
        if y<Y0+2*DY-1e-9 or y>Y1-2*DY+1e-9: val[i]=egg[i]
    for i,y in enumerate(ys):
        if not (Y0+2*DY-1e-9 <= y <= Y1-2*DY+1e-9): continue
        for k,ph in enumerate(TH):
            if ph<=math.radians(PHI_MAX) and k<NK-1: fixed[i,k]=False
    # flat windshield region -> fixed to the plane
    for i,y in enumerate(ys):
        for k,ph in enumerate(TH):
            den=KX*math.sin(ph)+KZ*math.cos(ph)
            if den<=1e-6: continue
            r=(y-2.770+0.06*KX-KZ*(ZC[i]-2.836))/den
            if r<=0: continue
            x=r*math.sin(ph); z=ZC[i]+r*math.cos(ph)
            if inside(FLAT,(x,z)):
                flat[i,k]=True; val[i,k]=r
                dd=edge_dist(FLAT,(x,z))
                if dd>=soft_d: fixed[i,k]=True
                else: soft[(i,k)]=(r, (dd/soft_d))
    free=np.argwhere(~fixed); idx=-np.ones((NI,NK),int); idx[~fixed]=np.arange(len(free))
    N=len(free)
    rows=[]; rhs=[]
    def addrow(coefs, b):   # coefs: list of ((i,k), c); fixed values moved to rhs
        r={}; bb=b
        for (i,k),c in coefs:
            if k<0: k=-k                         # mirror about the crown
            if idx[i,k]>=0: r[idx[i,k]]=r.get(idx[i,k],0)+c
            else: bb-=c*val[i,k]
        if r: rows.append(r); rhs.append(bb)
    def d2(hm,hp): return (2/(hm*(hm+hp)), -2/(hm*hp), 2/(hp*(hm+hp)))
    rbar=1.1
    for i in range(1,NI-1):
        hym=ys[i]-ys[i-1]; hyp=ys[i+1]-ys[i]
        for k in range(0,NK-1):
            # only rows whose stencil touches an unknown
            near=False
            for di in (-1,0,1):
                for dk in (-1,0,1):
                    kk=abs(k+dk)
                    if 0<=i+di<NI and kk<NK and idx[i+di,kk]>=0: near=True
            if not near: continue
            if crease and flat[i,k]: continue          # no bending rows centred on the flat glazing land: C0 knuckle at its edge
            hsm=rbar*(TH[k]-TH[k-1]) if k>0 else rbar*(TH[1]-TH[0]); hsp=rbar*(TH[k+1]-TH[k])
            A=math.sqrt((hym+hyp)*(hsm+hsp))/2
            a,b_,c=d2(hym,hyp); addrow([((i-1,k),a*A),((i,k),b_*A),((i+1,k),c*A)],0.0)
            a,b_,c=d2(hsm,hsp); addrow([((i,k-1),a*A),((i,k),b_*A),((i,k+1),c*A)],0.0)
            m=A*math.sqrt(2)/((hym+hyp)*(hsm+hsp))
            addrow([((i+1,k+1),m),((i+1,k-1),-m),((i-1,k+1),-m),((i-1,k-1),m)],0.0)
    # soft flat-land edge: nodes within soft_d of the land edge are pulled to the plane with a weight rising with depth
    for (i,k),(rv,q) in soft.items():
        if idx[i,k]>=0:
            w=w_soft*(0.15+0.85*q*q); addrow([((i,k),w)], w*rv)
    # soft attraction of the lower half (below PHI_SOFT) to the original sections (keel / NLG doors), smoothing only
    if lam_low>0:
        for i in range(NI):
            for k in range(NK):
                if idx[i,k]>=0 and TH[k]>math.radians(PHI_SOFT): addrow([((i,k),lam_low)], lam_low*base[i,k])
    # soft attraction to the cut-gem base everywhere (keeps the surface convex-ish)
    if lam_all>0:
        for i in range(NI):
            for k in range(NK):
                if idx[i,k]>=0: addrow([((i,k),lam_all)], lam_all*base[i,k])
    # soft: crown (GA side view) and max breadth (GA top view) away from the glazing
    for i,y in enumerate(ys):
        if idx[i,0]>=0: addrow([((i,0),lam_c)], lam_c*base[i,0])
        kb=int(np.argmin(abs(TH-math.radians(90))))
        if idx[i,kb]>=0: addrow([((i,kb),lam_b)], lam_b*base[i,kb])
    # point constraints: side-window glass corners lie on the skin
    for nm,(x,y,z) in CORN.items():
        i=int(np.searchsorted(ys,y))-1; t=(y-ys[i])/(ys[i+1]-ys[i])
        zc=ZC[i]*(1-t)+ZC[i+1]*t; ph=math.atan2(x,z-zc); rc=math.hypot(x,z-zc)
        k=int(np.searchsorted(TH,ph))-1; u=(ph-TH[k])/(TH[k+1]-TH[k])
        # radius measured about each ring's own zc: small correction ignored (zc varies slowly)
        addrow([((i,k),w_pt*(1-t)*(1-u)),((i+1,k),w_pt*t*(1-u)),((i,k+1),w_pt*(1-t)*u),((i+1,k+1),w_pt*t*u)], w_pt*rc)
    # v0.66: extra soft point constraints [(x, y, z, w)] (side-window edges / panel measured on photos)
    for (x,y,z,wp_) in (extra_pts or []):
        i=int(np.searchsorted(ys,y))-1; t=(y-ys[i])/(ys[i+1]-ys[i])
        zc=ZC[i]*(1-t)+ZC[i+1]*t; ph=math.atan2(x,z-zc); rc=math.hypot(x,z-zc)
        k=int(np.searchsorted(TH,ph))-1; u=(ph-TH[k])/(TH[k+1]-TH[k])
        addrow([((i,k),wp_*(1-t)*(1-u)),((i+1,k),wp_*t*(1-u)),((i,k+1),wp_*(1-t)*u),((i+1,k+1),wp_*t*u)], wp_*rc)
    # v0.66: pin nodes to a reference surface (pin = (ref_r NIxNK, weight NIxNK)) - localises a correction
    if pin is not None:
        ref_r, pw = pin
        for i in range(NI):
            for k in range(NK):
                if idx[i,k]>=0 and pw[i,k]>0: addrow([((i,k),pw[i,k])], pw[i,k]*ref_r[i,k])
    base_rows=len(rows)
    def solve():
        M=lil_matrix((len(rows),N)); b=np.array(rhs)
        for j,r in enumerate(rows):
            for c,v in r.items(): M[j,c]=v
        M=csr_matrix(M); sol=spsolve((M.T@M).tocsc(), M.T@b)
        out=val.copy(); out[~fixed]=sol; return out
    out=solve()
    # ---- section convexity: iteratively penalise concave polar curvature (linearised in r'')
    active={}
    for it in range(convex_iters):
        nviol=0
        for i in range(1,NI-1):
            for k in range(1,NK-1):
                if idx[i,k]<0 and not any(idx[i,kk]>=0 for kk in (k-1,k+1)): continue
                hm=TH[k]-TH[k-1]; hp=TH[k+1]-TH[k]
                r=out[i,k]; r1=(out[i,k+1]-out[i,k-1])/(hm+hp)
                a,b_,c=(2/(hm*(hm+hp)), -2/(hm*hp), 2/(hp*(hm+hp)))
                r2=a*out[i,k-1]+b_*out[i,k]+c*out[i,k+1]
                kap=(r*r+2*r1*r1-r*r2)/(r*r+r1*r1)**1.5
                if kap<kmin-1e-3 or (i,k) in active:
                    tgt=(r*r+2*r1*r1-kmin*(r*r+r1*r1)**1.5)/r
                    if (i,k) not in active: nviol+=1
                    active[(i,k)]=(a,b_,c,tgt)
        if long_cvx:
            for i in range(1,NI-1):
                if not (ys[i]>=2.15 and ys[i]<=Y1-0.05): continue
                for k in range(0,NK-1):
                    if idx[i,k]<0: continue
                    if TH[k]>math.radians(PHI_MAX-8) or TH[k]<math.radians(lcv_phi0): continue
                    near=False
                    for di in range(-band-1, band+2):
                        for dk in (-1,0,1):
                            ii=i+di; kk=abs(k+dk)
                            if 0<=ii<NI and kk<NK and flat[ii,kk]: near=True
                    if near: continue
                    hm=ys[i]-ys[i-1]; hp=ys[i+1]-ys[i]
                    a,b_,c=(2/(hm*(hm+hp)), -2/(hm*hp), 2/(hp*(hm+hp)))
                    zcc=a*ZC[i-1]+b_*ZC[i]+c*ZC[i+1]
                    tgt=lmax-zcc*math.cos(TH[k])          # normal curvature along the line: r'' + zc'' cos(phi) <= lmax
                    ryy=a*out[i-1,k]+b_*out[i,k]+c*out[i+1,k]
                    if ryy>tgt+1e-3 or ('L',i,k) in active:
                        if ('L',i,k) not in active: nviol+=1
                        active[('L',i,k)]=(a,b_,c,tgt)
        del rows[base_rows:]; del rhs[base_rows:]
        for key,(a,b_,c,tgt) in active.items():
            if key[0]=='L':
                _,i,k=key; r2=a*out[i-1,k]+b_*out[i,k]+c*out[i+1,k]
                if r2>tgt-1e-9: addrow([((i-1,k),w_lcv*a),((i,k),w_lcv*b_),((i+1,k),w_lcv*c)], w_lcv*tgt)
                continue
            i,k=key
            # only penalise when the current r'' exceeds the target (one-sided, re-checked each pass)
            r2=a*out[i,k-1]+b_*out[i,k]+c*out[i,k+1]
            if r2>tgt-1e-9:
                addrow([((i,k-1),w_cvx*a),((i,k),w_cvx*b_),((i,k+1),w_cvx*c)], w_cvx*tgt)
        out=solve()
        if verbose: print('  convex pass',it,'new violations',nviol,'active',len(active))
        if nviol==0 and it>0: break
    if verbose: print('nodes',NI,'x',NK,'free',N,'rows',len(rows))
    return dict(ys=ys,TH=TH,ZC=ZC,base=base,egg=egg,r=out,fixed=fixed,flat=flat)
def ring_xyz(S):
    ys,TH,ZC,r=S['ys'],S['TH'],S['ZC'],S['r']
    X=r*np.sin(TH)[None,:]; Z=ZC[:,None]+r*np.cos(TH)[None,:]
    return X,Z
