import json, numpy as np
R2=json.load(open('_wf_s2.json')); R3=json.load(open('_wf_s3.json')); PN=json.load(open('panes.json')); OL=json.load(open('outlines.json'))
def tris_of(o, sel=None):
    V=np.array(o['v']); T=[]; FI=[]
    for fi,f in enumerate(o['f']):
        if sel is not None and fi not in sel: continue
        for k in range(1,len(f)-1): T.append((V[f[0]],V[f[k]],V[f[k+1]])); FI.append(fi)
    return np.array(T), np.array(FI)
def unit(v): v=np.asarray(v,float); return v/np.linalg.norm(v,axis=-1,keepdims=True)
def ray_mesh(T, o, d, tmin=1e-6):
    # Moller-Trumbore vectorised over triangles; returns (t, tri index) of the nearest hit or (inf,-1)
    v0,v1,v2=T[:,0],T[:,1],T[:,2]; e1=v1-v0; e2=v2-v0
    p=np.cross(d,e2); det=(e1*p).sum(1); ok=np.abs(det)>1e-12; inv=np.where(ok,1/np.where(ok,det,1),0)
    s=o-v0; u=(s*p).sum(1)*inv; q=np.cross(s,e1); v=(q*d).sum(1)*inv; t=(e2*q).sum(1)*inv
    hit=ok&(u>=0)&(v>=0)&(u+v<=1)&(t>tmin)
    if not hit.any(): return np.inf,-1
    t=np.where(hit,t,np.inf); i=int(np.argmin(t)); return t[i],i
def closest_on_tris(T, P):
    # closest point on a triangle set (brute force, vectorised per query)
    out=[]; idx=[]
    for p in np.atleast_2d(P):
        a,b,c=T[:,0],T[:,1],T[:,2]
        ab=b-a; ac=c-a; ap=p-a
        d1=(ab*ap).sum(1); d2=(ac*ap).sum(1)
        bp=p-b; d3=(ab*bp).sum(1); d4=(ac*bp).sum(1)
        cp=p-c; d5=(ab*cp).sum(1); d6=(ac*cp).sum(1)
        va=d3*d6-d5*d4; vb=d5*d2-d1*d6; vc=d1*d4-d3*d2
        den=va+vb+vc; den=np.where(np.abs(den)<1e-18,1e-18,den)
        v=vb/den; w=vc/den
        res=a+ab*v[:,None]+ac*w[:,None]
        # region handling (clamp): fall back to clamped barycentrics
        m1=(d1<=0)&(d2<=0); res[m1]=a[m1]
        m2=(d3>=0)&(d4<=d3); res[m2]=b[m2]
        m3=(d6>=0)&(d5<=d6); res[m3]=c[m3]
        m4=(vc<=0)&(d1>=0)&(d3<=0)&~(m1|m2|m3); t4=d1/np.where(d1-d3==0,1e-18,d1-d3); res[m4]=(a+ab*t4[:,None])[m4]
        m5=(vb<=0)&(d2>=0)&(d6<=0)&~(m1|m2|m3|m4); t5=d2/np.where(d2-d6==0,1e-18,d2-d6); res[m5]=(a+ac*t5[:,None])[m5]
        m6=(va<=0)&((d4-d3)>=0)&((d5-d6)>=0)&~(m1|m2|m3|m4|m5); t6=(d4-d3)/np.where((d4-d3)+(d5-d6)==0,1e-18,(d4-d3)+(d5-d6)); res[m6]=(b+(c-b)*t6[:,None])[m6]
        dd=((res-p)**2).sum(1); i=int(np.argmin(dd)); out.append(res[i]); idx.append(i)
    return np.array(out), np.array(idx)
G=R2['GLASS_L']; GN=np.array(G['n'])
GV=np.array(G['v'])
sw_inner=OL['sw']['sel']
ws_ax=np.array(PN['ws']['ax']); ws_inner=[fi for fi in PN['ws']['fl'] if GN[fi]@ws_ax>0.9]
T_SW,FI_SW=tris_of(G,set(sw_inner)); T_WS,FI_WS=tris_of(G,set(ws_inner))
def tri_normal(T): n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); return unit(n)
N_SW=tri_normal(T_SW); N_SW=np.where((N_SW[:,0:1]<0),N_SW,-N_SW)   # into cockpit (inboard, -x for LH)
nW=unit(ws_ax)
T_LIN,FI_LIN=tris_of(R2['CKPT_Liner'])
T_FUS,_=tris_of(R3['FUS_Fuselage'])
SWL=np.array(OL['sw']['loop']); WSL=np.array(OL['ws']['loop'])

R4=json.load(open('_wf_s4.json'))
T_FUS,_=tris_of(R4['FUS_Fuselage'])
T_SP,_=tris_of(R4['CKPT_SidePanel_L'])
