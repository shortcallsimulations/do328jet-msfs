# DO328JET - GROUND EVACUATION placard on each glareshield ear (texture plan phase 1, item A; the author 2026-10-11: 'Yes please').
# v2 (the author: 'there is a section on evacuation in the QRH. You can use that to get every word perfect'): wording from the 328JET QRH,
# EMERGENCY page 31 GROUND EVACUATION (qrh/src_txt/emer.txt), all 8 items; line breaks as the sticker in the front photo (item 7 runs over
# three lines, item 8 is the last line - the photo's illegible last line).
# Geometry (v2): v1's quad cut the text short (the photo's lower edge bows down where the sticker wraps the ear).  Now:
#   RH outline  quad in the front photo (photosolve/gs3/gs_front.jpg, undistorted, fully visible): the segmented top edge and bottom
#               corners lowered so the straight lower edge passes the bow (R_CORNERS); every point of a dense grid (120 x 60) cast from
#               the solved front camera (cams_reg.json reg_front + the ear's registration offset) onto CKPT_GSEar_R and kept clear of the
#               surface (the grid's chords would cut the model ear's creases)
#   lettering   text anchors read on the RH photo (pixels, tex/pilot/gevac_R_grid.jpg) located in the quad's (u, v): title, number /
#               item / value columns, ten evenly spaced lines; letters keep their proportions on the sticker's measured size (Times New
#               Roman Bold - the photo's lettering is a serif face), lifted 1.2 mm (sticker 0.9 mm)
#   LH          the mirror image of the RH sticker (the ears are mirror images; in the photo the LH sticker's lower part curves out of
#               view), u reversed so it reads left to right from the seats, kept clear of CKPT_GSEar_L
# v3 (the author's close-ups of v2 from the seats: lettering stretched and sheared, letters dipping into the sticker).  Cause: the photo-cast
#   outline lands on the model ear as a trapezoid - 69 mm tall inboard, 111 mm outboard, both sides leaning ~16 deg (tex/earfit/*:
#   no flat rectangle on the model ear projects onto the photo's quad; the model ear face and the real one differ under the sticker).
#   Now the sticker is a flat paper sheet: a plane is fitted to the ear under the photo sticker (lower 20 % = the rolled lip left out);
#   the sheet's top edge is the photo's top edge cast onto the ear (it follows the glareshield lip), width = that edge, height = the
#   median cast column height over the inboard 70 % of the sticker (89 mm); every grid node is pressed onto the ear along the plane
#   normal (height field: no stretch where the ear is flat, ~1-4 % elsewhere, more only where it wraps the outboard lip).  Printed
#   layout: one line pitch, columns and title from the photo (fractions of the sheet).  Glyph triangles are split until their chords
#   follow the surface within 0.04 mm (SAG_TOL).  Seen from the photo camera the sheet's lower corners sit 45-55 px off the photo's
#   (the model ear), seen from the seats it reads as a flat sticker.  The model ear's flat face ends ~3 cm inboard of the photo
#   sticker's outer edge (a faceted roll, creases 35-85 deg), so the sheet is scaled down (photo proportions) until it stays on the
#   flat face (ROLL_DEG, ROLL_MARGIN) - INFERRED size; the photo-sized sheet (133 x 85 mm) folded over the roll and tore.
# Runs in either frame: the camera follows CKPT_GSEar_<s>['reg_dz']; the new objects carry the same reg_dz (_register.py stays idempotent).
# Rebuild chain: after build_glare.py (the ears), before _register apply.  Writes CKPT_GSEarPlacard_<L|R> in INT_Glareshield.
import bpy, bmesh, json, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
SCR = r"C:\dev\do328jet\blender"
# photo pixels (undistorted front photo): the RH sticker outline segmented on its orange (tex/earfit), lower edge bows down at the lip
SEG = dict(TL=(2259.0, 616.0), TR=(2496.0, 636.0), BR=(2467.0, 722.0), BL=(2239.0, 689.0))
BOT = [(2239, 689), (2250, 694), (2260, 697), (2300, 702), (2350, 712), (2400, 719), (2440, 723), (2467, 722)]
# printed layout (fractions of the sheet; title / columns / ten lines read on the photo, one pitch)
LAYOUT = dict(t_u=0.398, t_v=0.056, t_wu=0.469, pitch_v=0.0777, u_num=0.037, u_item=0.089, u_val=0.402,
              line_v=[0.202+0.0777*k for k in range(10)])
