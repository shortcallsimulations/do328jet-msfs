# DO328JET - FMS CDU v4 (Honeywell FMZ-2000 CD-810): high-detail rebuild (2026-10-16).  Replaces the v3.6 CDU section of
# build_pedestal.py (which now exec()s this file and calls cdu_build); also runs on its own in the open session (review mode, below).
# the author: 'a very high detail pass on the FMS.  The keys are currently round when they should be square, the "." and "-" buttons are
# messed up, and I'd like the screws in their recesses modeled as well ... Resize and remodel as necessary'; 'It'll still be flush with
# all of the other panels and the hole for the screws will go below it'.
# References (REFERENCE ONLY - never packaged): the author's front-on bench photo of a Honeywell CDU (1280 x 720; the unit 380 -> 916.5 x
# 14 -> 707.5 px = 0.2695 mm / px on both axes over our 144.6 x 186.9 mm unit), his photo of a real CDU (ACTIVE FLT PLAN) and his 328
# cockpit photo (same layout in the aircraft).  Measured on the bench photo (dark-key centroids, edge profiles), mm from the unit
# centre, X right, Y up:
#   display (lit area) 110.8 x 71.4 (aspect 1.55; v3.6 had 109.6 x 79.2 = 1.384 from the handout drawing) centred 36.7 up; bezel ~3.9 mm
#   annunciators 6 dark lenses 12.4 x 5.4 at y 85.1, 17.45 pitch; green photocells at (+-55.8, 88.5); 'Honeywell' under the LH lens
#   corner screws in U notches open to the side edge, heads below the face on the mounting rail: (+-66.0, 78.8) and (+-66.0, -78.0)
#   line keys at x +-65.4 between horizontal ribs (photo ribs y 61.0 / 46.8 / 32.5 / 18.2 / 3.9); here the keys stay level with screen
#     lines 2.25 / 4.25 / 6.25 / 8.25 of the 9-row raster (CduRenderer) and the ribs sit half a pitch either side
#   function keys 15.1 x 9.4 rounded rectangles, x -61.4 + 18.08 i, y -14.6, in a recessed channel; PREV / NEXT legends boxed
#   BRT knob r 4.9 at (63.6, -6.0), 'BRT' in a dark box at (63.1, -16.2)
#   alpha keys SQUARE 10 mm (small corner radius) at x -63.7 + 15.15 i, rows y -33.6 / -46.9 / -60.2 / -73.6 / -86.8;
#     rows 4 / 5 start in column 2 (S T U V W, X Y Z DEL CLR - X under S: v3.6 had X Y Z one column left)
#   numeric keys ROUND 10.6 mm at x 32.5 / 47.7 / 63.0: 1 2 3 / 4 5 6 / 7 8 9 / . 0 / - /  ('.' a round dot, '-' a bar - v3.6 scaled the
#     '.' and '-' glyphs up to the full cap height: a square block and a slab)
# Face 2 mm proud of the pedestal face as every pedestal unit (UNITS 'CDU'), so the screen sits only 1.35 mm deep (the pedestal face
# behind it); screen quad 0.53 mm over its black floor (>= 0.5 mm rule, v3.5).  Node names, clips and props unchanged (make_cfg.py
# cdu_components, FmsInstrument.ts): CKPT_PED_CDU_<KA..KZ, D0..D9, DOT, DASH, SLASH, DEL, CLR, LSK_L1..R4, PERF .. DIR, BRT>,
# CKPT_PED_CDU_ANN_<name>_Lit (now the amber LEGEND lit, as the photo's MSG - v3.6 drew an amber box), CKPT_PED_CDU_Screen.
# The display raster widens with the screen: CduRenderer 554 x 400 -> 620 x 400 px (panel.cfg [VCockpit18]).  Sizes ESTIMATED +-0.5 mm.
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
SCR = r"C:\dev\do328jet\blender"
if 'Acc' not in globals():                                              # review mode: load the toolkits
    exec(open(SCR+r"\eng_lib.py", encoding="utf-8").read())
    exec(open(SCR+r"\ctl_lib.py", encoding="utf-8").read())
    exec(open(SCR+r"\legend_lib.py", encoding="utf-8").read())
