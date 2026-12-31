# fgp_v7.py - GP-300 guidance panel controller v7 ("final pass", v0.87 review, 2026-10-19).
# exec'd by build_glare.py section 4 (GL['fgp_v7'], default on) or by tools/ck/fgp7/_fgp7_build.py (rebuild in place on the live
# frame).  Needs from the caller's namespace: math, Matrix, T, mm, rr_loop, circ, offset, scale_loop, loft, ring_loft, prism, lathe,
# box, fluted, Acc, MB, text_vfm, frame_vfm, rect_vfm, ring_vfm, outline_vfm, part, realize, legend_plate, PARTS, C_GS, and WF =
# frame at the FGP centre on the glareshield face (X right as seen by the pilots, Y up the face, Z out of the face).
#
# Sources (the author 2026-10-19: "our arrows should be a bit bigger and further away from the edge" + "final pass on the panel as a
# whole ... ignore the screws, they're hidden on the real plane" + side photo "how far the buttons and knobs stick out"):
#   * 'cockpit main panel.jpg' (Sony DSC-W380, f 4.25 mm = 2976 px): FGP outer frame rectified by a homography to the panel plane;
#     every control / legend measured in mm on the rectified photo (2 mm grids, review\fgp7).  Knob tops corrected for parallax with
#     the camera pose from the same homography (camera 1.13 m out, 0.13 m below the panel centre): with knob tops 24 mm proud the
#     corrected knob centres fall exactly under their CRS / IAS / HDG / ALT labels (x within 0.5 mm) - the knobs ARE that tall.
#   * frame aspect: the photo frame is 1023.5 x 190.6 px (5.37:1, view 6 deg off the normal); with the panel width kept (390.3 mm,
#     the DU-bezel width check in the same photo agrees to 1 %) the height is 71.3 mm (v6: 67.5).
#   * TMJ AFCS Fig. 6 (GP-300 Guidance Panel Controller): arrow shape / size relative to the AP / YD / CPL buttons, three plates in a
#     frame (its corner screws are hidden behind the glareshield on the aircraft - not modelled).
#   * the author's oblique photo (left seat, low): knobs are long knurled cylinders (~1.7x their diameter), buttons stand ~4 mm proud.
# Layout (local mm, plate face = ZF):
#   housing 390.3 x 71.3, dark 1.3 mm frame; plates L -193.85..-64.7, C -62.1..62.1, R 64.7..193.85, light divider line at +-63.4;
#   side sections identical, content centred on S = -+127.9: knobs at S-46.2 / S / S+46.2 (y +16.0) and S-+46.2 (y -17.0), buttons at
#   S-21.15 / S / S+21.15 (y -6.2 / -19.9); centre: mode buttons x -48.9 / -27.6 / -6.3, y 19.8 / 6.3 / -7.15 / -20.65; pitch slot
#   (21.9, 0.45) 11.25 x 36.9; AP / YD / CPL x 43.45, y 20.6 / 6.6 / -20.1; arrows 3.6 x 7.5 mm, 1.1 mm from the button bezel.
# Applied 2026-10-19 (the author: 'You can apply now, yes make them light'): unlit mode bars light grey (PALETTE M_FGP_Bar, photo), v0.87.
FGP7 = dict(W2=195.15, H2=35.65, PROUD=5.34, FRAME=1.3, PLATE_UP=0.4, DIV=63.4,
            PLATES=[(-193.85, -64.7), (-62.1, 62.1), (64.7, 193.85)], SIDE_C=127.9,
            KNOB_DX=46.2, KNOB_Y=(16.0, -17.0), BTN_DX=21.15, BTN_Y=(-6.2, -19.9),
            MODE_X=(-48.9, -27.6, -6.3), MODE_Y=(19.8, 6.3, -7.15, -20.65), SLOT=(21.9, 0.45), AP_X=43.45, AP_Y=(20.6, 6.6, -20.1),
            KNOB_H=23.0, CONC_H=23.0, RING_H=6.5, R_CRS=7.0, R_HDG=7.6, R_IAS=7.8, R_RING=10.75, R_INNER=7.1,
            BTN=(16.2, 10.1), BTN_AP=(16.5, 10.2), BEZ=1.05, ARROW=(3.6, 7.5), ARROW_GAP=1.1,
            CAP_LBL=3.0, CAP_LEG=3.1, HX_LBL=0.80, HX_LEG=0.95, EMB=0.025)          # EMB: bolder strokes (photo lettering is heavy)
