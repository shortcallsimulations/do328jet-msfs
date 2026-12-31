# ---- DO328 Blender helper library (exec'd inside Blender) ----
import bpy, bmesh, math, json
import numpy as np

def pchip(xs, ys):
    x=np.asarray(xs,float); y=np.asarray(ys,float)
    h=np.diff(x); d=np.diff(y)/h; n=len(x); m=np.zeros(n)
    for k in range(1,n-1):
        if d[k-1]*d[k]<=0: m[k]=0
        else:
            w1=2*h[k]+h[k-1]; w2=h[k]+2*h[k-1]; m[k]=(w1+w2)/(w1/d[k-1]+w2/d[k])
    def endm(h0,h1,d0,d1):
        v=((2*h0+h1)*d0-h0*d1)/(h0+h1)
        if np.sign(v)!=np.sign(d0): v=0
        elif np.sign(d0)!=np.sign(d1) and abs(v)>abs(3*d0): v=3*d0
        return v
    if n>2:
        m[0]=endm(h[0],h[1],d[0],d[1]); m[-1]=endm(h[-1],h[-2],d[-1],d[-2])
    else: m[0]=m[-1]=d[0]
    def f(q):
        q=np.clip(np.asarray(q,float), x[0], x[-1])
        i=np.clip(np.searchsorted(x,q)-1,0,n-2)
        t=(q-x[i])/h[i]; t2=t*t; t3=t2*t
        return ((2*t3-3*t2+1)*y[i]+(t3-2*t2+t)*h[i]*m[i]+(-2*t3+3*t2)*y[i+1]+(t3-t2)*h[i]*m[i+1])
    return f

def tablef(tbl, col=1):
    return pchip([p[0] for p in tbl],[p[col] for p in tbl])

def get_coll(name):
    return bpy.data.collections[name]

def new_mesh_obj(name, coll, verts, faces, mirror=True, smooth=True):
    old=bpy.data.objects.get(name)
    if old: bpy.data.objects.remove(old, do_unlink=True)
    me=bpy.data.meshes.get(name)
    if me:
        for o in [o for o in bpy.data.objects if o.type=='MESH' and o.data==me]:
            bpy.data.objects.remove(o, do_unlink=True)      # objects sharing this mesh (doors/glass) are rebuilt by build_cuts.py
        bpy.data.meshes.remove(me)
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    if smooth:
        me.shade_smooth()
    ob=bpy.data.objects.new(name, me); coll.objects.link(ob)
    if mirror:
        md=ob.modifiers.new("Mirror","MIRROR"); md.use_axis[0]=True; md.use_clip=True; md.use_mirror_merge=True; md.merge_threshold=0.0005
    return ob

def loft_half(stations, sec_fn, nseg, cap_start=None, cap_end=None):
    """sec_fn(y)-> list of (x,z) for k=0..nseg (top->bottom, x>=0). caps: (x,y,z) pole points."""
    verts=[]; faces=[]; rings=[]
    for y in stations:
        pts=sec_fn(y); base=len(verts)
        for (x,z) in pts: verts.append((x,y,z))
        rings.append(base)
    n=nseg+1
    for r in range(len(rings)-1):
        a=rings[r]; b=rings[r+1]
        for k in range(nseg):
            faces.append((a+k, a+k+1, b+k+1, b+k))
    if cap_start is not None:
        p=len(verts); verts.append(cap_start); a=rings[0]
        for k in range(nseg): faces.append((p, a+k+1, a+k))
    if cap_end is not None:
        p=len(verts); verts.append(cap_end); a=rings[-1]
        for k in range(nseg): faces.append((p, a+k, a+k+1))
    return verts, faces

# ---------- lifting surfaces ----------
def naca4(u, t, m=0.0, p=0.4, closed_te=True):
    """u: 0..1 chord fraction. returns (yc, yt) camber and half-thickness (fraction of chord)."""
    a4 = -0.1036 if closed_te else -0.1015
    yt = 5*t*(0.2969*math.sqrt(max(u,0))-0.1260*u-0.3516*u*u+0.2843*u**3+a4*u**4)
    if m>0:
        yc = m/p**2*(2*p*u-u*u) if u<p else m/(1-p)**2*((1-2*p)+2*p*u-u*u)
    else: yc=0.0
    return yc, yt

