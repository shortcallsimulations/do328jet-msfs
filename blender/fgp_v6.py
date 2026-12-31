# fgp_v6.py - GP-300 guidance panel as built by build_glare.py v6.x section 4 (colour-handout layout), kept for reference /
# rollback: build_glare.py execs it instead of fgp_v7.py when mainpanel_geom GLARE['fgp_v7'] is False.  Moved out unchanged 2026-10-19.
BODY = None
FGP_SEC = [(882, 1071), (1073, 1262), (1264, 1452)]; FGP_Y = (369, 464); FGP_PROUD = 6.0*K
uC, zC = h2uz((882+1452)/2, (FGP_Y[0]+FGP_Y[1])/2); WF = gframe(uC, zC)
def fl(x, y): return ((x-HX0)/HPX*1000-(uC*-1000), (HY0-y)/HPX*1000*1.035-(zC-FGP_Z)*1000)   # handout px -> FGP-local mm
fgp = MB(); fa = Acc(WF, fgp)
for (x0, x1) in FGP_SEC:
    cx, cy = fl((x0+x1)/2, (FGP_Y[0]+FGP_Y[1])/2); hx = (x1-x0)/HPX*500-0.6; hy = (FGP_Y[1]-FGP_Y[0])/HPX*500*1.035
    lp = [(x+cx, y+cy) for x, y in rr_loop(hx, hy, 2.0, 3)]
    fa.add(prism(lp, -1.5, FGP_PROUD, bev=1.0, nb=2, mats=('M_FGP_Body',)*3), True)
def fgp_W(x, y, z=FGP_PROUD): lx, ly = fl(x, y); return WF @ T(lx, ly, z)
BODY = 'GS_FGP'
def push_text(acc, cap, z, r, k=0.30, cmax=1.25):
    """v5: two-line white lettering on a knob's push centre ('PUSH DIR' -> PUSH / DIR), photo.  v6.1: k / cmax (cap height = k x face
    radius, at most cmax mm; v6.1) - the larger push centres carry lettering that fills the face, as on the UHQ / front photos"""
    a, b = (cap.split(' ', 1)+[''])[:2]; ch = min(cmax, k*r)
    acc.add(text_vfm(a, ch, 0.0, 0.62*ch+0.15, z, 'M_FGP_LegW', wmax=1.75*r))
    if b: acc.add(text_vfm(b, ch, 0.0, -0.62*ch-0.15, z, 'M_FGP_LegW', wmax=1.75*r))
# v6.1 (texture plan item E, the author 2026-10-11): push centres and their lettering were far too small.  UHQ photo zoom (knob diameters
# match the model): CRS / HDG push face ~0.69 of the knob diameter, lettering cap ~0.28 R; DH / BARO push face ~0.77 of the inner
# knob radius, cap ~0.29 Ri.  Was: push cap 0.56 R / face 0.45 R / opening 0.60 R, conc cap 0.55 Ri / face 0.42 Ri / opening 0.62 Ri,
# cap height min(1.25 mm, 0.30 x face radius)
PUSH_K = dict(open=0.72, cap=0.70, face=0.62, k=0.45, cmax=2.6)
CONC_K = dict(open=0.82, cap=0.80, face=0.74, k=0.40, cmax=2.6)
def _sid(name): return name.replace('GS_FGP_', '').lower()
def KNOB_ANIM(name): return dict(msfs_node=1, anim_clip='fgp_k_'+_sid(name), anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])     # v5.4
def PUSH_ANIM(name): return dict(msfs_node=1, anim_clip='fgp_p_'+_sid(name), anim_kind='LZ', anim_keys=[0.0, -0.0006, -0.0012])
def knob_push(name, x, y, R, cap='PUSH'):
    W = fgp_W(x, y)
    kb = part(name, W, None, _body=BODY, control=name, part='knob', motion='rotation_euler.z (+ = CCW seen from the pilots)', rest='0',
              **KNOB_ANIM(name))
    kb.add(lathe([(0, 0), (0, 1.05*R), (1.0, 1.05*R), (1.4, 0.98*R), (1.4, 0)], 32, mat='M_OH_Knob'), True)
    out = fluted(R, 30, 0.08, 120); ins_ = circ(PUSH_K['open']*R, 120)                 # v6.1: wider opening for the larger push centre
    kb.add(ring_loft([(out, 1.2), (scale_loop(out, 0.98), 10.4), (offset(scale_loop(out, 0.98), -0.6), 11.0), (ins_, 11.0), (ins_, 1.2)], 'M_OH_Knob'), True)
    pc = part(name+'_Push', W, name, _body=BODY, control=name, part='push centre', legend=cap, motion='push: location.z -1.2 mm', rest='out (0)',
              **PUSH_ANIM(name))
    rc, rf = PUSH_K['cap']*R, PUSH_K['face']*R
    pc.add(lathe([(4.0, 0), (4.0, rc), (10.9, rc), (11.5, rf), (11.7, 0)], 40, mat='M_OH_Knob'), True)    # v5: black cap (photo); v6.1 larger
    push_text(pc, cap, 11.72, rf, PUSH_K['k'], PUSH_K['cmax'])
