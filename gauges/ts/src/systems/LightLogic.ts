/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET lights / signs / wipers (v3, 2026-10-06): overhead EXT-LIGHTS, INT-LIGHTS, SIGNS, INT-LIGHT DIM and WIPER controls.
// Sources: FCOM 'Lights' p.1-5, Training Manual ATA 33 (T-LTS), FCOM Ice & Rain (wipers).  INFERRED / ESTIMATED where marked.
// The overhead switches are the authority: the sim's light switches are kept in step (a keyboard toggle is undone).
//   ANTI-COLL BUS 2 | NAV BUS 1 + CB D4 | STROBE BUS 2 | LOGO NON-ESS 2 | WING BUS 2 | TAXI NON-ESS 1 / 2, nose gear down only (T-LTS 17)
//   LAND LH / RH (ON / OFF / RECOG): LH BUS 1 + CBs D1 / D2, RH BUS 2 + CBs E27 / E28; RECOG = reduced 20 V, usable all flight.  The
//        sim has one landing-light switch (both lights, lightdef index 0): on if either side is ON or RECOG.
//   CKP (ON / OFF / TIMER): dome light 12LJ; TIMER = dome + cabin domes for 3 min (time relay 3LJ, HOT BUS 1) - v0.42a: the relay is
//        shared with the attendant panel's BOARDING TIMER and lives in CabinLogic
//   ANNUN DAY / NIGHT, LAMP TEST (held: every annunciator lamp - overhead, RWP, glareshield, main panel, pedestal)
//   v0.31 (cockpit pass, daylight lit states): L:DO328_ANN_BRT scales every lit legend in the model (EmissiveFactor; the materials
//        carry the daylight level): ANNUN DAY = 0.15 at night .. 1.0 in sunlight (sun elevation, shared/Daylight - a sim aid for the
//        photocell-less lamps, ESTIMATED), ANNUN NIGHT = 0.08 (dimmed).  FLAPS OVR switch-light legend (GPWS flap override) lit while
//        selected, any DC bus.
//   SEAT BELT / NO SMOKING (ON / AUTO / OFF): AUTO = gear extended; NO SMOKING also forced on by the oxygen masks (relay 14MO)
//   EMG LIGHTS (ON / ARM / OFF, lever-lock): ARM = on after loss of NON-ESS BUS 2 for ~10 min; NOT ARM (amber) while OFF.  v0.42a
//        (TMJ 33 24.1): the attendant panel's EMG switch (ON / ARM) - either switch ON lights them, automatic only with BOTH at ARM
//   dimmers: FLOOD -> light potentiometer 5, PEDESTAL FLOOD -> 6 (lightdefs 13 / 14); the others are kept for the displays later
//   wipers OFF / S / F: arm angle state for the model (LH BUS 1 + CB E7, RH BUS 2); speeds ESTIMATED 40 / 70 cycles/min
//   v0.42a cabin: the strip / dome levels come from CabinLogic (attendant panel 19VE) -> light potentiometer 28 (the cabin omni lights)
//        and the sim's cabin-light switch (read one tick late - CabinLogic runs after this)
//   v0.43 cockpit lighting (TMJ Lights 2-4, the author's night photos): integral lighting per circuit (OVERH, INSTRUMENTS upper / lower, STBY)
//        -> L:DO328_ILT_*; floodlight 7LF (FLOOD), pedestal light 4LR (PEDESTAL FLOOD), reading lights 2LR / 3LR and console lights
//        7LR / 8LR (knobs on the fixtures / consoles, L:DO328_RDL_<s> / L:DO328_CONSLT_<s>), dome 12LJ -> light potentiometers 5-11 and
//        the indexed panel-light circuits LT_CKP_*; lit lens levels L:DO328_LTS_FLOOD / PEDLT / RDL_<s> / CONS_<s> / DOME_CKP
//   v0.91n night (the author, 10-20 LGA-CAE at FL340: "very bright at night" - A-posts / ceiling / sidewalls evenly grey with every light off):
//        (1) the simulator's minimal cockpit fill (lightdef.23 LIGHT_ASOBO_CockpitMinimalAmbiantLow, Type 13 = Ambient: on no circuit,
//        follows only its potentiometer; it had PotentiometerIndex 0 = always full) -> potentiometer 30 at L:DO328_AMB_FILL percent
//        (EFB Settings > Aircraft > Night cockpit fill: Off 0 / Low 25 / Medium 50 / Sim 100; default Low; DataStorage keeps the choice).
//        (2) the cabin omni lights shine through the forward partition (sim lights ignore walls): the two forward ones (lightdefs 24 / 25,
//        STA 6.5 - was 6.0 - and 8.0) on potentiometer 29 = cabin level x 0.40 with the flight compartment door closed .. x 0.75 open;
//        the three aft ones stay on potentiometer 28 at the full cabin level.  Factors ESTIMATED (sim test).
//   v1.88L lighting (KCMH-KDCA 2026-11-17 ground test: FLOOD "works! A little too well, the first or second click looks like it should
//        be max" - the 2nd click = knob 4 = potentiometer 1 % already washed the panel white and lit the windshield centre post; the
//        pedestal / reading / console / dome lights never lit because their lightdefs sat on panel-light indexes 2-5, which no circuit
//        drives in the sim - systems.cfg moves them to index 1 with the floods, each still on its own potentiometer):
//        (1) floodlight variants for a live pick (L:DO328_LT_FLOOD_VAR): 0 LIGHT_ASOBO_GlareshieldShort (lightdefs 29-32, pot 12,
//        default), 1 the v0.57 LIGHT_ASOBO_Glareshield lamps (13-16, pot 5), 2 LIGHT_ASOBO_Gauge (33-36, pot 13), 3
//        LIGHT_ASOBO_CockpitSpotWideShort (37-40, pot 14) - same lamp positions / aims; only the selected one gets the knob level.
//        Full knob = FLOOD_MAX_DEF[var] (L:DO328_LT_FLOOD_MAX overrides, 0..1) - ESTIMATED, tune in the sim.
//        (2) potentiometers are sent with 0.1 % resolution (whole percent before: 1 % was the first step) - whether the sim keeps the
//        fraction is checked live (LIGHT POTENTIOMETER:n read-back).  (3) L:DO328_LT_POT_SCALE_<n> (unset / 0 = 1) scales any
//        potentiometer this logic drives, for live tuning.
//   v1.92L (KCAE ground test 2026-11-17 night: the pedestal lamp lit the overhead around itself, the floods the windshield frame / centre
//        post, the dome nothing, the console lights the pillar above them instead of the consoles): every cockpit spot lightdef had a
//        NEGATIVE pitch (build_ckptlights.py '+ pitch = up'), but the lightdef convention is + = down (Asobo's overhead spots 90,0,180; our
//        own logo lights +20 light the fin below the stabilizer, the belly beacon 180) - they all pointed up.  systems.cfg adds the same
//        lamps with the pitch flipped (lightdefs 41-62) on their own potentiometers (AIM_FLIP_POT); the flipped set is the default, L:
//        DO328_LT_AIM_OLD = 1 drives the old set instead (live A/B, one restart).  (2) circuit 41 LT_PANEL - the un-indexed panel-light
//        circuit every cockpit lightdef (Index 1) hangs on - was switched by nothing (off in the sim until switched on live): now on while
//        any cockpit light source is on.
//   v1.92f (the author 2026-11-18 after the v1.92L Build All: "nice work on the pedestal flood and reading lights. The panel floods were correct
//        before but I think they got flipped the wrong way now"): the glareshield floods (all four variants) go back to their original
//        lightdefs / potentiometers (12, 5, 13, 14); pedestal, reading, console and dome stay on the flipped set.  L:DO328_LT_FLOOD_AIM_FLIP
//        = 1 puts the floods on their flipped twins again (live A/B); L:DO328_LT_AIM_OLD = 1 still puts everything on the old set.
import { CB } from '../shared/Cb';
import { AIR, ANN, CAB, ELEC, LTS } from '../shared/LVars';
import { faPos } from './CabinLogic';
import { LTX, OHX } from '../shared/OhGen';
import { Pacer, clamp, dc, lampPower, num, setCircuit, setL } from '../shared/SimUtil';

