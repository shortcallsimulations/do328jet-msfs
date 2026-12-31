# DO328JET - overhead controls wired to the aircraft systems (systems pass 1, 2026-10-07).  Pure Python, no bpy.
# Single source for:  build_overhead.py  (legend artwork, lit legend twins, click boxes, animation props on the parts)
#                     msfs/make_cfg.py   (model behaviours: push / lever / guard animations, MouseRects, lamp visibility)
# Node names = Blender object names = glTF node names:  OH_<PANEL>_<CONTROL><suffix>.
# L:vars: L:DO328_OH_<CONTROL> (control position, written by the click spots, read by the systems host) and
#         L:DO328_LT_<CONTROL>_<WORD> (lamp, written by the systems host incl. lamp power / lamp test) - sys/ts/src/shared/LVars.ts.
SYS_PANELS = ('ELEC', 'APU', 'ICEFUEL', 'FIRE', 'CALLS', 'PRESS', 'PEDFLOOD', 'CVR', 'OXYECS', 'LDIM', 'ENGLT', 'RDIM', 'CB')   # v3: all live
FB = 'flowbar'
LEG_COL = {'FAIL': 'A', 'ICE': 'A', 'LOOP': 'A', 'ALT BRK': 'A', 'NOT ARM': 'A', 'AVAIL': 'G', 'READY': 'G', 'SQUIB': 'G', 'HIGH': 'B'}
BOXED = {'OFF', 'ON', 'MAN', 'HIGH', 'EXT'}           # lower legends drawn in an outline box (colour handout)
PUSH_MM = 1.8                                          # switch-light cap travel (build_overhead.py: push = location.z -1.8 mm)
TIP = {'NONESS_1': 'NON-ESS 1', 'NONESS_2': 'NON-ESS 2', 'DC_TIE': 'DC BUS TIE', 'GEN_LH': 'GEN LH', 'BAT_1': 'BAT 1',
       'EXT_DC': 'EXT DC POWER', 'GEN_APU': 'APU GEN', 'BAT_2': 'BAT 2', 'GEN_RH': 'GEN RH', 'ALT_LH': 'ALT LH', 'ALT_RH': 'ALT RH',
       'AC_TIE': 'AC BUS TIE', 'EXT_AC': 'EXT AC POWER', 'INV_1': 'INV 1', 'INV_2': 'INV 2', 'TRU': 'TRU (guarded)',
       'APU_MASTER': 'APU MASTER', 'APU_START': 'APU START', 'APU_STOP': 'APU STOP',
       'DETECTOR_TEST': 'ICE DETECTOR TEST', 'ENG_AI_LH': 'ENGINE ANTI-ICE LH', 'ENG_AI_RH': 'ENGINE ANTI-ICE RH',
       'WSHLD_1': 'WINDSHIELD HEAT 1', 'WSHLD_2': 'WINDSHIELD HEAT 2', 'AIRFOIL_LH': 'AIRFOIL DE-ICE BLEED LH',
       'AIRFOIL_RH': 'AIRFOIL DE-ICE BLEED RH', 'PROBES_1': 'PROBE HEAT 1', 'PROBES_2': 'PROBE HEAT 2', 'PROBES_STBY': 'PROBE HEAT STBY',
       'DEICE_CYCLE': 'DE-ICE CYCLE (S / OFF / F)', 'DEICE_SINGLE': 'DE-ICE SINGLE CYCLE', 'HORN_LH': 'HORN HEAT LH', 'HORN_RH': 'HORN HEAT RH',
       'FUEL_XFEED_SEL': 'FUEL X-FEED (LH / OFF / RH)', 'FUEL_AUTO_LH': 'FUEL PUMP AUTO LH', 'FUEL_AUTO_RH': 'FUEL PUMP AUTO RH',
       'ELPMP_LH': 'ELECTRIC FUEL PUMP LH', 'ELPMP_RH': 'ELECTRIC FUEL PUMP RH', 'JETPMP_LH': 'JET PUMP LH', 'JETPMP_RH': 'JET PUMP RH',
       'HYD_SYS_A': 'HYD SYSTEM A', 'HYD_SYS_B': 'HYD SYSTEM B', 'HYD_ALT_BRK': 'ALTERNATE BRAKES (BRK COV)',
       'HYD_STBY': 'HYD STBY PUMP (OFF / AUTO / CONT)',
       # v3 (overhead completion)
       'FIRE_LH': 'ENG LH FIRE', 'FIRE_APU': 'APU FIRE', 'FIRE_CARGO': 'CARGO FIRE', 'FIRE_RH': 'ENG RH FIRE',
       'TEST_LH': 'FIRE TEST LH (FIRE SQUIB / FAIL AGN)', 'TEST_APU': 'FIRE TEST APU (FIRE SQUIB / FAIL AGN)',
       'TEST_CARGO': 'FIRE TEST CARGO (FIRE SQUIB / FAIL AGN)', 'TEST_RH': 'FIRE TEST RH (FIRE SQUIB / FAIL AGN)',
       'SQUIB_LH_BTL1': 'LH BOTTLE 1 SQUIB', 'SQUIB_LH_BTL2': 'LH BOTTLE 2 SQUIB', 'SQUIB_APU': 'APU BOTTLE SQUIB',
       'SQUIB_CARGO': 'CARGO BOTTLES SQUIB', 'SQUIB_RH_BTL1': 'RH BOTTLE 1 SQUIB', 'SQUIB_RH_BTL2': 'RH BOTTLE 2 SQUIB',
       'SELCAL': 'SELCAL HF / VHF2 (reset)', 'SELCAL_RESET': 'SELCAL TEST', 'CALL_EMG': 'CALL EMG', 'CALL_CABIN': 'CALL CABIN',
       'CALL_GND': 'CALL GND', 'PED_FLOOD_DIM': 'PEDESTAL FLOOD', 'ELV_SET': 'LAND ELEV SET (+ / -)', 'PRESS_AUTO_MAN': 'PRESSURIZATION AUTO / MAN',
       'MAN_CAB_ALT': 'MAN CAB ALT (DN / UP)', 'CAB_DUMP': 'CAB DUMP (guarded)', 'CVR_TEST': 'CVR TEST', 'CVR_ERASE': 'CVR ERASE',
       'OXY_PAX_SUPPLY': 'OXYGEN PAX-SUPPLY (guarded)', 'OXY_DROPOUT': 'OXYGEN DROP-OUT (AUTO / MAN, guarded)',
       'FAN_RECIRC': 'RECIRC FANS', 'FAN_EFIS': 'EFIS FAN', 'FAN_AVIONIC': 'AVIONIC FAN', 'TEMP_CABIN_MAN': 'CABIN TEMP MAN',
       'FLOW_MODE': 'FLOW MODE', 'TEMP_COCKPIT_MAN': 'COCKPIT TEMP MAN', 'TEMP_SEL_CABIN': 'CABIN TEMP SEL (COLD / HOT)',
       'TEMP_SEL_COCKPIT': 'COCKPIT TEMP SEL (COLD / HOT)', 'PACK_LH': 'LH PACK', 'PACK_RH': 'RH PACK', 'XBLEED': 'X-BLEED',
       'BLEED_LH': 'LH BLEED', 'BLEED_APU': 'APU BLEED', 'BLEED_RH': 'RH BLEED',
       'DIM_EFIS1': 'EFIS 1 (outer PFD / inner MFD)', 'DIM_EICAS': 'EICAS', 'DIM_STBY': 'STBY INSTRUMENTS', 'DIM_FLOOD': 'FLOOD',
       'EFIS1_PFD_MFD': 'EFIS 1 PFD / MFD', 'WIPER_L': 'WIPER LH (F / S / OFF)', 'DIM_INSTR_1': 'INSTRUMENTS (outer CAPT / inner F/O)',
       'DIM_INSTR_2': 'INSTRUMENTS CENTER', 'DIM_OVERH': 'OVERHEAD', 'DIM_EFIS2': 'EFIS 2 (outer PFD / inner MFD)',
       'EFIS2_PFD_MFD': 'EFIS 2 PFD / MFD', 'WIPER_R': 'WIPER RH (OFF / S / F)',
       'ENG_CONT_LH': 'IGNITION LH (CONT)', 'ENG_START_LH': 'START LH', 'ENG_START_RH': 'START RH', 'ENG_CONT_RH': 'IGNITION RH (CONT)',
       'ENG_MODE_LH': 'ENG MODE LH (RUN / OFF / VENT)', 'ENG_MODE_RH': 'ENG MODE RH (VENT / OFF / RUN)',
       'LT_ANTICOLL': 'ANTI-COLL', 'LT_NAV': 'NAV', 'LT_STROBE': 'STROBE', 'LT_LOGO': 'LOGO', 'LT_LAND_LH': 'LAND LH (ON / OFF / RECOG)',
       'LT_LAND_RH': 'LAND RH (ON / OFF / RECOG)', 'LT_TAXI': 'TAXI', 'LT_WING': 'WING', 'LT_CKP': 'COCKPIT LIGHT (ON / OFF / TIMER)',
       'LT_LAMPTEST': 'LAMP TEST', 'LT_ANNUN': 'ANNUNCIATORS DAY / NIGHT', 'SIGN_SEATBELT': 'SEAT BELT (ON / AUTO / OFF)',
       'SIGN_NOSMOKING': 'NO SMOKING (ON / AUTO / OFF)', 'EMG_LIGHTS': 'EMERGENCY LIGHTS (ON / ARM / OFF)'}
