# DO328JET v0.90 batch B (ep6, 2026-10-20): ep_build4 with the end piece's lower edge raised near the PFD so the PFD's top band
# is not hidden from the sim eye (cameras.cfg BL 0.466 STA 4.15 WL 3.163; the author: PFD 'not clipped in the top corner') - VARIANT for review.
# Changed: ZBT (cove / box lower edge) and ZLT + L6 z (band bottom on the lining) for x 0.462 .. 0.60; tapered back to ep v5 by x 0.60.
# (was) DO328JET gs8 step 2, v2 (2026-10-20): glareshield END PIECE (replaces CKPT_GSCloseout_<s>) - cloud builder, LH; RH = mirror in Blender.
# v2 from the well-registered photo cameras (uhq undistorted, blue; panel / PFD / slip-ind / TIP match within a few px):
#   - navy tongue ends at XT = 0.632 (curl measured 0.628-0.638 on the glass), the black bead runs nearly level (z 2.873-2.884 from
#     x 0.53) along the tongue's lower edge and CURLS UP at the end into the windshield seal (both photos)
#   - outboard of the curl the coaming brow hugs the glass (seal strip) - done in the patch (_gs8_build.py v3), mirrored here
#   - BOX face: vertical, top tucked under the seal strip (~1 cm off the glass), lower edge z 2.848 (TIP) .. 2.822 (post)
#     (blue 2.818-2.834, uhq 2.836-2.85 - blend leaning to the blue aircraft = the author's livery)
#   - below the face an UNDERSIDE band rising aft (photos: mid-grey band) down/forward to the lining (gap line z ~2.78-2.79)
#   - COVE under the tongue: from the bead down/aft to the same lower edge (diagonal crease at the curl, uhq)
#   - LIP: light strip only x 0.585 .. 0.725 (blue 0.57-0.72, uhq 0.59-0.75), on the photo lip line L6
import json, math, numpy as np, sys
sys.path.insert(0, '/home/claude/do328/gs8'); from ep_lib import *
TIP = np.array([0.462, 3.248, 2.854]); XT = 0.632
XPOST = 0.775; MARG = 0.006; PSI = math.radians(12.0); UC = 0.22; CG = 0.010; CB = 0.006; ZFB = 2.889
# ---- bead path (x increasing, then the curl up the tongue end); y = straight from TIP, then under the face bottom / on the glass
BZ = [(0.462, 2.854), (0.50, 2.865), (0.53, 2.872), (0.56, 2.877), (0.59, 2.880), (0.615, 2.882), (0.627, 2.884),
      (0.6325, 2.889), (0.6335, 2.895), (0.632, 2.900), (0.6295, 2.905)]
def face_y0(x):
    y0 = 3.3787 if x < 0.4749 else 3.3793
    y = y0-max(0.0, x-UC)*math.tan(PSI); g = glass_y(x, ZFB)
    return max(y, g+CG) if g is not None else y
BEAD = []
for i, (x, z) in enumerate(BZ):
    if i == 0: y = TIP[1]
    elif x <= 0.53: y = TIP[1]+(x-TIP[0])/(0.53-TIP[0])*(3.293-TIP[1])
    else: y = max(face_y0(min(x, XT))-CB, glass_y(x, z)+0.006)
    BEAD.append(np.array([x, y, z]))
BEAD = np.array(BEAD); NB_LEVEL = 7                          # BEAD[:7] = TIP .. 0.627 (level part), BEAD[6:] = curl
def bead_at(x):                                              # level part only, by x
    P = BEAD[:NB_LEVEL]; return np.array([x, np.interp(x, P[:, 0], P[:, 1]), np.interp(x, P[:, 0], P[:, 2])])
# ---- coaming brow after the patch (same rule as _gs8_build.py v3): roles 2..8 pulled forward onto the glass outboard of the tongue
GN = json.load(open('/mnt/user-data/uploads/do328jet/blender/tools/ck/gs8/_gs8_geom_now.json'))
RG = np.array(GN['CKPT_Glareshield']['V']).reshape(-1, 11, 3); RG = RG[RG[:, 0, 0] > 0]; RG = RG[np.argsort(RG[:, 0, 0])]
def smooth(t): t = min(1.0, max(0.0, t)); return t*t*(3-2*t)
ZS = 2.904                                                    # photo seal line (curl top / seal at the post, blue + uhq)
def brow_new(R):
    x = R[0, 0]; w = smooth((x-(XT-0.025))/0.03); wz = smooth((x-XT)/0.02); R = R.copy()
    if w <= 0: return R
    z2 = R[2, 2]; z2n = z2+(max(z2, ZS)-z2)*wz
    G0 = [glass_y(x, R[r, 2]) for r in range(9)]
    if any(g is None for g in G0[2:9]): return R
    off = [R[r, 1]-G0[r] if G0[r] is not None else 0.0 for r in range(9)]; d2 = max(0.0, off[2]-0.006)*w; Q = R.copy()
    for r in range(2, 9):
        zn = z2n+(R[r, 2]-z2)*(1.0-0.55*wz); g1 = glass_y(x, zn)
        if g1 is not None: Q[r, 1] = g1+max(0.004, off[r]-d2); Q[r, 2] = zn
    R = Q
    return R
