/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - Weight & Balance app (v0.45): seat map (tap a seat), bags / cargo / bins / fuel steppers, loadsheet with the CG
// envelope, limit checks; 'Apply' writes the payload stations and the tank quantities into the sim, 'Send to FMS' fills PERF INIT.
// Model: shared/Wb.ts (limits from the TCDS; the CG envelope is ESTIMATED until the AFM page is in hand - said on the page).
// v1.99T (the author 2026-11-19: take-off trim per CG, on the loadsheet only): 'Takeoff trim' line from the take-off CG (shared/ToTrim.ts,
// PROVISIONAL until the calibration flight) + the same for the aircraft's live CG.
import { LAYOUTS, LIMITS, Point, STATIONS, cgMargin, compute, fromStations, seatCount, seatForCg, seatsFor } from '../../shared/Wb';
import { AppDef, Shell } from '../Shell';
import { button, page, row, section, segmented, stepper } from '../kit';
import { K, STATE } from '../state';
import { el, onTap, sget, sset } from '../ui';
import { FUEL_KEYS, readFuelCfg } from '../../shared/Fuel';
import { TO_TRIM, fmtTrim, toTrim } from '../../shared/ToTrim';

const num = (n: string, u = 'number'): number => SimVar.GetSimVarValue(n, u) as number;
export function wbApp(): AppDef { return { id: 'wb', name: 'W&B', icon: 'wb', tile: 't-wb', build }; }