BODY = None
F7 = FGP7; ZF = F7['PROUD']+F7['PLATE_UP']
def fgp_W(x, y, z=ZF): return WF @ T(x, y, z)
fgp = MB(); fa = Acc(WF, fgp)
# ---- housing: dark frame + three plates, light divider line in each plate gap (photo; TMJ Fig. 6 corner screws not modelled)
fa.add(prism(rr_loop(F7['W2'], F7['H2'], 2.6, 3), -1.5, F7['PROUD'], bev=0.6, nb=2, mats=('M_FGP_Bezel',)*3), True)
_hy = F7['H2']-F7['FRAME']
for (x0, x1) in F7['PLATES']:
    cx = (x0+x1)/2.0; hx = (x1-x0)/2.0
    fa.add(prism([(x+cx, y) for x, y in rr_loop(hx, _hy, 2.0, 3)], F7['PROUD']-1.0, ZF, bev=0.5, nb=2, mats=('M_FGP_Body',)*3), True)
for xd in (-F7['DIV'], F7['DIV']):
    fa.add(rect_vfm(xd-0.28, xd+0.28, -_hy+1.0, _hy-1.0, F7['PROUD']+0.03, 'M_FGP_Arrow'))
BODY = 'GS_FGP'
# ---- helpers
def _sid(name): return name.replace('GS_FGP_', '').lower()
def KNOB_ANIM(name): return dict(msfs_node=1, anim_clip='fgp_k_'+_sid(name), anim_kind='RZ', anim_keys=[0.0, 180.0, 360.0])
def PUSH_ANIM(name): return dict(msfs_node=1, anim_clip='fgp_p_'+_sid(name), anim_kind='LZ', anim_keys=[0.0, -0.0006, -0.0012])
def _rot_vfm(VFM, deg):
    V, F, M_ = VFM; a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    return [(x*ca-y*sa, x*sa+y*ca, z) for x, y, z in V], F, M_
def push_text(acc, cap, z, r, k=0.52, cmax=2.8):                     # v7: lettering fills the push face (photo; v6.1 0.45 / 2.6)
    a, b = (cap.split(' ', 1)+[''])[:2]; ch = min(cmax, k*r)
    acc.add(text_vfm(a, ch, 0.0, 0.62*ch+0.15, z, 'M_FGP_LegW', wmax=1.75*r, emb=F7['EMB']))
    if b: acc.add(text_vfm(b, ch, 0.0, -0.62*ch-0.15, z, 'M_FGP_LegW', wmax=1.75*r, emb=F7['EMB']))
PUSH7 = dict(open=0.80, cap=0.78, face=0.72)          # photo: push face ~0.74 of the knob diameter (v6.1: 0.62)
CONC7 = dict(open=0.82, cap=0.80, face=0.76)
def knob_push(name, x, y, R, cap, H):
    """v7: tall knurled knob (photo + the author's side photo: ~1.7 x its diameter), recessed push centre with lettering at the top"""
    W = fgp_W(x, y)
    kb = part(name, W, None, _body=BODY, control=name, part='knob', motion='rotation_euler.z (+ = CCW seen from the pilots)', rest='0',
              **KNOB_ANIM(name))
    kb.add(lathe([(0, 0), (0, 1.05*R), (1.0, 1.05*R), (1.4, 0.98*R), (1.4, 0)], 32, mat='M_OH_Knob'), True)
    out = fluted(R, 30, 0.08, 120); ins_ = circ(PUSH7['open']*R, 120)
    kb.add(ring_loft([(out, 1.2), (scale_loop(out, 0.98), H-0.6), (offset(scale_loop(out, 0.98), -0.6), H), (ins_, H), (ins_, 1.2)],
                     'M_OH_Knob'), True)
    pc = part(name+'_Push', W, name, _body=BODY, control=name, part='push centre', legend=cap, motion='push: location.z -1.2 mm', rest='out (0)',
              **PUSH_ANIM(name))
    rc, rf = PUSH7['cap']*R, PUSH7['face']*R
    pc.add(lathe([(H-7.0, 0), (H-7.0, rc), (H-0.1, rc), (H+0.5, rf), (H+0.7, 0)], 40, mat='M_OH_Knob'), True)
    push_text(pc, cap, H+0.72, rf)
