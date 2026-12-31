# DO328JET - glareshield ends as a solid wedge (2026-10-16, the author on the LH close-up: "This looks like a larger thickness").  The
# close-up photo shows the glareshield end as one thick navy wedge under the black lip: navy face flush under the lip, down to the black
# bead, tapering to a rounded tip at |BL| ~0.645.  Ours had the navy face 3-10 cm forward under the overhang (a dark recess) and the bead
# on the shelf further forward.  For rings with BL0 <= |BL| <= U_TIP (both sides, after glare_lip_v1.py):
#   k1 (face top) -> just under the lip bottom, FACE_IN forward of the lip's aft face; k0 (face bottom) -> same STA, down to the bead
#   line ZF(BL) (blue-photo navy|light boundary, WL ~2.817-2.822), rising round the tip to the lip bottom over TIP_W; blended in over
#   BL0 .. BL1.  Face k0-k1 navy M_CkGlare, underside k10-k0 M_GS_Under.  The bead = CKPT_GSBead_<s> (new tube along the new k0 line
#   and round the tip); endcap_v2.py with BEAD_MODE='diag' keeps only the shelf-diagonal part of the old trim.
# v1b: RESTORE (re-run from the session backup mesh) and BEAD_FMIN (bead only where the wedge is fully in - A20 showed the bead hooking
# up into the inboard blend).
# exec(); result in GWEDGE.  Session only.
import bpy, bmesh, math
from mathutils import Vector
G_ = globals()
BL0 = G_.get('BL0', 0.47); BL1 = G_.get('BL1', 0.53); U_TIP = G_.get('U_TIP', 0.645); TIP_W = G_.get('TIP_W', 0.020)
FACE_IN = G_.get('FACE_IN', 0.010); BEAD_R = G_.get('BEAD_R', 0.0045)
BEAD_FMIN = G_.get('BEAD_FMIN', 0.0)          # v1b: bead only on rings blended at least this far (0.99 = no rise into the inboard blend)
RESTORE = G_.get('RESTORE', None)             # v1b: mesh to copy coords + material indices from first (e.g. 'CKPT_Glareshield_pre_wedge')
ZF_T = G_.get('ZF_T', [(0.47, 2.843), (0.53, 2.818), (0.55, 2.817), (0.58, 2.820), (0.60, 2.820), (0.62, 2.820), (0.645, 2.822)])
def pchip(xs, ys):
    n = len(xs); h = [xs[i+1]-xs[i] for i in range(n-1)]; d = [(ys[i+1]-ys[i])/h[i] for i in range(n-1)]
    m = [d[0]]
    for i in range(1, n-1):
        if d[i-1]*d[i] <= 0: m.append(0.0)
        else:
            w1 = 2*h[i]+h[i-1]; w2 = h[i]+2*h[i-1]; m.append((w1+w2)/(w1/d[i-1]+w2/d[i]))
    m.append(d[-1])
    def f(x):
        if x <= xs[0]: return ys[0]
        if x >= xs[-1]: return ys[-1]
        i = max(k for k in range(n-1) if xs[k] <= x); t = (x-xs[i])/h[i]
        return (2*t**3-3*t**2+1)*ys[i]+(t**3-2*t**2+t)*h[i]*m[i]+(-2*t**3+3*t**2)*ys[i+1]+(t**3-t**2)*h[i]*m[i+1]
    return f
def ss(a, b, x):
    q = max(0.0, min(1.0, (x-a)/(b-a))); return q*q*(3-2*q)
fZF = pchip([a for a, b in ZF_T], [b for a, b in ZF_T])
o = bpy.data.objects['CKPT_Glareshield']; me = o.data; M = o.matrix_world; Mi = M.inverted(); NR = 11; nr = len(me.vertices)//NR
if RESTORE:
    src = bpy.data.meshes[RESTORE]
    assert len(src.vertices) == len(me.vertices) and len(src.polygons) == len(me.polygons)
    for a, b in zip(me.vertices, src.vertices): a.co = b.co
    smn = [m.name for m in src.materials]; dmn = [m.name for m in me.materials]
    for a, b in zip(me.polygons, src.polygons): a.material_index = dmn.index(smn[b.material_index])
    me.update()
W = [M @ v.co for v in me.vertices]
R = {'rings': []}; wedge = set(); bead = {1.0: [], -1.0: []}
for ri in range(nr):
    x = W[ri*NR+4].x; bl = abs(x); sg = 1.0 if x > 0 else -1.0
    if bl < BL0-1e-6 or bl > U_TIP+1e-6: continue
    f = ss(BL0, BL1, bl); S = W[ri*NR+4].y; zb = W[ri*NR+2].z; yF = S-FACE_IN
    zf = fZF(bl)
    if bl > U_TIP-TIP_W:
        q = (bl-(U_TIP-TIP_W))/TIP_W; zf = zf+(zb-0.002-zf)*(1.0-math.sqrt(max(0.0, 1.0-q*q)))
    zf = min(zf, zb-0.002)
    for k, (y, z) in ((1, (yF, zb)), (0, (yF, zf))):
        old = W[ri*NR+k]; new = old.lerp(Vector((old.x, y, z)), f); me.vertices[ri*NR+k].co = Mi @ new
        if k == 0 and f >= BEAD_FMIN: bead[sg].append((bl, new.copy()))
    wedge.add(ri); R['rings'].append((ri, round(bl, 3), round(yF, 3), round(zb, 4), round(zf, 4), round(f, 2)))