/** v1.88L: floodlight variants -> their potentiometers (see the header) and the full-knob level of each (ESTIMATED; 1 = 100 %) */
export const FLOOD_POTS = [12, 5, 13, 14] as const;
export const FLOOD_MAX_DEF = [0.05, 0.02, 0.3, 0.1] as const;
/** v1.92L: the flipped-aim lamps (systems.cfg lightdefs 41-62): each original potentiometer -> its flipped twin */
export const AIM_FLIP_POT: Record<number, number> = { 12: 15, 5: 16, 13: 17, 14: 18, 6: 19, 7: 20, 8: 21, 9: 22, 10: 23, 11: 24 };
/** v1.99TL (s3 squawk 12, claude/tiplights_design.md): wingtip nav + strobe lightdef sets - 0 fixed to the datum (lightdef.0-3, as before),
 *  1 attached to the flexing tip helpers (Node:LIGHT_TIP_*, LocalPosition 0,0,0; lightdef.63-66), 2 attached with the datum LocalPosition
 *  (lightdef.67-70).  Only the chosen set gets the exterior level (potentiometer 1, 100 when unread); the SDK does not say whether
 *  LocalPosition is node-relative, so the right set is picked live (L:DO328_LT_TIP_SET) and the others are dropped afterwards. */
export const TIP_POTS = [25, 26, 27] as const;
const AMB_DEFAULT = 0;                     // v1.31 (the author: "night cockpit looks best without the MSFS ambient light"): Off until the EFB
                                           // choice is stored (v0.91n: Low 25)
