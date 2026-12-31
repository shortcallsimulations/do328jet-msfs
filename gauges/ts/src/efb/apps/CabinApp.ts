/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - Cabin app (v1.31; the author: "I'd like to have the flight attendant panel as an app on the EFB").  The attendant panel
// 19VE on the iPad: its levers write the same L:vars as the panel's own (CabinLogic FA_SW: lever position = (L + default) % positions,
// so the panel and the app always agree), its lamps (ON / NOT ARM, CALL L H / R H / TOILET / CAPT, WATER / WASTE) and LAMP TEST, the
// TEMP ADJUST knob (+-5 deg C on the cabin target in AUTO).  Plus what the attendant does around it: the cabin map (reading light per
// seat - a tap toggles it while that side's PSU channel is powered; calls per row), the calls list (cancel, call the flight deck), the
// lavatory lock and the flight deck door (key from the cabin), and the passenger information panel.  Systems: CabinLogic / MiscLogic.
import { AIR, CAB, LTS, MISC } from '../../shared/LVars';
import { FA_SW, FaSw, faPos } from '../../systems/CabinLogic';
import { Layout, Seat, layoutOf, seatsFor } from '../../shared/Wb';
import { AppDef, Shell } from '../Shell';
import { button, page, row, section, segmented, stepper } from '../kit';
import { el, onTap } from '../ui';

const num = (n: string): number => { try { return SimVar.GetSimVarValue(n, 'number') as number || 0; } catch (e) { return 0; } };
const setL = (n: string, v: number): void => { try { SimVar.SetSimVarValue(n, 'number', v); } catch (e) { /* preview */ } };
const on = (n: string): boolean => num(n) > 0.5;

/** lever to position p (0 = lever up), the way the panel's click spot writes it */
export const setFa = (id: FaSw, p: number): void => { const [n, d] = FA_SW[id]; setL(CAB.FA(id), (((p - d) % n) + n) % n); };

/** a map seat's PSU ids: reading light (RH / LH-double PSUs: W window, A aisle) and the row's attendant call */
export function psuOf(s: Seat, lay: Layout): { rdg: string; call: string; side: 'L' | 'R' } {
  if (s.side === 'R') { const r = s.id.slice(0, 3); return { rdg: r + (s.win ? 'W' : 'A'), call: r, side: 'R' }; }
  if (lay === 32 && s.row === 11) { return { rdg: s.win ? 'L11W' : 'L11A', call: 'L11D', side: 'L' }; }
  return { rdg: s.id, call: s.id, side: 'L' };
}
const callName = (c: string): string => c === 'LAV' ? 'Lavatory' : `${c[0] === 'R' ? 'RH' : 'LH'} row ${parseInt(c.slice(1, 3), 10)}`;

const LEVERS: { id: FaSw; label: string; items: string[]; sub?: string }[] = [
  { id: 'CAB_LHRH', label: 'Cabin LH / RH', items: ['ON', 'OFF'], sub: 'Sidewall strips' },
  { id: 'CAB_CENT', label: 'Cabin centre', items: ['ON', 'OFF'], sub: 'Ceiling strip' },
  { id: 'CAB_DIM', label: 'Cab dim', items: ['100 %', '50 %', '10 %'] },
  { id: 'BOARDING', label: 'Boarding', items: ['ON', 'OFF', 'TIMER'] },
  { id: 'STAIR', label: 'Stair', items: ['ON', 'OFF', 'AUTO'], sub: 'AUTO: with the passenger door open' },
];
const READ: { id: FaSw; label: string; items: string[] }[] = [
  { id: 'READ_LH', label: 'Reading LH', items: ['ON', 'OFF'] },
  { id: 'READ_RH', label: 'Reading RH', items: ['ON', 'OFF'] },
  { id: 'READ_TEST', label: 'Reading test', items: ['TEST', 'OFF'] },
];
const LAMP_GROUPS: [string, [string, string, boolean][]][] = [     // [group, [lamp key, legend, amber]]
  ['EMER LTS', [['ON', 'ON', false], ['NOTARM', 'NOT\nARM', true]]],
  ['CALL', [['CALL_L', 'L\nH', false], ['CALL_R', 'R\nH', false], ['TOILET', 'TOILET', false], ['CAPT', 'CAPT', false]]],
  ['SIGNS', [['WATER', 'WATER\nLEVEL\nLOW', false], ['WASTE', 'WASTE\nTANK\nFULL', false]]],
];

export function cabinApp(): AppDef {
  let paint: (() => void) | null = null;
  return { id: 'cabin', name: 'Cabin', icon: 'cabin', tile: 't-cab', build: (root, shell) => { paint = build(root, shell); }, onOpen: () => { if (paint) { paint(); } } };
}