KNOB_DEG = 45.0                                        # selector detents (build_overhead.py k_knob); L:var -1 / 0 / +1 = left / middle / right label
RB_PUSH_MM = 1.5                                       # round push-button travel (build_overhead.py k_rb)

def ctl_var(cid): return 'L:DO328_OH_' + cid
def lamp_var(cid, word): return 'L:DO328_LT_%s_%s' % (cid, word.replace(' ', '_').replace('-', '_'))   # 'ALT BRK' -> ALT_BRK
def node(pid, cid, suf=''): return 'OH_%s_%s%s' % (pid, cid, suf)
def live(pid): return pid in SYS_PANELS

def legend_spec(cid, kind, ex):
    """legend elements of a switch-light / annunciator -> [dict(suf, role, text, col, word)]
       role: upper | lower | lower_box | full | fb_h | fb_v | fb_vs | bar | off_v | sov_v | sov_h | bar_h ;  word = lamp name (L:DO328_LT_<cid>_<word>)"""
    U, L = ex.get('leg', ('', '')); cu, cl = (ex.get('col') or ('', ''))
    c_ = lambda t, cc: cc or LEG_COL.get(t, 'W')
    if kind == 'pbv':                                  # NON-ESS / PACK / BLEED: vertical bar + vertical 'OFF' in a box
        return [dict(suf='_LegBar', role='bar', text='', col='W', word='BAR'),
                dict(suf='_LegOff', role='off_v', text='OFF', col='W', word='OFF')]
    if U == FB:                                        # bus-tie / cross-feed flow bar: horizontal bar over a vertical stem
        cc = c_('', cu)                                # (bus tie: horizontal = closed, vertical = open; fuel X-FEED: fbw=('OPEN', 'CLOSED'))
        wh, wv = ex.get('fbw', ('CLOSED', 'OPEN'))
        return [dict(suf='_LegH', role='fb_h', text='', col=cc, word=wh),
                dict(suf='_LegV', role='fb_vs' if ex.get('fb_short') else 'fb_v', text='', col=cc, word=wv)]
    if U == 'SOV':                                     # engine fuel SOV flow bar (TMJ 28 Fig. 8): vertical = open, horizontal = closed
        cc = c_('', cu)
        return [dict(suf='_LegV', role='sov_v', text='', col=cc, word='OPEN'), dict(suf='_LegH', role='sov_h', text='', col=cc, word='CLOSED')]
    if U == 'BARH':                                    # DE-ICE BLEED: horizontal white bar = valve open (FCOM 30 panel sheet) + OFF
        return [dict(suf='_LegU', role='bar_h', text='', col='W', word='BAR'),
                dict(suf='_LegL', role='lower_box', text=L, col=c_(L, cl), word=L)]
    if kind == 'loop':                                 # FIRE panel LOOP FAIL lamp (FCOM cargo-fire panel): one amber lamp
        return [dict(suf='_Leg', role='vloop', text='LOOP FAIL', col='A', word='FAIL')]
    if ex.get('ign'):                                  # IGN button (FCOM Ignition): CONT / IG1 / IG2, three lamps
        return [dict(suf='_LegU', role='upper', text='CONT', col='A', word='CONT'),   # amber CONT (handout)
                dict(suf='_LegIg1', role='lower_l', text='IG1', col='W', word='IG1'),
                dict(suf='_LegIg2', role='lower_r', text='IG2', col='W', word='IG2')]
    if ex.get('squib'):                                # FIRE panel SQUIB / DIS AGN button: three lamps (FCOM)
        return [dict(suf='_LegU', role='upper', text='SQUIB', col='G', word='SQUIB'),
                dict(suf='_LegDis', role='lower_l', text='DIS', col='W', word='DIS'),
                dict(suf='_LegAgn', role='lower_r', text='AGN', col='G', word='AGN')]
    low = lambda t: 'lower_box' if (t in BOXED and kind != 'ann') else 'lower'
    if U and L: return [dict(suf='_LegU', role='upper', text=U, col=c_(U, cu), word=U),
                        dict(suf='_LegL', role=low(L), text=L, col=c_(L, cl), word=L)]
    if U: return [dict(suf='_Leg', role='full', text=U, col=c_(U, cu), word=U)]
    if L: return [dict(suf='_LegL', role=low(L), text=L, col=c_(L, cl), word=L)]
    return []

