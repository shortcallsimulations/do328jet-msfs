/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB (v0.51) - the REFUEL / DEFUEL panel of the RH wing leading edge, drawn for the iPad (Ground app > Refuel).  Our own
// drawing of the panel's layout (TMJ Fuel Fig. 15, T-FU p21; F-FU p3-4): AUTOMATIC field - HI LEVEL WARNING lights, FUEL QUANTITY
// REMAINING displays, LBS / KGS lights, PRESELECTED QTY with the INC / DEC toggle; MANUAL field - REFUELING VALVES CLSD / OPEN lights,
// REFUEL / AUTO / DEFUEL toggles, guarded INTERTANK XFER; MASTER toggle on the top edge.  Behind it: the access panel (closed = a
// cover to tap open; closing it switches MASTER off).  The logic is the systems host's (RefuelLogic) - this only reads / writes L:vars.
import { REFUEL_DOOR, RF } from '../../shared/Fuel';
import { el, onTap } from '../ui';
import { LB_KG, UNITS_KG } from '../../shared/Units';

const num = (n: string, u = 'number'): number => { try { return (SimVar.GetSimVarValue(n, u) as number) || 0; } catch (e) { return 0; } };
const setL = (n: string, v: number): void => { try { SimVar.SetSimVarValue(n, 'number', v); } catch (e) { /* preview */ } };

/** hold-to-act zone: mousedown sets the L:var, mouseup / leave releases it */
function hold(e: HTMLElement, lv: string, v: number): void {
  let on = false;
  const down = (ev: Event): void => { ev.stopPropagation(); on = true; setL(lv, v); e.classList.add('press'); };
  const up = (): void => { if (on) { on = false; setL(lv, 0); } e.classList.remove('press'); };
  e.addEventListener('mousedown', down); e.addEventListener('mouseup', up); e.addEventListener('mouseleave', up);
}

/** 2- or 3-position toggle: base + lever; `pos` -1 / 0 / +1 maps to down / centre / up (or left / centre / right when horizontal) */
class Toggle {
  public root: HTMLElement; private lever: HTMLElement;
  constructor(parent: HTMLElement, cls: string, private horiz = false) {
    this.root = el('div', 'rp-tg ' + cls + (horiz ? ' h' : ''), parent);
    el('div', 'rp-tg-nut', this.root); this.lever = el('div', 'rp-tg-lv', this.root);
  }
  public set(pos: number): void { this.lever.className = 'rp-tg-lv ' + (pos > 0 ? 'p1' : pos < 0 ? 'm1' : 'z'); }
  /** tap zones (thirds) -> position */
  public zones(fn: (pos: number) => void, three = true): void {
    const z = el('div', 'rp-zones' + (this.horiz ? ' h' : ''), this.root);
    const order = this.horiz ? [-1, 0, 1] : [1, 0, -1];
    for (const p of (three ? order : [order[0], order[2]])) { const d = el('div', 'rp-zone', z); onTap(d, () => fn(p)); }
  }
}

export interface RefuelPanel { root: HTMLElement; update(now: number): void }