if 'PG' not in globals():
    PG = {}; exec(open(SCR+r"\pedestal_geom.py", encoding="utf-8").read(), PG)
# pedestal colours used here (= build_pedestal.py PALETTE; mat() re-applies them)
PALETTE.update({'M_PedUnit': (0.09, 0.09, 0.10, 1), 'M_PedUnitFace': (0.13, 0.135, 0.145, 1), 'M_PedKey': (0.06, 0.06, 0.065, 1),
                'M_PedKeyLeg': (0.86, 0.86, 0.84, 1), 'M_PedScreen': (0.01, 0.012, 0.016, 1), 'M_PedSlot': (0.01, 0.01, 0.012, 1),
                'M_PedLabel': (0.90, 0.90, 0.88, 1), 'M_PedKnob': (0.06, 0.06, 0.065, 1), 'M_PedGrey': (0.42, 0.44, 0.47, 1),
                'M_PedLens': (0.015, 0.015, 0.02, 1), 'M_PedGreenLamp': (0.10, 0.45, 0.15, 1), 'M_PedRecess': (0.015, 0.015, 0.018, 1),
                'M_CDU_Screen': (0.01, 0.012, 0.016, 1), 'M_OH_LitA': (1.0, 0.55, 0.05, 1), 'M_OH_LegA': (0.10, 0.055, 0.015, 1),
                'M_PedDzus': (0.045, 0.045, 0.05, 1)})
CDU4 = dict(
    PZ=2.0, ZB=-3.0, BEV=0.8, RC=4.0,                                    # face height / plate bottom / edge bevel / corner radius
    SCR_W=110.8, SCR_ASPECT=1.55, SCR_Y=36.7, BEZ=3.9, R_OPEN=6.0, R_SCR=3.0, Z_SCR=0.65, Z_FLOOR=0.12,
    RASTER=(620, 400), ROWS=9, PAD_Y=6, LSK_LINES=(2.25, 4.25, 6.25, 8.25), LSK_X=65.4, LSK=(8.2, 5.4),
    ANN_Y=85.1, ANN_X=(-43.6, -26.15, -8.7, 8.7, 26.15, 43.6), ANN=(12.4, 5.4), CELL=((-55.8, 88.5), (55.8, 88.5)),
    LOGO=(-42.2, 79.0, 1.9),
    SCREW_DX=6.3, SCREW_Y=(78.8, -78.0), NOTCH_R=4.7, HEAD_R=3.55, Z_RAIL=0.25, SLOT_DEG=(28.0, -52.0, 74.0, -12.0),
    FN_X0=-61.4, FN_P=18.08, FN_Y=-14.6, FN=(15.1, 9.4), WELL=(-70.2, 56.4, -22.0, -7.2), Z_WELL=0.8,
    BRT=(63.6, -6.0, 4.6), BRT_LBL=(63.1, -16.2),
    A_X0=-63.7, A_P=15.15, ROW_Y=(-33.6, -46.9, -60.2, -73.6, -86.8), N_X=(32.5, 47.7, 63.0), AK=10.0, AK_R=1.5, NK_R=5.3,
    ALPHA=(('A', 'B', 'C', 'D', 'E', 'F'), ('G', 'H', 'I', 'J', 'K', 'L'), ('M', 'N', 'O', 'P', 'Q', 'R'),
           (None, 'S', 'T', 'U', 'V', 'W'), (None, 'X', 'Y', 'Z', 'DEL', 'CLR')),
    NUM=(('1', '2', '3'), ('4', '5', '6'), ('7', '8', '9'), ('.', '0', None), ('-', '/', None)),
    GAP=0.5, FACE='dincb')
CDU4_KEY_ID = {'.': 'DOT', '-': 'DASH', '/': 'SLASH'}

