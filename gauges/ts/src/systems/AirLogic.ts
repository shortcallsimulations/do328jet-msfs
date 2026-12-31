/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET air systems (v0.50, pass 2 - 2026-10-10): orchestrates the pneumatic (BleedLogic), ECS (EcsLogic), pressurization
// (CpcsLogic + SimCabin) and oxygen (OxyLogic) models, drives the overhead ECS / PRESSURIZATION / OXYGEN panel lamps and publishes the
// AIR / CPCS / OXY L:vars for the MFD ECS and CPCS/OXYGEN pages, the EICAS, the RMU, the CAS and the EFB.  Specs: sys/ref/ecs_airpath.md,
// ecs_cpcs.md, ecs_oxygen.md, msfs_pressurization.md.  v3 (2026-10-06) is superseded; the legacy AIR names keep their meaning.
//   Overhead: BLEED / PACK pbs pushed in = selected open (bar), X-BLEED in = open; FLOW MODE in = ECONOMY (HIGH lit when out or
//   unpowered); CABIN / COCKPIT MAN pushed in; RECIRC / EFIS / AVIONIC fans in = on; PRESS AUTO/MAN in = MAN; CAB DUMP (guarded) in =
//   dump; ELV SET spring-loaded + / -; MAN CAB ALT 0..100 (< 8 = AUTO detent); PAX-SUPPLY in = OFF; DROP-OUT MAN.  The EXT legend shows
//   the HP ground connector door (EXT AIR) open (the HP air itself only with the air-start cart there too - v1.99GH, shared/Gse.ts).
import { BleedLogic } from './BleedLogic';
import { CpcsLogic, SimCabin } from './CpcsLogic';
import { EcsLogic } from './EcsLogic';
import { OxyLogic } from './OxyLogic';
import { readDoors } from '../shared/Doors';
import { acuOn, asuOn } from '../shared/Gse';
import { AIR, APU, CAB, CPCS, ELEC, ENG, FAIL, ICE, OXY, tlaPct } from '../shared/LVars';   // tlaPct: pressurization cam 36 deg TLA (TMJ 76)
import { LTX, OHX } from '../shared/OhGen';
import { dc, lampPower, num, setL } from '../shared/SimUtil';
import { altOf } from '../shared/AirModel';

const r1 = (v: number): number => Math.round(v * 10) / 10;
const b = (v: boolean): number => (v ? 1 : 0);

export class AirLogic {
  public readonly bleed = new BleedLogic();
  public readonly ecs = new EcsLogic();
  public readonly cpcs = new CpcsLogic();
  public readonly oxy = new OxyLogic();
  private readonly sim = new SimCabin();
  private last = Date.now();
  private simT = 0;

