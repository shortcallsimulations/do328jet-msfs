// DO328JET EFB - SimBrief app (v0.45): fetch the pilot's latest OFP, show flight / fuel / weights / route / the OFP text, send the route
// to the FMS (it arrives as a datalink uplink - review and activate on the CDU) and prepare the W&B loadsheet from the OFP.
import { fetchOfp } from '../../shared/Ofp';
import { LIMITS, seatCount, seatForCg } from '../../shared/Wb';
import { AppDef, Shell } from '../Shell';
import { NavBtn, button, navButton, page, row, section, segmented, stat } from '../kit';
import { K, STATE } from '../state';
import { el, grp, hm, onTap, sset, zulu } from '../ui';

export function simbriefApp(): AppDef {
  return { id: 'simbrief', name: 'SimBrief', icon: 'simbrief', tile: 't-sb', build };
}

function build(root: HTMLElement, shell: Shell): void {
  let busy = false;
  const fetchNow = (): void => {
    const id = STATE.simbriefId();
    if (!id) { askId(); return; }
    if (busy) { return; }
    busy = true; fbtn.classList.add('busy'); fl.textContent = 'Fetching…';
    fetchOfp(id).then(j => { STATE.setOfp(j); shell.toast('Flight plan downloaded', `${STATE.ofp!.sum.origin.icao} → ${STATE.ofp!.sum.dest.icao}`, 'ok'); },
      (e) => {
        // v0.65: a transport failure (no network / timeout) and a SimBrief answer (unknown user, no OFP) read differently
        const m = String(e && e.message || e), net = /no answer|fetch failed|network/i.test(m);
        shell.alert('Couldn’t download the flight plan', net ? `Couldn’t reach SimBrief (${m}). Check the sim’s internet access; Pilot ID ${id}.`
          : `SimBrief answered: ${m}. Check the Pilot ID or username in Settings (now ${id}).`, [{ label: 'OK', bold: true }]); })
      .then(() => { busy = false; fbtn.classList.remove('busy'); fl.textContent = 'Fetch'; });
  };
  const askId = (): void => shell.prompt({
    title: 'SimBrief Account', label: 'Pilot ID / user', value: STATE.simbriefId(), filter: /[A-Za-z0-9_.\-@]/,
    hint: 'Your SimBrief Pilot ID (numbers, Account Settings page) or user name. The FMS DATALINK pages use the same one.',
    onSave: (v) => { STATE.setSimbriefId(v); if (v) { fetchNow(); } },
  });
  const pv = page(root, { title: 'SimBrief' });
  const fbtn = navButton(pv.right, { icon: 'refresh', label: 'Fetch', bold: true, run: fetchNow } as NavBtn);
  const fl = fbtn.querySelector('span') as HTMLElement;
  const body = pv.body;
  // ---- empty state
  const empty = el('div', 'empty', body);
  empty.appendChild(el('div', 'empty-ico t-sb'));
  el('div', 'empty-t', empty, 'No flight plan yet');
  const emptyM = el('div', 'empty-m', empty, '');
  const emptyB = button(empty, 'Fetch latest OFP', { filled: true, icon: 'refresh' }, fetchNow);
  // ---- loaded
  const full = el('div', '', body);
  const hero = el('div', 'hero', full);
  const hr = el('div', 'hero-route', hero);
  const ho = el('div', 'hero-apt', hr); const hoC = el('div', 'hero-code', ho); const hoN = el('div', 'hero-name', ho);
  const hm_ = el('div', 'hero-mid', hr); el('div', 'hero-line', hm_); const hEte = el('div', 'hero-ete', hm_);
  const hd = el('div', 'hero-apt r', hr); const hdC = el('div', 'hero-code', hd); const hdN = el('div', 'hero-name', hd);
  const hSub = el('div', 'hero-sub', hero); const hMeta = el('div', 'hero-meta', hero);
  const acct = el('div', 'acct', full); onTap(acct, askId);
  const segBox = el('div', 'seg-wrap', full);
  const tabs = ['Summary', 'Fuel', 'Weights', 'Route', 'OFP'];
  const panes = tabs.map(() => el('div', 'pane', full));
  let cur = 0;
  const showPane = (i: number): void => { cur = i; panes.forEach((p, j) => { p.style.display = j === i ? 'block' : 'none'; }); pv.scroller.set(0); };
  segmented(segBox, tabs, 0, showPane);
  const acts = el('div', 'actions', full);
  button(acts, 'Send to FMS', { filled: true, icon: 'send' }, () => {
    if (!STATE.ofp) { return; }
    sset(K.UPLINK, `${Date.now()}|${JSON.stringify(STATE.ofp.up)}`);
    shell.toast('Route sent to the FMS', 'CDU: FLIGHT PLAN RECEIVED → DATALINK › FPL REVIEW › ACTIVATE', 'ok');
  });
  button(acts, 'Load into W&B', { icon: 'wb' }, () => {
    const o = STATE.ofp; if (!o) { return; }
    const s = o.sum, l = STATE.load;
    if (s.paxWt) { l.paxWt = s.paxWt; } if (s.bagWt) { l.bagWt = s.bagWt; }
    l.bags = s.bags; l.cargo = s.freight; l.fuel = Math.min(s.fuel.block, Math.round(LIMITS.fuelGal * 6.7)); l.taxi = s.fuel.taxi; l.trip = s.fuel.trip || null;
    l.seats = seatForCg(l, Math.min(seatCount(l.layout), s.pax));        // v0.84: seated last, for the CG of the whole load (v1.17: the layout's seats)
    STATE.saveLoad();
    shell.alert('Loadsheet prepared', `${s.pax} passengers, ${s.bags} bags, ${STATE.w(s.freight)} cargo and ${STATE.w(s.fuel.block)} block fuel are in Weight & Balance. Apply them to the aircraft there.`,
      [{ label: 'Later' }, { label: 'Open W&B', bold: true, run: () => shell.openApp('wb') }]);
  });
  // panes
  const pSum = panes[0], pFuel = panes[1], pW = panes[2], pRte = panes[3], pOfp = panes[4];
  const grid = el('div', 'stats', pSum);
  const sv = {
    crz: stat(grid, 'Cruise'), dist: stat(grid, 'Distance'), ete: stat(grid, 'Time en route'),
    block: stat(grid, 'Block fuel'), trip: stat(grid, 'Trip fuel'), tow: stat(grid, 'Takeoff weight'),
    pax: stat(grid, 'Passengers'), altn: stat(grid, 'Alternate'), rwy: stat(grid, 'Runways'),
  };
  const lsMet = section(pSum, 'Weather');
  const mO = row(lsMet, { label: 'Departure', sub: '' }), mD = row(lsMet, { label: 'Destination', sub: '' });
  const lFuel = section(pFuel, 'Fuel plan');
  const fr: Record<string, ReturnType<typeof row>> = {};
  ([['taxi', 'Taxi'], ['trip', 'Trip'], ['cont', 'Contingency'], ['altn', 'Alternate'], ['reserve', 'Final reserve'], ['extra', 'Extra']] as [string, string][])
    .forEach(([k, t]) => { fr[k] = row(lFuel, { label: t }); });
  const lFuel2 = section(pFuel, '', 'Block = takeoff + taxi. Tank capacity 1,199.8 US gal (about 8,040 lb).');
  fr.takeoff = row(lFuel2, { label: 'Takeoff fuel', cls: 'bold' }); fr.block = row(lFuel2, { label: 'Block fuel', cls: 'bold' }); fr.landing = row(lFuel2, { label: 'Landing fuel' });
  const lW = section(pW, 'Payload');
  const wPax = row(lW, { label: 'Passengers' }), wBag = row(lW, { label: 'Checked bags' }), wCargo = row(lW, { label: 'Cargo' }), wPay = row(lW, { label: 'Payload', cls: 'bold' });
  const lW2 = section(pW, 'Weights', 'Planned by SimBrief against its airframe limits; the 328-300 limits (TCDS, ‘Basic’) are shown in brackets.');
  const wZ = row(lW2, { label: 'Zero fuel weight' }), wT = row(lW2, { label: 'Takeoff weight' }), wL = row(lW2, { label: 'Landing weight' });
  const lR = section(pRte, 'Procedures');
  const rDep = row(lR, { label: 'Departure' }), rArr = row(lR, { label: 'Arrival' }), rFix = row(lR, { label: 'Enroute fixes' });
  el('div', 'list-h', pRte, 'Route');
  const rTxt = el('div', 'mono card-pad', pRte);
  const ofpBox = el('div', 'mono ofp', pOfp);

  const paint = (): void => {
    const o = STATE.ofp;
    const id = STATE.simbriefId();
    emptyM.textContent = id ? `Pilot ID / user: ${id}. Plan a flight on simbrief.com, then fetch it here.` : 'Add your SimBrief Pilot ID or user name to download your latest flight plan.';
    (emptyB.querySelector('span') as HTMLElement).textContent = id ? 'Fetch latest OFP' : 'Add SimBrief account';
    empty.style.display = o ? 'none' : 'block'; full.style.display = o ? 'block' : 'none';
    acct.textContent = `SimBrief · ${id || 'no account'} ›`;
    if (!o) { return; }
    const s = o.sum;
    hoC.textContent = s.origin.icao; hoN.textContent = s.origin.name; hdC.textContent = s.dest.icao; hdN.textContent = s.dest.name;
    hEte.textContent = s.eteMin ? hm(s.eteMin) : '';
    hSub.textContent = [s.flight || 'Flight', s.aircraft.icao, s.aircraft.reg].filter(x => x).join(' · ');
    hMeta.textContent = `OFP ${s.reqId || ''} · out ${zulu(s.schedOut)} · in ${zulu(s.schedIn)} · weights in ${s.units === 'kgs' ? 'kg' : 'lb'} on the OFP`;
    sv.crz.textContent = s.cruiseFt ? 'FL' + String(Math.round(s.cruiseFt / 100)).padStart(3, '0') : '—';
    sv.dist.textContent = s.distNm ? grp(s.distNm) + ' nm' : '—'; sv.ete.textContent = s.eteMin ? hm(s.eteMin) : '—';
    sv.block.textContent = STATE.w(s.fuel.block); sv.trip.textContent = STATE.w(s.fuel.trip); sv.tow.textContent = STATE.w(s.tow);
    sv.pax.textContent = String(s.pax); sv.altn.textContent = s.altn.icao || '—'; sv.rwy.textContent = `${s.origin.rwy || '—'} / ${s.dest.rwy || '—'}`;
    mO.sub.textContent = s.origin.metar || 'no METAR in the OFP'; mO.sub.style.display = 'block'; mO.set(s.origin.icao);
    mD.sub.textContent = s.dest.metar || 'no METAR in the OFP'; mD.sub.style.display = 'block'; mD.set(s.dest.icao);
    for (const k of Object.keys(fr)) { fr[k].set(STATE.w((s.fuel as unknown as Record<string, number>)[k] || 0)); }
    wPax.set(`${s.pax} × ${STATE.w(s.paxWt)}`); wBag.set(`${s.bags} × ${STATE.w(s.bagWt)}`); wCargo.set(STATE.w(s.freight)); wPay.set(STATE.w(s.payload));
    const lim = (v: number, mx: number, ac: number): [string, string] => [`${STATE.w(v)}  (max ${STATE.w(mx || ac, false)} / ${STATE.w(ac, false)})`, v > ac ? 'red' : ''];
    wZ.set(...lim(s.zfw, s.zfwMax, LIMITS.mzfw)); wT.set(...lim(s.tow, s.towMax, LIMITS.mtow)); wL.set(...lim(s.ldw, s.ldwMax, LIMITS.mlw));
    const u = o.up;
    rDep.set([u.depRwy && 'RWY ' + u.depRwy, u.sid && `${u.sid}${u.sidTrans ? '.' + u.sidTrans : ''}`].filter(x => x).join(' · ') || '—');
    rArr.set([u.star && `${u.starTrans ? u.starTrans + '.' : ''}${u.star}`, u.arrRwy && 'RWY ' + u.arrRwy].filter(x => x).join(' · ') || '—');
    rFix.set(String(u.fixes.length));
    rTxt.textContent = `${s.origin.icao}/${s.origin.rwy} ${s.route} ${s.dest.icao}/${s.dest.rwy}`;
    ofpBox.textContent = STATE.ofpTxt || 'The OFP text was not included in the download.';
    showPane(cur);
  };
  STATE.on(paint); paint();
}