def knob_plain(name, x, y, R, H):
    """v7: IAS / ALT - tall plain knob, fine knurl band at the skirt, flat top with a small round-over (front photo: light top disc)"""
    W = fgp_W(x, y)
    kb = part(name, W, None, _body=BODY, control=name, part='knob', motion='rotation_euler.z (+ = CCW seen from the pilots)', rest='0',
              **KNOB_ANIM(name))
    kb.add(lathe([(0, 0), (0, 1.04*R), (1.0, 1.04*R), (1.4, 0.96*R), (1.4, 0)], 32, mat='M_OH_Knob'), True)
    kb.add(prism(fluted(R, 60, 0.025, 240), 1.2, 4.2, bev=0.0, nb=1, mats=('M_OH_Knob',)*3), True)
    kb.add(lathe([(4.2, 0.0), (4.2, 0.985*R), (H-1.2, 0.975*R), (H-0.4, 0.93*R), (H-0.1, 0.80*R), (H, 0.0)], 48, mat='M_OH_Knob'), True)
def knob_conc(name, x, y, Ro, Ri, cap, ptr_deg, H, HR):
    """v7: concentric DH-MDA / BARO: knurled selector ring HR tall with a white index line at the selected label and a lever tab opposite
       (photo: tab at the lower left while MDA / hPa is selected), tall inner knob, push centre.  Clip keys unchanged (frame 0 = ptr_deg)"""
    W = fgp_W(x, y)
    rg = part(name+'_Ring', W, None, _body=BODY, control=name, part='selector ring', motion='rotation_euler.z (2-position selector)', rest='0',
              msfs_node=1, anim_clip='fgp_r_'+_sid(name), anim_kind='RZ', anim_keys=([0.0, 45.0, 90.0] if 'BARO' in name else [0.0, -45.0, -90.0]))
    o_ = fluted(Ro, 48, 0.06, 192); i_ = circ(Ri+0.4, 192)                 # every ring_loft loop: same point count
    rg.add(ring_loft([(o_, 0.0), (scale_loop(o_, 0.995), HR-0.6), (circ(Ro-0.7, 192), HR), (circ(Ri+1.0, 192), HR), (i_, HR-0.4), (i_, 0.0)],
                     'M_OH_Knob'), True)
    tab = [(-1.7, Ro-0.4), (1.7, Ro-0.4), (1.2, Ro+3.4), (-1.2, Ro+3.4)]          # lever tab, local +Y, turned to ptr_deg+180 below
    rg.add(_rot_vfm(loft([(tab, 0.0), (tab, HR-1.2)], True, True, ('M_OH_Knob',)*3), ptr_deg+90.0))
    rg.add(_rot_vfm(box(-0.42, 0.42, Ro-2.8, Ro-0.5, HR-0.05, HR+0.30, 'M_OH_KnobLine'), ptr_deg-90.0))
    ik = part(name, W, name+'_Ring', _body=BODY, control=name, part='inner knob', motion='rotation_euler.z', rest='0', **KNOB_ANIM(name))
    io = fluted(Ri, 26, 0.08, 104); ii = circ(CONC7['open']*Ri, 104); it = scale_loop(io, 0.98)
    ik.add(ring_loft([(io, HR-0.5), (it, H-0.7), (offset(it, -0.7), H), (ii, H), (ii, HR-0.5)], 'M_OH_Knob'), True)
    pc = part(name+'_Push', W, name, _body=BODY, control=name, part='push centre', legend=cap, motion='push: location.z -1.2 mm', rest='out (0)',
              **PUSH_ANIM(name))
    rc, rf = CONC7['cap']*Ri, CONC7['face']*Ri
    pc.add(lathe([(H-2.0, 0), (H-2.0, rc), (H+0.6, rc), (H+1.1, rf), (H+1.3, 0)], 40, mat='M_OH_Knob'), True)
    push_text(pc, cap, H+1.32, rf)
