// DO328JET EFB - Failures app aircraft overview (v1.84; the author: "less of a long settings looking list and something more graphic"): one pin
// per system at the place it lives on our top view (efb/acplan.ts), the two engines as places of their own (everything on that engine:
// engine, fire, generator / alternator, bleed), and every failure tinting the part of the airframe it belongs to.
import { FailDef, FailGroup } from '../../shared/Failures';
import { PinDef, planPt } from '../acplan';
import { PlanPart } from '../acplanData';

export type FailZone = FailGroup | 'eng:L' | 'eng:R';
export interface FPin extends PinDef { zone: FailZone }

const NOSE = planPt(0, 7.8), WSH = planPt(-0.35, 6.9), AVB = planPt(0, 5.6), MAIN = planPt(1.0, 4.41), CAB = planPt(-0.5, 2.2);
const COWL_L = planPt(3.56, 1.35), COWL_R = planPt(-3.56, 1.35), TANK_R = planPt(-6.0, 0.0), HYD_A = planPt(1.23, -1.62), HYD_B = planPt(-1.23, -1.62);
const MLG_R = planPt(-0.49, -0.79), O2 = planPt(-1.2, -2.38), BAG = planPt(1.0, -5.92), FLAP_R = planPt(-4.6, -1.15), APU = planPt(0, -12.1);

export const FPINS: FPin[] = [
  { id: 'inst', zone: 'Flight Instruments', label: 'Instruments', icon: 'gauge', at: [NOSE], pin: [640, 330], lab: 'l' },
  { id: 'elec', zone: 'Electrical', label: 'Electrical', icon: 'bolt', at: [AVB], pin: [640, 590], lab: 'l' },
  { id: 'doors', zone: 'Doors', label: 'Doors', icon: 'door', at: [MAIN], pin: [640, 850], lab: 'l' },
  { id: 'engL', zone: 'eng:L', label: 'LH engine', icon: 'engine', at: [COWL_L], pin: [844, 1030] },
  { id: 'engR', zone: 'eng:R', label: 'RH engine', icon: 'engine', at: [COWL_R], pin: [1556, 1030] },
  { id: 'hyd', zone: 'Hydraulics', label: 'Hydraulics', icon: 'hyd', at: [HYD_A, HYD_B], pin: [640, 1430], lab: 'l' },
  { id: 'fire', zone: 'Fire', label: 'Fire', icon: 'flame', at: [BAG], pin: [640, 1700], lab: 'l' },
  { id: 'apu', zone: 'APU', label: 'APU', icon: 'apu', at: [APU], pin: [640, 2150], lab: 'l' },
  { id: 'ice', zone: 'Ice & Rain', label: 'Ice & rain', icon: 'svcDeice', at: [WSH], pin: [1730, 330], lab: 'r' },
  { id: 'air', zone: 'Air & Pressurization', label: 'Air & press.', icon: 'air', at: [CAB], pin: [1730, 570], lab: 'r' },
  { id: 'fuel', zone: 'Fuel', label: 'Fuel', icon: 'fuel', at: [TANK_R], pin: [1730, 810], lab: 'r' },
  { id: 'gear', zone: 'Landing Gear', label: 'Gear & brakes', icon: 'wheel', at: [MLG_R], pin: [1730, 1430], lab: 'r' },
  { id: 'oxy', zone: 'Oxygen', label: 'Oxygen', icon: 'oxygen', at: [O2], pin: [1730, 1660], lab: 'r' },
  { id: 'ctl', zone: 'Flight Controls', label: 'Flight controls', icon: 'yoke', at: [FLAP_R], pin: [1730, 1890], lab: 'r' },
];

const side = (d: FailDef): 'L' | 'R' | '' => /(_LH|_L)$/.test(d.id) ? 'L' : /(_RH|_R)$/.test(d.id) ? 'R' : '';
const ON_ENGINE = /^(FLAMEOUT|ENG|STALL|START|FIRE|LOOP|GEN|ALT|PRECOOL|REG|MDSOV|BLEED_LEAK)_(LH|RH)$/;

/** the failures a pin opens (engines: everything mounted on that engine) */
export function inZone(d: FailDef, z: FailZone): boolean {
  if (z === 'eng:L' || z === 'eng:R') { return ON_ENGINE.test(d.id) && side(d) === z.slice(4); }
  return d.group === z;
}
export const zoneTitle = (z: FailZone): string => z === 'eng:L' ? 'LH Engine' : z === 'eng:R' ? 'RH Engine' : z;

/** where a failure is on the airframe (tinted on the overview) */
export function partsFor(d: FailDef): PlanPart[] {
  const s = side(d), id = d.id;
  const nac: PlanPart[] = s === 'L' ? ['nacL'] : s === 'R' ? ['nacR'] : [];
  if (ON_ENGINE.test(id)) { return nac; }
  switch (d.group) {
    case 'Fire': return id.indexOf('APU') >= 0 ? ['secTail'] : ['secAft'];
    case 'Electrical': return id === 'GEN_APU' ? ['secTail'] : ['secNose'];
    case 'Fuel': return s === 'L' ? ['wingL'] : s === 'R' ? ['wingR'] : ['secCtr'];
    case 'Hydraulics': return ['secCtr'];
    case 'Air & Pressurization':
      if (/^(PACK|HX_FAN|XBLEED)/.test(id)) { return ['secCtr']; }
      if (id === 'APU_BLEED_LEAK') { return ['secTail']; }
      if (/^(TCV_CKP|FAN_)/.test(id)) { return ['secNose']; }
      if (id === 'REC_FAN_AFT') { return ['secAft']; }
      return ['secFwd', 'secAft'];
    case 'Oxygen': return ['secAft'];
    case 'Ice & Rain': return id === 'DEICE' ? ['wingL', 'wingR', 'tail'] : /^HORN/.test(id) ? ['tail'] : ['secNose'];
    case 'Flight Instruments': return ['secNose'];
    case 'Flight Controls': return ['wingL', 'wingR'];
    case 'Landing Gear': return /^NWS/.test(id) ? ['secNose'] : ['secCtr'];
    case 'APU': return ['secTail'];
    case 'Doors': return ['secFwd'];
    default: return [];
  }
}