# RH photo text anchors (pixels; read on a 5x grid of the undistorted photo, tex/pilot/gevac_R_grid.jpg)
A_TITLE = ((2343.0, 630.0), (2289.0, 625.6), (2396.0, 633.0))        # centre, left end, right end of GROUND EVACUATION
A_NUM = [(2261.0, 639.6), (2258.0, 646.4), (2256.0, 653.0), (2253.0, 659.6), (2251.6, 664.6), (2249.0, 671.0), (2247.0, 676.6)]  # 1.-7.
A_ITEM = (2270.0, 642.0)                                             # start of PARK BRAKE lever
A_VAL = [(2356.0, 648.4), (2346.0, 654.4), (2344.0, 661.0), (2342.0, 668.0), (2339.0, 675.4), (2337.0, 682.0), (2333.0, 688.0),
         (2331.0, 695.0), (2332.0, 703.0), (2336.0, 708.0)]           # one per line (10 lines); [1:8] give the value column
LINES = [('1.', 'PARK BRAKE lever', 'PARK'), ('2.', 'THRUST levers', 'IDLE \u2013 then CUT OFF'),
         ('3.', 'ATC', 'Notify \u2013 if time permits'), ('4.', 'EMG LIGHTS switch', 'ON'), ('5.', 'APU (if running)', 'STOP'),
         ('6.', 'CAB DUMP button', 'DUMP'), ('7.', 'Evacuation', 'Initiate \u2013 in case of fire to nonaffected side only'),
         (None, None, '\u2013 in case of ditching use exits above the'), (None, None, '#waterline only'),
         ('8.', 'BAT1 and 2 buttons', 'OFF \u2013 just before leaving airplane')]          # '#' = indented past the dash
NU, NV = 120, 60; Z_STK, Z_TXT = 0.0009, 0.0012
SAG_TOL, SAG_LMIN, SAG_DEPTH = 0.00004, 0.2, 5                     # v3: glyph triangles split until chords stay within 0.04 mm
ROLL_DEG, ROLL_MARGIN = 18.0, 0.003                                 # v3: the sheet stops short of the ear's rolled outer edge
CAP_ROW, CAP_TITLE = 0.47, 0.9                                       # x line pitch
FONT = r"C:\Windows\Fonts\timesbd.ttf"
COL = {'M_PL_Orange': (0.86, 0.40, 0.20, 1.0), 'M_PL_TxtRed': (0.17, 0.012, 0.008, 1.0)}   # linear (sRGB ~ 240,170,124 / 115,28,22)
def _font():
    f = bpy.data.fonts.get('PLC_TimesBold')
    if f is None:
        try: f = bpy.data.fonts.load(FONT); f.name = 'PLC_TimesBold'
        except Exception: f = None
    return f
_GC = {}
def glyphs(txt):
    if txt in _GC: return _GC[txt]
    cu = bpy.data.curves.new('_PLC_TXT', 'FONT'); f = _font()
    if f: cu.font = f
    cu.body = txt; cu.size = 1.0; cu.resolution_u = 4; cu.fill_mode = 'BOTH'
    sc = bpy.data.scenes.get('_LEG_SCENE') or bpy.data.scenes.new('_LEG_SCENE')
    ob = bpy.data.objects.new('_PLC_TXT', cu); sc.collection.objects.link(ob); vl_ = sc.view_layers[0]; vl_.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(vl_.depsgraph))
    V = [(v.co.x, v.co.y) for v in me.vertices]; F = []
    for p in me.polygons:                                            # v3: triangles (n-gons tessellated) for the sag subdivision
        vi = list(p.vertices)
        if len(vi) == 3: F.append(tuple(vi)); continue
        for t in tessellate_polygon([[Vector((V[i][0], V[i][1], 0.0)) for i in vi]]): F.append(tuple(vi[k] for k in t))
    bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me)
    _GC[txt] = (V, F); return _GC[txt]