function build(root: HTMLElement, shell: Shell): () => void {
  const pv = page(root, { title: 'Cabin' });
  const body = pv.body;
  el('div', 'cab-sub', body, 'Flight attendant panel');
  const painters: (() => void)[] = [];
  // ---------------------------------------------------------------- the panel's lamps + LAMP TEST
  const fa = el('div', 'fa-panel', body);
  const lampEls: [string, HTMLElement][] = [];
  for (const [g, lamps] of LAMP_GROUPS) {
    const grp = el('div', 'fa-grp', fa); el('div', 'fa-grp-t', grp, g); const row_ = el('div', 'fa-lamps', grp);
    for (const [k, legend, amber] of lamps) {
      const l = el('div', 'fa-lamp' + (amber ? ' amb' : ''), row_);
      legend.split('\n').forEach(t => el('div', '', l, t));
      lampEls.push([k, l]);
    }
  }
  const tg = el('div', 'fa-grp fa-grp-test', fa); el('div', 'fa-grp-t', tg, 'LAMP TEST');
  const tb = el('div', 'fa-test', tg, 'PUSH');
  const hold = (v: number): void => { setL(CAB.FA_LAMPTEST, v); tb.classList.toggle('press', v > 0); };
  tb.addEventListener('mousedown', () => hold(1)); tb.addEventListener('mouseup', () => hold(0)); tb.addEventListener('mouseleave', () => { if (on(CAB.FA_LAMPTEST)) { hold(0); } });
  painters.push(() => { for (const [k, l] of lampEls) { l.classList.toggle('on', on(CAB.FA_LT(k))); } });
  // ---------------------------------------------------------------- levers
  const lever = (list: HTMLElement, d: { id: FaSw; label: string; items: string[]; sub?: string }): ReturnType<typeof row> => {
    const r = row(list, { label: d.label, sub: d.sub, cls: 'cab-row' });
    const sg = segmented(r.root, d.items, faPos(d.id), (i) => { setFa(d.id, i); setTimeout(paint, 120); });
    let last = -1;
    painters.push(() => { const p = faPos(d.id); if (p !== last) { sg.set(p); last = p; } });
    return r;
  };
  const lLt = section(body, 'Cabin lights', 'The cabin strips start about 3 s after switching on. BOARDING ON lights the entrance domes and the toilet light; TIMER runs the 3-minute relay (also the cockpit dome’s TIMER).');
  const rows: Record<string, ReturnType<typeof row>> = {};
  for (const d of LEVERS) { rows[d.id] = lever(lLt, d); }
  painters.push(() => {
    const t = Math.round(num(LTS.CKP_TIMER)); const r = rows.BOARDING;
    r.sub.textContent = t > 0 ? `Timer ${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')} left` : ''; r.sub.style.display = t > 0 ? '' : 'none';
  });
  // ---------------------------------------------------------------- cabin map: reading lights + calls
  const sMap = section(body, 'Passenger service units', 'Tap a seat to switch its reading light. A row with an attendant call is ringed. READING LH / RH OFF switches that side’s units off and clears its reading lights and calls.');
  const cab = el('div', 'cabin cab-psu', sMap);
  const X0 = 3.25, PX = 44.5, x = (sta: number): number => 16 + (sta - X0) * PX;
  el('div', 'cab-hull', cab); el('div', 'cab-aisle', cab);
  const crew = (label: string, sta: number, top: number): void => { const e = el('div', 'seat crew', cab, label); e.style.left = (x(sta) - 13) + 'px'; e.style.top = top + 'px'; };
  crew('CA', 3.84, 118); crew('FO', 3.84, 14); crew('FA', 5.20, 82);
  const lav = el('div', 'cab-lav', cab, 'LAV'); lav.style.left = (x(15.35) - 4) + 'px';
  let seatEls: { e: HTMLElement; p: ReturnType<typeof psuOf> }[] = []; let lay: Layout | 0 = 0;
  const drawSeats = (): void => {
    seatEls.forEach(s => s.e.remove()); seatEls = []; lay = layoutOf(num(CAB.LAYOUT));
    for (const s of seatsFor(lay)) {
      const e = el('div', 'seat', cab); e.style.left = (x(s.sta) - 13) + 'px';
      e.style.top = s.side === 'L' ? (s.win ? '118px' : '88px') : (s.win ? '14px' : '44px');
      el('span', '', e, String(s.row));
      const p = psuOf(s, lay);
      onTap(e, () => {
        if (!on(p.side === 'L' ? CAB.PSU_PWR_L : CAB.PSU_PWR_R)) {
          shell.toast('No power on that side', `READING ${p.side}H is OFF (or its bus is unpowered).`, 'info', { app: 'Cabin', icon: 'cabin' }); return;
        }
        setL(CAB.RDG(p.rdg), on(CAB.RDG(p.rdg)) ? 0 : 1); setTimeout(paint, 80);
      });
      seatEls.push({ e, p });
    }
  };
  const leg = el('div', 'cab-legend', sMap);
  el('span', 'lg-rdg', leg); el('span', '', leg, 'Reading light'); el('span', 'lg-call', leg); el('span', '', leg, 'Attendant call');
  painters.push(() => {
    if (layoutOf(num(CAB.LAYOUT)) !== lay) { drawSeats(); }
    const tL = on(CAB.RDG_TEST_L), tR = on(CAB.RDG_TEST_R);
    for (const { e, p } of seatEls) {
      e.classList.toggle('rdg', on(CAB.RDG(p.rdg)) || (p.side === 'L' ? tL : tR));
      e.classList.toggle('call', on(CAB.CALL(p.call)));
      e.classList.toggle('off', !on(p.side === 'L' ? CAB.PSU_PWR_L : CAB.PSU_PWR_R));
    }
    lav.classList.toggle('call', on(CAB.LAV_CALL)); lav.classList.toggle('occ', on(CAB.OCC));
  });
  const lRd = section(body);
  for (const d of READ) { lever(lRd, d); }
  // ---------------------------------------------------------------- calls
  const lCall = section(body, 'Calls', 'Each new call sounds the cabin chime. The flight deck’s CABIN or EMER call lights CAPT; Call flight deck flashes the CABIN call light on the overhead.');
  const callBox = el('div', '', lCall);
  const rFd = row(lCall, { label: 'Flight deck', sub: '', cls: 'cab-row' });
  const fdBtn = button(rFd.root, 'Call', { small: true }, () => {
    const inc = Math.round(num(MISC.CALL_IN)); setL(MISC.CALL_IN, (inc & 2) ? inc & ~2 : inc | 2); setTimeout(paint, 80);
  });
  const quick = el('div', 'row quick', lCall);
  button(quick, 'Cancel all calls', { small: true }, () => { for (const c of activeCalls()) { cancel(c); } setTimeout(paint, 80); });
  const allCalls = (): string[] => {
    const L = lay === 30 ? ['L01', 'L02B', 'L03B', 'L04B', 'L05B', 'L07', 'L08', 'L09', 'L10', 'L11'] : lay === 32 ? ['L01', 'L02', 'L03', 'L04', 'L05', 'L06', 'L07', 'L08', 'L09', 'L10', 'L11D']
      : ['L01', 'L02', 'L03', 'L04', 'L05', 'L06', 'L07', 'L08', 'L09', 'L10', 'L11'];
    return [...L, ...Array.from({ length: 10 }, (_, k) => `R${String(k + 1).padStart(2, '0')}`), 'LAV'];
  };
  const activeCalls = (): string[] => allCalls().filter(c => on(c === 'LAV' ? CAB.LAV_CALL : CAB.CALL(c)));
  const cancel = (c: string): void => setL(c === 'LAV' ? CAB.LAV_CALL : CAB.CALL(c), 0);
  const lab = (c: string): string => { if (c === 'LAV') { return 'Lavatory'; } const s = seatsFor(lay || 31).find(z => psuOf(z, lay || 31).call === c); return s ? `${s.side}H row ${s.row}` : callName(c); };
  let callKey = '';
  painters.push(() => {
    const act = activeCalls(); const k = act.join();
    if (k !== callKey) {
      callKey = k; callBox.innerHTML = '';
      if (!act.length) { row(callBox, { label: 'No passenger calls' }); }
      for (const c of act) {
        const r = row(callBox, { label: lab(c), icon: 'bell', tile: 't-orange', cls: 'cab-row' });
        button(r.root, 'Cancel', { small: true }, () => { cancel(c); setTimeout(paint, 80); });
      }
    }
    const inc = Math.round(num(MISC.CALL_IN)), out = Math.round(num(MISC.CALL));
    const calling = (inc & 2) !== 0, capt = (out & 3) !== 0;
    rFd.sub.textContent = calling ? 'Calling the flight deck…' : capt ? 'The flight deck is calling the cabin (CAPT)' : 'Cabin call to the flight deck';
    rFd.sub.style.display = '';
    (fdBtn.querySelector('span') as HTMLElement).textContent = calling ? 'Cancel' : 'Call';
  });
  // ---------------------------------------------------------------- emergency lights
  const lEm = section(body, 'Emergency lights', 'ON switches the emergency lights on. ARM: they come on by themselves on a loss of power when the cockpit EMER LIGHTS switch is ARMED. The NOT ARM light shows that switch OFF.');
  lever(lEm, { id: 'EMG', label: 'Emergency lights', items: ['ON', 'ARM'] });
  const rEmS = row(lEm, { label: 'Status' });
  painters.push(() => { const e = on(LTS.EMG); rEmS.set(e ? 'On' : on(CAB.FA_LT('NOTARM')) ? 'Not armed' : 'Off', e ? 'green' : on(CAB.FA_LT('NOTARM')) ? 'orange' : ''); });
  // ---------------------------------------------------------------- temperature
  const lT = section(body, 'Cabin temperature', 'TEMP ADJUST trims the cabin target by up to 5 °C either way while the cockpit CABIN selector is in AUTO.');
  const rTc = row(lT, { label: 'Cabin', sub: '' });
  const rAdj = row(lT, { label: 'Temp adjust', value: '' });
  stepper(rAdj, (dd) => { const v = Math.max(-1, Math.min(1, Math.round((num(CAB.FA_TEMP) + dd * 0.1) * 10) / 10)); setL(CAB.FA_TEMP, v); setTimeout(paint, 60); });
  painters.push(() => {
    const t = num(AIR.T_CAB), s = num(AIR.T_CAB_SEL), a = num(CAB.FA_TEMP) * 5;
    rTc.set(isFinite(t) && t !== 0 ? `${t.toFixed(1)} °C` : '--');
    rTc.sub.textContent = s ? `Target ${s.toFixed(1)} °C` : ''; rTc.sub.style.display = s ? '' : 'none';
    rAdj.set(Math.abs(a) < 0.05 ? '0.0 °C' : `${a > 0 ? '+' : '−'}${Math.abs(a).toFixed(1)} °C ${a > 0 ? 'warmer' : 'cooler'}`);
  });
  // ---------------------------------------------------------------- doors: flight deck door + lavatory
  const lD = section(body, 'Doors', 'From the cabin the flight deck door opens with the key only; it latches and locks itself when closed. The attendant can unlock an occupied lavatory from outside.');
  const rFcd = row(lD, { label: 'Flight deck door', icon: 'door', tile: 't-indigo', cls: 'cab-row' });
  const fcdBtn = button(rFcd.root, 'Unlock', { small: true }, () => { setL(CAB.FCD, Math.round(num(CAB.FCD)) >= 1 ? 0 : 2); setTimeout(paint, 80); });
  const rFlap = row(lD, { label: 'Decompression flap', sub: 'Reset on the ground', cls: 'cab-row' });
  button(rFlap.root, 'Reset', { small: true }, () => setL(CAB.FCD_FLAP_RST, 1));
  const rLav = row(lD, { label: 'Lavatory', icon: 'svcLav', tile: 't-teal', cls: 'cab-row' });
  const lavBtn = button(rLav.root, 'Unlock', { small: true }, () => { setL(CAB.LAV_LOCK, 0); setTimeout(paint, 80); });
  painters.push(() => {
    const pos = num(CAB.FCD_POS), lock = on(CAB.FCD_LOCK), cmd = Math.round(num(CAB.FCD));
    const moving = pos > 0.5 && pos < 99.5;
    rFcd.set(lock ? 'Closed · locked' : moving ? (cmd >= 1 ? 'Opening…' : 'Closing…') : pos >= 99.5 ? 'Open' : 'Closed', lock ? '' : 'orange');
    (fcdBtn.querySelector('span') as HTMLElement).textContent = cmd >= 1 ? 'Close' : 'Unlock';
    rFlap.root.style.display = num(CAB.FCD_FLAP) > 50 ? '' : 'none';
    const lk = on(CAB.LAV_LOCK), open = num(CAB.LAV_DOOR) > 1;
    rLav.set(lk ? 'Occupied' : open ? 'Door open' : 'Vacant', lk ? 'orange' : '');
    lavBtn.style.display = lk ? '' : 'none';
  });
  // ---------------------------------------------------------------- passenger information panel (FA seat)
  const lI = section(body, 'Information panel', 'The lights above the attendant seat. NO SMOKING and FASTEN SEAT BELT follow the cockpit SIGNS switches; EXIT lights with the emergency lights.');
  const info = el('div', 'info-lamps', lI);
  const infoEls: [string, HTMLElement][] = [];
  for (const [lv, t] of [[LTS.NOSMOKING, 'NO SMOKING'], [LTS.SEATBELT, 'FASTEN SEAT BELT'], [CAB.OCC, 'TOILET OCCUPIED'], [LTS.EMG, 'EXIT']] as [string, string][]) {
    const e = el('div', 'info-lamp', info, t); infoEls.push([lv, e]);
  }
  painters.push(() => { for (const [lv, e] of infoEls) { e.classList.toggle('on', on(lv)); } });
  // ---------------------------------------------------------------- 5 Hz
  drawSeats();
  const paint = (): void => { for (const p of painters) { try { p(); } catch (e) { /* keep */ } } };
  shell.tick(() => { if (shell.isOpen('cabin')) { paint(); } });
  paint();
  return paint;
}