def knob_plain(name, x, y, R):
    W = fgp_W(x, y)
    kb = part(name, W, None, _body=BODY, control=name, part='knob', motion='rotation_euler.z (+ = CCW seen from the pilots)', rest='0',
              **KNOB_ANIM(name))
    kb.add(lathe([(0, 0), (0, 1.04*R), (1.0, 1.04*R), (1.4, 0.96*R), (1.4, 0)], 32, mat='M_OH_Knob'), True)
    # v5: IAS / ALT = plain smooth knob with a shallow dome and a fine knurl band at the skirt (photo 'cockpit main panel')
    kb.add(prism(fluted(R, 60, 0.025, 240), 1.2, 4.2, bev=0.0, nb=1, mats=('M_OH_Knob',)*3), True)
    kb.add(lathe([(4.2, 0.0), (4.2, 0.985*R), (11.8, 0.97*R), (12.8, 0.90*R), (13.4, 0.70*R), (13.7, 0.0)], 48, mat='M_OH_Knob'), True)
def knob_conc(name, x, y, Ro, Ri, cap, ptr_deg):
    W = fgp_W(x, y)
    # v5.4: pointer built on hPa (BARO, 45 deg) / DH (DH-MDA, 135 deg); frame 100 = IN (+90 deg) / MDA (-90 deg) - label angles 133 / 45 deg
    rg = part(name+'_Ring', W, None, _body=BODY, control=name, part='selector ring', motion='rotation_euler.z (2-position selector)', rest='0',
              msfs_node=1, anim_clip='fgp_r_'+_sid(name), anim_kind='RZ', anim_keys=([0.0, 45.0, 90.0] if 'BARO' in name else [0.0, -45.0, -90.0]))
    o_ = circ(Ro, 64); i_ = circ(Ri+0.4, 64)
    rg.add(ring_loft([(o_, 0.0), (o_, 4.6), (circ(Ro-0.6, 64), 5.2), (circ(Ri+1.0, 64), 5.2), (i_, 4.8), (i_, 0.0)], 'M_OH_Knob'), True)
    a = math.radians(ptr_deg); ca, sa = math.cos(a), math.sin(a)
    tab = [(ca*(Ro-0.2)-sa*1.6, sa*(Ro-0.2)+ca*1.6), (ca*(Ro-0.2)+sa*1.6, sa*(Ro-0.2)-ca*1.6), (ca*(Ro+2.6), sa*(Ro+2.6))]
    if (tab[1][0]-tab[0][0])*(tab[2][1]-tab[0][1])-(tab[1][1]-tab[0][1])*(tab[2][0]-tab[0][0]) < 0: tab = tab[::-1]
    rg.add(loft([(tab, 0.0), (tab, 4.0)], True, True, ('M_OH_Knob',)*3))
    rg.add(_rot_box(-0.45, 0.45, Ro-2.6, Ro+1.2, 4.9, 5.35, 'M_OH_KnobLine', ptr_deg-90))
    ik = part(name, W, name+'_Ring', _body=BODY, control=name, part='inner knob', motion='rotation_euler.z', rest='0', **KNOB_ANIM(name))
    io = fluted(Ri, 26, 0.08, 104); ii = circ(CONC_K['open']*Ri, 104); it = scale_loop(io, 0.98)    # v6.1: wider opening
    ik.add(ring_loft([(io, 4.0), (it, 14.3), (offset(it, -0.7), 15.0), (ii, 15.0), (ii, 4.0)], 'M_OH_Knob'), True)
    pc = part(name+'_Push', W, name, _body=BODY, control=name, part='push centre', legend=cap, motion='push: location.z -1.2 mm', rest='out (0)',
              **PUSH_ANIM(name))
    rc, rf = CONC_K['cap']*Ri, CONC_K['face']*Ri
    pc.add(lathe([(13.0, 0), (13.0, rc), (15.6, rc), (16.1, rf), (16.3, 0)], 40, mat='M_OH_Knob'), True)
    push_text(pc, cap, 16.32, rf, CONC_K['k'], CONC_K['cmax'])