const sgetLt = (k: string): string => { try { return typeof GetStoredData === 'function' ? (GetStoredData(k) || '') : ''; } catch (e) { return ''; } };
const ssetLt = (k: string, v: string): void => { try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); } } catch (e) { /* no store */ } };

const SIM_LIGHTS: [string, string][] = [   // simvar, toggle event
  ['LIGHT BEACON', 'K:TOGGLE_BEACON_LIGHTS'], ['LIGHT NAV', 'K:TOGGLE_NAV_LIGHTS'], ['LIGHT STROBE', 'K:STROBES_TOGGLE'],
  ['LIGHT LOGO', 'K:TOGGLE_LOGO_LIGHTS'], ['LIGHT WING', 'K:TOGGLE_WING_LIGHTS'], ['LIGHT TAXI', 'K:TOGGLE_TAXI_LIGHTS'],
  ['LIGHT LANDING', 'K:LANDING_LIGHTS_TOGGLE'], ['LIGHT RECOGNITION', 'K:TOGGLE_RECOGNITION_LIGHTS'],
];

export class LightLogic {
  private pace = new Pacer(1000);
  private emgT = 0;
  private wiper = { L: 0, R: 0 };
  private wph = { L: 0, R: 0 };
  private ohT = 0;                       // v0.90w: time the overhead start positions (L:DO328_INIT_OH) were first seen applied
  private last = Date.now();
  private pot: Record<number, number> = {};
  private brt = -1;
  private ambInit = false;