mn = [m.name for m in me.materials]
for nm in ('M_CkGlare', 'M_GS_Under'):
    if nm not in mn: me.materials.append(bpy.data.materials[nm]); mn.append(nm)
iG = mn.index('M_CkGlare'); iU = mn.index('M_GS_Under'); nch = 0
for p in me.polygons:
    vs = list(p.vertices); ris = {v//NR for v in vs}
    if not (ris & wedge) or len(ris) != 2: continue
    ks = sorted({v % NR for v in vs})
    if ks == [0, 1]: mi = iG
    elif ks == [0, 10]: mi = iU
    else: continue
    if p.material_index != mi: p.material_index = mi; nch += 1
me.update(); R['faces_rematerialled'] = nch
# the bead along the new face bottom + round the tip (one tube per side)
def tube(path, r, ns=10):
    V = []; F = []
    for k, p in enumerate(path):
        t_ = (path[min(k+1, len(path)-1)]-path[max(k-1, 0)]).normalized(); a_ = t_.cross(Vector((0, 0, 1)))
        if a_.length < 1e-6: a_ = t_.cross(Vector((0, 1, 0)))
        a_.normalize(); b_ = t_.cross(a_)
        for m_ in range(ns):
            ang = 2*math.pi*m_/ns; V.append(p+a_*r*math.cos(ang)+b_*r*math.sin(ang))
    for k in range(len(path)-1):
        for m_ in range(ns): F.append((k*ns+m_, k*ns+(m_+1) % ns, (k+1)*ns+(m_+1) % ns, (k+1)*ns+m_))
    c0 = len(V); V.append(path[0]); F += [(c0, (m_+1) % ns, m_) for m_ in range(ns)]
    c1 = len(V); V.append(path[-1]); b = (len(path)-1)*ns; F += [(c1, b+m_, b+(m_+1) % ns) for m_ in range(ns)]
    return V, F
coll = bpy.data.objects['CKPT_GSEar_L'].users_collection[0]
for sg, s in ((1.0, 'L'), (-1.0, 'R')):
    nm = 'CKPT_GSBead_'+s; old = bpy.data.objects.get(nm)
    if old:
        om = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if om.users == 0: bpy.data.meshes.remove(om)
    pts = [p for bl, p in sorted(bead[sg], key=lambda q: q[0])]
    path = [p+Vector((0.0, 0.0025, 0.0005)) for p in pts]
    for _ in range(2):                                                       # Chaikin
        Q = [path[0]]
        for a, b in zip(path[:-1], path[1:]): Q += [a.lerp(b, 0.25), a.lerp(b, 0.75)]
        Q.append(path[-1]); path = Q
    V, F = tube(path, BEAD_R)
    m = bpy.data.meshes.new(nm); m.from_pydata([tuple(v) for v in V], [], F); m.materials.append(bpy.data.materials['M_GS_Top'])
    for p in m.polygons: p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); bm.free()
    ob = bpy.data.objects.new(nm, m); coll.objects.link(ob)
    ob['detail'] = ("Glareshield %s end: black bead along the bottom edge of the navy wedge face (blue-photo line, WL ~2.82) and round the "
                    "rounded tip at |BL| %.3f up to the lip (2026-10-16, glare_wedge_v1.py)" % ('LH' if sg > 0 else 'RH', U_TIP))
    R['bead_'+s] = dict(points=len(pts), v=len(m.vertices))
# v1c: the end pieces' navy band (endcap_v2: the old navy face, |BL| 0.52-0.64, STA 3.27-3.39) now sits under / forward of the wedge
# and shows as a stepped navy edge below the bead (A21) - the photos have the light shelf there.  END_GREY: those faces -> M_CkLiner.
if G_.get('END_GREY', False):
    for s in ('L', 'R'):
        e = bpy.data.objects.get('CKPT_GSEnd_'+s)
        if not e: continue
        emn = [m.name for m in e.data.materials]
        if 'M_CkGlare' not in emn or 'M_CkLiner' not in emn: continue
        gi_, li_ = emn.index('M_CkGlare'), emn.index('M_CkLiner'); n_ = 0
        for p in e.data.polygons:
            if p.material_index == gi_: p.material_index = li_; n_ += 1
        e.data.update(); R['end_grey_'+s] = n_
GWEDGE = R