def lamp_of(cid, kind, ex, el):
    """L:var lighting one legend element (None = not wired)"""
    if ex.get('lamp'): return ex['lamp']
    return lamp_var(cid, el['word'])

def lit_spec(pid, cid, kind, ex):
    """lit legend twins (emissive, visibility = lamp): [(node suffix, parent suffix, lamp L:var)]"""
    if not live(pid): return []
    if kind == 'lamp': return [('_Lens_Lit', '_Lens', ex.get('lamp'))] if ex.get('lamp') else []
    if kind == 'fire': return [('_Face_Lit', '_Face', lamp_var(cid, 'FIRE'))]   # red button light (fire / test)
    if kind == 'rb': return [('_Lit', '', lamp_var(cid, ex['lit']))] if ex.get('lit') else []   # lit round button (CVR TEST)
    if kind == 'grd' and ex.get('guard') == 'cross':   # guarded switch-light: the lamps of the button under the guard
        und = ex.get('under', ('pb', ('', ''), None)); ex2 = dict(ex); ex2['leg'] = und[1]; ex2['col'] = und[2]
        return lit_spec(pid, cid, 'pb', ex2)
    if kind not in ('pb', 'pbv', 'ann', 'loop'): return []
    return [(el['suf']+'_Lit', el['suf'], lamp_of(cid, kind, ex, el)) for el in legend_spec(cid, kind, ex)]