  public update(): void {
    const now = Date.now(), dt = Math.min(0.5, (now - this.last) / 1000); this.last = now;
    const v = (k: keyof typeof OHX): number => num(OHX[k]) || 0;
    const on = (k: keyof typeof OHX): boolean => v(k) > 0.5;
    const ess = dc('ESS_BUS'), dc1 = dc('DC_BUS_1'), dc2 = dc('DC_BUS_2'), ne1 = dc('NON_ESS_1'), ne2 = dc('NON_ESS_2');
    const ground = num('SIM ON GROUND', 'bool') > 0.5;
    const oat = num('AMBIENT TEMPERATURE', 'celsius'), tat = num('TOTAL AIR TEMPERATURE', 'celsius');
    const pAmb = num('AMBIENT PRESSURE', 'inHg') * 0.491154, alt = altOf(pAmb);
    const kias = num('AIRSPEED INDICATED', 'knots');
    const doors = readDoors();                                          // DOOR_LIST: PAX, SERVICE, BAGGAGE, ..., GND_AIR, EXT_AIR
    // ---------------------------------------------------------------- pneumatics
    const bl = this.bleed;
    bl.update({ now, dt, ground, oat, pAmb, dc1, dc2, ess, extDoor: (doors[7] ? doors[7].open : false) && asuOn(),   // v1.99GH: HP door open AND the air-start cart there
      sel: { L: on('BLEED_LH'), R: on('BLEED_RH'), apu: on('BLEED_APU'), x: on('XBLEED') } });
    // ---------------------------------------------------------------- ECS
    const ec = this.ecs;
    ec.update({ now, dt, ground, oat, tat, kcas: kias, dc1, dc2, ne1, ne2,
      side: { L: bl.sideL, R: bl.sideR }, lock: { L: bl.L.lock, R: bl.R.lock },
      pb: { packL: on('PACK_LH'), packR: on('PACK_RH'), econ: on('FLOW_MODE'), cabMan: on('TEMP_CABIN_MAN'), ckpMan: on('TEMP_COCKPIT_MAN'),
        recirc: on('FAN_RECIRC'), efis: on('FAN_EFIS'), avionic: on('FAN_AVIONIC') },
      selCab: v('TEMP_SEL_CABIN'), selCkp: v('TEMP_SEL_COCKPIT'), faAdj: num(CAB.FA_TEMP) || 0,
      lpCart: (doors[6] ? doors[6].open : false) && acuOn() });       // v1.99G: GND AIR door open AND the A/C cart there (shared/Gse.ts)
    // ---------------------------------------------------------------- pressurization
    const cp = this.cpcs;
    const t1 = num(ENG.TLA_1), t2 = num(ENG.TLA_2), cam = tlaPct(36);
    cp.update({ now, dt, ground, pAmb, alt, vs: num('VERTICAL SPEED', 'feet per minute'), kias, qnh: num('KOHLSMAN SETTING MB:1', 'millibars'),
      dc1, dc2, ess, man: on('PRESS_AUTO_MAN'), dumpPb: on('CAB_DUMP'), knob: v('MAN_CAB_ALT'), elvSet: v('ELV_SET'),
      bothAdv: t1 > cam && t2 > cam, anyGi: t1 <= cam || t2 <= cam, doorsClosed: doors.slice(0, 3).every(d => !d.open),
      inflow: ec.flow + (ec.lp ? 0.8 : 0), vacuum: num(ICE.BLEED_P) > 0,
      adc1: num('L:DO328_ADC_VALID_1') > 0.5, adc2: num('L:DO328_ADC_VALID_2') > 0.5 });
    if (now - this.simT > 200) { this.sim.update(now, cp.cab, (cp.dump && cp.aft > 0.5) || Math.round(num(FAIL.CAB_LEAK)) === 2); this.simT = now; }
    // ---------------------------------------------------------------- oxygen
    const ox = this.oxy;
    ox.update({ now, dt, ground, cab: cp.cab, alt, oat, dc1, supplyOff: on('OXY_PAX_SUPPLY'), dropMan: v('OXY_DROPOUT') > 0.5,
      le: cp.disp === 1 ? cp.elev : NaN });
    // ---------------------------------------------------------------- lamps (lamp power, +28 V lamp test)
    const lp = lampPower(), lt = num(ELEC.LAMP_TEST) > 0.5;
    const lamps: [string, boolean][] = [
      ['BLEED_LH_BAR', on('BLEED_LH')], ['BLEED_LH_OFF', !on('BLEED_LH')], ['BLEED_RH_BAR', on('BLEED_RH')], ['BLEED_RH_OFF', !on('BLEED_RH')],
      ['BLEED_APU_ON', on('BLEED_APU')], ['BLEED_APU_AVAIL', num(APU.AVAIL) > 0.5 && !on('BLEED_APU')], ['BLEED_EXT_EXT', !!doors[7] && doors[7].open],
      ['XBLEED_OPEN', on('XBLEED')], ['XBLEED_CLOSED', !on('XBLEED')],
      ['PACK_LH_BAR', on('PACK_LH')], ['PACK_LH_OFF', !on('PACK_LH')], ['PACK_RH_BAR', on('PACK_RH')], ['PACK_RH_OFF', !on('PACK_RH')],
      ['FLOW_MODE_HIGH', ec.high], ['TEMP_CABIN_MAN_MAN', on('TEMP_CABIN_MAN')], ['TEMP_COCKPIT_MAN_MAN', on('TEMP_COCKPIT_MAN')],
      ['FAN_RECIRC_OFF', !on('FAN_RECIRC')], ['FAN_EFIS_OFF', !on('FAN_EFIS')], ['FAN_EFIS_FAIL', ec.efisFail],
      ['FAN_AVIONIC_OFF', !on('FAN_AVIONIC')], ['FAN_AVIONIC_FAIL', ec.aviFail],
      ['PRESS_AUTO_MAN_MAN', on('PRESS_AUTO_MAN')], ['CAB_DUMP_DUMP', on('CAB_DUMP')], ['OXY_PAX_SUPPLY_OFF', on('OXY_PAX_SUPPLY')],
    ];
    for (const [k, x] of lamps) { const lv = (LTX as Record<string, string>)[k]; if (lv) { setL(lv, lp && (x || lt) ? 1 : 0); } }
    // ---------------------------------------------------------------- pneumatic state
    const sL = bl.sideL, sR = bl.sideR;
    setL(AIR.DUCT_L, r1(sL.p)); setL(AIR.DUCT_R, r1(sR.p)); setL(ENG.START_P, Math.round(Math.max(sL.p, sR.p)));
    setL(AIR.DUCT_T_L, Math.round(sL.t)); setL(AIR.DUCT_T_R, Math.round(sR.t));
    setL(AIR.BLEED_L, b(bl.L.md > 0.5)); setL(AIR.BLEED_R, b(bl.R.md > 0.5)); setL(AIR.HP_L, b(bl.L.hp)); setL(AIR.HP_R, b(bl.R.hp));
    setL(AIR.APU_LCV, b(bl.lcv > 0.5)); setL(AIR.XBLEED, b(bl.xpos > 0.5)); setL(AIR.EXT_AIR, b(bl.ext));
    setL(AIR.BLEED_FAULT_L, bl.faultBits(bl.L)); setL(AIR.BLEED_FAULT_R, bl.faultBits(bl.R)); setL(AIR.APU_LEAK, b(bl.apuLeak));
    setL(AIR.SOV_FAIL, bl.sovFail);
    setL(CPCS.M_ECS, (bl.L.ovht3 ? 1 : 0) | (bl.R.ovht3 ? 2 : 0));
    // ---------------------------------------------------------------- ECS state
    setL(AIR.PACK_L, r1(ec.L.flow)); setL(AIR.PACK_R, r1(ec.R.flow));
    setL(AIR.PACK_OVHT_L, b(ec.L.ovht)); setL(AIR.PACK_OVHT_R, b(ec.R.ovht)); setL(AIR.PACK_FAIL_L, b(ec.L.fail)); setL(AIR.PACK_FAIL_R, b(ec.R.fail));
    setL(AIR.CDT_L, Math.round(ec.L.cdt)); setL(AIR.CDT_R, Math.round(ec.R.cdt));
    setL(AIR.HX_FAN_L, b(ec.L.hx)); setL(AIR.HX_FAN_R, b(ec.R.hx)); setL(AIR.HX_FAN_FAIL_L, b(ec.L.hxFail)); setL(AIR.HX_FAN_FAIL_R, b(ec.R.hxFail));
    setL(AIR.T_CAB, r1(ec.cab.t)); setL(AIR.T_CKP, r1(ec.ckp.t)); setL(AIR.T_CAB_SEL, r1(ec.cab.sel)); setL(AIR.T_CKP_SEL, r1(ec.ckp.sel));
    setL(AIR.SUPPLY_CAB, Math.round(ec.cab.sup)); setL(AIR.SUPPLY_CKP, Math.round(ec.ckp.sup));
    setL(AIR.TCV_CAB, Math.round(ec.cab.tcv)); setL(AIR.TCV_CKP, Math.round(ec.ckp.tcv));
    setL(AIR.FAN_REC, b(ec.recRun.fwd || ec.recRun.aft)); setL(AIR.REC_FAN_FAIL, ec.recFail); setL(AIR.REC_FAST, b(ec.recFast));
    setL(AIR.FAN_EFIS, b(ec.efis)); setL(AIR.FAN_AVI, b(ec.avi));
    // ---------------------------------------------------------------- CPCS state
    setL(AIR.CAB_ALT, Math.round(cp.ind.cab)); setL(AIR.CAB_RATE, Math.round(cp.ind.rate)); setL(AIR.DP, Math.round(cp.ind.dp * 100) / 100);
    setL(AIR.LAND_ELEV, cp.elev); setL(AIR.ELEV_DISP, cp.disp); setL(AIR.ELEV_CODE, cp.code);
    setL(AIR.OUTFLOW, Math.round(Math.max(cp.aft, cp.fwd) * 100) / 100); setL(AIR.OUTFLOW_AFT, Math.round(cp.aft * 100) / 100); setL(AIR.OUTFLOW_FWD, Math.round(cp.fwd * 100) / 100);
    setL(AIR.CPCS_PHASE, cp.phase); setL(AIR.CAB_TARGET, cp.target);
    setL(AIR.CAB_ALT_BKUP, Math.round(cp.cabB)); setL(AIR.CAB_RATE_BKUP, Math.round(cp.rateB)); setL(AIR.CAB_WARN, b(cp.warn));
    setL(AIR.SIMCAB, Math.round(this.sim.simCab));
    setL(CPCS.AUTO_FAIL, b(cp.autoFail)); setL(CPCS.MISCOMPARE, b(cp.miscompare)); setL(CPCS.DIFF, b(cp.diffAlert(ground))); setL(CPCS.M_CPCS, cp.maint);
    // ---------------------------------------------------------------- oxygen state
    setL(AIR.OXY_PAX, !ox.powered ? -1 : (on('OXY_PAX_SUPPLY') ? 0 : (ox.solenoid ? 2 : 1))); setL(AIR.OXY_MASKS, b(ox.dropped));
    setL(OXY.QTY_1, ox.qty[0]); setL(OXY.QTY_2, ox.qty[1]); setL(OXY.QTY_FAIL_1, b(ox.qtyFail[0])); setL(OXY.QTY_FAIL_2, b(ox.qtyFail[1]));
    setL(OXY.CREW_LOW, b(ox.crewLow)); setL(OXY.PAX_LOW, b(ox.paxLow)); setL(OXY.DROP_OUT_AUTO, b(ox.dropOutAuto));
    setL(OXY.CREW_PSI, Math.round(ox.crewPsi)); setL(OXY.PAX_PSI, r1(ox.paxPsi)); setL(OXY.BOTTLE_PSI, Math.round(ox.psi));
    setL(OXY.QTY_LOW, b(ox.qtyLow())); setL(OXY.CREW_MODE, ox.crewOn);
    setL(CPCS.M_OXY, 0);
  }
}