def fgp_button(name, x, y, txt, bar, w, h, lb):
    """v7: cap w x h, bezel 1.05 mm round it (photo outline 18.3 x 12.2); legend box lb = (w, h, x offset); mode bar 0.75 x 3.5 mm"""
    bm = F7['BEZ']; W = fgp_W(x, y); stat = Acc(W, fgp)
    stat.add(ring_loft([(rr_loop(w/2+bm, h/2+bm, 2.0, 3), -0.6), (rr_loop(w/2+bm, h/2+bm, 2.0, 3), 0.9), (rr_loop(w/2+bm-0.4, h/2+bm-0.4, 1.7, 3), 1.3),
                        (rr_loop(w/2+0.3, h/2+0.3, 1.7, 3), 1.3), (rr_loop(w/2+0.3, h/2+0.3, 1.7, 3), -0.6)], 'M_FGP_Bezel'))
    stat.add(loft([(rr_loop(w/2+0.3, h/2+0.3, 1.7, 3), -0.4), (rr_loop(w/2+0.3, h/2+0.3, 1.7, 3), -0.2)], True, True, ('M_OH_Back',)*3))
    cap = part(name, W, None, _body=BODY, control=name, part='button', legend=txt, motion='push: location.z -1.5 mm', rest='out (0)',
               msfs_node=1, anim_clip='fgp_b_'+_sid(name), anim_kind='LZ', anim_keys=[0.0, -0.00075, -0.0015])
    cap.add(prism(rr_loop(w/2, h/2, 1.6, 3), -2.5, 3.4, bev=0.5, nb=2, mats=('M_FGP_Btn',)*3), True)
    lg = part(name+'_Leg', W, name, _body=BODY, control=name, part='legend', legend=txt, colour='W', motion='rides with its button', rest='-')
    bw, bh, bx = lb; zl = 3.45
    lg.add(frame_vfm(bx, 0.0, bw, bh, 0.55, zl, 'M_FGP_LegW'))
    if txt == 'BRG O': lg.add(ring_vfm(bx, 0.0, 2.0, 1.25, zl, 'M_FGP_LegW'))
    elif txt == 'BRG <>': lg.add(outline_vfm([(bx+2.75, 0.0), (bx, 2.5), (bx-2.75, 0.0), (bx, -2.5)], 0.6, zl, 'M_FGP_LegW'))
    else: lg.add(text_vfm(txt, F7['CAP_LEG'], bx, 0.0, zl, 'M_FGP_LegW', wmax=bw-1.8, hx=F7['HX_LEG'], emb=F7['EMB']))
    if bar:
        Wb = W @ T(-5.15, 0, 0)
        br = part(name+'_Bar', Wb, name, _body=BODY, control=name, part='mode bar', legend='active-mode bar', colour='G', motion='rides with its button', rest='-')
        legend_plate(br, 0.38, 0, -1.75, 1.75, 3.35, 3.48, 'M_FGP_Bar', r=0.2)
        bl = part(name+'_BarLit', Wb, name, _body=BODY, control=name, part='mode bar lit twin', colour='G', msfs_node=1,
                  motion='visibility (ApLogic L:DO328_FGP_LT_<mode>)', rest='-')
        legend_plate(bl, 0.40, 0, -1.8, 1.8, 3.50, 3.60, 'M_OH_LitG', r=0.2)