def _rot_box(x0, x1, y0, y1, z0, z1, m, deg):
    V, F, M_ = box(x0, x1, y0, y1, z0, z1, m); a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    return [(x*ca-y*sa, x*sa+y*ca, z) for x, y, z in V], F, M_
def fgp_button(name, x, y, txt, bar=False, w=18.6, h=11.2):
    W = fgp_W(x, y); stat = Acc(W, fgp)
    stat.add(ring_loft([(rr_loop(w/2+1.6, h/2+1.6, 2.4, 3), -0.6), (rr_loop(w/2+1.6, h/2+1.6, 2.4, 3), 0.9), (rr_loop(w/2+1.1, h/2+1.1, 1.9, 3), 1.3),
                        (rr_loop(w/2+0.4, h/2+0.4, 1.9, 3), 1.3), (rr_loop(w/2+0.4, h/2+0.4, 1.9, 3), -0.6)], 'M_FGP_Bezel'))
    stat.add(loft([(rr_loop(w/2+0.4, h/2+0.4, 1.9, 3), -0.4), (rr_loop(w/2+0.4, h/2+0.4, 1.9, 3), -0.2)], True, True, ('M_OH_Back',)*3))
    cap = part(name, W, None, _body=BODY, control=name, part='button', legend=txt, motion='push: location.z -1.5 mm', rest='out (0)',
               msfs_node=1, anim_clip='fgp_b_'+_sid(name), anim_kind='LZ', anim_keys=[0.0, -0.00075, -0.0015])     # v5.4
    cap.add(prism(rr_loop(w/2, h/2, 1.8, 3), -2.5, 3.4, bev=0.5, nb=2, mats=('M_FGP_Btn',)*3), True)
    lg = part(name+'_Leg', W, name, _body=BODY, control=name, part='legend', legend=txt, colour='W', motion='rides with its button', rest='-')
    # v5 (photo 'cockpit main panel'): white outline box round the legend, mode buttons with the box right of the mode bar
    bw, bh = (0.58*w, 0.60*h) if bar else (0.66*w, 0.60*h); bx = 0.12*w if bar else 0.0; zl = 3.45; ft = 0.42
    lg.add(frame_vfm(bx, 0.0, bw, bh, ft, zl, 'M_FGP_LegW'))
    if txt == 'BRG O': lg.add(ring_vfm(bx, 0.0, 1.75, 1.25, zl, 'M_FGP_LegW'))
    elif txt == 'BRG <>': lg.add(outline_vfm([(bx+2.3, 0.0), (bx, 2.3*0.92), (bx-2.3, 0.0), (bx, -2.3*0.92)], 0.5, zl, 'M_FGP_LegW'))
    else: lg.add(text_vfm(txt, min(2.5, 0.27*h), bx, 0.0, zl, 'M_FGP_LegW', wmax=bw-2.0))
    if bar:
        Wb = W @ T(-(w/2-2.0), 0, 0)
        br = part(name+'_Bar', Wb, name, _body=BODY, control=name, part='mode bar', legend='active-mode bar', colour='G', motion='rides with its button', rest='-')
        legend_plate(br, 0.6, 0, -h*0.30, h*0.30, 3.35, 3.48, 'M_FGP_Bar', r=0.2)
        bl = part(name+'_BarLit', Wb, name, _body=BODY, control=name, part='mode bar lit twin', colour='G', msfs_node=1,
                  motion='visibility (ApLogic L:DO328_FGP_LT_<mode>)', rest='-')                                        # v5.4
        legend_plate(bl, 0.62, 0, -h*0.31, h*0.31, 3.50, 3.60, 'M_OH_LitG', r=0.2)
FGP_KNOBS = [('CRS_L', 'push', 911.4, 389.8, 7.4*SC, 'PUSH DIR'), ('IAS', 'plain', 981.9, 390.8, 8.5*SC, ''), ('HDG_L', 'push', 1048.0, 389.8, 7.8*SC, 'PUSH SYNC'),
             ('CRS_R', 'push', 1293.0, 389.8, 7.4*SC, 'PUSH DIR'), ('ALT', 'plain', 1363.5, 391.3, 8.5*SC, ''), ('HDG_R', 'push', 1429.7, 389.8, 7.8*SC, 'PUSH SYNC')]