class _IM:
    """indexed mesh in local mm (shared vertices: the face plate is one closed solid, so recalc_face_normals is reliable)"""
    def __init__(s): s.V = []; s.F = []; s.M = []; s.S = []
    def ring(s, loop, z):
        i0 = len(s.V); s.V += [(x, y, z) for x, y in loop]; return list(range(i0, i0+len(loop)))
    def strip(s, A, B, m, smooth=False):
        n = len(A)
        for k in range(n): s.F.append((A[k], A[(k+1) % n], B[(k+1) % n], B[k])); s.M.append(m); s.S.append(smooth)
    def fill(s, rings, m):
        flat = [i for r in rings for i in r]
        for t in tessellate_polygon([[s.V[i] for i in r] for r in rings]):
            s.F.append(tuple(flat[k] for k in t)); s.M.append(m); s.S.append(False)
    def into(s, mb, W):
        o = len(mb.v); mb.v += [tuple(W @ Vector((x*mm, y*mm, z*mm))) for x, y, z in s.V]
        mb.f += [tuple(i+o for i in f) for f in s.F]; mb.m += s.M; mb.s += s.S

def cdu_outline(X0, Y0, C=CDU4):
    """unit outline (CCW, mm): rounded rectangle with U notches open to the side edges round the four screws"""
    rn, dx, rf = C['NOTCH_R'], C['SCREW_DX'], 1.0
    P, R = [], []
    def add(p, r): P.append(p); R.append(r)
    def notch(side, ys):
        xs = side*(X0-dx); N = 12
        if side > 0:                                                     # right edge, walking up
            add((X0, ys-rn), rf)
            for k in range(N+1): a = math.radians(-90-180*k/N); add((xs+rn*math.cos(a), ys+rn*math.sin(a)), 0.0)
            add((X0, ys+rn), rf)
        else:                                                            # left edge, walking down
            add((-X0, ys+rn), rf)
            for k in range(N+1): a = math.radians(90-180*k/N); add((xs+rn*math.cos(a), ys+rn*math.sin(a)), 0.0)
            add((-X0, ys-rn), rf)
    yt, yb = C['SCREW_Y']
    add((X0, -Y0), C['RC']); notch(1, yb); notch(1, yt); add((X0, Y0), C['RC'])
    add((-X0, Y0), C['RC']); notch(-1, yt); notch(-1, yb); add((-X0, -Y0), C['RC'])
    return round_path(P, R, 6)

def cdu_layout(hx, hy, C=CDU4):
    """derived positions (mm): screen, window, line keys / ribs"""
    L = {}
    sw = C['SCR_W']; sh = sw/C['SCR_ASPECT']; L['scr'] = (0.0, C['SCR_Y'], sw, sh)
    L['open'] = (sw/2+C['BEZ'], sh/2+C['BEZ'])
    RW, RH_ = C['RASTER']; rh = (RH_-2*C['PAD_Y'])/C['ROWS']; top = C['SCR_Y']+sh/2
    L['lsk_y'] = [top-(C['PAD_Y']+(n-0.5)*rh)/RH_*sh for n in C['LSK_LINES']]
    p = (L['lsk_y'][0]-L['lsk_y'][-1])/3.0
    L['rib_y'] = [L['lsk_y'][0]+p/2]+[(a+b)/2 for a, b in zip(L['lsk_y'][:-1], L['lsk_y'][1:])]+[L['lsk_y'][-1]-p/2]
    L['X0'], L['Y0'] = hx-0.3, hy-0.3
    return L