TOG_A3, TOG_A2 = 25.0, 20.0                            # toggle throw: 3-position +-25 deg, 2-position +-20 deg (build_overhead rest poses)
CONT_DEG = 135.0                                       # continuous knobs / dimmers: L:var 0..100 = +135 .. -135 deg (CCW .. CW)
FIRE_OUT_MM = 6.0                                      # fire button released OUT (FCOM 'Engine fire extinguishing sequence')

def tog_n(ex):
    """number of toggle positions: 3 if spring-loaded or a middle label, else 2.  L:var 0 = lower, 1 = middle (3-pos) / upper (2-pos),
       2 = upper (3-pos)"""
    pos = tuple(ex.get('pos', ('', '', ''))) + ('', '', '')
    return 3 if (ex.get('spring') or pos[1]) else 2

def is_tog(kind): return kind in ('tog', 'land')
def cont_knob(kind, ex): return kind in ('pot', 'hexk') or (kind == 'knob' and ex.get('cont'))

def default_of(pid, cid, kind, ex):
    """{lvar: value} for one control (positions as built / FCOM normal cold-and-dark)"""
    v = ctl_var(cid); out = {}
    if is_tog(kind):
        n = tog_n(ex); r = ex.get('rest', 0)
        if n == 3: out[v] = 0 if r > 0 else (2 if r < 0 else 1)
        else: out[v] = 0 if r > 0 else 1
    if kind == 'knob' and not ex.get('cont') and 'init' in ex: out[v] = ex['init']
    if cont_knob(kind, ex) or kind == 'pot2':
        out[v] = ex.get('init', 50)
        if kind == 'pot2': out[v+'_INNER'] = ex.get('init_in', ex.get('init', 50))
    return {k: x for k, x in out.items() if x != 0}