CAP_H = None
def text_w(txt, cap):
    V, _ = glyphs(txt); xs = [v[0] for v in V] or [0.0]; return (max(xs)-min(xs))*cap/CAP_H
def text_mm(txt, cap, x, y, anchor='left', wfit=None, wmax=None):
    """text in sticker mm (s right, d DOWN from the top-left corner); y = vertical centre of the capitals"""
    V, F = glyphs(txt)
    if not V: return [], []
    k = cap/CAP_H; xs = [v[0] for v in V]; x0, x1 = min(xs), max(xs); sx = k
    if wfit: sx = wfit/max(1e-6, x1-x0)
    if wmax and (x1-x0)*sx > wmax: sx = wmax/max(1e-6, x1-x0)
    w = (x1-x0)*sx; xo = x if anchor == 'left' else (x-w/2 if anchor == 'centre' else x-w)
    return [(xo+(vx-x0)*sx, y-(vy-CAP_H/2)*k) for vx, vy in V], F
def _mat(n):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.diffuse_color = COL[n]; return m
class Ear:
    def __init__(s, tag):
        s.ob = bpy.data.objects['CKPT_GSEar_'+tag]; s.reg = float(s.ob.get('reg_dz', 0.0))
        cam = [c for c in json.load(open(SCR+r"\cams_reg.json")) if c['name'] == 'reg_front'][0]
        s.R = Matrix(cam['R']); s.C = Vector(cam['C'])+Vector((0, 0, s.reg)); s.f = cam['f']; s.W, s.H = cam['W'], cam['H']
        M = s.ob.matrix_world; me = s.ob.data
        s.bvh = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [tuple(q.vertices) for q in me.polygons], epsilon=0.0)
    def cast(s, px, py):
        d = (s.R.transposed() @ Vector(((px-s.W/2)/s.f, (py-s.H/2)/s.f, 1.0))).normalized()
        loc, n, i, dist = s.bvh.ray_cast(s.C, d)
        if loc is None: return None
        return loc, (n if n.dot(d) < 0 else -n)
    def snap(s, p, nref):
        loc, n, i, dist = s.bvh.find_nearest(p)
        return loc, (n if n.dot(nref) >= 0 else -n)