# ---- side sections (identical units; IAS on the left, ALT on the right)
S_ = F7['SIDE_C']; KD = F7['KNOB_DX']; KY0, KY1 = F7['KNOB_Y']; BD = F7['BTN_DX']; BY0, BY1 = F7['BTN_Y']
for sd, S, mid in (('L', -S_, 'IAS'), ('R', S_, 'ALT')):
    knob_push('GS_FGP_CRS_'+sd, S-KD, KY0, F7['R_CRS'], 'PUSH DIR', F7['KNOB_H'])
    knob_plain('GS_FGP_'+mid, S, KY0, F7['R_IAS'], F7['KNOB_H'])
    knob_push('GS_FGP_HDG_'+sd, S+KD, KY0, F7['R_HDG'], 'PUSH SYNC', F7['KNOB_H'])
    knob_conc('GS_FGP_DH_'+sd, S-KD, KY1, F7['R_RING'], F7['R_INNER'], 'PUSH PRE', 135, F7['CONC_H'], F7['RING_H'])
    knob_conc('GS_FGP_BARO_'+sd, S+KD, KY1, F7['R_RING'], F7['R_INNER'], 'PUSH STD', 45, F7['CONC_H'], F7['RING_H'])
    w, h = F7['BTN']
    for nm, dx, yy, txt in (('FMT', -BD, BY0, 'FMT'), ('VL', -BD, BY1, 'V/L'), ('BRG1', 0.0, BY0, 'BRG O'), ('MLS', 0.0, BY1, 'MLS'),
                            ('BRG2', BD, BY0, 'BRG <>'), ('FMS', BD, BY1, 'FMS')):
        fgp_button('GS_FGP_%s_%s' % (nm, sd), S+dx, yy, txt, False, w, h, (13.0, 6.75, 0.0))
# ---- centre section: mode selector, pitch wheel, AP / YD / CPL with coupling arrows
w, h = F7['BTN']
MX = F7['MODE_X']; MY = F7['MODE_Y']
for nm, ci, ri in (('HDG', 0, 0), ('NAV', 0, 1), ('APP', 0, 2), ('BC', 0, 3), ('BANK', 1, 0), ('STBY', 1, 1),
                   ('FLCH', 2, 0), ('VS', 2, 1), ('ALTSEL', 2, 2), ('VNAV', 2, 3)):
    fgp_button('GS_FGP_'+nm, MX[ci], MY[ri], 'ALT' if nm == 'ALTSEL' else nm, True, w, h, (9.25, 6.75, 1.85))
wa, ha = F7['BTN_AP']; AX = F7['AP_X']
for nm, yy in zip(('AP', 'YD', 'CPL'), F7['AP_Y']):
    fgp_button('GS_FGP_'+nm, AX, yy, nm, False, wa, ha, (13.5, 6.6, 0.0))
    aw, ah = F7['ARROW']; xb = wa/2+F7['BEZ']+F7['ARROW_GAP']          # arrow base 1.1 mm outside the bezel
    for side, sx in (('L', -1), ('R', 1)):
        W = fgp_W(AX+sx*(xb+aw/3.0), yy)                                # origin on the triangle's centroid
        tri = [(sx*2.0*aw/3.0, 0.0), (-sx*aw/3.0, ah/2.0), (-sx*aw/3.0, -ah/2.0)]
        if sx < 0: tri = tri[::-1]
        a_ = part('GS_FGP_%s_Arrow%s' % (nm, side), W, None, _body=BODY, control='GS_FGP_'+nm, part='coupling arrow', colour='Y', motion='-', rest='-')
        a_.add(loft([(tri, -0.3), (tri, 0.35)], True, True, ('M_FGP_Arrow',)*3))
        al = part('GS_FGP_%s_Arrow%s_Lit' % (nm, side), W, None, _body=BODY, control='GS_FGP_'+nm, part='coupling arrow lit twin', colour='Y',
                  msfs_node=1, motion='visibility (ApLogic L:DO328_FGP_LT_<AP|YD|CPL>)', rest='-')
        al.add(loft([(tri, 0.37), (tri, 0.47)], True, True, ('M_OH_LitY',)*3))
# pitch wheel: slot 11.25 x 36.9 mm (opening 10 x 35.5), knurled wheel turning about local X
Ws = fgp_W(*F7['SLOT']); sa_ = Acc(Ws, fgp)
sa_.add(ring_loft([(rr_loop(5.62, 18.45, 1.8, 3), -0.5), (rr_loop(5.62, 18.45, 1.8, 3), 1.0), (rr_loop(5.25, 18.1, 1.4, 3), 1.4),
                   (rr_loop(5.0, 17.75, 1.0, 3), 1.4), (rr_loop(5.0, 17.75, 1.0, 3), -0.5)], 'M_FGP_Bezel'))