def anim_spec(pid, cid, kind, ex):
    """[dict(suf, clip, akind, keys, code, lag)]: akind LZ = translate local Z (metres), RX / RY / RZ = rotate local X / Y / Z (deg);
       keys = values at frames 0 / 50 / 100 relative to the built (rest) pose"""
    if not live(pid): return []
    v = ctl_var(cid); base = ('oh_%s_%s' % (pid, cid)).lower()
    push = lambda suf='', var=v, mm=PUSH_MM: dict(suf=suf, clip=base, akind='LZ', keys=(0.0, -mm*0.5e-3, -mm*1e-3),
                                                code='(%s, number) 100 *' % var, lag=800)
    if kind == 'cb':                                   # circuit breaker: 0 = in, 1 = pulled (+4 mm)
        return [] if ex.get('blank') else [dict(suf='', clip=base, akind='LZ', keys=(0.0, 2e-3, 4e-3), code='(%s, number) 100 *' % v, lag=300)]
    if kind in ('pb', 'pbv'):                          # switch-light: 0 = out (released), 100 = pushed in (momentary ones spring back
        return [] if ex.get('ind') else [push()]       # when the host resets the L:var); ind = indicator only (EXT)
    if kind == 'rb': return [push(mm=RB_PUSH_MM)]      # round momentary push-button
    if kind == 'knob' and not ex.get('cont'):          # rotary selector: -1 / 0 / +1 -> frames 0 / 50 / 100, +45 / 0 / -45 deg about local Z
        det = ex.get('det', (-KNOB_DEG, 0.0, KNOB_DEG))   # detent angles (deg clockwise from up, handout ticks) of -1 / 0 / +1
        return [dict(suf='', clip=base, akind='RZ', keys=tuple(-float(a) for a in det), code='(%s, number) 50 * 50 +' % v, lag=400)]
    if cont_knob(kind, ex):                            # continuous: 0..100
        return [dict(suf='', clip=base, akind='RZ', keys=(CONT_DEG, 0.0, -CONT_DEG), code='(%s, number)' % v, lag=300)]
    if kind == 'pot2':                                 # concentric dimmer: outer + inner knob, own L:vars (inner = <cid>_INNER)
        return [dict(suf='', clip=base, akind='RZ', keys=(CONT_DEG, 0.0, -CONT_DEG), code='(%s, number)' % v, lag=300),
                dict(suf='_Inner', clip=base+'_inner', akind='RZ', keys=(CONT_DEG, 0.0, -CONT_DEG), code='(%s_INNER, number)' % v, lag=300)]
    if is_tog(kind):                                   # toggle lever about local X, + = towards the lower legend; built at 'rest' deg
        r = ex.get('rest', 0); n = tog_n(ex); A = TOG_A3 if n == 3 else TOG_A2
        return [dict(suf='', clip=base, akind='RX', keys=(A-r, -r, -A-r), code='(%s, number) %d *' % (v, 50 if n == 3 else 100),
                     lag=250 if ex.get('spring') else 400)]
    if kind == 'fire':                                 # fire button IN (0) / released OUT (+6 mm); cover open -135 deg (hinge aft)
        return [dict(suf='', clip=base, akind='LZ', keys=(0.0, FIRE_OUT_MM*0.5e-3, FIRE_OUT_MM*1e-3), code='(%s, number) 100 *' % v, lag=500),
                dict(suf='_Cover', clip=base+'_cover', akind='RX', keys=(0.0, -67.5, -135.0), code='(%s_COVER, number) 100 *' % v, lag=250)]
    if kind == 'grd':
        g = v+'_GUARD'; guard = dict(suf='_Guard', clip=base+'_guard', akind='RX', keys=(0.0, -47.5, -95.0), code='(%s, number) 100 *' % g, lag=300)
        und = ex.get('under', ('pb',))
        if ex.get('guard') == 'cross': return [push(), guard]
        if und[0] == 'tog':                            # TRU: lever built at its guarded OFF position (+r deg); 0 OFF / 1 / 2
            r = und[1]
            return [dict(suf='', clip=base, akind='RX', keys=(0.0, -r, -2*r), code='(%s, number) 50 *' % v, lag=400), guard]
        if und[0] == 'htog':                           # DROP-OUT: lever built at AUTO (r < 0, towards -X); 0 AUTO / 1 MAN
            r = und[1]
            return [dict(suf='', clip=base, akind='RY', keys=(0.0, -r, -2*r), code='(%s, number) 100 *' % v, lag=400), guard]
    return []