def smooth_clear(G, ear, it=12):
    """Laplacian smoothing of the cast grid (the sticker bridges the model ear's sharper creases, as paper would), corners and the
    top edge kept; then every node is pushed out to Z_STK clearance above the ear and normals are rebuilt from the grid"""
    nv = len(G)-1; P = [[G[j][i][0].copy() for i in range(NU+1)] for j in range(nv+1)]; N0 = G[nv//2][NU//2][1]
    for _ in range(it):
        Q = [[p.copy() for p in row] for row in P]
        for j in range(1, nv+1):
            for i in range(NU+1):
                if j == nv and i in (0, NU): continue
                nb = [P[j-1][i]] + ([P[j+1][i]] if j < nv else []) + ([P[j][i-1]] if i > 0 else []) + ([P[j][i+1]] if i < NU else [])
                Q[j][i] = P[j][i]*0.5+sum(nb, Vector())/len(nb)*0.5
        P = Q
    out = [[None]*(NU+1) for _ in range(nv+1)]
    for j in range(nv+1):
        for i in range(NU+1):
            a = P[j][min(NU, i+1)]-P[j][max(0, i-1)]; b = P[min(nv, j+1)][i]-P[max(0, j-1)][i]; n = b.cross(a).normalized()
            if n.dot(N0) < 0: n = -n
            p = P[j][i]; loc, nn, k, dist = ear.bvh.find_nearest(p)
            h = (p-loc).dot(n)
            if h < 0.0002: p = p+n*(0.0002-h)                         # never under the ear surface (Z_STK is added on top)
            out[j][i] = (p, n)
    return out
def stretch(G):
    """surface mm per unit grid parameter, max/min over the interior cells (1.0 = uniform)"""
    nv, nu = len(G)-1, len(G[0])-1
    su = [(G[j][i+1][0]-G[j][i][0]).length*nu for j in range(nv+1) for i in range(nu)]
    sv = [(G[j+1][i][0]-G[j][i][0]).length*nv for j in range(nv) for i in range(nu+1)]
    return round(max(su)/max(1e-9, min(su)), 2), round(max(sv)/max(1e-9, min(sv)), 2)
def bil(G, u, v):
    nu, nv = len(G[0])-1, len(G)-1; x, y = u*nu, v*nv
    i = int(min(nu-1, max(0, math.floor(x)))); j = int(min(nv-1, max(0, math.floor(y)))); a = x-i; b = y-j
    P = lambda k: G[j+k[1]][i+k[0]]
    p = P((0, 0))[0]*(1-a)*(1-b)+P((1, 0))[0]*a*(1-b)+P((0, 1))[0]*(1-a)*b+P((1, 1))[0]*a*b
    n = (P((0, 0))[1]*(1-a)*(1-b)+P((1, 0))[1]*a*(1-b)+P((0, 1))[1]*(1-a)*b+P((1, 1))[1]*a*b).normalized()
    return p, n
def build_obj(tag, ear, G, lay):
    nv = len(G)-1
    Lw = sum(sum((G[j][i+1][0]-G[j][i][0]).length for i in range(NU)) for j in (0, nv))/2
    Lh = sum(sum((G[j+1][i][0]-G[j][i][0]).length for j in range(nv)) for i in (0, NU))/2
    Wmm, Hmm = Lw*1000, Lh*1000
    def to3(smm, dmm, z):
        p, n = bil(G, smm/Wmm, dmm/Hmm); return p+n*z
    bm = bmesh.new(); mo = _mat('M_PL_Orange'); mt = _mat('M_PL_TxtRed')
    vg = [[bm.verts.new(G[j][i][0]+G[j][i][1]*Z_STK) for i in range(NU+1)] for j in range(nv+1)]
    for j in range(nv):
        for i in range(NU):
            bm.faces.new((vg[j][i], vg[j+1][i], vg[j+1][i+1], vg[j][i+1])).material_index = 0
    nst = len(bm.faces); items = []
    S = lambda u: u*Wmm; D = lambda v: v*Hmm
    pitch = lay['pitch_v']*Hmm; capr = CAP_ROW*pitch; dash = text_w('\u2013 ', capr)
    items.append(text_mm('GROUND EVACUATION', CAP_TITLE*pitch, S(lay['t_u']), D(lay['t_v']), 'centre', wfit=lay['t_wu']*Wmm))
    s_num, s_item, s_val = S(lay['u_num']), S(lay['u_item']), S(lay['u_val'])
    for k, (num, item, val) in enumerate(LINES):
        y = D(lay['line_v'][k])
        if num: items.append(text_mm(num, capr, s_num, y, 'centre'))
        if item:
            Vt, Ft = text_mm(item, capr, s_item, y, 'left', wmax=s_val-s_item-3.0); items.append((Vt, Ft))
            xd = max(vx for vx, vy in Vt)+0.9; yb = y+capr*0.5-0.25
            while xd < s_val-0.9:                                         # leader dots on the baseline
                items.append(([(xd, yb-0.18), (xd+0.36, yb-0.18), (xd+0.36, yb+0.18), (xd, yb+0.18)], [(0, 1, 2, 3)])); xd += 0.85
        if val:
            x0 = s_val+(dash if val.startswith('#') else 0.0); v_ = val.lstrip('#')
            items.append(text_mm(v_, capr, x0, y, 'left', wmax=Wmm-2.5-x0))
    # v3: glyph triangles are split (shared edge midpoints) until every edge's chord stays within SAG_TOL of the mapped surface - the
    # long fill triangles cut into the ear where it curves (the author's close-ups: letters dipping into the sticker on the outboard edges)
    vc = {}; ntri = [0]
    def vx(p):
        k = (round(p[0], 4), round(p[1], 4)); v = vc.get(k)
        if v is None: v = vc[k] = bm.verts.new(to3(p[0], p[1], Z_TXT))
        return v
    def tri(a, b, c, dep):
        if dep < SAG_DEPTH:
            for p, q in ((a, b), (b, c), (c, a)):
                if math.hypot(q[0]-p[0], q[1]-p[1]) < SAG_LMIN: continue
                m = ((p[0]+q[0])/2, (p[1]+q[1])/2)
                if (to3(m[0], m[1], Z_TXT)-(vx(p).co+vx(q).co)/2).length > SAG_TOL:
                    ab, bc, ca = ((a[0]+b[0])/2, (a[1]+b[1])/2), ((b[0]+c[0])/2, (b[1]+c[1])/2), ((c[0]+a[0])/2, (c[1]+a[1])/2)
                    for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)): tri(*t, dep+1)
                    return
        try: bm.faces.new((vx(a), vx(b), vx(c))).material_index = 1; ntri[0] += 1
        except ValueError: pass
    for Vt, Ft in items:
        for fc in Ft:
            if len(fc) == 3: tri(Vt[fc[0]], Vt[fc[1]], Vt[fc[2]], 0)
            else:
                for k in range(1, len(fc)-1): tri(Vt[fc[0]], Vt[fc[k]], Vt[fc[k+1]], 0)
    name = 'CKPT_GSEarPlacard_'+tag; old = bpy.data.objects.get(name)
    if old:
        om = old.data; bpy.data.objects.remove(old, do_unlink=True)
        if om and om.users == 0: bpy.data.meshes.remove(om)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free(); mesh.materials.append(mo); mesh.materials.append(mt)
    flip = 0
    for poly in mesh.polygons:
        poly.use_smooth = False
        nref = bil(G, 0.5, 0.5)[1]
        if poly.normal.dot(nref) < 0: poly.flip(); flip += 1
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    (bpy.data.collections.get('INT_Glareshield') or ear.ob.users_collection[0]).objects.link(ob)
    ob['reg_dz'] = ear.reg
    ob['detail'] = ("GROUND EVACUATION placard (QRH EMERGENCY p31 wording; orange sticker, red Times lettering) on the %s glareshield ear, "
                    "%.0f x %.0f mm: RH from the front photo (sticker outline cast onto the ear), LH its mirror image on the LH ear"
                    % ('LH' if tag == 'L' else 'RH', Wmm, Hmm))
    return {'size_mm': [round(Wmm, 1), round(Hmm, 1)], 'faces': len(mesh.polygons), 'sticker_faces': nst, 'text_tris': ntri[0],
            'flipped': flip, 'reg': ear.reg}