function build(root: HTMLElement, shell: Shell): void {
  const pv = page(root, { title: 'Weight & Balance', right: [{ label: 'Apply', bold: true, run: () => apply() }] });
  const body = pv.body;
  // ---------------------------------------------------------------- seat map
  const sCab = section(body, 'Cabin');
  const cab = el('div', 'cabin', sCab);
  const X0 = 3.25, PX = 44.5, x = (sta: number): number => 16 + (sta - X0) * PX;
  el('div', 'cab-hull', cab); el('div', 'cab-nose', cab); el('div', 'cab-aisle', cab);
  const hold = el('div', 'cab-hold', cab); hold.style.left = x(15.35) + 'px'; el('div', 'cab-hold-t', hold, 'Hold');
  const holdV = el('div', 'cab-hold-v', hold);
  // v1.17: the seat map of the load's cabin layout (30 / 31 / 32 seats) - redrawn when the layout changes
  let seatEls: HTMLElement[] = []; let seatLay = 0;
  const drawSeats = (): void => {
    seatEls.forEach(e => e.remove()); seatEls = []; seatLay = STATE.load.layout || 31;
    seatsFor(STATE.load.layout).forEach((s, i) => {
      const e = el('div', 'seat', cab); e.style.left = (x(s.sta) - 13) + 'px';
      e.style.top = s.side === 'L' ? (s.win ? '118px' : '88px') : (s.win ? '14px' : '44px');
      el('span', '', e, String(s.row));
      onTap(e, () => { STATE.load.seats[i] = !STATE.load.seats[i]; STATE.saveLoad(); });
      seatEls.push(e);
    });
  };
  drawSeats();
  const crew = (label: string, sta: number, top: number, key?: 'obs'): void => {
    const e = el('div', 'seat crew' + (key ? ' tapable' : ''), cab, label); e.style.left = (x(sta) - 13) + 'px'; e.style.top = top + 'px';
    if (key) { onTap(e, () => { STATE.load.crew.obs = STATE.load.crew.obs > 0 ? 0 : STATE.stdw.crew; STATE.saveLoad(); }); obsEl = e; }
  };
  let obsEl: HTMLElement | null = null;
  crew('CA', 3.84, 118); crew('FO', 3.84, 14); crew('OBS', 4.72, 118, 'obs'); crew('FA', 5.20, 82);
  const lPax = section(body);
  const rLay = row(lPax, { label: 'Cabin layout', sub: 'Seats in the aircraft - also in Settings > Aircraft' });
  const segLay = segmented(rLay.root, LAYOUTS.map(n => String(n)), LAYOUTS.indexOf(STATE.load.layout || 31), (i) => STATE.setLayout(LAYOUTS[i]));
  const rPax = row(lPax, { label: 'Passengers', sub: '' });
  // v0.84: every automatic seating places the passengers for the CG of the whole load (shared/Wb seatForCg); seat taps stay manual
  const seat = (n: number): void => { STATE.load.seats = seatForCg(STATE.load, n); STATE.saveLoad(); };
  stepper(rPax, (d) => seat(STATE.load.seats.filter(v => v).length + d));
  const quick = el('div', 'row quick', lPax);
  button(quick, 'Empty', { small: true }, () => seat(0));
  button(quick, 'Half', { small: true }, () => seat(Math.round(seatCount(STATE.load.layout) / 2)));
  button(quick, 'Full', { small: true }, () => seat(seatCount(STATE.load.layout)));
  button(quick, 'Re-seat', { small: true }, () => {
    seat(STATE.load.seats.filter(v => v).length);
    if (cgMargin(compute(STATE.load)) < 0) { shell.toast('CG outside the limits', 'No seating brings this load inside the CG limits. Reduce the hold load.', 'warn', { app: 'W&B', icon: 'wb' }); }
  });
  // ---------------------------------------------------------------- cargo + fuel
  const lCf = section(body, 'Cargo and fuel', 'Bags and cargo go into the aft hold (max 1,653 lb), hand baggage into the RH overhead bins (max 347 lb). Taxi and trip fuel come from the SimBrief OFP when you load one; trip fuel gives the landing weight.');
  const rBags = row(lCf, { label: 'Checked bags', icon: 'bag', tile: 't-orange' });
  stepper(rBags, (d) => { STATE.load.bags = Math.max(0, STATE.load.bags + d); STATE.saveLoad(); });
  const rCargo = row(lCf, { label: 'Cargo', icon: 'bag', tile: 't-brown' });
  stepper(rCargo, (d) => { STATE.load.cargo = Math.max(0, STATE.load.cargo + d * step(50)); STATE.saveLoad(); });
  const rBins = row(lCf, { label: 'Overhead bins', icon: 'bag', tile: 't-indigo' });
  stepper(rBins, (d) => { STATE.load.bins = Math.max(0, Math.min(LIMITS.bins, STATE.load.bins + d * step(25))); STATE.saveLoad(); });
  const rFuel = row(lCf, { label: 'Block fuel', icon: 'fuel', tile: 't-green', sub: '' });
  stepper(rFuel, (d) => { STATE.load.fuel = Math.max(0, Math.min(maxFuel(), STATE.load.fuel + d * step(250))); STATE.saveLoad(); });
  const rTrip = row(lCf, { label: 'Trip fuel', icon: 'fuel', tile: 't-teal' });
  stepper(rTrip, (d) => { const t = (STATE.load.trip || 0) + d * step(100); STATE.load.trip = t > 0 ? t : null; STATE.saveLoad(); });
  // ---------------------------------------------------------------- loadsheet
  el('div', 'list-h', body, 'Loadsheet');
  const ls = el('div', 'list loadsheet', body);
  const tbl = el('div', 'ls-tbl', ls);
  const hdr = el('div', 'ls-r head', tbl); ['', 'Weight', 'Limit', 'CG'].forEach(t => el('div', 'ls-c', hdr, t));
  const lr = (label: string): HTMLElement[] => { const r = el('div', 'ls-r', tbl); return [label, '', '', ''].map((t, i) => el('div', 'ls-c' + (i === 0 ? ' k' : ''), r, t)); };
  const rows = { dow: lr('Dry operating'), zfw: lr('Zero fuel'), tow: lr('Takeoff'), lw: lr('Landing') };
  const chart = el('div', 'env', ls);
  const checks = el('div', 'chips2', body);
  // v1.99R: calibrated per flap setting (6 test take-offs 2026-11-24, shared/ToTrim.ts): a light pull at VR, about hands-off at V2 + 10
  const sTrim = section(body, 'Takeoff trim', `Set on the ELEV ladder (FLIGHT CONTROL page) before take-off. Expect a light pull at VR and ` +
    `little force at V2 + 10. Green T/O band ND ${-TO_TRIM.band[0]} to NU ${TO_TRIM.band[1]}. ` + (TO_TRIM.calibrated ? 'From test take-offs (flaps 20: one take-off).' : 'PROVISIONAL: estimated until it is checked in flight.'));
  const rTrim = row(sTrim, { label: 'Elevator trim, flaps 12', sub: '' });
  const rTrim20 = row(sTrim, { label: 'Elevator trim, flaps 20' });
  const live = section(body, 'Aircraft now', 'Computed from the simulator’s payload stations and tank quantities. The CG limits (10 to 36 % MAC) are ESTIMATED until the AFM envelope page is available.');
  const rLive = row(live, { label: 'Gross weight / CG' }); const rLiveZ = row(live, { label: 'Zero fuel weight / CG' });
  const rLiveT = row(live, { label: 'Takeoff trim for this CG' });
  const acts = el('div', 'actions', body);
  button(acts, 'Apply to aircraft', { filled: true, icon: 'check' }, () => apply());
  button(acts, 'Send to FMS', { icon: 'send' }, () => {
    const r = compute(STATE.load);
    sset(K.PERF, `${Date.now()}|${JSON.stringify({ bow: Math.round(r.dow.lb), pax: r.pax, paxWt: Math.round(STATE.load.paxWt), cargo: Math.round(r.holdLb + STATE.load.bins) })}`);
    shell.toast('Sent to the FMS', `PERF INIT: BOW ${STATE.w(r.dow.lb)}, ${r.pax} pax, cargo ${STATE.w(r.holdLb + STATE.load.bins)}`, 'ok');
  });

  function step(lb: number): number { return STATE.units === 'kg' ? Math.round(lb / 2.2046 / 5) * 5 / 0.45359237 : lb; }
  function lbPerGal(): number { const v = num('FUEL WEIGHT PER GALLON', 'pounds'); return v > 5 ? v : 6.7; }
  function maxFuel(): number { return Math.floor(LIMITS.fuelGal * lbPerGal()); }
  function apply(): void {
    const r = compute(STATE.load);
    const fc = readFuelCfg(sget(FUEL_KEYS.CFG)), instant = fc.wbInstant;    // v0.51: or the fuel goes in through the refuel panel
    shell.alert('Apply loadsheet?', `Sets the ${STATIONS.length} payload stations (${r.pax} passengers, crew, ${STATE.w(r.holdLb)} in the hold)` +
      (instant ? ` and ${STATE.w(STATE.load.fuel)} of fuel in the simulator.` : '. The fuel goes in through the refuel panel (Ground app > Refuel).') +
      (r.ok ? '' : ' Some limits are exceeded.'), [{ label: 'Cancel' }, {
      label: 'Apply', bold: true, run: () => {
        r.stationLb.forEach((lb, i) => { SimVar.SetSimVarValue(`PAYLOAD STATION WEIGHT:${i + 1}`, 'pounds', lb); });
        if (instant) {
          const g = STATE.load.fuel / 2 / lbPerGal();
          SimVar.SetSimVarValue('FUEL TANK LEFT MAIN QUANTITY', 'gallons', g); SimVar.SetSimVarValue('FUEL TANK RIGHT MAIN QUANTITY', 'gallons', g);
        }
        shell.toast('Loadsheet applied', `GW ${STATE.w(r.ramp.lb)} · CG ${r.ramp.mac.toFixed(1)} % MAC`, 'ok');
      },
    }]);
  }
  // ---------------------------------------------------------------- envelope chart (SVG)
  const W = 290, H = 236, M0 = 4, M1 = 46, W0 = 18000, W1 = 35000;
  const cx = (mac: number): number => 36 + (mac - M0) / (M1 - M0) * (W - 74), cy = (lb: number): number => H - 26 - (lb - W0) / (W1 - W0) * (H - 40);
  function drawChart(pts: { zfw: Point; tow: Point; lw: Point | null }): void {
    // colours inline (SVG presentation attributes): no CSS on SVG elements needed in the sim's view
    const dk = shell.isDark();
    const C = dk ? { grid: '#38383A', txt: '#98989F', lbl: '#FFFFFF', env: '#0A84FF', envF: 'rgba(10,132,255,0.16)', lim: '#636366', zfw: '#0A84FF', tow: '#30D158', lw: '#FF9F0A' }
      : { grid: '#E5E5EA', txt: '#6C6C70', lbl: '#000000', env: '#007AFF', envF: 'rgba(0,122,255,0.12)', lim: '#AEAEB2', zfw: '#007AFF', tow: '#34C759', lw: '#FF9500' };
    const L = LIMITS, g: string[] = [], T = (x: number, y: number, t: string, anchor: string, col: string, size = 10, bold = false): string =>
      `<text x="${x}" y="${y}" text-anchor="${anchor}" fill="${col}" font-size="${size}" font-family="D328M, Inter, Arial" ${bold ? 'font-weight="700"' : ''}>${t}</text>`;
    for (let m = 5; m <= 45; m += 5) { g.push(`<line x1="${cx(m)}" y1="${cy(W0)}" x2="${cx(m)}" y2="${cy(W1)}" stroke="${C.grid}" stroke-width="1"/>` + (m % 10 === 0 ? T(cx(m), H - 8, String(m), 'middle', C.txt) : '')); }
    for (let w = 20000; w <= 34000; w += 2000) { g.push(`<line x1="${cx(M0)}" y1="${cy(w)}" x2="${cx(M1)}" y2="${cy(w)}" stroke="${C.grid}" stroke-width="1"/>` + (w % 4000 === 0 ? T(30, cy(w) + 4, (w / 1000) + 'k', 'end', C.txt) : '')); }
    const env = `<path d="M${cx(L.fwd)},${cy(W0)} L${cx(L.fwd)},${cy(L.mtow)} L${cx(L.aft)},${cy(L.mtow)} L${cx(L.aft)},${cy(W0)} Z" fill="${C.envF}" stroke="${C.env}" stroke-width="1.6"/>`;
    const lim = (lb: number, t: string): string => `<line x1="${cx(L.fwd)}" y1="${cy(lb)}" x2="${cx(L.aft)}" y2="${cy(lb)}" stroke="${C.lim}" stroke-width="1.2" stroke-dasharray="4 3"/>` + T(cx(L.aft) + 4, cy(lb) + 3, t, 'start', C.txt, 9);
    const p = (q: Point, col: string, t: string): string => `<circle cx="${cx(q.mac)}" cy="${cy(q.lb)}" r="6" fill="${col}" stroke="${dk ? '#000' : '#fff'}" stroke-width="2"/>` + T(cx(q.mac) - 10, cy(q.lb) + 4, t, 'end', C.lbl, 10, true);
    const vec = `<line x1="${cx(pts.zfw.mac)}" y1="${cy(pts.zfw.lb)}" x2="${cx(pts.tow.mac)}" y2="${cy(pts.tow.lb)}" stroke="${C.txt}" stroke-width="1.5" stroke-dasharray="3 3"/>`;
    chart.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" xmlns="http://www.w3.org/2000/svg">${g.join('')}${env}${lim(L.mzfw, 'MZFW')}${lim(L.mlw, 'MLW')}${lim(L.mtow, 'MTOW')}${vec}` +
      `${pts.lw ? p(pts.lw, C.lw, 'LW') : ''}${p(pts.zfw, C.zfw, 'ZFW')}${p(pts.tow, C.tow, 'TOW')}${T(W - 4, 12, '% MAC', 'end', C.txt)}</svg>`;
  }
  let lastDark: boolean | null = null;
  shell.tick(() => { if (shell.isOpen('wb') && lastDark !== shell.isDark()) { lastDark = shell.isDark(); paint(); } });
  // ---------------------------------------------------------------- paint
  const paint = (): void => {
    const l = STATE.load, r = compute(l);
    if ((l.layout || 31) !== seatLay) { drawSeats(); }
    segLay.set(LAYOUTS.indexOf(l.layout || 31));
    seatEls.forEach((e, i) => e.classList.toggle('on', !!l.seats[i]));
    if (obsEl) { obsEl.classList.toggle('on', l.crew.obs > 0); }
    holdV.textContent = STATE.w(r.holdLb);
    rPax.set(`${r.pax} / ${seatCount(l.layout)}`); rPax.sub.textContent = `${STATE.w(l.paxWt)} each incl. hand baggage · ${STATE.w(r.paxLb)}`; rPax.sub.style.display = 'block';
    rBags.set(`${l.bags} × ${STATE.w(l.bagWt)} = ${STATE.w(l.bags * l.bagWt)}`); rCargo.set(STATE.w(l.cargo)); rBins.set(STATE.w(l.bins));
    rFuel.set(STATE.w(l.fuel)); rFuel.sub.textContent = `${(l.fuel / lbPerGal()).toFixed(0)} US gal · taxi ${STATE.w(l.taxi)} · max ${STATE.w(maxFuel())}`; rFuel.sub.style.display = 'block';
    rTrip.set(l.trip ? STATE.w(l.trip) : 'not set');
    const put = (c: HTMLElement[], q: Point | null, lim: number | null): void => {
      c[1].textContent = q ? STATE.w(q.lb, false) : '—'; c[2].textContent = lim ? STATE.w(lim, false) : '';
      c[3].textContent = q ? q.mac.toFixed(1) + ' %' : '';
      c[1].className = 'ls-c' + (q && lim && q.lb > lim ? ' red' : '');
      c[3].className = 'ls-c' + (q && (q.mac < LIMITS.fwd || q.mac > LIMITS.aft) ? ' red' : '');
    };
    put(rows.dow, r.dow, null); put(rows.zfw, r.zfw, LIMITS.mzfw); put(rows.tow, r.tow, LIMITS.mtow); put(rows.lw, r.lw, LIMITS.mlw);
    drawChart({ zfw: r.zfw, tow: r.tow, lw: r.lw });
    checks.innerHTML = '';
    for (const c of r.checks) { const e = el('div', 'chk ' + (c.ok ? 'ok' : 'bad'), checks); el('span', 'dot', e); el('span', '', e, c.label); }
    const tt = toTrim(r.tow.mac, 12), t20 = toTrim(r.tow.mac, 20);
    rTrim.set(fmtTrim(tt.set), tt.inBand ? 'green' : 'orange');
    rTrim.sub.textContent = `For the takeoff CG ${r.tow.mac.toFixed(1)} % MAC` + (tt.inBand ? '' : ' - outside the T/O band, check the load'); rTrim.sub.style.display = 'block';
    rTrim20.set(fmtTrim(t20.set), t20.inBand ? 'green' : 'orange');
  };
  STATE.on(paint); paint();
  // live aircraft (5 Hz while the app is open)
  const liveUpd = (): void => {
    if (!shell.isOpen('wb')) { return; }
    const st = STATIONS.map((_, i) => num(`PAYLOAD STATION WEIGHT:${i + 1}`, 'pounds') || 0);
    const fuel = (num('FUEL TANK LEFT MAIN QUANTITY', 'gallons') + num('FUEL TANK RIGHT MAIN QUANTITY', 'gallons')) * lbPerGal();
    const f = fromStations(st, fuel);
    rLive.set(`${STATE.w(f.lb)} · ${f.mac.toFixed(1)} %`); rLiveZ.set(`${STATE.w(f.zfw.lb)} · ${f.zfw.mac.toFixed(1)} %`);
    const lt = toTrim(f.mac, 12), l20 = toTrim(f.mac, 20);
    rLiveT.set(`F12 ${fmtTrim(lt.set)} · F20 ${fmtTrim(l20.set)}`, lt.inBand && l20.inBand ? '' : 'orange');
  };
  shell.tick(liveUpd);
}