def cdu_build(W, coll, made=None, reg_dz=None, C=CDU4, hx=None, hy=None):
    """build CKPT_PED_CDU (+ children) with its frame W (unit centre on the pedestal face, X right, Y up, Z out).  Returns the body."""
    made = made if made is not None else []
    if hx is None:
        x0, x1, y0, y1 = PG['UNITS']['CDU'][:4]; hx = (x1-x0)/PG['HPX']*500; hy = (y1-y0)/PG['HPX']*500
    L = cdu_layout(hx, hy, C); PZ, ZB, BEV = C['PZ'], C['ZB'], C['BEV']; X0, Y0 = L['X0'], L['Y0']
    face = C['FACE']; body_mb = MB(); acc = Acc(W, body_mb); parts = []
    def P_(name, x, y, **props):
        props.setdefault('control', name.replace('CKPT_PED_', '')); p = {'name': name, 'W': W @ T(x, y, PZ), 'props': props, 'mb': MB()}
        parts.append(p); return p, Acc(p['W'], p['mb'])
    KEYP = lambda cid: dict(control='CDU_'+cid, kind='pb', motion='push: location.z -1.5 mm', rest='out (0)', msfs_node=1,
                            anim_clip='cdu_%s' % cid.lower(), anim_kind='LZ', anim_keys=[0.0, -0.00075, -0.0015])
    # ---- 1. face plate: one closed solid - notched outline with a rounded top edge, display window (bezel slope -> screen floor),
    #         function-key channel; flat top
    im = _IM(); O = cdu_outline(X0, Y0, C)
    r0 = im.ring(O, ZB); r1 = im.ring(O, PZ-BEV); prev = r1
    for k in (1, 2, 3):
        t = math.pi/2*k/3; rk = im.ring(offset(O, -BEV*(1-math.cos(t))), PZ-BEV+BEV*math.sin(t)); im.strip(prev, rk, 'M_PedUnit', True); prev = rk
    im.strip(r0, r1, 'M_PedUnit'); im.fill([r0], 'M_PedUnit'); rT = prev
    sx, sy, sw, sh = L['scr']; ox, oy = L['open']
    Wo = [(x+sx, y+sy) for x, y in rr_loop(ox, oy, C['R_OPEN'], 8)]; Wi = [(x+sx, y+sy) for x, y in rr_loop(sw/2, sh/2, C['R_SCR'], 8)]
    w0 = im.ring(Wo, PZ); w1 = im.ring(offset(Wo, -0.45), PZ-0.3); w2 = im.ring(Wi, C['Z_SCR']+0.05); w3 = im.ring(Wi, C['Z_FLOOR'])
    im.strip(w0, w1, 'M_PedUnit', True); im.strip(w1, w2, 'M_PedUnitFace'); im.strip(w2, w3, 'M_PedScreen'); im.fill([w3], 'M_PedScreen')
    wx0, wx1, wy0, wy1 = C['WELL']; Wl = [(x+(wx0+wx1)/2, y+(wy0+wy1)/2) for x, y in rr_loop((wx1-wx0)/2, (wy1-wy0)/2, 2.2, 6)]
    l0 = im.ring(Wl, PZ); l1 = im.ring(Wl, C['Z_WELL']); im.strip(l0, l1, 'M_PedUnit'); im.fill([l1], 'M_PedUnit')
    im.fill([rT, w0, l0], 'M_PedUnit')
    im.into(body_mb, W)
    # ---- 2. screw notches: dark mounting rail under each notch, slotted pan heads below the face (the author: 'the hole for the screws will
    #         go below it')
    rn, dx = C['NOTCH_R'], C['SCREW_DX']
    for i, (sgx, ys) in enumerate(((-1, C['SCREW_Y'][0]), (1, C['SCREW_Y'][0]), (-1, C['SCREW_Y'][1]), (1, C['SCREW_Y'][1]))):
        xs = sgx*(X0-dx); xa, xb = sorted((sgx*X0, xs-sgx*(rn+1.0)))
        acc.add(box(xa, xb, ys-rn-1.5, ys+rn+1.5, ZB+0.5, C['Z_RAIL'], 'M_PedRecess'))
        zr, R_ = C['Z_RAIL'], C['HEAD_R']
        acc.add(lathe([(zr-0.1, 0), (zr-0.1, R_), (zr+0.45, R_), (zr+0.8, 0.84*R_), (zr+1.05, 0.55*R_), (zr+1.13, 0)], 32, c=(xs, ys), mat='M_PedDzus'), True)
        a = math.radians(C['SLOT_DEG'][i]); ca, sa = math.cos(a), math.sin(a)
        sl = [(-0.86*R_, -0.36), (0.86*R_, -0.36), (0.86*R_, 0.36), (-0.86*R_, 0.36)]
        sl = [(xs+px*ca-py*sa, ys+px*sa+py*ca) for px, py in sl]
        acc.add(loft([(sl, zr+0.5), (sl, zr+1.16)], True, True, ('M_PedSlot',)*3))
    # ---- 3. line-key ribs (horizontal fins between the keys, edge to bezel), line keys
    # ribs: round rods ~1.1 mm thick from 2.4 mm inside the side edge across the face and down the bezel slope (both photos: the rods run
    # onto the bezel up to the glass); the line keys sit between them
    zl = PZ-0.3; xi = sw/2; xr = ox-2.6; zr_ = zl-(ox-0.45-xr)/(ox-0.45-xi)*(zl-(C['Z_SCR']+0.05))
    for sg in (-1, 1):
        for y in L['rib_y']:
            acc.add(_rod([(sg*(X0-2.4), PZ+0.12), (sg*ox, PZ+0.12), (sg*(ox-0.45), zl+0.12), (sg*xr, zr_+0.12)], y, 0.55, 'M_PedUnit'), True)
        for j, y in enumerate(L['lsk_y']):
            cid = 'LSK_%s%d' % ('L' if sg < 0 else 'R', j+1); x = sg*C['LSK_X']; kw, kh = C['LSK']
            acc.add(_gap_ring(rr_loop(kw/2+C['GAP'], kh/2+C['GAP'], 1.4, 4), rr_loop(kw/2, kh/2, 0.9, 4), x, y, PZ+0.015))
            p, pa = P_('CKPT_PED_CDU_'+cid, x, y, **KEYP(cid))
            pa.add(prism(rr_loop(kw/2, kh/2, 0.9, 4), -1.5, 2.2, bev=0.5, nb=2, draft=0.97, mats=('M_PedKey',)*3), True)
            pa.add(box(-2.3, 2.3, -0.27, 0.27, 2.22, 2.25, 'M_PedKeyLeg'))
    # ---- 4. display: screen quad (render target, UV 0-1 = the CduRenderer raster) 0.53 mm over the black floor
    # ---- 5. annunciators (dead-front legends, lit twins = the amber legend), photocells, logo
    lw, lh = C['ANN']
    for t, x in zip(PG['CDU_ANN'], C['ANN_X']):
        y = C['ANN_Y']
        acc.add(_shift(prism(rr_loop(lw/2, lh/2, 1.2, 4), PZ-0.4, PZ+0.25, bev=0.2, nb=1, mats=('M_PedLens',)*3), x, y), True)
        acc.add(text_vfm(t, 2.3, x, y, PZ+0.27, 'M_OH_LegA', wmax=lw-1.8, face=face))
        p, pa = P_('CKPT_PED_CDU_ANN_%s_Lit' % t, x, y, control='CDU_ANN_'+t, part='annunciator lit twin', colour='A', msfs_node=1)
        pa.add(text_vfm(t, 2.3, 0.0, 0.0, 0.33, 'M_OH_LitA', wmax=lw-1.8, face=face))
    for (x, y) in C['CELL']:
        acc.add(lathe([(PZ-0.2, 0), (PZ-0.2, 2.9), (PZ+0.5, 2.9), (PZ+0.7, 2.4), (PZ+0.7, 0)], 32, c=(x, y), mat='M_PedUnitFace'), True)
        acc.add(lathe([(PZ+0.6, 0), (PZ+0.6, 1.9), (PZ+1.0, 1.75), (PZ+1.28, 1.05), (PZ+1.38, 0)], 24, c=(x, y), mat='M_PedGreenLamp'), True)
    lx, ly, lc = C['LOGO']; acc.add(text_vfm('Honeywell', lc, lx, ly, PZ+0.03, 'M_PedGrey', face='arial'))
    # ---- 6. function keys in their channel (PREV / NEXT legends boxed), BRT knob + label
    zw = C['Z_WELL']-PZ; fw, fh = C['FN']
    for i, t in enumerate(PG['CDU_FN']):
        x, y = C['FN_X0']+i*C['FN_P'], C['FN_Y']
        acc.add(_gap_ring(rr_loop(fw/2+C['GAP'], fh/2+C['GAP'], 2.1, 4), rr_loop(fw/2, fh/2, 1.6, 4), x, y, C['Z_WELL']+0.015))
        p, pa = P_('CKPT_PED_CDU_%s' % t, x, y, **KEYP(t))
        pa.add(prism(rr_loop(fw/2, fh/2, 1.6, 4), zw-0.6, 2.4, bev=0.6, nb=3, draft=0.98, mats=('M_PedKey',)*3), True)
        pa.add(text_vfm(t, 2.9, 0.0, 0.0, 2.43, 'M_PedKeyLeg', wmax=fw-4.2, face=face))
        if t in ('PREV', 'NEXT'): pa.add(frame_vfm(0.0, 0.0, 11.0, 5.4, 0.42, 2.43, 'M_PedKeyLeg'))
    bx, by, br = C['BRT']
    p, pa = P_('CKPT_PED_CDU_BRT', bx, by, control='CDU_BRT', kind='knob', motion='rotation_euler.z (+ = CCW seen from the crew)', rest='0',
               msfs_node=1, anim_clip='cdu_brt', anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])
    pa.add(lathe([(-0.3, 0), (-0.3, br+0.9), (0.6, br+0.9), (0.9, br+0.4), (0.9, 0)], 40, mat='M_PedKnob'), True)
    pa.add(prism(fluted(br, 30, 0.07, 120), 0.8, 7.0, bev=0.8, nb=2, draft=0.96, mats=('M_PedKnob',)*3), True)
    lx, ly = C['BRT_LBL']
    acc.add(_shift(prism(rr_loop(4.3, 2.1, 0.9, 4), PZ-0.3, PZ+0.15, bev=0.1, nb=1, mats=('M_PedRecess',)*3), lx, ly), True)
    acc.add(text_vfm('BRT', 2.0, lx, ly, PZ+0.17, 'M_PedLabel', face=face))
    # ---- 7. alpha keys (square), numeric keys (round; '.' dot, '-' bar), DEL / CLR
    ak, ar = C['AK'], C['AK_R']
    for j, row in enumerate(C['ALPHA']):
        for i, ch in enumerate(row):
            if ch is None: continue
            x, y = C['A_X0']+i*C['A_P'], C['ROW_Y'][j]; cid = ch if len(ch) > 1 else 'K'+ch
            acc.add(_gap_ring(rr_loop(ak/2+C['GAP'], ak/2+C['GAP'], ar+C['GAP'], 4), rr_loop(ak/2, ak/2, ar, 4), x, y, PZ+0.015))
            p, pa = P_('CKPT_PED_CDU_'+cid, x, y, **KEYP(cid))
            pa.add(prism(rr_loop(ak/2, ak/2, ar, 4), -1.5, 3.0, bev=0.7, nb=3, draft=0.97, mats=('M_PedKey',)*3), True)
            pa.add(text_vfm(ch, 4.0 if len(ch) == 1 else 2.5, 0.0, 0.0, 3.03, 'M_PedKeyLeg', wmax=ak-3.0, face=face))
    nr = C['NK_R']
    for j, row in enumerate(C['NUM']):
        for i, ch in enumerate(row):
            if ch is None: continue
            x, y = C['N_X'][i], C['ROW_Y'][j]; cid = CDU4_KEY_ID.get(ch, 'D'+ch)
            acc.add(_gap_ring(circ(nr+C['GAP'], 48), circ(nr, 48), x, y, PZ+0.015))
            p, pa = P_('CKPT_PED_CDU_'+cid, x, y, **KEYP(cid))
            pa.add(lathe([(-1.5, 0), (-1.5, nr), (2.2, nr-0.1), (2.62, nr-0.35), (2.88, nr-0.8), (3.0, nr-1.4), (3.0, 0)], 48, mat='M_PedKey'), True)
            if ch == '.': pa.add(_disc(0.95, 0.0, 0.0, 3.03, 'M_PedKeyLeg'))
            elif ch == '-': pa.add(box(-2.1, 2.1, -0.4, 0.4, 3.0, 3.04, 'M_PedKeyLeg'))
            else: pa.add(text_vfm(ch, 4.2, 0.0, 0.0, 3.03, 'M_PedKeyLeg', wmax=6.5, face=face))
    # ---- realise: body + children (custom props as build_pedestal.realize); screen quad
    body = _build(body_mb, 'CKPT_PED_CDU', coll, W); made.append(body.name)
    body["detail"] = ("FMS control display unit v4 (Honeywell FMZ-2000 CD-810; high-detail pass 2026-10-16 from the author's CDU photos): %.1f x %.1f mm "
                      "display (render target CKPT_PED_CDU_Screen = gauge $CDU, raster %d x %d) behind a sloped bezel, DSPLY DR DGRAD MSG OFFSET "
                      "APRCH dead-front annunciators with lit legends, photocells, 4 + 4 line keys between ribs, PERF NAV PREV NEXT FPL PROG DIR in "
                      "a recessed channel, BRT, square alpha keys, round numeric keys, corner screws in side notches below the face"
                      % (sw, sh, C['RASTER'][0], C['RASTER'][1]))
    if reg_dz is not None: body['reg_dz'] = reg_dz
    for p in parts:
        o = _build(p['mb'], p['name'], coll, p['W']); o.parent = body; o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = W.inverted() @ p['W']
        for k, v in p['props'].items(): o[k] = v
        if reg_dz is not None: o['reg_dz'] = reg_dz
        made.append(o.name)
    me = bpy.data.meshes.new('CKPT_PED_CDU_Screen'); hw_, hh_ = (sw-0.05)/2*mm, (sh-0.05)/2*mm
    me.from_pydata([(-hw_, -hh_, 0), (hw_, -hh_, 0), (hw_, hh_, 0), (-hw_, hh_, 0)], [], [(0, 1, 2, 3)]); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for li, uv in zip(me.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): uvl.data[li].uv = uv
    me.materials.append(mat('M_CDU_Screen'))
    so = bpy.data.objects.new('CKPT_PED_CDU_Screen', me); coll.objects.link(so); so.parent = body; so.matrix_parent_inverse = Matrix.Identity(4)
    so.matrix_basis = T(sx, sy, C['Z_SCR'])
    if reg_dz is not None: so['reg_dz'] = reg_dz
    made.append(so.name)
    return body