def sheet(ear):
    """v3: the flat sheet on the RH ear - plane fit, sheet frame from the photo's top edge, grid pressed onto the ear"""
    q = lambda u, v: [(1-u)*(1-v)*SEG['TL'][k]+u*(1-v)*SEG['TR'][k]+u*v*SEG['BR'][k]+(1-u)*v*SEG['BL'][k] for k in (0, 1)]
    P = [g[0] for g in (ear.cast(*q(u, v)) for u in np.linspace(0.03, 0.97, 40) for v in np.linspace(0.03, 0.80, 20)) if g]
    A = np.array([tuple(p) for p in P]); O = A.mean(0); _, sv, Vt = np.linalg.svd(A-O); n0 = Vector(Vt[2]); O = Vector(O)
    if n0.dot(ear.C-O) < 0: n0 = -n0                                  # the visible side
    cTL, cTR, cBL = (ear.cast(*SEG[k])[0] for k in ('TL', 'TR', 'BL'))
    e1 = (cTR-cTL); e1 = (e1-n0*e1.dot(n0)).normalized(); e2 = n0.cross(e1)
    if e2.dot(cBL-cTL) < 0: e2 = -e2
    O2 = cTL-n0*(cTL-O).dot(n0); W = (cTR-cTL).dot(e1)
    bx, by = [p[0] for p in BOT], [p[1] for p in BOT]; cols = []
    for u in np.linspace(0.0, 0.7, 15):
        t = (SEG['TL'][0]+(SEG['TR'][0]-SEG['TL'][0])*u, SEG['TL'][1]+(SEG['TR'][1]-SEG['TL'][1])*u)
        xb = SEG['BL'][0]+(SEG['BR'][0]-SEG['BL'][0])*u; b_ = (xb, float(np.interp(xb, bx, by)))
        seg = [ear.cast(t[0]+(b_[0]-t[0])*k/40, t[1]+(b_[1]-t[1])*k/40) for k in range(41)]
        seg = [g[0] for g in seg if g]
        cols.append(sum(abs((seg[k+1]-seg[k]).dot(e2)) for k in range(len(seg)-1)))
    H = float(np.median(cols)); W0, H0 = W, H
    def press(Q):
        loc, n, k, d = ear.bvh.ray_cast(Q+n0*0.06, -n0, 0.09)
        if loc is None: loc, n, k, d = ear.bvh.ray_cast(Q-n0*0.03, n0, 0.09)
        if loc is None: loc, n, k, d = ear.bvh.find_nearest(Q)
        return loc, (n if n.dot(n0) >= 0 else -n)
    # v3: the sheet stays on the ear's flat face - the model ear rolls over (facet creases 35-85 deg) about 3 cm inboard of where the
    # photo's sticker ends, and a sheet pressed over the roll folds and tears.  Width = up to the first facet turned > ROLL_DEG from the
    # plane, less a margin, in every row; the sheet keeps the photo's proportions (height scaled with it).
    for _ in range(3):
        smax = W
        for j in range(0, 25):
            d_ = H*j/24
            for i in range(0, 241):
                s_ = W0*1.1*i/240; loc, n = press(O2+e1*s_+e2*d_)
                if s_ > 0.03 and math.degrees(n.angle(n0)) > ROLL_DEG: smax = min(smax, s_-ROLL_MARGIN); break
        k = min(1.0, smax/W); W, H = W*k, H*k
    G = [[None]*(NU+1) for _ in range(NV+1)]; hs = []; miss = 0
    for j in range(NV+1):
        for i in range(NU+1):
            Q = O2+e1*(W*i/NU)+e2*(H*j/NV)
            loc, n = press(Q); G[j][i] = (loc, n); hs.append((loc-Q).dot(n0))
    px = lambda p: (lambda c: (ear.W/2+ear.f*c.x/c.z, ear.H/2+ear.f*c.y/c.z))(ear.R @ (p-ear.C))
    rep = dict(plane_rms_mm=round(float(sv[2]/math.sqrt(len(A))*1000), 2), sheet_mm=[round(W*1000, 1), round(H*1000, 1)],
               photo_sheet_mm=[round(W0*1000, 1), round(H0*1000, 1)],
               press_mm=[round(min(hs)*1000, 1), round(max(hs)*1000, 1)], miss=miss,
               corners_px={k: [round(c, 1) for c in px(G[j][i][0])] for k, (j, i) in (('TL', (0, 0)), ('TR', (0, NU)), ('BR', (NV, NU)), ('BL', (NV, 0)))},
               photo_px=SEG)
    return G, rep