RN = np.array([brow_new(R) for R in RG])
def ring_at(x):
    xs = RN[:, 0, 0]; i = int(np.clip(np.searchsorted(xs, x), 1, len(xs)-1)); a, b = xs[i-1], xs[i]; t = (x-a)/(b-a)
    return (1-t)*RN[i-1]+t*RN[i]
# ---- lines
ZBT = np.array([(0.462, 2.858), (0.50, 2.866), (0.53, 2.869), (0.555, 2.866), (0.585, 2.846), (0.61, 2.835), (0.63, 2.832), (0.70, 2.826), (0.80, 2.822)])
def ZB(x): return float(np.interp(x, ZBT[:, 0], ZBT[:, 1]))
L6 = np.array([[0.462, 3.248, 2.850], [0.5, 3.222, 2.837], [0.536, 3.204, 2.825], [0.55, 3.21, 2.818], [0.566, 3.211, 2.81], [0.582, 3.213, 2.801],
               [0.6, 3.209, 2.792], [0.616, 3.211, 2.783], [0.657, 3.223, 2.775], [0.68, 3.251, 2.782], [0.698, 3.28, 2.79], [0.714, 3.3, 2.793],
               [0.729, 3.32, 2.797], [0.744, 3.362, 2.801], [0.759, 3.388, 2.805], [0.774, 3.407, 2.809], [0.79, 3.423, 2.811], [0.805, 3.44, 2.813]])
def lipL(x): return np.array([x, np.interp(x, L6[:, 0], L6[:, 1]), np.interp(x, L6[:, 0], L6[:, 2])])
ZLT = np.array([(0.462, 2.855), (0.50, 2.847), (0.536, 2.842), (0.555, 2.843), (0.575, 2.829), (0.60, 2.815), (0.66, 2.808), (0.72, 2.800), (0.76, 2.792), (0.80, 2.785)])
def Lline(x):
    """band bottom / lip top: photo lip line on the lining (blue + uhq lip ends), L6 near the wedge tip"""
    z = float(np.interp(x, ZLT[:, 0], ZLT[:, 1])); t = smooth((x-0.515)/0.04)
    P6 = lipL(x); P6[2] = z; PL = np.array([x, lining_y(x, z, MARG), z])
    return push_in((1-t)*P6+t*PL, MARG)
def lipw(x): return smooth((x-0.572)/0.010)*smooth((0.735-x)/0.010)
def yface(x): return glass_y(x, 2.90)+0.010                  # box face plane (vertical), extended inboard for the cove's lower edge
# ---- columns
XI = np.linspace(TIP[0], XT, 12)                             # cove (under the tongue)
XO = np.linspace(XT, XPOST, 12)[1:]                          # box
XS = np.r_[XI, XO]; NM = 4
rows = {k: [] for k in ('top', 'A', 'B', 'mid', 'L', 'Lt', 'Lb')}
for x in XS:
    if x <= XT+1e-9:
        Bd = bead_at(x); top = Bd.copy(); A = Bd+np.array([0, 0.0, -0.004])
        B = np.array([x, max(Bd[1]+0.002, yface(x)), ZB(x)])
        if x < TIP[0]+0.02: B = A+(B-A)*smooth((x-TIP[0])/0.02)                 # close onto the tip
    else:
        R = ring_at(x); zA = R[2, 2]-0.001; top = np.array([x, max(R[2, 1]+0.001, glass_y(x, R[2, 2]+0.003)+0.004), R[2, 2]+0.003]); A = np.array([x, max(R[2, 1]+0.003, glass_y(x, zA)+0.008), zA])
        B = np.array([x, A[1], ZB(x)])
    B = push_in(B, MARG); L = Lline(x)
    mid = [push_in(B+(L-B)*t, MARG) for t in np.linspace(0, 1, NM+2)[1:-1]]
    w = lipw(x)
    Lt = push_in(L+np.array([0, 0.004*w, -0.0015]), 0.002)
    Lb = push_in(L+np.array([0, -0.002*w-0.006*(1-w), -0.013*w-0.004*(1-w)]), 0.002)
    for k, v in (('top', top), ('A', A), ('B', B), ('mid', mid), ('L', L), ('Lt', Lt), ('Lb', Lb)): rows[k].append(v)