def _wheel(v, step=10, wstep=4, lo=0, hi=100):
    return ("(M:Event) 'LeftSingle' scmi 0 == if{ (%s, number) %d - %d max (&gt;%s, number) } "
            "(M:Event) 'RightSingle' scmi 0 == if{ (%s, number) %d + %d min (&gt;%s, number) } "
            "(M:Event) 'WheelDown' scmi 0 == if{ (%s, number) %d - %d max (&gt;%s, number) } "
            "(M:Event) 'WheelUp' scmi 0 == if{ (%s, number) %d + %d min (&gt;%s, number) }"
            % (v, step, lo, v, v, step, hi, v, v, wstep, lo, v, v, wstep, hi, v))

def _pb_code(v, ex, kind):
    if ex.get('hold'):                                 # held while the mouse button is down (LAMP TEST, CVR TEST / ERASE, SELCAL TEST)
        return "(M:Event) 'LeftSingle' scmi 0 == if{ 1 (&gt;%s, number) } (M:Event) 'LeftRelease' scmi 0 == if{ 0 (&gt;%s, number) }" % (v, v)
    if kind == 'rb' or ex.get('mom'): return '1 (&gt;%s, number)' % v
    return '(%s, number) ! (&gt;%s, number)' % (v, v)

def click_spec(pid, cid, kind, ex):
    """click spots: [dict(suf, parent, flags, code, tip)] - parent None = the panel (static), '' = the control's main part"""
    if not live(pid): return []
    v = ctl_var(cid); tip = TIP.get(cid, cid.replace('_', ' '))
    if kind == 'cb':
        if ex.get('blank'): return []
        return [dict(suf='_Click', parent=None, flags='LeftSingle', tip='CB %s %s (%s A) - pull / push' % (cid[3:], ' '.join(ex.get('lab', ())), ex.get('amps', '')),
                     code='(%s, number) ! (&gt;%s, number)' % (v, v))]
    if kind in ('pb', 'pbv', 'rb'):
        if ex.get('ind'): return []
        return [dict(suf='_Click', parent=None, flags='LeftSingle+LeftRelease' if ex.get('hold') else 'LeftSingle', tip=tip,
                     code=_pb_code(v, ex, kind), r=ex.get('r') if kind == 'rb' else None)]
    if kind == 'knob' and not ex.get('cont'):          # left click = one detent left (CCW), right click = one detent right
        p = ex.get('pos', ('', '', ''))
        code = ("(M:Event) 'LeftSingle' scmi 0 == if{ (%s, number) 1 - -1 max (&gt;%s, number) } "
                "(M:Event) 'RightSingle' scmi 0 == if{ (%s, number) 1 + 1 min (&gt;%s, number) }" % (v, v, v, v))
        return [dict(suf='_Click', parent=None, flags='LeftSingle+RightSingle', tip='%s - left click: towards %s, right click: towards %s' % (tip, p[0], p[2]),
                     code=code)]
    if cont_knob(kind, ex):
        return [dict(suf='_Click', parent=None, flags='LeftSingle+RightSingle+WheelUp+WheelDown',
                     tip=tip+' - left click / wheel down: CCW, right click / wheel up: CW', code=_wheel(v))]
    if kind == 'pot2':
        return [dict(suf='_Click', parent=None, flags='LeftSingle+RightSingle+WheelUp+WheelDown', tip=tip+' - outer knob', code=_wheel(v)),
                dict(suf='_InnerClick', parent=None, flags='LeftSingle+RightSingle+WheelUp+WheelDown', tip=tip+' - inner knob',
                     code=_wheel(v+'_INNER'))]
    if is_tog(kind):
        n = tog_n(ex); p = tuple(ex.get('pos', ('', '', ''))) + ('', '', '')
        if ex.get('spring'):                           # spring-loaded to the middle: held while the button is down
            code = ("(M:Event) 'LeftSingle' scmi 0 == if{ 2 (&gt;%s, number) } (M:Event) 'LeftRelease' scmi 0 == if{ 1 (&gt;%s, number) } "
                    "(M:Event) 'RightSingle' scmi 0 == if{ 0 (&gt;%s, number) } (M:Event) 'RightRelease' scmi 0 == if{ 1 (&gt;%s, number) }"
                    % (v, v, v, v))
            return [dict(suf='_LeverClick', parent='', flags='LeftSingle+LeftRelease+RightSingle+RightRelease',
                         tip='%s - hold left: %s, hold right: %s' % (tip, p[0], p[2]), code=code)]
        if n == 3:
            code = ("(M:Event) 'LeftSingle' scmi 0 == if{ (%s, number) 1 + 2 min (&gt;%s, number) } "
                    "(M:Event) 'RightSingle' scmi 0 == if{ (%s, number) 1 - 0 max (&gt;%s, number) }" % (v, v, v, v))
            return [dict(suf='_LeverClick', parent='', flags='LeftSingle+RightSingle',
                         tip='%s - left click: up (%s), right click: down (%s)' % (tip, p[0], p[2]), code=code)]
        return [dict(suf='_LeverClick', parent='', flags='LeftSingle', tip='%s (%s / %s)' % (tip, p[0], p[2]),
                     code='(%s, number) ! (&gt;%s, number)' % (v, v))]
    if kind == 'fire':                                 # cover: opens any time, closes only with the button IN; button: cover open
        c_ = v+'_COVER'
        cover = ('(%s, number) 0.5 &lt; if{ 1 (&gt;%s, number) } els{ (%s, number) 0.5 &lt; if{ 0 (&gt;%s, number) } }' % (c_, c_, v, c_))
        btn = '(%s, number) 0.5 &gt; if{ (%s, number) ! (&gt;%s, number) }' % (c_, v, v)
        return [dict(suf='_CoverClick', parent='_Cover', flags='LeftSingle', tip=tip+' - cover', code=cover),
                dict(suf='_Click', parent='', flags='LeftSingle', tip=tip+' - push (cover open)', code=btn)]
    if kind == 'grd':
        g = v+'_GUARD'; und = ex.get('under', ('pb',))
        if ex.get('guard') == 'cross':                 # red cross guard over a switch-light: push only with the guard open
            return [dict(suf='_GuardClick', parent='_Guard', flags='LeftSingle', tip=tip+' - guard', code='(%s, number) ! (&gt;%s, number)' % (g, g)),
                    dict(suf='_Click', parent=None, flags='LeftSingle', tip=tip,
                         code='(%s, number) 0.5 &gt; if{ %s }' % (g, _pb_code(v, ex, 'pb')))]
        guard = ('(%s, number) ! d (&gt;%s, number) ! if{ 0 (&gt;%s, number) }' % (g, g, v))      # closing the guard returns the lever
        if und[0] == 'tog':
            lever = ("(%s, number) 0.5 &gt; if{ "
                     "(M:Event) 'LeftSingle' scmi 0 == if{ (%s, number) 1 + 2 min (&gt;%s, number) } "
                     "(M:Event) 'RightSingle' scmi 0 == if{ (%s, number) 1 - 0 max (&gt;%s, number) } }" % (g, v, v, v, v))
            ltip = tip+' - left click: next position (OFF, 1, 2), right click: back'; fl = 'LeftSingle+RightSingle'
        else:
            lever = '(%s, number) 0.5 &gt; if{ (%s, number) ! (&gt;%s, number) }' % (g, v, v)
            ltip = tip+' - AUTO / MAN (guard open)'; fl = 'LeftSingle'
        return [dict(suf='_GuardClick', parent='_Guard', flags='LeftSingle', tip=tip+' - guard', code=guard),
                dict(suf='_LeverClick', parent='', flags=fl, tip=ltip, code=lever)]
    return []