export function refuelPanel(parent: HTMLElement): RefuelPanel {
  const wrap = el('div', 'rp-wrap', parent);
  const P = el('div', 'rp', wrap);
  // ---------------------------------------------------------------- MASTER on the top edge
  const top = el('div', 'rp-top', P);
  el('div', 'rp-lbl small', top, 'MASTER');
  const master = new Toggle(top, 'rp-t-master');
  master.zones((p) => setL(RF.MASTER, p > 0 ? 1 : 0), false);
  el('div', 'rp-lbl tiny', top, 'ON ▲  ▼ OFF');
  const body = el('div', 'rp-body', P);
  // ---------------------------------------------------------------- AUTOMATIC field
  const A = el('div', 'rp-auto', body);
  const hdr = el('div', 'rp-row', A); el('div', 'rp-lbl big', hdr, 'LEFT'); el('div', 'rp-lbl big', hdr, 'RIGHT');
  const hiRow = el('div', 'rp-row hi', A);
  const hiL = el('div', 'rp-lamp red', hiRow); el('div', 'rp-lbl small c', hiRow, 'HI LEVEL\nWARNING'); const hiR = el('div', 'rp-lamp red', hiRow);
  el('div', 'rp-lbl small c', A, 'FUEL QUANTITY REMAINING');
  const dRow = el('div', 'rp-row', A);
  const dispL = el('div', 'rp-disp', dRow); const dispR = el('div', 'rp-disp', dRow);
  const uRow = el('div', 'rp-row units', A);
  const lbs = el('div', 'rp-pill', uRow); const kgs = el('div', 'rp-pill', uRow);
  const uLab = el('div', 'rp-row units', A); el('div', 'rp-lbl tiny', uLab, 'LBS'); el('div', 'rp-lbl tiny', uLab, 'KGS');
  el('div', 'rp-lbl small', A, 'PRESELECTED QTY');
  const pRow = el('div', 'rp-row pre', A);
  const disp = el('div', 'rp-disp wide', pRow);
  const incW = el('div', 'rp-inc', pRow); el('div', 'rp-lbl tiny', incW, 'INC');
  const inc = new Toggle(incW, 'rp-t-inc'); el('div', 'rp-lbl tiny', incW, 'DEC');
  const iz = el('div', 'rp-zones', inc.root); hold(el('div', 'rp-zone', iz), RF.INC, 1); hold(el('div', 'rp-zone', iz), RF.INC, -1);
  el('div', 'rp-cap', A, 'AUTOMATIC');
  el('div', 'rp-de', A, 'DATA ENTRY');
  // ---------------------------------------------------------------- MANUAL field
  const M = el('div', 'rp-man', body);
  const mh = el('div', 'rp-row', M); el('div', 'rp-lbl big', mh, 'LEFT'); el('div', 'rp-lbl big', mh, 'RIGHT');
  el('div', 'rp-lbl small c', M, 'REFUELING VALVES');
  const cRow = el('div', 'rp-row valves', M);
  const clsL = el('div', 'rp-lamp grn hz', cRow); el('div', 'rp-lbl tiny', cRow, 'CLSD'); const clsR = el('div', 'rp-lamp grn hz', cRow);
  const oRow = el('div', 'rp-row valves', M);
  const opL = el('div', 'rp-lamp grn vt', oRow); el('div', 'rp-lbl tiny', oRow, 'OPEN'); const opR = el('div', 'rp-lamp grn vt', oRow);
  const sRow = el('div', 'rp-row sw', M);
  const swL = new Toggle(sRow, 'rp-t-side'); el('div', 'rp-lbl tiny c', sRow, 'REFUEL\nA\nU\nT\nO\nDEFUEL'); const swR = new Toggle(sRow, 'rp-t-side');
  swL.zones((p) => setL(RF.SW_L, p)); swR.zones((p) => setL(RF.SW_R, p));
  el('div', 'rp-lbl small c', M, 'INTERTANK XFER');
  const xRow = el('div', 'rp-row xfer', M);
  el('div', 'rp-lbl tiny', xRow, 'TO\nLH'); const xfer = new Toggle(xRow, 'rp-t-xfer guarded', true); el('div', 'rp-lbl tiny', xRow, 'TO\nRH');
  xfer.zones((p) => setL(RF.XFER, p));
  el('div', 'rp-lbl tiny c', M, 'OFF');
  el('div', 'rp-cap', M, 'MANUAL');
  // ---------------------------------------------------------------- access panel cover
  const cover = el('div', 'rp-cover', wrap);
  el('div', 'rp-cover-t', cover, 'PRESSURE FUELING');
  el('div', 'rp-cover-s', cover, 'Access panel closed - tap to open');
  onTap(cover, () => setL(REFUEL_DOOR, 100));

  const digits = (e: HTMLElement, v: string): void => { if (e.textContent !== v) { e.textContent = v; } };
  const lamp = (e: HTMLElement, on: boolean): void => { e.classList.toggle('on', on); };
  return {
    root: wrap,
    update(now: number): void {
      const door = num(REFUEL_DOOR) > 50, pw = Math.round(num(RF.POWER)), live = pw !== 0;
      cover.style.display = door ? 'none' : '';
      master.set(num(RF.MASTER) > 0.5 ? 1 : -1);
      const flash = Math.floor(now / 400) % 2 === 0;
      const hi = (e: HTMLElement, k: string): void => { const h = Math.round(num(k)); lamp(e, h === 1 || (h === 2 && flash)); };
      hi(hiL, RF.HI_L); hi(hiR, RF.HI_R);
      // v0.54: each display is its processor's own reading (FqLogic); a failed processor shows dashes and PRESELECTED QTY 'HELP' (T-FU p35)
      const gL = Math.round(num('L:DO328_FUEL_FQ_GAUGE_L')), gR = Math.round(num('L:DO328_FUEL_FQ_GAUGE_R'));
      // v0.59: the panel shows the aircraft's weight units (EFB operator option) - LBS or KGS light, digits converted
      const kg = num(UNITS_KG) > 0.5, cv = (lb: number): string => String(Math.round(kg ? lb * LB_KG : lb));
      digits(dispL, live && (pw & 1) ? (gL < 0 ? '----' : cv(gL)) : '');
      digits(dispR, live && (pw & 2) ? (gR < 0 ? '----' : cv(gR)) : '');
      lamp(lbs, live && !kg); lamp(kgs, live && kg);
      const help = ((pw & 1) !== 0 && gL < 0) || ((pw & 2) !== 0 && gR < 0);
      digits(disp, live ? (help ? 'HELP' : cv(num('L:DO328_FUEL_PRESEL'))) : '');
      inc.set(Math.round(num(RF.INC)));
      // valve lights: OPEN with the valve open; CLSD otherwise (also with no pressure / suction on the coupling, F-FU p4)
      const vL = num(RF.VALVE_L) > 0.5, vR = num(RF.VALVE_R) > 0.5;
      lamp(opL, live && (pw & 1) !== 0 && vL); lamp(clsL, live && (pw & 1) !== 0 && !vL);
      lamp(opR, live && (pw & 2) !== 0 && vR); lamp(clsR, live && (pw & 2) !== 0 && !vR);
      swL.set(Math.round(num(RF.SW_L))); swR.set(Math.round(num(RF.SW_R))); xfer.set(Math.round(num(RF.XFER)));
      P.classList.toggle('dark', !live);
    },
  };
}
