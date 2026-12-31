// DO328JET EFB - Performance app (v0.55, 2026-10-11; the author: 'V-speeds would be good' -> 'iPad Performance app', with the approach bugs,
// a runway distance check and the take-off N1).  A take-off / landing data card from shared/Told.ts (model, sources and ESTIMATED parts
// documented there): V1 / VR / V2 / VSEC + T/O N1 and the field length, VREF / APP + go-around N1 and the landing distance.  'Send to
// EICAS' writes the EICAS REF DATA values (L:DO328_REF_*), which drive the PFD speed bugs and the cyan N1 targets; the crew can still
// change them on the EICAS bezel.
//   runways   the FMS gauge answers DO328_PERF_RWYREQ with the airport's runways (fms/core/PerfRwys.ts): course, TORA, LDA, elevation, slope.
//   defaults  take-off: the SimBrief origin and planned runway (else the nearest airport, the runway most into wind), the sim's weather,
//             the aircraft's weight minus the taxi fuel; landing: the SimBrief destination, its METAR, the planned landing weight (in
//             flight: the present weight).  Every input can be changed; 'Sim weather' / 'METAR' and 'Present weight' take them back.
//   v0.84     'Sim weather' = the sim's weather AT THE AIRPORT: the aircraft's own (ambient) values only while it is on the ground within
//             5 NM of that airport, otherwise the sim's METAR for the airport (FMS gauge, with the runway answer; refreshed every 10 min
//             and on the button).  the author 2026-10-19 in flight: 'refreshing EFB sim weather for performance loads current weather at the
//             planes position not at the airport'.
import { AppDef, Shell } from '../Shell';
import { Row, button, page, row, section, segmented, stepper, toggle } from '../kit';
import { STATE } from '../state';
import { LIMITS } from '../../shared/Wb';
import { Field, LdgResult, PerfApt, PerfRwy, RWY_ANS, RWY_REQ, TOLD, ToResult, landing, parseMetar, takeoff } from '../../shared/Told';
import { el, grp, sget, sgetJson, sset } from '../ui';

const num = (n: string, u = 'number'): number => { try { return (SimVar.GetSimVarValue(n, u) as number) || 0; } catch (e) { return 0; } };
const setL = (n: string, v: number): void => { try { SimVar.SetSimVarValue(n, 'number', v); } catch (e) { /* preview */ } };
const KEY = 'DO328_EFB_TOLD';
const M_FT = 3.28084;

type Wx = 'sim' | 'metar' | 'man';
interface Side { apt: string; rwy: string; wx: Wx; windFromT: number; windKt: number; gustKt: number; oatC: number; qnhHpa: number; wet: boolean; flaps: number; wLb: number; wMan: boolean }
interface St { to: Side; ldg: Side }
const side = (flaps: number): Side => ({ apt: '', rwy: '', wx: 'sim', windFromT: 0, windKt: 0, gustKt: 0, oatC: 15, qnhHpa: 1013, wet: false, flaps, wLb: 0, wMan: false });

/** request / answer queue for the FMS gauge's runway data */
class Rwys {
  private cache = new Map<string, PerfApt>(); private pending = ''; private seq = 0; private at = 0; private queue: string[] = [];
  public get(id: string): PerfApt | null { return this.cache.get(id) || null; }
  public want(id: string, again = false): void {
    if (!id) { return; }
    // v0.84: a refresh keeps the cached answer until the new one arrives (no 'Loading runway data…' flicker)
    if (this.pending === id || this.queue.indexOf(id) >= 0 || (!again && this.cache.has(id))) { return; }
    this.queue.push(id);
  }
  /** returns true when an answer arrived */
  public tick(now: number): boolean {
    if (this.pending) {
      const a = sgetJson<PerfApt | null>(RWY_ANS, null);
      if (a && a.seq === this.seq) { this.cache.set(this.pending, a); if (a.ident && a.ident !== this.pending) { this.cache.set(a.ident, a); } this.pending = ''; return true; }
      if (now - this.at > 6000) { this.cache.set(this.pending, { seq: this.seq, ident: this.pending, name: '', elevFt: 0, rwys: [], err: 'NO ANSWER (FMS gauge not running)' }); this.pending = ''; return true; }
      return false;
    }
    const n = this.queue.shift();
    if (n) { this.pending = n; this.seq = now; this.at = now; sset(RWY_REQ, `${this.seq}|${n}`); }
    return false;
  }
}