sa_.add(loft([(rr_loop(5.0, 17.75, 1.0, 3), -3.0), (rr_loop(5.0, 17.75, 1.0, 3), -2.6)], True, True, ('M_OH_Back',)*3))
RW = 28.0; Ww = Ws @ T(0, 0, 5.2-RW)
wh = part('GS_FGP_PITCH_WHEEL', Ww, None, _body=BODY, control='GS_FGP_PITCH_WHEEL', part='pitch wheel',
          motion='rotation_euler.x (about the FGP local X; NOSE DN / NOSE UP)', rest='0',
          msfs_node=1, anim_clip='fgp_pitch', anim_kind='RX', anim_keys=[0.0, 180.0, 360.0])
Acc(Ww @ Matrix.Rotation(math.radians(90), 4, 'Y'), PARTS[-1].acc.mb).add(prism(fluted(RW, 56, 0.035, 224), -4.2, 4.2, bev=0.5, nb=1, mats=('M_OH_Knob',)*3, bev0=0.5), True)
# ---- panel lettering (white paint), measured on the rectified photo; condensed bold (photo glyph widths ~0.8 of Arial Bold)
ZP = ZF+0.05; pa_ = Acc(WF, fgp)
def plab(txt, x, y, cap=None, wmax=None):
    pa_.add(text_vfm(txt, cap or F7['CAP_LBL'], x, y, ZP, 'M_FGP_Paint', wmax=wmax, hx=F7['HX_LBL'], emb=F7['EMB']))
def pline(x0, x1, y, t=0.6): pa_.add(rect_vfm(min(x0, x1), max(x0, x1), y-t/2, y+t/2, ZP, 'M_FGP_Paint'))
for S, mid in ((-S_, 'IAS'), (S_, 'ALT')):
    plab('CRS', S-45.9, 28.1); plab(mid, S+0.1, 28.3); plab('HDG', S+46.1, 28.3)
    plab('PFD', S-21.25, 3.6); pline(S-29.4, S-26.0, 3.5); pline(S-16.1, S-12.9, 3.5)
    plab('BRG', S+10.7, 3.6); pline(S-8.4, S+5.75, 3.5); pline(S+15.5, S+29.5, 3.5)
    plab('DH', S-54.15, -5.6, 2.8); plab('MDA', S-36.8, -5.6, 2.8)
    plab('BARO', S+46.1, -0.15); plab('IN', S+38.45, -5.25, 2.8); plab('hPa', S+54.75, -5.0, 2.8)
plab('NOSE', 21.8, 27.1, 2.8); plab('DN', 21.8, 22.75, 2.8); plab('NOSE', 21.8, -22.75, 2.8); plab('UP', 21.8, -27.4, 2.8)
pa_.add(text_vfm('Honeywell', 2.0, S_+54.2, -29.1, ZP, 'M_FGP_Paint', wmax=14.8))
fgp_ob = realize('GS_FGP', fgp, WF, C_GS)
fgp_ob["detail"] = ("Flight guidance panel GP-300 v7 (final pass, photo-rectified layout): housing %.1f x %.1f mm with a dark frame and three "
                    "plates, %.1f mm proud; tall knurled CRS / HDG / IAS / ALT knobs (%.0f mm), concentric DH-MDA / BARO with lever-tab selector "
                    "rings, FMT V/L BRG MLS FMS, HDG BANK FLCH NAV STBY VS APP ALT BC VNAV with mode bars, AP / YD / CPL with 3.6 x 7.5 mm "
                    "coupling arrows, pitch wheel; panel lettering per 'cockpit main panel.jpg'" % (2*F7['W2'], 2*F7['H2'], ZF, F7['KNOB_H']))
PARTS = [p for p in PARTS if p.props.get('_body') != 'GS_FGP']