G = [rows['top'], rows['A'], rows['B']]+[list(r) for r in zip(*rows['mid'])]+[rows['L'], rows['Lt'], rows['Lb']]
G = np.array(G); nr, nc = G.shape[:2]
V = G.reshape(-1, 3).tolist(); F = []; M = []
for k in range(nr-1):
    for j in range(nc-1):
        a = k*nc+j; F.append([a, a+1, a+nc+1, a+nc]); M.append(0)
# ---- outboard end cap (column XPOST, A..L) - closes the box end inside the post lining
# ---- navy chin: face bottom -> bead top, TIP .. XM
XM = float(np.interp(ZFB-0.005, BEAD[:NB_LEVEL, 2], BEAD[:NB_LEVEL, 0]))
XC = np.linspace(TIP[0], XM, 10); NC = 4; base = len(V)
def face_bottom(x):
    Bd = bead_at(x); y = max(face_y0(x), Bd[1]+CB); return np.array([x, min(y, 3.3793), max(ZFB, Bd[2]+0.004)])
for k in range(NC+1):
    t = k/NC
    for x in XC:
        top = face_bottom(x)+np.array([0, -0.0005, 0]); bot = bead_at(x)+np.array([0, 0, 0.0035])
        V.append(list(top+(bot-top)*t+np.array([0, -0.002*math.sin(math.pi*t), 0])))
ncc = len(XC)
for k in range(NC):
    for j in range(ncc-1):
        a = base+k*ncc+j; F.append([a, a+1, a+ncc+1, a+ncc]); M.append(1)
# ---- black bead: TIP -> level -> curl up into the seal; elliptic 10 x 6 mm (along the level part), tapered tip / seal end
def resample(P, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], n)
    return np.c_[[np.interp(t, s, P[:, i]) for i in range(3)]].T
path = resample(BEAD, 26); NS = 12; BH, BD = 0.010, 0.006
rings = []
for i, P in enumerate(path):
    t = path[min(i+1, len(path)-1)]-path[max(i-1, 0)]; t /= np.linalg.norm(t)
    w = np.cross(t, [0, 1.0, 0]) if abs(t[2]) > 0.7 else np.cross(t, [0, 0, 1.0]); w /= np.linalg.norm(w); u = np.cross(w, t)
    sc = 0.35 if i == 0 else 1.0
    rings.append(len(V)); V += [list(P+sc*(BH/2*math.cos(th)*u+BD/2*math.sin(th)*w)) for th in np.linspace(0, 2*math.pi, NS, endpoint=False)]
for i in range(len(path)-1):
    a0, a1 = rings[i], rings[i+1]
    for q in range(NS): F.append([a0+q, a0+(q+1) % NS, a1+(q+1) % NS, a1+q]); M.append(2)
for i in (0, len(path)-1):
    c = len(V); V.append(list(path[i])); a0 = rings[i]
    for q in range(NS): F.append([a0+q, c, a0+(q+1) % NS] if i == 0 else [a0+(q+1) % NS, c, a0+q]); M.append(2)
# ---- orient: grey / navy toward the cabin eye, bead outward
EYE = np.array([0.0, 4.60, 2.92]); Va = np.array(V); nflip = 0
for i, f in enumerate(F):
    P = Va[f]; n = np.zeros(3)
    for a in range(len(f)): n += np.cross(P[a], P[(a+1) % len(f)])
    c = P.mean(0)
    ref = (c-path[int(np.argmin(np.linalg.norm(path-c, axis=1)))]) if M[i] == 2 else (EYE-c)
    if n@ref < 0: F[i] = list(reversed(f)); nflip += 1
out = dict(verts=V, faces=F, mats=M, matnames=['M_CkLiner', 'M_CkGlare', 'M_GS_Top', 'M_CkPanel'], XT=XT, TIP=TIP.tolist(), XM=XM,
           bead=BEAD.round(5).tolist(), grid=[nr, nc], version='ep v5 2026-10-20')
out['version'] = 'ep v6 2026-10-20 (PFD-clear variant)'
json.dump(out, open('/home/claude/do328/gs8/ep_L6.json', 'w'))
mm = [cabin_margin(np.array(p)) for p in G.reshape(-1, 3)]
print('grid', nr, nc, 'verts', len(V), 'faces', len(F), 'flipped', nflip, 'XM %.4f' % XM, 'min skin margin %.1f mm' % (min(mm)*1000))
print('bead', BEAD.round(4).tolist())
names = ['top', 'A', 'B']+['m%d' % i for i in range(NM)]+['L', 'Lt', 'Lb']
for j in (0, 6, 11, 14, 18, nc-1):
    print('  col x %.3f ' % XS[j]+' '.join('%s%s' % (names[k], G[k, j].round(3).tolist()) for k in (0, 1, 2, 3, nr-3, nr-1)))