for nm, kd, x, y, R, cp in FGP_KNOBS:
    if kd == 'push': knob_push('GS_FGP_'+nm, x, y, R, cp)
    else: knob_plain('GS_FGP_'+nm, x, y, R)
for nm, x, y, cp, pd in (('DH_L', 910.0, 434.8, 'PUSH PRE', 135), ('BARO_L', 1048.0, 434.8, 'PUSH STD', 45),
                         ('DH_R', 1294.5, 434.8, 'PUSH PRE', 135), ('BARO_R', 1429.7, 434.8, 'PUSH STD', 45)):
    knob_conc('GS_FGP_'+nm, x, y, 12.4*SC, 7.4*SC, cp, pd)
BTN = [('FMT_L', 950, 424, 'FMT', False), ('VL_L', 950, 441, 'V/L', False), ('BRG1_L', 983, 424, 'BRG O', False), ('MLS_L', 983, 441, 'MLS', False),
       ('BRG2_L', 1015, 424, 'BRG <>', False), ('FMS_L', 1015, 441, 'FMS', False),
       ('HDG', 1101, 387, 'HDG', True), ('NAV', 1101, 405, 'NAV', True), ('APP', 1101, 422.5, 'APP', True), ('BC', 1101, 441.5, 'BC', True),
       ('BANK', 1131, 387, 'BANK', True), ('STBY', 1131, 405, 'STBY', True), ('FLCH', 1161, 387, 'FLCH', True), ('VS', 1161, 405, 'VS', True),
       ('ALTSEL', 1161, 422.5, 'ALT', True), ('VNAV', 1161, 441.5, 'VNAV', True), ('AP', 1240, 386.5, 'AP', False), ('YD', 1240, 404.5, 'YD', False),
       ('CPL', 1240, 441.5, 'CPL', False),
       ('FMT_R', 1332, 424, 'FMT', False), ('VL_R', 1332, 441, 'V/L', False), ('BRG1_R', 1364, 424, 'BRG O', False), ('MLS_R', 1364, 441, 'MLS', False),
       ('BRG2_R', 1397, 424, 'BRG <>', False), ('FMS_R', 1397, 441, 'FMS', False)]
for nm, x, y, txt, bar in BTN:
    fgp_button('GS_FGP_'+nm, x, y, txt, bar, w=(19.4 if 1080 < x < 1260 else 18.6)*SC, h=(11.4 if 1080 < x < 1260 else 11.0)*SC)
# AP / YD / CPL side arrows (yellow triangles, handout) - lamp nodes on the body
for nm, y in (('AP', 386.5), ('YD', 404.5), ('CPL', 441.5)):
    for side, sx in (('L', -1), ('R', 1)):
        W = fgp_W(1240+sx*20.5, y)
        tri = [(sx*1.9, 0.0), (-sx*1.0, 2.2), (-sx*1.0, -2.2)]
        if sx < 0: tri = tri[::-1]
        a_ = part('GS_FGP_%s_Arrow%s' % (nm, side), W, None, _body=BODY, control='GS_FGP_'+nm, part='coupling arrow', colour='Y', motion='-', rest='-')
        a_.add(loft([(tri, -0.3), (tri, 0.35)], True, True, ('M_FGP_Arrow',)*3))
        al = part('GS_FGP_%s_Arrow%s_Lit' % (nm, side), W, None, _body=BODY, control='GS_FGP_'+nm, part='coupling arrow lit twin', colour='Y',
                  msfs_node=1, motion='visibility (ApLogic L:DO328_FGP_LT_<AP|YD|CPL>)', rest='-')                             # v5.4
        al.add(loft([(tri, 0.37), (tri, 0.47)], True, True, ('M_OH_LitY',)*3))
# pitch wheel (NOSE DN / NOSE UP): slot in the centre section, knurled wheel turning about local X
Ws = fgp_W(1209, 413.5); sa_ = Acc(Ws, fgp)
sa_.add(ring_loft([(rr_loop(6.0, 22.6, 1.8, 3), -0.5), (rr_loop(6.0, 22.6, 1.8, 3), 1.2), (rr_loop(5.5, 22.1, 1.4, 3), 1.6),
                   (rr_loop(4.1, 20.7, 1.0, 3), 1.6), (rr_loop(4.1, 20.7, 1.0, 3), -0.5)], 'M_FGP_Bezel'))
