# OFFLINE tool (Python 3 + numpy/scipy, NOT Blender). Paths below point at the session workspace; edit them to run locally.
# offline helper: rebuild the build_fus.py section law (base egg) without Blender
import math, json, numpy as np, re, builtins, sys, types
sys.modules.setdefault('bpy', types.ModuleType('bpy')); sys.modules.setdefault('bmesh', types.ModuleType('bmesh'))
_m=types.ModuleType('mathutils'); _m.Vector=None; _m.Matrix=None; sys.modules.setdefault('mathutils',_m)
_open=builtins.open
def _myopen(p,*a,**k):
    if isinstance(p,str) and p.startswith('C:\\Users'): p='/home/claude/do328/'+p.split('\\')[-1]
    return _open(p,*a,**k)
def load(build_fus='/home/claude/do328/build_fus.py'):
    builtins.open=_myopen
    try:
        src=_open(build_fus).read()
        body=src.split("idx={y:i for i,y in enumerate(R['y'])}")[0]
        if "_yn=list(NOSE_Y)" in body: body=body.split("_yn=list(NOSE_Y)")[0]   # original section law only (no feedback)
        g={'__name__':'x'}; exec(body,g)
    finally:
        builtins.open=_open
    return g
_SPL={}
def _spl(g,key):
    from scipy.interpolate import PchipInterpolator
    k=(id(g),key)
    if k not in _SPL:
        R=g['R']; Y=np.array(R['y']); V=np.array(R[key])
        _,u=np.unique(Y,return_index=True); _SPL[k]=PchipInterpolator(Y[u],V[u])
    return _SPL[k]
def egg_params(g, y):
    top=float(_spl(g,'top')(y)); bot=float(_spl(g,'bot')(y)); w=float(_spl(g,'hw')(y))
    kn=g['sstep'](3.9,4.7,y); zc=bot+(0.45+0.05*kn)*(top-bot); eup=1.80+0.20*kn
    return top,bot,w,zc,eup
def egg_r(g, y, phis):
    """plain egg (no glazing): radius along polar angle phi (from +z, toward +x) about (0, zc)"""
    top,bot,w,zc,eup=egg_params(g,y)
    ts=np.linspace(0,math.pi,2001); pts=[]
    for th in ts:
        c=math.cos(th); s=math.sin(th)
        if c>=0: x=w*s**(2/eup) if s>0 else 0.0; z=zc+(top-zc)*c**(2/eup)
        else: x=w*s; z=zc+(zc-bot)*c
        pts.append((x,z))
    P=np.array(pts); ang=np.arctan2(P[:,0],P[:,1]-zc); rr=np.hypot(P[:,0],P[:,1]-zc)
    o=np.argsort(ang); return np.interp(phis,ang[o],rr[o]), zc
