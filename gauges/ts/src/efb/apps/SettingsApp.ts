// DO328JET EFB - Settings (v0.45): iPad-style split view - sidebar list on the left, detail pane on the right.  Appearance, brightness,
// SimBrief account, Navigraph (placeholder until the add-on is registered), weight & balance defaults, about.
import { ICON } from '../icons';
import { AppDef, Appearance, Shell } from '../Shell';
import { button, row, section, segmented, stepper, toggle } from '../kit';
import { LAYOUTS } from '../../shared/Wb';
import { K, STATE } from '../state';
import { BARO_SYNC, ENG, LTS, NWS } from '../../shared/LVars';
import { DET_NAMES, SNAP_STEPS, THR_CAL, ThrCal, axisToLever, calDefault, calString, calValid, detentAt, parseCal } from '../../shared/ThrottleCal';
const NWS_CFG = NWS.CFG;
// v0.68c: captain / F/O baro + minimums sync (0 off, 1 from CA, 2 from F/O) - the L:var drives ApLogic, DataStorage keeps it
const baroSync = (): number => { try { return Math.round(SimVar.GetSimVarValue(BARO_SYNC.LV, 'number')) || 0; } catch (e) { return parseInt(sget(BARO_SYNC.KEY), 10) || 0; } };
const setBaroSync = (v: number): void => { try { SimVar.SetSimVarValue(BARO_SYNC.LV, 'number', v); } catch (e) { /* preview */ } sset(BARO_SYNC.KEY, String(v)); };
// v0.60: the NWS mode is the L:var (NwsLogic reads it); DataStorage keeps it for the next session
const nwsFull = (): boolean => { try { return SimVar.GetSimVarValue(NWS.FULL, 'number') > 0.5; } catch (e) { return sget(NWS_CFG) === 'full'; } };
const setNwsFull = (f: boolean): void => { try { SimVar.SetSimVarValue(NWS.FULL, 'number', f ? 1 : 0); } catch (e) { /* preview */ } sset(NWS_CFG, f ? 'full' : 'real'); };
// v0.71 flight test: FLCH / VFLCH on the FGC's own law (ApLogic FLCH_LAW, default) or the sim's FLC as in v0.70 - session only
const FLCH_SIM = 'L:DO328_FLCH_SIM';
const flchSim = (): boolean => { try { return SimVar.GetSimVarValue(FLCH_SIM, 'number') > 0.5; } catch (e) { return false; } };
const setFlchSim = (v: boolean): void => { try { SimVar.SetSimVarValue(FLCH_SIM, 'number', v ? 1 : 0); } catch (e) { /* preview */ } };
// v0.90 flight test: ILS LOC / GS on the FGC's own laws (ApLogic + IlsLaw, default) or the sim's approach hold as before - session only
const APP_SIM = 'L:DO328_APP_SIM';
const appSim = (): boolean => { try { return SimVar.GetSimVarValue(APP_SIM, 'number') > 0.5; } catch (e) { return false; } };
const setAppSim = (v: boolean): void => { try { SimVar.SetSimVarValue(APP_SIM, 'number', v ? 1 : 0); } catch (e) { /* preview */ } };
import { Scroller, el, onTap, sget, sset, svg } from '../ui';
// v0.91n (the author: "very bright at night"): the simulator's minimal cockpit fill light - LightLogic drives its potentiometer 30 from the
// L:var; DataStorage keeps the choice for the next flight (LightLogic restores it)
const AMB_STEPS = [0, 25, 50, 100];
const ambGet = (): number => { try { return SimVar.GetSimVarValue(LTS.AMB_FILL, 'number'); } catch (e) { const s = parseFloat(sget(LTS.AMB_FILL_KEY)); return isFinite(s) ? s : 0; } };
const ambIdx = (): number => { const v = ambGet(); let b = 0; AMB_STEPS.forEach((s, i) => { if (Math.abs(s - v) < Math.abs(AMB_STEPS[b] - v)) { b = i; } }); return b; };
const setAmb = (v: number): void => { try { SimVar.SetSimVarValue(LTS.AMB_FILL, 'number', v); } catch (e) { /* preview */ } sset(LTS.AMB_FILL_KEY, String(v)); };
// v1.32 hardware throttle calibration + detent snap (shared/ThrottleCal.ts) - DataStorage, the systems host re-reads it when SEQ changes
const lv = (n: string): number => { try { return SimVar.GetSimVarValue(n, 'number'); } catch (e) { return 0; } };
const thrRaw = (i: number): number => lv(i === 0 ? THR_CAL.RAW_1 : THR_CAL.RAW_2);
const thrCal = (): ThrCal => parseCal(sget(THR_CAL.KEY));
const thrSave = (c: ThrCal): void => { sset(THR_CAL.KEY, calString(c)); try { SimVar.SetSimVarValue(THR_CAL.SEQ, 'number', (lv(THR_CAL.SEQ) || 0) + 1); } catch (e) { /* preview */ } };
const isLinear = (c: number[]): boolean => calDefault().l[0].every((x, k) => Math.abs(x - c[k]) < 1e-4);
const pct = (x: number): string => (x * 100).toFixed(1) + ' %';