def _build(mb, name, coll, W):
    """MB.build + the flat faces kept flat: in Blender 4.1+ Mesh.set_sharp_from_angle (MB.build, sharp=) also clears 'sharp_face', so
    flat-flagged faces came out smooth-shaded - on large flat faces with long triangles that is the shading swirl the v3.6 plate showed"""
    o = mb.build(name, coll, frame=W, sharp=40); me = o.data
    me.polygons.foreach_set('use_smooth', mb.s); me.update(); return o
def _rod(path, y, r, m, n=12):
    """round rod along a polyline in the XZ plane at height y (local mm), rounded ends; closed solid"""
    pts = [Vector((x, y, z)) for x, z in path]; rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)]-pts[max(i-1, 0)]).normalized(); u = Vector((0, 1, 0)); v = d.cross(u).normalized()
        rings.append((p, d, u, v))
    p0, d0, u0, v0 = rings[0]; p1, d1, u1, v1 = rings[-1]
    seq = [(p0-d0*r*0.85, u0, v0, 0.0), (p0-d0*r*0.55, u0, v0, r*0.62), (p0-d0*r*0.2, u0, v0, r*0.93)]
    seq += [(p, u, v, r) for p, d, u, v in rings]
    seq += [(p1+d1*r*0.2, u1, v1, r*0.93), (p1+d1*r*0.55, u1, v1, r*0.62), (p1+d1*r*0.85, u1, v1, 0.0)]
    V, F = [], []; ids = []
    for c, u, v, rr in seq:
        if rr <= 0: ids.append([len(V)]); V.append(tuple(c*mm)); continue
        row = []
        for k in range(n):
            t = 2*math.pi*k/n; q = c+(u*math.cos(t)+v*math.sin(t))*rr; row.append(len(V)); V.append(tuple(q*mm))
        ids.append(row)
    for A, B in zip(ids[:-1], ids[1:]):
        if len(A) == 1: F += [(A[0], B[k], B[(k+1) % n]) for k in range(n)]
        elif len(B) == 1: F += [(A[k], A[(k+1) % n], B[0]) for k in range(n)]
        else: F += [(A[k], A[(k+1) % n], B[(k+1) % n], B[k]) for k in range(n)]
    return V, F, [m]*len(F)