export function perfApp(): AppDef { return { id: 'perf', name: 'Performance', icon: 'perf', tile: 't-perf', build }; }

function build(root: HTMLElement, shell: Shell): void {
  const st: St = { to: side(12), ldg: side(32), ...sgetJson<Partial<St>>(KEY, {}) };
  const save = (): void => sset(KEY, JSON.stringify(st));
  const rw = new Rwys();
  const pv = page(root, { title: 'Performance' });
  const body = pv.body;
  const segBox = el('div', 'seg-wrap', body);
  const panes = [el('div', '', body), el('div', '', body)];
  let tab = 0;
  segmented(segBox, ['Take-off', 'Landing'], 0, (i) => { tab = i; panes.forEach((p, j) => { p.style.display = j === i ? 'block' : 'none'; }); pv.scroller.set(0); paint(); });
  panes[1].style.display = 'none';

  // ---------------------------------------------------------------- defaults (once per new OFP / flight)
  const onGround = (): boolean => num('SIM ON GROUND', 'bool') > 0.5;
  const ofp = (): typeof STATE.ofp => STATE.ofp;
  let ofpSeen = sget(KEY + '_OFP');
  const applyOfp = (): void => {
    const o = ofp(); if (!o) { return; }
    const id = `${o.sum.origin.icao}-${o.sum.dest.icao}-${o.at}`;
    if (id === ofpSeen) { return; }
    ofpSeen = id; sset(KEY + '_OFP', id);
    st.to.apt = o.sum.origin.icao; st.to.rwy = o.sum.origin.rwy || ''; st.ldg.apt = o.sum.dest.icao; st.ldg.rwy = o.sum.dest.rwy || '';
    st.ldg.wx = o.sum.dest.metar ? 'metar' : 'sim'; st.to.wMan = false; st.ldg.wMan = false; save();
  };
  applyOfp();
  if (!st.to.apt) { st.to.apt = '*'; }
  if (!st.ldg.apt) { st.ldg.apt = st.to.apt; }

  // ---------------------------------------------------------------- weights
  const presentLb = (): number => num('TOTAL WEIGHT', 'pounds');
  const autoW = (s: 0 | 1): { lb: number; how: string } => {
    const o = ofp(), taxi = o ? o.sum.fuel.taxi : STATE.load.taxi;
    if (s === 0) { return onGround() ? { lb: presentLb() - taxi, how: `Present weight − taxi fuel ${STATE.w(taxi)}` } : { lb: presentLb(), how: 'Present weight' }; }
    if (!onGround()) { return { lb: presentLb(), how: 'Present weight (in flight)' }; }
    if (o && o.sum.ldw > 0) { return { lb: o.sum.ldw, how: 'SimBrief planned landing weight' }; }
    return { lb: presentLb() - taxi - (STATE.load.trip || 0), how: STATE.load.trip ? 'Present weight − taxi − trip fuel' : 'Present weight − taxi fuel (no trip fuel known)' };
  };
  // ---------------------------------------------------------------- weather
  const wxAsked = new Map<string, number>();                                          // v0.84: last METAR refresh request per airport
  /** v0.84: true while the aircraft is on the ground at this airport (within 5 NM) - then its own weather is the airport's */
  const atApt = (S: Side): boolean => {
    if (!onGround()) { return false; }
    const a = rw.get(S.apt); if (S.apt === '*') { return true; }
    if (!a || a.lat === undefined || a.lon === undefined) { return false; }
    const r = Math.PI / 180, la1 = num('PLANE LATITUDE', 'degrees') * r, la2 = a.lat * r, dl = (a.lon - num('PLANE LONGITUDE', 'degrees')) * r;
    const d = Math.acos(Math.max(-1, Math.min(1, Math.sin(la1) * Math.sin(la2) + Math.cos(la1) * Math.cos(la2) * Math.cos(dl)))) * 3440.065;
    return d < 5;
  };
  /** the sim's weather for this side's airport: aircraft ambient at the airport, else the sim's METAR (false = not known yet) */
  const simWx = (s: Side): boolean => {
    if (atApt(s)) {
      s.windFromT = Math.round(num('AMBIENT WIND DIRECTION', 'degrees')); s.windKt = Math.round(num('AMBIENT WIND VELOCITY', 'knots')); s.gustKt = 0;
      s.oatC = Math.round(num('AMBIENT TEMPERATURE', 'celsius')); s.qnhHpa = Math.round(num('SEA LEVEL PRESSURE', 'millibars')) || 1013;
      return true;
    }
    const a = rw.get(s.apt), w = a ? a.wx : undefined, now = Date.now();
    if (a && (w ? now - w.t > 600000 : now - (wxAsked.get(s.apt) || 0) > 60000)) {     // stale (10 min) / none yet (retry each minute)
      wxAsked.set(s.apt, now); rw.want(s.apt, true);
    }
    if (!w) { return false; }
    if (w.windKt !== undefined) { s.windFromT = w.windFromT || 0; s.windKt = w.windKt; s.gustKt = w.gustKt || 0; }
    if (w.oatC !== undefined) { s.oatC = w.oatC; } if (w.qnhHpa) { s.qnhHpa = w.qnhHpa; }
    return true;
  };
  const metarWx = (s: Side, metar: string): boolean => {
    const m = parseMetar(metar); if (m.windKt === undefined && m.oatC === undefined) { return false; }
    if (m.windKt !== undefined) { s.windFromT = m.windFromT || 0; s.windKt = m.windKt; s.gustKt = m.gustKt || 0; }
    if (m.oatC !== undefined) { s.oatC = m.oatC; } if (m.qnhHpa) { s.qnhHpa = m.qnhHpa; }
    return true;
  };
  const metarFor = (s: 0 | 1): string => { const o = ofp(); if (!o) { return ''; } return s === 0 ? o.sum.origin.metar : o.sum.dest.metar; };

  // ---------------------------------------------------------------- one pane (take-off or landing)
  interface Pane { s: 0 | 1; rApt: Row; rRwy: Row; rWind: Row; rOat: Row; rQnh: Row; rWt: Row; flapSeg: { set(i: number): void }; wetPaint: () => void;
    tiles: HTMLElement[]; tileU: HTMLElement[]; n1: HTMLElement; req: HTMLElement; avail: HTMLElement; bar: HTMLElement; flags: HTMLElement; note: HTMLElement; wxSrc: HTMLElement }
  const mk = (s: 0 | 1, P: HTMLElement): Pane => {
    const S = (): Side => (s === 0 ? st.to : st.ldg);
    // results card on top
    const card = el('div', 'pf-card', P);
    const tl = el('div', 'pf-tiles', card);
    const names = s === 0 ? ['V1', 'VR', 'V2', 'VSEC'] : ['VREF', 'APP', 'GA N1'];
    const tiles: HTMLElement[] = [], tileU: HTMLElement[] = [];
    for (const n of names) { const t = el('div', 'pf-t', tl); el('div', 'pf-tl', t, n); tiles.push(el('div', 'pf-tv', t, '---')); tileU.push(el('div', 'pf-tu', t, n === 'GA N1' ? '%' : 'KIAS')); }
    const sub = el('div', 'pf-sub', card); const n1 = el('div', '', sub, ''); const req = el('div', '', sub, '');
    const bar = el('div', 'pf-bar-f', el('div', 'pf-bar', card));
    const sub2 = el('div', 'pf-sub', card); el('div', '', sub2, s === 0 ? 'Field length required' : 'Landing distance required (factored)'); const avail = el('div', '', sub2, '');
    const flags = el('div', 'pf-flags', card);
    const note = el('div', 'pf-note', card, '');
    const acts = el('div', 'actions', P);
    button(acts, 'Send to EICAS', { filled: true, icon: 'send' }, () => send(s));
    // runway
    const L1 = section(P, s === 0 ? 'Departure' : 'Arrival');
    const rApt = row(L1, { label: 'Airport', chevron: true, tap: () => pickApt(s) });
    const rRwy = row(L1, { label: 'Runway', chevron: true, tap: () => pickRwy(s) });
    const rWet = row(L1, { label: 'Wet runway', sub: s === 0 ? 'V1 6 kt lower, field length x1.12 (ESTIMATED)' : 'Landing distance x1.15 (ESTIMATED)' });
    const wetPaint = toggle(rWet, () => S().wet, (v) => { S().wet = v; save(); paint(); });
    // weather
    const wxL = section(P, 'Weather');
    const rWind = row(wxL, { label: 'Wind (true)', chevron: true, tap: () => editWind(s) });
    const rOat = row(wxL, { label: 'Temperature' }); stepper(rOat, (d) => { S().oatC += d; S().wx = 'man'; save(); paint(); });
    const rQnh = row(wxL, { label: 'QNH' }); stepper(rQnh, (d) => { S().qnhHpa += d; S().wx = 'man'; save(); paint(); });
    const wxB = el('div', 'actions', P);
    button(wxB, 'Sim weather', { small: true, icon: 'refresh' }, () => {
      S().wx = 'sim'; if (!atApt(S())) { wxAsked.set(S().apt, Date.now()); rw.want(S().apt, true); } simWx(S()); save(); paint();
    });
    button(wxB, 'METAR (SimBrief)', { small: true, icon: 'doc' }, () => {
      const m = metarFor(s);
      if (m && metarWx(S(), m)) { S().wx = 'metar'; save(); paint(); } else { shell.toast('No METAR', 'Fetch a SimBrief flight plan first.', 'warn'); }
    });
    const wxSrc = el('div', 'list-foot', P, '');
    // aircraft
    const acL = section(P, 'Aircraft');
    const rWt = row(acL, { label: s === 0 ? 'Take-off weight' : 'Landing weight', tap: () => typeWeight(s) });
    stepper(rWt, (d) => { S().wLb = Math.max(0, cur(s).w + d * (STATE.units === 'kg' ? 100 / 0.45359237 : 200)); S().wMan = true; save(); paint(); });
    const wB = el('div', 'actions', P);
    button(wB, 'Present / planned weight', { small: true, icon: 'refresh' }, () => { S().wMan = false; save(); paint(); });
    const fl = section(P, 'Flaps');
    const fBox = el('div', 'seg-wrap', fl.parentElement as HTMLElement);
    const opts = s === 0 ? [12, 20] : [20, 32];
    const flapSeg = segmented(fBox, opts.map(String), Math.max(0, opts.indexOf(S().flaps)), (i) => { S().flaps = opts[i]; save(); paint(); });
    (fl as HTMLElement).style.display = 'none';
    el('div', 'list-foot', P, 'Speeds, distances and N1 come from a model built from the documented 328JET numbers (QRH, TMJ, Eurocontrol, flight test) - ESTIMATED where noted, not certified data.');
    return { s, rApt, rRwy, rWind, rOat, rQnh, rWt, flapSeg, wetPaint, tiles, tileU, n1, req, avail, bar, flags, note, wxSrc };
  };
  const cur = (s: 0 | 1): { w: number; how: string } => {
    const S = s === 0 ? st.to : st.ldg;
    if (S.wMan && S.wLb > 0) { return { w: S.wLb, how: 'Entered' }; }
    const a = autoW(s); return { w: Math.max(0, a.lb), how: a.how };
  };
  const P0 = mk(0, panes[0]), P1 = mk(1, panes[1]);

  // ---------------------------------------------------------------- pickers
  const pickApt = (s: 0 | 1): void => {
    const S = s === 0 ? st.to : st.ldg, o = ofp();
    const acts: { label: string; bold?: boolean; run?: () => void }[] = [
      { label: 'Type an ICAO code', bold: true, run: () => shell.prompt({ title: 'Airport', label: 'ICAO', value: S.apt === '*' ? '' : S.apt, filter: /[A-Za-z0-9]/, max: 4,
        onSave: (v) => { if (v) { S.apt = v.toUpperCase(); S.rwy = ''; rw.want(S.apt, true); save(); paint(); } } }) },
      { label: 'Nearest airport', run: () => { S.apt = '*'; S.rwy = ''; rw.want('*', true); save(); paint(); } },
    ];
    if (o) { const id = s === 0 ? o.sum.origin.icao : o.sum.dest.icao, r = s === 0 ? o.sum.origin.rwy : o.sum.dest.rwy;
      acts.push({ label: `SimBrief ${s === 0 ? 'origin' : 'destination'} ${id}`, run: () => { S.apt = id; S.rwy = r || ''; rw.want(id); save(); paint(); } }); }
    acts.push({ label: 'Cancel' });
    shell.alert('Airport', 'Runway data comes from the sim\'s airport data base (through the FMS).', acts);
  };
  const pickRwy = (s: 0 | 1): void => {
    const S = s === 0 ? st.to : st.ldg, a = rw.get(S.apt);
    if (!a || !a.rwys.length) { shell.toast('No runways', a && a.err ? a.err : 'Waiting for the runway data…', 'warn'); return; }
    shell.sheet({ title: `${a.ident} runways`, build: (b) => {
      const L = section(b);
      for (const r of a.rwys) {
        const h = Math.round(S.windKt * Math.cos((S.windFromT - r.crsT) * Math.PI / 180));
        const x = row(L, { label: r.id, sub: `TORA ${grp(r.lenM)} m · LDA ${grp(r.ldaM)} m${r.ils ? ' · ILS ' + r.ils : ''}`, value: h >= 0 ? `head ${h} kt` : `tail ${-h} kt`,
          tap: () => { S.rwy = r.id; save(); shell.closeModal(); paint(); } });
        if (r.id === S.rwy) { x.root.classList.add('sel'); }
      }
    } });
  };
  const editWind = (s: 0 | 1): void => {
    const S = s === 0 ? st.to : st.ldg;
    shell.prompt({ title: 'Wind', label: 'ddd/ss(Gg)', value: `${String(S.windFromT).padStart(3, '0')}/${S.windKt}${S.gustKt ? 'G' + (S.windKt + S.gustKt) : ''}`,
      filter: /[0-9/G]/, max: 10, hint: 'Direction the wind comes from (true, as in a METAR), speed in knots, optional gust: 220/12G20',
      onSave: (v) => {
        const m = /^(\d{1,3})\/(\d{1,3})(?:G(\d{1,3}))?$/.exec(v); if (!m) { shell.toast('Wind not understood', v, 'warn'); return; }
        S.windFromT = (+m[1]) % 360; S.windKt = +m[2]; S.gustKt = m[3] ? Math.max(0, +m[3] - S.windKt) : 0; S.wx = 'man'; save(); paint();
      } });
  };
  const typeWeight = (s: 0 | 1): void => {
    const S = s === 0 ? st.to : st.ldg, u = STATE.units;
    shell.prompt({ title: s === 0 ? 'Take-off weight' : 'Landing weight', label: u, value: String(Math.round(u === 'kg' ? cur(s).w * 0.45359237 : cur(s).w)), filter: /[0-9]/, max: 5,
      onSave: (v) => { const n = parseFloat(v); if (isFinite(n) && n > 0) { S.wLb = STATE.toLb(n); S.wMan = true; save(); paint(); } } });
  };

  // ---------------------------------------------------------------- compute + paint
  const rwyOf = (S: Side): { a: PerfApt | null; r: PerfRwy | null } => {
    const a = rw.get(S.apt); if (!a || !a.rwys.length) { return { a, r: null }; }
    let r = a.rwys.find(x => x.id === S.rwy) || null;
    if (!r) {                                                   // most into wind, then longest
      r = a.rwys.slice().sort((p, q) => (S.windKt * Math.cos((S.windFromT - q.crsT) * Math.PI / 180) - S.windKt * Math.cos((S.windFromT - p.crsT) * Math.PI / 180)) || q.lenM - p.lenM)[0];
      S.rwy = r.id;
    }
    return { a, r };
  };
  const fieldOf = (S: Side, r: PerfRwy, ldg: boolean): Field => ({ elevFt: r.elevFt, qnhHpa: S.qnhHpa, oatC: S.oatC, windFromT: S.windFromT, windKt: S.windKt, gustKt: S.gustKt,
    crsT: r.crsT, lenM: ldg ? r.ldaM : r.lenM, slopePct: ldg ? -r.slope : r.slope, wet: S.wet });
  const res: { to: ToResult | null; ldg: LdgResult | null } = { to: null, ldg: null };
  const flag = (P: Pane, t: string, cls = ''): void => { el('div', 'pf-flag' + (cls ? ' ' + cls : ''), P.flags, t); };
  const paintPane = (P: Pane): void => {
    const s = P.s, S = s === 0 ? st.to : st.ldg;
    if (S.wx === 'sim') { simWx(S); } else if (S.wx === 'metar' && !metarWx(S, metarFor(s))) { S.wx = 'sim'; simWx(S); }
    rw.want(S.apt);
    const { a, r } = rwyOf(S);
    P.rApt.set(a && a.ident ? a.ident : (S.apt === '*' ? 'Nearest…' : S.apt || '—'));
    const nm = a && a.name && a.name.indexOf('TT:') !== 0 ? a.name : (a && a.err ? a.err : (a ? '' : 'Loading runway data…'));
    P.rApt.sub.textContent = nm; P.rApt.sub.style.display = nm ? 'block' : 'none';
    P.rRwy.set(r ? `${r.id} · ${grp(s === 0 ? r.lenM : r.ldaM)} m` : '—');
    P.rRwy.sub.textContent = r ? `Elevation ${grp(r.elevFt)} ft · course ${Math.round(r.crsT)}°T${r.slope ? ` · slope ${r.slope > 0 ? '+' : ''}${r.slope}%` : ''}` : ''; P.rRwy.sub.style.display = r ? 'block' : 'none';
    P.rWind.set(`${String(S.windFromT).padStart(3, '0')}° / ${S.windKt} kt${S.gustKt ? ` G${S.windKt + S.gustKt}` : ''}`);
    P.rOat.set(`${S.oatC} °C`); P.rQnh.set(`${S.qnhHpa} hPa`);
    const aw = rw.get(S.apt), apId = aw && aw.ident ? aw.ident : S.apt;
    P.wxSrc.textContent = S.wx === 'sim' ? (atApt(S) ? `Weather: the sim's weather at ${apId} (the aircraft's own, on the ground there).`
      : aw && aw.wx ? `Weather: the sim's weather at ${apId} - ${aw.wx.metar || 'METAR'}` : `Weather: waiting for the sim's weather at ${apId}…`)
      : S.wx === 'metar' ? `Weather: SimBrief METAR - ${metarFor(s)}` : 'Weather: entered.';
    const w = cur(s); P.rWt.set(STATE.w(w.w)); P.rWt.sub.textContent = w.how; P.rWt.sub.style.display = 'block';
    P.flapSeg.set(Math.max(0, (s === 0 ? [12, 20] : [20, 32]).indexOf(S.flaps))); P.wetPaint();
    P.flags.innerHTML = '';
    if (!r || w.w < 1000) {
      P.tiles.forEach(t => { t.textContent = '---'; }); P.n1.textContent = ''; P.req.textContent = ''; P.avail.textContent = ''; P.bar.style.width = '0';
      P.note.textContent = !r ? 'Pick an airport and runway.' : 'No weight.'; if (s === 0) { res.to = null; } else { res.ldg = null; } return;
    }
    const f = fieldOf(S, r, s === 1), mtow = LIMITS.mtow, mlw = LIMITS.mlw;
    const wind = (h: number, x: number): string => `${h >= 0 ? 'Head' : 'Tail'} ${Math.abs(Math.round(h))} kt · cross ${Math.abs(Math.round(x))} kt ${x >= 0 ? 'from the right' : 'from the left'}`;
    if (s === 0) {
      const t = takeoff(w.w, S.flaps, f); res.to = t;
      [t.v1, t.vr, t.v2, t.vsec].forEach((v, i) => { P.tiles[i].textContent = String(v); });
      P.n1.textContent = `T/O N1 ${t.n1.toFixed(1)} %`;
      P.req.textContent = wind(t.head, t.cross);
      P.avail.textContent = `${grp(t.reqM)} / ${grp(t.availM)} m (${grp(t.reqM * M_FT)} / ${grp(t.availM * M_FT)} ft)`;
      const fr = t.reqM / Math.max(1, t.availM);
      P.bar.style.width = Math.min(100, fr * 100).toFixed(1) + '%'; P.bar.className = 'pf-bar-f' + (fr > 1 ? ' lim' : fr > 0.85 ? ' tight' : '');
      if (t.rwyLimit) { flag(P, `RWY LIMIT - max ${STATE.w(t.maxWLb)}`, 'red'); }
      if (w.w > mtow + 0.5) { flag(P, `Above MTOW ${STATE.w(mtow)}`, 'red'); }
      if (t.tailLimit) { flag(P, `Tailwind above ${TOLD.TAILWIND_MAX} kt`, 'red'); }
      if (t.vmcLimited) { flag(P, 'V2 set by VMCA (light weight)'); }
      if (!t.rwyLimit && w.w <= mtow + 0.5 && !t.tailLimit) { flag(P, 'Take-off OK', 'ok'); }
      P.note.textContent = `Pressure altitude ${grp(t.atm.paFt)} ft, ISA ${t.atm.isaDev >= 0 ? '+' : ''}${Math.round(t.atm.isaDev)} °C. Flaps ${t.flaps}.`;
    } else {
      const l = landing(w.w, S.flaps, f); res.ldg = l;
      P.tiles[0].textContent = String(l.vref); P.tiles[1].textContent = String(l.vapp); P.tiles[2].textContent = l.n1.toFixed(1);
      P.n1.textContent = `APP = VREF + ${l.vapp - l.vref} kt`;
      P.req.textContent = wind(l.head, l.cross);
      P.avail.textContent = `${grp(l.reqM)} / ${grp(l.availM)} m (${grp(l.reqM * M_FT)} / ${grp(l.availM * M_FT)} ft)`;
      const fr = l.reqM / Math.max(1, l.availM);
      P.bar.style.width = Math.min(100, fr * 100).toFixed(1) + '%'; P.bar.className = 'pf-bar-f' + (fr > 1 ? ' lim' : fr > 0.85 ? ' tight' : '');
      if (l.rwyLimit) { flag(P, `RWY LIMIT - max ${STATE.w(l.maxWLb)}`, 'red'); }
      if (w.w > mlw + 0.5) { flag(P, `Above MLW ${STATE.w(mlw)}`, 'red'); }
      if (l.tailLimit) { flag(P, `Tailwind above ${TOLD.TAILWIND_MAX} kt`, 'red'); }
      if (!l.rwyLimit && w.w <= mlw + 0.5 && !l.tailLimit) { flag(P, 'Landing OK', 'ok'); }
      P.note.textContent = `Flaps ${l.flaps}. Pressure altitude ${grp(l.atm.paFt)} ft. GA N1 = take-off N1 for the airport.`;
    }
  };
  const paint = (): void => { try { paintPane(P0); paintPane(P1); } catch (e) { console.error('[DO328 EFB perf]', e); } };

  // ---------------------------------------------------------------- send to the EICAS REF DATA
  const send = (s: 0 | 1): void => {
    if (s === 0) {
      const t = res.to; if (!t) { shell.toast('Nothing to send', 'Pick a runway first.', 'warn'); return; }
      setL('L:DO328_REF_TO_FLAPS', t.flaps); setL('L:DO328_REF_V1', t.v1); setL('L:DO328_REF_VR', t.vr); setL('L:DO328_REF_V2', t.v2);
      setL('L:DO328_REF_VSEC', t.vsec); setL('L:DO328_REF_N1T_TO', t.n1);
      shell.toast('Take-off data sent', `Flaps ${t.flaps} · V1 ${t.v1} · VR ${t.vr} · V2 ${t.v2} · VSEC ${t.vsec} · N1 ${t.n1.toFixed(1)}`, 'ok');
    } else {
      const l = res.ldg; if (!l) { shell.toast('Nothing to send', 'Pick a runway first.', 'warn'); return; }
      setL('L:DO328_REF_LDG_FLAPS', l.flaps); setL('L:DO328_REF_VFLO', l.vref); setL('L:DO328_REF_VAPP', l.vapp); setL('L:DO328_REF_N1T_LDG', l.n1);
      shell.toast('Landing data sent', `Flaps ${l.flaps} · VREF ${l.vref} · APP ${l.vapp} · GA N1 ${l.n1.toFixed(1)}`, 'ok');
    }
  };

  paint();
  let lastPaint = 0;
  shell.tick(() => {
    const now = Date.now();
    applyOfp();
    const got = rw.tick(now);
    if (shell.isOpen('perf') && (got || now - lastPaint > 2000)) { lastPaint = now; paint(); }
  });
  void tab;
}
