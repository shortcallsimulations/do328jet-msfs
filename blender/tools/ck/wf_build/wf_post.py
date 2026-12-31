# A-post lining (LH, mirrored for RH in Blender): clean prismatic loft along the windshield outboard edge
import numpy as np, json
exec(open('geo.py').read())
a=unit(np.array([0.639,3.722,3.227])-np.array([0.834,3.479,2.847])); pdir=-unit(np.cross(a,nW)); qdir=nW
E0=np.array([0.834,3.479,2.847])
def ws_edge(z): return E0+a*((z-E0[2])/a[2])
P=dict(D=0.041, PW=-0.036, PS=0.030, R=0.007, WSG=-0.017, SWB=(0.066,0.0105), SWG=(0.0715,0.0035), ZB=2.735, ZT=3.300, ZBASE=2.866, ZTUCK=3.228, TUCKL=0.03, ZSWC=2.90, SWLIFT=0.16, PE=0.0385, PSF=0.0455, ZC0=2.875, ZC1=2.915, FOOTF=0.007, FOOTZ=2.875, FOOTL=0.09, PEWTOP=0.035, ZWT0=3.228, ZWTL=0.02, PEW=-0.027, ZW0=2.852, ZW1=2.875)
P.update(json.load(open('wf_params.json')) if __import__('os').path.exists('wf_params.json') else {})
def arc(c, r, a0, a1, n):
    t=np.linspace(np.radians(a0),np.radians(a1),n); return [(c[0]+r*np.cos(x), c[1]+r*np.sin(x)) for x in t]
def profile(z):
    D,PW,PS,R=P['D'],P['PW'],P['PS'],P['R']
    # blend factors: wsg = 1 where the windshield glass exists (z >= ZBASE), 0 below (wall back to the lining)
    wsg=np.clip((z-(P['ZBASE']-0.015))/0.015,0,1)
    tuck=np.clip((z-P['ZTUCK'])/P['TUCKL'],0,1)       # top: face tucks back under the ceiling lining
    Dz=D-0.012*tuck+P['FOOTF']*float(np.clip((P['FOOTZ']-z)/P['FOOTL'],0,1))   # lower column eases forward so it clears the sidewall lining
    top=np.clip((z-3.212)/0.02,0,1)                                 # above the windshield top-outboard corner: no glass
    g=wsg*(1-top)
    # below the windshield base the post has its own inboard wall; above it the windshield surround (its lip) takes over
    fullw=[(PW+0.004, 0.007+0.2*max(0.0,z-3.30)),(PW, Dz-R)]+arc((PW+R, Dz-R), R, 180, 90, 5)[1:]
    PEW=P['PEW']-P['PEWTOP']*float(np.clip((z-P['ZWT0'])/P['ZWTL'],0,1))   # above the windshield top corner the face widens inboard over the corner
    tkw=[(PEW+0.003, Dz-0.016),(PEW+0.001, Dz-0.008)]+[(PEW+(PW+R-PEW)*0+((PW+R)-PEW)*0, Dz)]*0+[(PEW+((PW+R)-PEW)*0+ (k/4.0)*((PW+R+0.004)-PEW)*0, Dz) for k in range(5)]
    tkw=[(PEW+0.003, Dz-0.016),(PEW+0.001, Dz-0.008)]+[(PEW+k*0.0012, Dz) for k in range(5)]
    ww=np.clip((z-P['ZW0'])/(P['ZW1']-P['ZW0']),0,1)
    pts=[(f[0]*(1-ww)+t[0]*ww, f[1]*(1-ww)+t[1]*ww) for f,t in zip(fullw,tkw)]
    PSF=P['PSF']
    full=arc((PSF-R, Dz-R), R, 90, 0, 4)
    lift=max(0.0,(P['ZSWC']-z))*P['SWLIFT']+0.012*tuck                     # below the side window corner: keep the chamfer end inside the lining
    full+=[(P['SWB'][0],P['SWB'][1]+lift), (P['SWG'][0],P['SWG'][1]+lift)]
    # above the side window's forward-bottom corner the window surround (its lip) takes over: face runs flat to PE, then dives under the lip
    PE=P['PE']
    tk=[(PSF-R-0.007+(PE-(PSF-R-0.007))*k/3, Dz) for k in range(4)]+[(PE+0.003, Dz-0.011),(PE+0.006, Dz-0.021)]
    w=np.clip((z-P['ZC0'])/(P['ZC1']-P['ZC0']),0,1)*(1-tuck)
    sw=[(f[0]*(1-w)+t[0]*w, f[1]*(1-w)+t[1]*w) for f,t in zip(full,tk)]
    # extra face vertices 3 mm in from each edge: keeps the smooth-shading blend of the rounded edges off the flat face
    pts+=[(pts[-1][0]+0.003, Dz),(sw[0][0]-0.003, Dz)]+sw
    return pts
zs=np.concatenate([np.linspace(P['ZB'],P['ZBASE']-0.02,6),np.linspace(P['ZBASE']-0.015,P['ZBASE']+0.005,5),np.linspace(P['ZBASE']+0.015,P['ZTUCK'],17),np.linspace(P['ZTUCK']+0.006,P['ZTUCK']+P['TUCKL'],4),np.linspace(P['ZTUCK']+P['TUCKL']+0.01,P['ZT'],4)])
rings=[]
for z in zs:
    O=ws_edge(z); rings.append([O+pdir*p+qdir*q for p,q in profile(z)])
V=np.array(rings); nr,npf=V.shape[:2]
F=[]
for i in range(nr-1):
    for j in range(npf-1):
        F.append([i*npf+j,i*npf+j+1,(i+1)*npf+j+1,(i+1)*npf+j])
# orient faces toward the cockpit (+q side)
V2=V.reshape(-1,3); FF=[]
for f in F:
    n=np.cross(V2[f[1]]-V2[f[0]],V2[f[3]]-V2[f[0]])
    c=V2[f].mean(0)
    FF.append(f if n@qdir>=0 or (n@(-pdir)>0 and False) else f[::-1])
out={'post':{'v':V2.round(6).tolist(),'f':FF,'mat':'M_CkLiner','nr':nr,'np':npf,'zs':zs.round(4).tolist()}}
# seal bead on the windshield glass along the reveal base (glass part only)
seal=[]; sf=[]
zz=np.linspace(P['ZBASE']+0.004,3.212,20)
prof=[(P['WSG']-0.006,0.0012),(P['WSG']-0.004,0.0035),(P['WSG']-0.001,0.0045),(P['WSG']+0.0015,0.0030)]
for z in zz:
    O=ws_edge(z); seal.append([O+pdir*p+qdir*q for p,q in prof])
S=np.array(seal); ns,nps=S.shape[:2]
for i in range(ns-1):
    for j in range(nps-1): sf.append([i*nps+j,i*nps+j+1,(i+1)*nps+j+1,(i+1)*nps+j])
out['seal_ws']={'v':S.reshape(-1,3).round(6).tolist(),'f':sf,'mat':'M_SealRubber'}
json.dump(out,open('wf_post.json','w'))
print('post rings',nr,'x',npf,'verts',len(V2),'faces',len(FF),'| z range',zs[0],zs[-1])
print('bottom ring centre',V[0].mean(0).round(3),'top ring centre',V[-1].mean(0).round(3))