def run():
    global CAP_H
    V, _ = glyphs('H'); ys = [v[1] for v in V]; CAP_H = max(ys)-min(ys)
    out = {}
    eR = Ear('R')
    GR, rep = sheet(eR); out['sheet'] = rep
    GR = smooth_clear(GR, eR, it=0)                                   # normals from the grid, clearance kept
    out['stretch_maxmin'] = stretch(GR)
    out['R'] = build_obj('R', eR, GR, LAYOUT)
    # ---- LH: mirror image of the RH sheet (x -> -x), u reversed so the text reads left to right from the seats, kept clear of the LH ear
    eL = Ear('L')
    GL = [[None]*(NU+1) for _ in range(NV+1)]
    for j in range(NV+1):
        for i in range(NU+1):
            p, n = GR[j][NU-i]; GL[j][i] = (Vector((-p.x, p.y, p.z)), Vector((-n.x, n.y, n.z)))
    GL = smooth_clear(GL, eL, it=0)
    out['L'] = build_obj('L', eL, GL, LAYOUT)
    out['L']['mirror_push_max_mm'] = round(max((GL[j][i][0]-Vector((-GR[j][NU-i][0].x, GR[j][NU-i][0].y, GR[j][NU-i][0].z))).length
                                               for j in range(NV+1) for i in range(NU+1))*1000, 2)
    return out
EAR_PLACARD = run()
_ls = bpy.data.scenes.get('_LEG_SCENE')
if _ls: bpy.data.scenes.remove(_ls)
result = EAR_PLACARD