  public update(): void {
    const now = Date.now(), dt = Math.min(0.5, (now - this.last) / 1000); this.last = now;
    const v = (k: keyof typeof OHX): number => Math.round(num(OHX[k]));
    const dc1 = dc('DC_BUS_1'), dc2 = dc('DC_BUS_2'), ne1 = dc('NON_ESS_1'), ne2 = dc('NON_ESS_2');
    const gearDown = num('GEAR CENTER POSITION', 'percent over 100') > 0.9;
    // ---------------------------------------------------------------- exterior lights (2-position: 1 = ON; LAND: 2 ON, 1 OFF, 0 RECOG)
    const landL = dc1 && CB.ok('D1') && CB.ok('D2') && v('LT_LAND_LH') !== 1;
    const landR = dc2 && CB.ok('E27') && CB.ok('E28') && v('LT_LAND_RH') !== 1;
    const want: Record<string, boolean> = {
      'LIGHT BEACON': v('LT_ANTICOLL') === 1 && dc2,
      'LIGHT NAV': v('LT_NAV') === 1 && dc1 && CB.ok('D4'),
      'LIGHT STROBE': v('LT_STROBE') === 1 && dc2,
      'LIGHT LOGO': v('LT_LOGO') === 1 && ne2,
      'LIGHT WING': v('LT_WING') === 1 && dc2,
      'LIGHT TAXI': v('LT_TAXI') === 1 && (ne1 || ne2) && gearDown,
      'LIGHT LANDING': landL || landR,
      'LIGHT RECOGNITION': false,
    };
    for (const [sv, ev] of SIM_LIGHTS) {
      const is = num(sv, 'bool') > 0.5;
      if (is !== want[sv] && this.pace.ready(sv, now)) { SimVar.SetSimVarValue(ev, 'number', 0); }
    }
    // ---------------------------------------------------------------- signs (2 ON, 1 AUTO, 0 OFF), NON-ESS BUS 1
    const masks = num(AIR.OXY_PAX) >= 2;
    const sb = ne1 && (v('SIGN_SEATBELT') === 2 || (v('SIGN_SEATBELT') === 1 && gearDown));
    const ns = ne1 && (v('SIGN_NOSMOKING') === 2 || (v('SIGN_NOSMOKING') === 1 && gearDown) || masks);
    this.simSet('CABIN SEATBELTS ALERT SWITCH', 'K:CABIN_SEATBELTS_ALERT_SWITCH_TOGGLE', sb, now);
    this.simSet('CABIN NO SMOKING ALERT SWITCH', 'K:CABIN_NO_SMOKING_ALERT_SWITCH_TOGGLE', ns, now);
    setL(LTS.SEATBELT, sb ? 1 : 0); setL(LTS.NOSMOKING, ns ? 1 : 0);
    // ---------------------------------------------------------------- emergency lights (2 ON, 1 ARM, 0 OFF)
    const emgSel = v('EMG_LIGHTS');
    const faEmg = faPos('EMG');                                                        // attendant panel: 0 ON, 1 ARM
    const emg = (emgSel === 2 || faEmg === 0 || (emgSel === 1 && faEmg === 1 && !ne2)) && this.emgT < 600;
    if (emg) { this.emgT += dt; } else if (ne2) { this.emgT = Math.max(0, this.emgT - dt * 0.2); }   // recharge from NON-ESS 2 (ESTIMATED)
    setL(LTS.EMG, emg ? 1 : 0); setL(LTS.EMG_T, Math.round(this.emgT));
    // ---------------------------------------------------------------- lamp test, annunciator dimming, NOT ARM
    const lp = lampPower();
    const test = (v('LT_LAMPTEST') === 1 || num(ELEC.LAMP_TEST_EFB) > 0.5) && (dc1 || dc2);
    setL(ELEC.LAMP_TEST, test ? 1 : 0);
    const night = v('LT_ANNUN') === 0;
    setL(LTS.NIGHT, night ? 1 : 0);
    // v0.33c: ANNUN DAY / NIGHT only - no photocell.  The lit materials carry the night (DAY switch) level and the sim's own day multiplier
    // (msfs_export LIT_EMIS / LIT_DAY); NIGHT = the old 0.08 of the daylight level = 0.53 of the new base
    const brt = night ? 0.53 : 1;
    if (brt !== this.brt) { this.brt = brt; setL(ANN.BRT, brt); }
    setL(ANN.FLAPS_OVR_LT, lp && (num(ANN.FLAPS_OVRD) > 0.5 || test) ? 1 : 0);
    const nl = (LTX as Record<string, string>).EMG_NOT_ARM_NOT_ARM;
    if (nl) { setL(nl, lp && (emgSel === 0 || test) ? 1 : 0); }
    // ---------------------------------------------------------------- v0.43 cockpit lighting (TMJ Lights 2-4)
    // integral lighting: dimmer 2LF (DC BUS 1 2PP) per circuit - OVERH 3LF, INSTRUMENTS 15LF upper knob (instrument panel + glareshield) /
    // lower knob (pedestal), STBY 16LF (also from the emergency power supply 2FM when the 28 VDC fails) -> L:DO328_ILT_<circuit> 0..1
    // (EmissiveFactor of the lit lettering nodes).  Knob law ESTIMATED: level = (knob / 100) ^ 1.5.
    const curve = (k: number): number => Math.pow(clamp(k, 0, 100) / 100, 1.5);
    const emPwr = dc('EM_PWR_BUS');
    setL(LTS.ILT_OVERH, dc1 ? curve(num(OHX.DIM_OVERH)) : 0);
    setL(LTS.ILT_INSTR, dc1 ? curve(num(OHX.DIM_INSTR_1)) : 0);
    setL(LTS.ILT_PED, dc1 ? curve(num(OHX.DIM_INSTR_2)) : 0);
    setL(LTS.ILT_STBY, dc1 || emPwr ? curve(num(OHX.DIM_STBY)) : 0);
    // light sources -> potentiometers + their indexed panel-light circuits (elec_model LT_CKP_*), lit lens levels for the model
    const flood = dc1 ? curve(num(OHX.DIM_FLOOD)) : 0;                                  // floodlight 7LF (4 lamps under the glareshield)
    const ped = ne1 ? curve(num(OHX.PED_FLOOD_DIM)) : 0;                                // pedestal light 4LR (NON ESS 1)
    const rdl = { L: ne1 ? curve(num(LTS.RDL_KNOB_L)) : 0, R: ne1 ? curve(num(LTS.RDL_KNOB_R)) : 0 };   // reading lights 2LR / 3LR
    const cons = { L: ne2 ? curve(num(LTS.CONS_KNOB_L)) : 0, R: ne2 ? curve(num(LTS.CONS_KNOB_R)) : 0 }; // console lights 7LR / 8LR
    const ckpOn = v('LT_CKP') === 2 && dc2, relay = num(LTS.CKP_TIMER) > 0;               // dome 12LJ: CKP ON or time relay 3LJ
    const dome = ckpOn || relay ? 1 : emg ? 0.35 : 0;                                   // + its emergency lamp 10LK
    setL(LTS.FLOOD, flood); setL(LTS.PEDLT, ped); setL(LTS.RDL_L, rdl.L); setL(LTS.RDL_R, rdl.R);
    setL(LTS.CONS_L, cons.L); setL(LTS.CONS_R, cons.R); setL(LTS.DOME_CKP, dome);
    const fv = clamp(Math.round(num(LTS.FLOOD_VAR)), 0, FLOOD_POTS.length - 1);     // v1.88L floodlight variant (live pick)
    const fmxSet = num(LTS.FLOOD_MAX), fmx = fmxSet > 0 ? clamp(fmxSet, 0, 1) : FLOOD_MAX_DEF[fv];
    const oldAim = num(LTS.AIM_OLD) > 0.5;                                                 // v1.92L: aim A / B (default: flipped)
    const floodOld = oldAim || !(num(LTS.FLOOD_AIM_FLIP) > 0.5);                            // v1.92f: floods keep their original aim
    FLOOD_POTS.forEach((pi, k) => this.lamp(pi, k === fv ? flood * fmx * 100 : 0, floodOld, now));
    this.lamp(6, ped * 100, oldAim, now); this.lamp(7, rdl.L * 100, oldAim, now); this.lamp(8, rdl.R * 100, oldAim, now);
    this.lamp(9, cons.L * 100, oldAim, now); this.lamp(10, cons.R * 100, oldAim, now); this.lamp(11, dome * 100, oldAim, now);
    setCircuit(this.pace, 'LT_PANEL', flood > 0 || ped > 0 || rdl.L > 0 || rdl.R > 0 || cons.L > 0 || cons.R > 0 || dome > 0, now);   // v1.92L
    setCircuit(this.pace, 'LT_CKP_FLOOD', flood > 0, now); setCircuit(this.pace, 'LT_CKP_PED', ped > 0, now);
    setCircuit(this.pace, 'LT_CKP_READ', rdl.L > 0 || rdl.R > 0, now); setCircuit(this.pace, 'LT_CKP_CONS', cons.L > 0 || cons.R > 0, now);
    setCircuit(this.pace, 'LT_CKP_DOME', dome > 0, now);
    // v1.99TL: wingtip nav / strobe set (TIP_POTS) - the sim's nav / strobe switches still switch them; the potentiometer picks the set
    const tipSet = Math.round(num(LTS.TIP_SET)), ts_ = tipSet >= 0 && tipSet < TIP_POTS.length ? tipSet : 0;
    const p1 = num('LIGHT POTENTIOMETER:1', 'percent'), extLvl = p1 > 0 ? p1 : 100;
    TIP_POTS.forEach((pi, k) => this.potSet(pi, k === ts_ ? extLvl : 0, now));
    // cabin (CabinLogic levels) -> potentiometer 28, the cabin omni lights (Type 10 Index 1, circuit LT_CABIN_1)
    const cab = clamp(0.45 * num(CAB.CAB_CENT) + 0.275 * (num(CAB.CAB_LH) + num(CAB.CAB_RH)) +
                      0.2 * Math.max(num(CAB.DOME_A), num(CAB.DOME_B)), 0, 1);
    this.potSet(28, cab * 100, now);
    // v0.91n: the two forward cabin lights (lightdefs 24 / 25) - less through the partition, least with the cockpit door closed
    const fcdOpen = clamp(num(CAB.FCD_POS) / 100, 0, 1);
    this.potSet(29, cab * 100 * (0.40 + 0.35 * fcdOpen), now);
    // v0.91n: the simulator's minimal cockpit fill (lightdef.23) at the EFB level - the stored choice (or Low) on the first update
    if (!this.ambInit) {
      this.ambInit = true;
      // v1.31: one-time reset of a choice stored before the new default (so the cockpit starts without the fill once); later choices stay
      if (sgetLt(LTS.AMB_FILL_VER_KEY) !== '2') { ssetLt(LTS.AMB_FILL_KEY, String(AMB_DEFAULT)); ssetLt(LTS.AMB_FILL_VER_KEY, '2'); }
      const st = parseFloat(sgetLt(LTS.AMB_FILL_KEY));
      setL(LTS.AMB_FILL, isFinite(st) ? clamp(st, 0, 100) : AMB_DEFAULT);
    }
    this.potSet(30, num(LTS.AMB_FILL), now);
    setCircuit(this.pace, 'LT_CABIN_1', cab > 0, now);
    this.simSet('LIGHT CABIN', 'K:TOGGLE_CABIN_LIGHTS', cab > 0, now);
    // ---------------------------------------------------------------- wipers (L: -1 F, 0 S, +1 OFF;  R: -1 OFF, 0 S, +1 F)
    const sel = { L: v('WIPER_L'), R: v('WIPER_R') };
    const spd = { L: sel.L === -1 ? 70 : sel.L === 0 ? 40 : 0, R: sel.R === 1 ? 70 : sel.R === 0 ? 40 : 0 };
    const pw = { L: dc1 && CB.ok('E7'), R: dc2 };
    // v0.90w (the author: "wipers still start in the not parked position"): until the host's overhead start positions have been applied
    // and read back (L:DO328_INIT_OH, + 1 s for the async writes) the knob L:vars still read 0 = S; with the buses powered for a moment
    // at spawn the arms began a stroke and froze mid-sweep when cold & dark removed the power.  Hold both arms parked until then.
    if (num('L:DO328_INIT_OH') < 0.5) { this.ohT = 0; } else if (this.ohT === 0) { this.ohT = now; }
    const ohReady = this.ohT > 0 && now - this.ohT >= 1000;
    for (const s of ['L', 'R'] as const) {
      if (!ohReady) { this.wiper[s] = 0; this.wph[s] = 0; setL(s === 'L' ? LTS.WIPER_L : LTS.WIPER_R, 0); continue; }
      if (pw[s] && spd[s] > 0) { this.wph[s] += dt * spd[s] / 60; this.wiper[s] = 0.5 - 0.5 * Math.cos(this.wph[s] * 2 * Math.PI); }
      else if (pw[s] && this.wiper[s] > 0.01) { this.wiper[s] = clamp(this.wiper[s] - dt * 1.5, 0, 1); this.wph[s] = 0; }   // run to park
      setL(s === 'L' ? LTS.WIPER_L : LTS.WIPER_R, Math.round(this.wiper[s] * 1000) / 1000);
    }
  }

  private simSet(sv: string, ev: string, want: boolean, now: number): void {
    const is = num(sv, 'bool') > 0.5;
    if (is !== want && this.pace.ready(sv, now)) { SimVar.SetSimVarValue(ev, 'number', 0); }
  }

  /** v1.92L: a cockpit lamp on its original or its flipped-aim potentiometer (the other one held at 0) */
  private lamp(p: number, val: number, oldAim: boolean, now: number): void {
    const f = AIM_FLIP_POT[p];
    this.potSet(oldAim ? p : f, val, now); this.potSet(oldAim ? f : p, 0, now);
  }

  private potSet(i: number, val: number, now: number): void {
    const sc = num(`${LTS.POT_SCALE}${i}`);                                // v1.88L live tuning scale (unset / 0 = 1)
    const v = Math.round(clamp(val * (sc > 0 ? sc : 1), 0, 100) * 10) / 10;   // v1.88L: 0.1 % steps (was whole percent)
    if (this.pot[i] !== v && this.pace.ready('pot' + i, now)) { this.pot[i] = v; SimVar.SetSimVarValue(`K:LIGHT_POTENTIOMETER_${i}_SET`, 'number', v); }
  }
}