def _shift(vfm, x, y):
    V, F, M = vfm; return [(v[0]+x*mm, v[1]+y*mm, v[2]) for v in V], F, M
def _gap_ring(outer, inner, x, y, z, m='M_PedSlot'):
    """flat dark ring round a key (the gap between the key and its hole in the face), facing +Z; outer / inner loops equal length, CCW"""
    n = len(outer); V = [((px+x)*mm, (py+y)*mm, z*mm) for px, py in outer+inner]
    return V, [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], [m]*n
def _disc(r, x, y, z, m, n=24):
    V = [(x*mm, y*mm, z*mm)]+[((x+r*math.cos(2*math.pi*k/n))*mm, (y+r*math.sin(2*math.pi*k/n))*mm, z*mm) for k in range(n)]
    return V, [(0, 1+k, 1+(k+1) % n) for k in range(n)], [m]*n

# ------------------------------------------------------------------ review mode (run on its own in the open session)
if __name__ == '__main__' and globals().get('CDU4_REVIEW', False):
    def _tree(o): return [o]+[d for c in o.children for d in _tree(c)]
    old = bpy.data.objects.get('CKPT_PED_CDU'); res = {}
    if old is not None and not old.get('cdu_v4'):
        W0 = old.matrix_world.copy(); rdz = old.get('reg_dz'); cl = old.users_collection[0]
        keep = bpy.data.collections.get('_CDU_v3_review') or bpy.data.collections.new('_CDU_v3_review')
        if keep.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(keep)
        for o in _tree(old):
            for c in list(o.users_collection): c.objects.unlink(o)
            keep.objects.link(o); o.name = o.name+'.v3'; o.hide_render = True; o.hide_set(True)
            if o.data is not None and o.data.users == 1: o.data.name = o.data.name+'.v3'
        b = cdu_build(W0, cl, reg_dz=rdz); b['cdu_v4'] = 1
        res = {'built': len(_tree(b)), 'v3_kept': len(keep.objects)}
    elif old is not None:                                                # re-run: replace the v4 review build in place
        W0 = old.matrix_world.copy(); rdz = old.get('reg_dz'); cl = old.users_collection[0]
        for o in reversed(_tree(old)):
            me_ = o.data if o.type == 'MESH' else None; bpy.data.objects.remove(o, do_unlink=True)
            if me_ is not None and me_.users == 0: bpy.data.meshes.remove(me_)
        b = cdu_build(W0, cl, reg_dz=rdz); b['cdu_v4'] = 1
        res = {'rebuilt': len(_tree(b))}
    result = res