export function settingsApp(): AppDef { return { id: 'settings', name: 'Settings', icon: 'settings', tile: 't-set', build }; }

interface Item { id: string; label: string; icon: keyof typeof ICON; tile: string; value?: () => string; draw(p: HTMLElement): void }

function build(root: HTMLElement, shell: Shell): void {
  const split = el('div', 'split', root);
  const side = el('div', 'side', split); const detail = el('div', 'detail', split);
  const sideSc = new Scroller(side);
  el('div', 'ltitle side-t', sideSc.inner, 'Settings');
  const prof = el('div', 'list prof', sideSc.inner);
  const pr = el('div', 'row', prof); const av = el('div', 'avatar', pr); av.appendChild(svg(ICON.plane));
  const pc = el('div', 'row-lc', pr); el('div', 'row-l big', pc, 'Dornier 328JET'); el('div', 'row-sub show', pc, 'iPad mini · 328 EFB');
  const dnav = el('div', 'navbar', detail); el('div', 'nav-l', dnav); const dTitle = el('div', 'nav-title', dnav); el('div', 'nav-r', dnav);
  const dsc = new Scroller(el('div', 'pg-body', detail));
  const sideRows: { item: Item; row: ReturnType<typeof row> }[] = [];
  let cur = '';
  let curItem: Item | null = null;
  const redraw = (): void => { if (curItem) { show(curItem); } };
  const show = (it: Item): void => {
    cur = it.id; curItem = it; dTitle.textContent = it.label; dsc.inner.innerHTML = ''; dsc.top(); it.draw(dsc.inner);
    sideRows.forEach(s => s.row.root.classList.toggle('sel', s.item.id === cur));
  };
  const groups: Item[][] = [
    [{ id: 'appear', label: 'Appearance', icon: 'moon', tile: 't-indigo', value: () => ({ auto: 'Automatic', light: 'Light', dark: 'Dark' } as Record<string, string>)[shell.appearance], draw: drawAppearance },
      { id: 'brt', label: 'Display & Brightness', icon: 'sun', tile: 't-blue', value: () => Math.round(shell.brightness.get() * 100) + ' %', draw: drawBrt }],
    [{ id: 'sb', label: 'SimBrief', icon: 'simbrief', tile: 't-sb', value: () => STATE.simbriefId() || 'Not set', draw: drawSb },
      { id: 'ng', label: 'Navigraph', icon: 'charts', tile: 't-charts', value: () => 'Not connected', draw: drawNg }],
    [{ id: 'wb', label: 'Weight & Balance', icon: 'wb', tile: 't-wb', value: () => STATE.units, draw: drawWb },
      { id: 'qrh', label: 'QRH', icon: 'qrh', tile: 't-qrh', draw: drawQrh },
      { id: 'acft', label: 'Aircraft', icon: 'plane', tile: 't-blue', value: () => (STATE.units === 'kg' ? 'KG' : 'LBS') + ' · ' + (nwsFull() ? 'Pedals 60°' : 'Real NWS'), draw: drawAcft },
      { id: 'thr', label: 'Throttles', icon: 'perf', tile: 't-orange', value: () => { const c = thrCal(); return (c.l.every(isLinear) ? 'Linear' : 'Calibrated') + ' · snap ' + (c.snap > 0 ? Math.round(c.snap * 100) + ' %' : 'off'); }, draw: drawThr }],
    [{ id: 'about', label: 'About', icon: 'info', tile: 't-gray', draw: drawAbout }],
  ];
  for (const g of groups) {
    const l = section(sideSc.inner);
    for (const it of g) { const r = row(l, { label: it.label, icon: it.icon, tile: it.tile, value: it.value ? it.value() : '', tap: () => show(it) }); sideRows.push({ item: it, row: r }); }
  }
  const refresh = (): void => { sideRows.forEach(s => { if (s.item.value) { s.row.set(s.item.value()); } }); };
  let thrPaint: (() => void) | null = null;
  STATE.on(refresh); shell.tick(() => { if (shell.isOpen('settings')) { refresh(); if (cur === 'thr' && thrPaint) { thrPaint(); } } });
  show(groups[0][0]);

  function drawAppearance(p: HTMLElement): void {
    el('div', 'list-h', p, 'Appearance');
    const box = el('div', 'list appear', p);
    const opts: [Appearance, string][] = [['light', 'Light'], ['dark', 'Dark']];
    const tiles: HTMLElement[] = [];
    for (const [m, t] of opts) {
      const o = el('div', 'ap-opt', box); const prev = el('div', 'ap-prev ' + m, o);
      el('div', 'ap-bar', prev); el('div', 'ap-card', prev); el('div', 'ap-card short', prev);
      el('div', 'ap-t', o, t); const rd = el('div', 'radio', o); tiles.push(rd);
      onTap(o, () => { shell.setAppearance(m); paint(); });
    }
    const l = section(p, '', 'Automatic follows the simulator: light by day, dark at dusk, night and dawn.');
    const ra = row(l, { label: 'Automatic' });
    const paintSw = toggle(ra, () => shell.appearance === 'auto', (v) => { shell.setAppearance(v ? 'auto' : (shell.isDark() ? 'dark' : 'light')); paint(); });
    const paint = (): void => { opts.forEach(([m], i) => tiles[i].classList.toggle('on', shell.appearance === 'auto' ? (m === 'dark') === shell.isDark() : shell.appearance === m)); paintSw(); refresh(); };
    paint();
  }
  function drawBrt(p: HTMLElement): void {
    const l = section(p, 'Brightness', 'Each iPad keeps its own level. The black overlay dims the page; the sim’s display brightness sets the maximum.');
    const r = el('div', 'row slider-row', l); r.appendChild(svg(ICON.sun, 'ico small-sun'));
    const tr = el('div', 'hslider', r); const fill = el('div', 'hs-fill', tr); const knob = el('div', 'hs-knob', tr); r.appendChild(svg(ICON.sun, 'ico big-sun'));
    const paint = (): void => { const v = shell.brightness.get(), tw = tr.offsetWidth || 300; fill.style.width = (v * 100) + '%'; knob.style.left = (v * tw - 14) + 'px'; refresh(); };
    const at = (ev: MouseEvent): void => { const b = tr.getBoundingClientRect(); const w = b.width > 0 ? b.width : 300; shell.brightness.set(Math.min(1, Math.max(0, (ev.clientX - b.left) / w))); paint(); };
    let drag = false;
    tr.addEventListener('mousedown', (ev) => { drag = true; at(ev); }); tr.addEventListener('mousemove', (ev) => { if (drag) { at(ev); } });
    tr.addEventListener('mouseup', () => { drag = false; }); tr.addEventListener('mouseleave', () => { drag = false; });
    paint();
    const l2 = section(p, 'Presets');
    row(l2, { label: 'Night', value: '75 %', tap: () => { shell.brightness.set(0.75); paint(); } });
    row(l2, { label: 'Day', value: '100 %', tap: () => { shell.brightness.set(1); paint(); } });
  }
  function drawSb(p: HTMLElement): void {
    const l = section(p, 'Account', 'Your SimBrief Pilot ID (on the Account Settings page) or user name. The EFB and the FMS DATALINK pages share it.');
    const r = row(l, { label: 'Pilot ID / user name', value: STATE.simbriefId() || 'Not set', chevron: true, tap: () => shell.prompt({
      title: 'SimBrief Account', label: 'Pilot ID / user', value: STATE.simbriefId(), filter: /[A-Za-z0-9_.\-@]/,
      onSave: (v) => { STATE.setSimbriefId(v); r.set(v || 'Not set'); },
    }) });
    const a = el('div', 'actions', p);
    button(a, 'Open SimBrief', { filled: true, icon: 'simbrief' }, () => shell.openApp('simbrief'));
  }
  function drawNg(p: HTMLElement): void {
    const e = el('div', 'empty small', p); const ic = el('div', 'empty-ico t-charts', e); ic.appendChild(svg(ICON.charts));
    el('div', 'empty-t', e, 'Navigraph Charts');
    el('div', 'empty-m', e, 'Charts will appear here once this add-on is registered with Navigraph. You’ll sign in with your Navigraph account (charts need a Navigraph Ultimate subscription).');
  }
  function drawWb(p: HTMLElement): void {
    const l = section(p, 'Units', 'The aircraft’s weight units - the same setting as Aircraft > Weight units.');
    const ur = el('div', 'row', l); el('div', 'row-l', ur, 'Weights in');
    segmented(el('div', 'row-v', ur), ['lb', 'kg'], STATE.units === 'kg' ? 1 : 0, (i) => { STATE.setUnits(i ? 'kg' : 'lb'); redraw(); });
    const l2 = section(p, 'Standard weights', 'Defaults for loadsheets you make by hand. A loadsheet prepared from a SimBrief OFP uses the OFP’s passenger and bag weights.');
    const mk = (label: string, k: 'pax' | 'bag' | 'crew', sub = ''): void => {
      const r = row(l2, { label, sub, value: STATE.w(STATE.stdw[k]) });
      stepper(r, (d) => { STATE.setStdw({ [k]: Math.max(0, STATE.stdw[k] + d * (STATE.units === 'kg' ? 2 / 0.45359237 : 5)) }); r.set(STATE.w(STATE.stdw[k])); });
    };
    mk('Passenger', 'pax', 'including hand baggage'); mk('Checked bag', 'bag'); mk('Crew member', 'crew');
  }
  function drawQrh(p: HTMLElement): void {
    const l = section(p, 'Alerts', 'When a new red warning or amber caution with a QRH procedure appears on the EICAS or the warning panel.');
    toggle(row(l, { label: 'Show banners' }), () => sget(K.QRH_BANNER) !== '0', (v) => sset(K.QRH_BANNER, v ? '1' : '0'));
    toggle(row(l, { label: 'Open procedure automatically', sub: 'Only from the home screen or while the QRH is open' }), () => sget(K.QRH_AUTO) === '1', (v) => sset(K.QRH_AUTO, v ? '1' : '0'));
    const l2 = section(p, 'Source', 'Checklists from the 328JET Quick Reference Handbook (issue May 05/99), reformatted for this EFB. For flight simulation only.');
    row(l2, { label: 'Normal checklists', value: '14' }); row(l2, { label: 'Emergency procedures', value: '28' }); row(l2, { label: 'Abnormal procedures', value: '188' });
    const a = el('div', 'actions', p);
    button(a, 'Open QRH', { filled: true, icon: 'qrh' }, () => shell.openApp('qrh'));
  }
  // v0.53 (gear / hydraulics pass): nosewheel steering authority - the 328 steers +-10 deg with the pedals and +-60 deg with the tiller
  // (NWS HIGH on); without a tiller axis bound in the sim, 'Pedals 60°' gives the pedals the full angle (NwsLogic.ts)
  function drawAcft(p: HTMLElement): void {
    const l = section(p, 'Nosewheel steering', 'Real: rudder pedals steer the nosewheel ±10°, the tiller ±60° with NWS HIGH on (bind the sim\'s "nose wheel steering" axis to a tiller or lever). Pedals 60°: for setups without a tiller - with NWS HIGH on (taxi) the pedals get the full ±60°, easing back to ±10° between 12 and 30 kt; with NWS HIGH off (take-off, landing) they have the real ±10°.');
    const r = row(l, { label: 'Pedal authority' });
    segmented(r.root, ['Real ±10°', 'Pedals 60°'], nwsFull() ? 1 : 0, (i) => { setNwsFull(i === 1); refresh(); });
    // v0.59 (the author: 'an efb option to change the units in the plane from LBS to KG for the European operators'): operator option
    const l2 = section(p, 'Weight units', 'Pounds or kilograms for the whole aircraft, as an operator orders it: EICAS fuel flow and quantity, the MFD engine and fuel pages, the RMU engine pages, the FMS performance page, the refuel panel, these apps, and the FUEL INDICATION placard on the main panel.');
    const r2 = row(l2, { label: 'Units' });
    segmented(r2.root, ['Pounds (LBS)', 'Kilograms (KG)'], STATE.units === 'kg' ? 1 : 0, (i) => { STATE.setUnits(i ? 'kg' : 'lb'); refresh(); });
    // v1.17 (the author: 'offer 30 / 31 / 32', default today's 31): the cabin layout - model LH seats, PSUs, row placards; W&B, GSX, SimBrief seating
    const l2b = section(p, 'Cabin layout', '31 seats: LH 11 singles (30 in pitch ahead of the overwing exit). 30 seats: LH 10 singles, 36 in pitch ahead of the exit. 32 seats: LH 10 singles and a double in the last row beside the lavatory. The RH 10 doubles are the same in all three. Changing it re-seats the W&B passengers; it is kept for the next flight.');
    const r2b = row(l2b, { label: 'Seats' });
    segmented(r2b.root, LAYOUTS.map(n => String(n)), LAYOUTS.indexOf(STATE.layout()), (i) => { STATE.setLayout(LAYOUTS[i]); refresh(); });
    // v0.68c (the author: 'an option to sync CA and FO or vise versa in the EFB for altimeter settings and minimums') - ApLogic does the copying
    const l3 = section(p, 'Baro & minimums sync', 'Simulator option. Choosing a side copies its altimeter setting (IN / hPa, STD) and minimums (DH / MDA and both values) to the other side. While sync is on, either pilot\'s BARO and DH / MDA knobs set both sides. Off: each side is independent, as in the aircraft.');
    const r3 = row(l3, { label: 'Sync' });
    segmented(r3.root, ['Off', 'From CA', 'From F/O'], baroSync(), (i) => { setBaroSync(i); refresh(); });
    // v0.71 flight test option (the author's A/B of the new FLCH): takes effect at the next FLCH / VFLCH engagement
    const l4 = section(p, 'FLCH (flight test)', 'FGC law: FLCH and VFLCH hold the speed through the vertical speed mode, starting from the present vertical speed (v0.71). Sim FLC: the simulator\'s flight level change, as in v0.70. FLCH changes at the next push, VFLCH at once; back to FGC law when the simulator restarts.');
    const r4 = row(l4, { label: 'FLCH' });
    segmented(r4.root, ['FGC law', 'Sim FLC'], flchSim() ? 1 : 0, (i) => { setFlchSim(i === 1); });
    // v0.90 flight test option (A/B of the new ILS laws): takes effect at the next APP / LOC capture
    const l5 = section(p, 'ILS (flight test)', 'FGC law: the localizer and glideslope are flown by the flight guidance computer\'s own laws through the bank hold and vertical speed modes (v0.90). Sim APR: the simulator\'s approach hold, as before. Changes at the next APP selection; back to FGC law when the simulator restarts.');
    const r5 = row(l5, { label: 'ILS' });
    segmented(r5.root, ['FGC law', 'Sim APR'], appSim() ? 1 : 0, (i) => { setAppSim(i === 1); });
    // v0.91n simulator option: the sim's soft cockpit fill light (always on before v0.91n) - changes at once, kept for the next flight
    const l6 = section(p, 'Night cockpit fill', 'Simulator option. The simulator adds a soft fill light in the cockpit so it is never completely dark. Off (default): only the aircraft\'s own lights - as dark as the real cockpit at night. Sim: the simulator\'s full fill, as before v0.91. Changes at once and is kept for the next flight.');
    const r6 = row(l6, { label: 'Fill' });
    segmented(r6.root, ['Off', 'Low', 'Medium', 'Sim'], ambIdx(), (i) => { setAmb(AMB_STEPS[i]); });
  }
  function drawThr(p: HTMLElement): void {
    let cal = thrCal();
    const draft = cal.l.map(a => a.slice());
    const l = section(p, 'Detent snap', 'A hardware throttle within this distance of a detent - IDLE, MAX CRUISE, MAX CLIMB, TAKE OFF - is put exactly on it, so the FADEC holds that detent\'s rated N1. Off: the lever follows the axis exactly. The cockpit levers\' click spots and the throttle keys always stop on the detents.');
    const rs = row(l, { label: 'Snap', cls: 'cab-row' });
    const si = SNAP_STEPS.findIndex(x => Math.abs(x - cal.snap) < 1e-4);
    segmented(rs.root, ['Off', '1 %', '2 %', '4 %'], si < 0 ? 2 : si, (i) => { cal = thrCal(); cal.snap = SNAP_STEPS[i]; thrSave(cal); refresh(); });
    const l2 = section(p, 'Your throttles', 'The throttle axes as the aircraft reads them, and where each puts its thrust lever. Nothing shown: move the throttles once.');
    const live = [row(l2, { label: 'Lever 1 (LH)', sub: ' ' }), row(l2, { label: 'Lever 2 (RH)', sub: ' ' })];
    const l3 = section(p, 'Calibration', 'Put both throttles where you want a detent and tap Set. The four points of each lever must be in order, at least 3 % of travel apart; until they are, that lever keeps its previous calibration. Reset: the linear map, axis 0-100 % = IDLE to TAKE OFF.');
    const pts: ReturnType<typeof row>[] = [];
    DET_NAMES.forEach((nm, k) => {
      const r = row(l3, { label: nm, cls: 'cab-row' });
      button(r.root, 'Set', { small: true }, () => {
        for (const i of [0, 1]) {
          const h = thrRaw(i); if (h < 0) { continue; }
          draft[i][k] = h / 100;
          if (calValid(draft[i])) { cal = thrCal(); cal.l[i] = draft[i].slice(); thrSave(cal); }
        }
        paint(); refresh();
      });
      pts.push(r);
    });
    const st = row(l3, { label: 'Status' });
    const a = el('div', 'actions', p);
    button(a, 'Reset to linear', {}, () => { cal = thrCal(); const d = calDefault(); cal.l = d.l; for (const i of [0, 1]) { draft[i] = d.l[i].slice(); } thrSave(cal); paint(); refresh(); });
    const paint = (): void => {
      const c = thrCal();
      for (const i of [0, 1]) {
        const h = thrRaw(i);
        if (h < 0) { live[i].set('no axis yet'); live[i].sub.textContent = 'Move the throttle once'; continue; }
        const lp = axisToLever(h / 100, c, i), d = detentAt(lp);
        live[i].set(d || pct(lp), d ? 'green' : ''); live[i].sub.textContent = 'axis ' + h.toFixed(1) + ' %  →  thrust lever ' + pct(lp);
      }
      DET_NAMES.forEach((_n, k) => { pts[k].set('L ' + pct(draft[0][k]) + '  ·  R ' + pct(draft[1][k])); });
      const msg = [0, 1].map(i => calValid(draft[i]) ? (isLinear(c.l[i]) ? 'linear' : 'calibrated') : 'points out of order - keeps the previous');
      st.set('L ' + msg[0] + '  ·  R ' + msg[1], calValid(draft[0]) && calValid(draft[1]) ? 'green' : 'orange');
    };
    thrPaint = paint; paint();
  }
  function drawAbout(p: HTMLElement): void {
    const l = section(p);
    row(l, { label: 'Name', value: '328 EFB' }); row(l, { label: 'Aircraft', value: 'Dornier 328-300 (328JET)' }); row(l, { label: 'Version', value: 'v0.46' });
    const l2 = section(p, 'Data', 'For flight simulation only. Limits from the EASA type certificate data sheet A.096 (‘Basic’ weights); the CG envelope is estimated.');
    row(l2, { label: 'Flight plans', value: 'SimBrief' }); row(l2, { label: 'Checklists', value: '328JET QRH' }); row(l2, { label: 'Charts', value: 'Navigraph (pending)' });
    const l3 = section(p, 'Acknowledgements');
    row(l3, { label: 'Typeface', value: 'Inter · SIL Open Font License' });
  }
}