def cosine_u(n):
    return [0.5*(1-math.cos(math.pi*i/n)) for i in range(n+1)]

def airfoil_loop(t, m, p, n=36):
    """closed loop of (u, v) normalised, starting at TE upper -> LE -> TE lower (TE shared)."""
    us=cosine_u(n)
    up=[(u, naca4(u,t,m,p)[0]+naca4(u,t,m,p)[1]) for u in reversed(us)]   # TE->LE upper
    lo=[(u, naca4(u,t,m,p)[0]-naca4(u,t,m,p)[1]) for u in us[1:-1]]      # LE->TE lower (excl. ends)
    return up+lo

def build_wing_half(name, coll, sections, n=36, mirror=True, cap_tip=True):
    """sections: list of dict(x, le_y, z, c, t, m, p, twist_deg). Horizontal surface, span along +X.
       twist about the quarter chord, positive = nose up."""
    verts=[]; faces=[]; rings=[]
    for s in sections:
        loop=airfoil_loop(s['t'], s.get('m',0.0), s.get('p',0.4), n)
        tw=math.radians(s.get('twist',0.0)); ca=math.cos(tw); sa=math.sin(tw)
        base=len(verts)
        for (u,v) in loop:
            du=(u-0.25)*s['c']; dv=v*s['c']
            yy=du*ca + dv*sa*0   # rotate in (Y,Z): nose-up = LE goes up
            y = s['le_y']+0.25*s['c'] + du*ca + dv*sa
            z = s['z'] - du*sa + dv*ca
            verts.append((s['x'], y, z))
        rings.append(base)
    L=len(airfoil_loop(sections[0]['t'],0,0.4,n))
    for r in range(len(rings)-1):
        a=rings[r]; b=rings[r+1]
        for k in range(L):
            k2=(k+1)%L
            faces.append((a+k, a+k2, b+k2, b+k))
    if cap_tip:
        a=rings[-1]; faces.append(tuple(a+k for k in range(L)))
    return verts, faces

def build_fin_half(name, sections, n=36):
    """vertical symmetric surface: sections dict(z, le_y, c, t). generates +X half: LE->TE at x>=0."""
    verts=[]; faces=[]; rings=[]
    us=cosine_u(n)
    for s in sections:
        base=len(verts)
        for u in us:
            yt=naca4(u, s['t'])[1]*s['c']
            x = 0.0 if (u==0 or u==1) else yt
            verts.append((x, s['le_y']+u*s['c'], s['z']))
        rings.append(base)
    N=len(us)
    for r in range(len(rings)-1):
        a=rings[r]; b=rings[r+1]
        for k in range(N-1):
            faces.append((a+k, a+k+1, b+k+1, b+k))
    return verts, faces

def loft_ring(stations, ring_fn, cap_start=None, cap_end=None, close_start_face=False, close_end_face=False):
    """ring_fn(y)-> closed list of (x,z). caps: pole points; close_*_face: ngon cap."""
    verts=[]; faces=[]; rings=[]; L=None
    for y in stations:
        pts=ring_fn(y); L=len(pts); base=len(verts)
        for (x,z) in pts: verts.append((x,y,z))
        rings.append(base)
    for r in range(len(rings)-1):
        a=rings[r]; b=rings[r+1]
        for k in range(L):
            k2=(k+1)%L; faces.append((a+k, a+k2, b+k2, b+k))
    if cap_start is not None:
        p=len(verts); verts.append(cap_start); a=rings[0]
        for k in range(L): faces.append((p, a+(k+1)%L, a+k))
    if cap_end is not None:
        p=len(verts); verts.append(cap_end); a=rings[-1]
        for k in range(L): faces.append((p, a+k, a+(k+1)%L))
    if close_start_face: faces.append(tuple(rings[0]+k for k in reversed(range(L))))
    if close_end_face: faces.append(tuple(rings[-1]+k for k in range(L)))
    return verts, faces

def set_mat(ob, name, rgba):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=rgba
    ob.data.materials.clear(); ob.data.materials.append(m)