sa_.add(loft([(rr_loop(4.1, 20.7, 1.0, 3), -3.0), (rr_loop(4.1, 20.7, 1.0, 3), -2.6)], True, True, ('M_OH_Back',)*3))
# v5.2 (the author, v0.21 bug report: 'NOSE DN and UP scroll wheel is too small for its housing'): R 25.6 -> 30 mm, 6.2 -> 7.4 mm wide,
# 4.0 mm proud of the bezel - the exposed arc now spans 30 mm of the 41 mm slot at the face (was 22 mm), 60 flutes
RW = 30.0; Ww = Ws @ T(0, 0, 5.6-RW)
wh = part('GS_FGP_PITCH_WHEEL', Ww, None, _body=BODY, control='GS_FGP_PITCH_WHEEL', part='pitch wheel',
          motion='rotation_euler.x (about the FGP local X; NOSE DN / NOSE UP)', rest='0',
          msfs_node=1, anim_clip='fgp_pitch', anim_kind='RX', anim_keys=[0.0, 180.0, 360.0])     # v5.4: + = front rim moves down (NOSE UP)
Acc(Ww @ Matrix.Rotation(math.radians(90), 4, 'Y'), PARTS[-1].acc.mb).add(prism(fluted(RW, 60, 0.03, 240), -3.7, 3.7, bev=0.5, nb=1, mats=('M_OH_Knob',)*3, bev0=0.5), True)
# v5: panel lettering (white paint), handout positions (ch-02 px, measured on the white glyph clusters) + photo ('cockpit main panel')
ZP = FGP_PROUD+0.05; pa_ = Acc(WF, fgp)
def plab(txt, x, y, cap):
    lx, ly = fl(x, y); pa_.add(text_vfm(txt, cap, lx, ly, ZP, 'M_FGP_Paint'))
def pline(x0, x1, y):
    (a, b), (c, _) = fl(x0, y), fl(x1, y); pa_.add(rect_vfm(min(a, c), max(a, c), b-0.22, b+0.22, ZP, 'M_FGP_Paint'))
for dx_, crs_, mid_, mtx_ in ((0.0, 911.0, 981.5, 'IAS'), (381.5, 1292.0, 1360.0, 'ALT')):
    plab('CRS', crs_, 373.5, 2.3); plab(mtx_, mid_, 373.5, 2.3); plab('HDG', 1048.0+dx_, 373.5, 2.3)
    plab('PFD', 949.5+dx_, 410.0, 2.0); pline(937+dx_, 942.5+dx_, 411.5); pline(956.5+dx_, 963+dx_, 411.5)
    plab('BRG', 998.5+dx_, 410.0, 2.0); pline(972+dx_, 991+dx_, 411.5); pline(1006+dx_, 1027+dx_, 411.5)
    plab('DH', 894.5+dx_, 417.5, 2.0); plab('MDA', 928.5+dx_, 418.0, 2.0)
    plab('BARO', 1049.5+dx_, 413.0, 2.0); plab('IN', 1033.0+dx_, 418.5, 2.0); plab('hPa', 1064.0+dx_, 419.0, 2.0)
plab('NOSE', 1204.5, 371.0, 2.0); plab('DN', 1204.5, 378.3, 2.0); plab('NOSE', 1204.5, 449.8, 2.0); plab('UP', 1204.5, 457.0, 2.0)
plab('Honeywell', 1428.0, 458.5, 1.6)
fgp_ob = realize('GS_FGP', fgp, WF, C_GS)
fgp_ob["detail"] = ("Flight guidance panel, 3 sections %.0f x %.0f mm each, %.0f mm proud; every knob / button at its colour-handout "
                    "position (ch-02 1295 px/m): CRS / IAS / HDG, DH-MDA and BARO concentric with selector rings and push centres, "
                    "PFD FMT / V/L, BRG / MLS / FMS, HDG BANK FLCH NAV STBY VS APP ALT BC VNAV with mode bars, AP / YD / CPL with "
                    "coupling arrows, pitch wheel" % ((FGP_SEC[0][1]-FGP_SEC[0][0])/HPX*1000, (FGP_Y[1]-FGP_Y[0])/HPX*1000, FGP_PROUD))
PARTS = [p for p in PARTS if p.props.get('_body') != 'GS_FGP']
