// EFB preview only: a stand-in for GSX Pro's Couatl Remote API v2 (protocol as described in the GSX Pro manual pp. 265-291) so the
// Ground app can be exercised in Chromium without the sim.  Replaces window.WebSocket; also plays GSX's side of the documented L:vars
// (service states, passenger / cargo counters, the door toggles, the fuel hose) and animates the doors the systems host opens.
// ?gsx=1 normal, ?gsx=boot (engine starting), ?gsx=down (server up, GSX not running), ?gsx=refused (no server); &gsxrate=N speeds it up.
(function () {
  const Q = new URLSearchParams(location.search), MODE = Q.get('gsx') || '1', RATE = +Q.get('gsxrate') || 1;
  const V = window.__V || {};
  const sv = window.SimVar, rawSet = sv.SetSimVarValue;
  const getL = (n) => +(sv.GetSimVarValue(n, 'number') || 0);
  const setL = (n, v) => rawSet.call(sv, n, 'number', v);
  // doors: OPEN / CLOSE_AIRCRAFT_DOORS (1-based) animate INTERACTIVE POINT OPEN:i (percent) at ~40 %/s
  const doorTgt = {};
  sv.SetSimVarValue = function (n, u, v) {
    if (n === 'K:OPEN_AIRCRAFT_DOORS' || n === 'K:CLOSE_AIRCRAFT_DOORS') { doorTgt[v - 1] = n.indexOf('OPEN') > 0 ? 100 : 0; window.__doorKeys = (window.__doorKeys || []).concat([n.slice(2) + ':' + v]); return Promise.resolve(); }
    return rawSet.apply(this, arguments);
  };
  setInterval(() => {
    Object.keys(doorTgt).forEach((i) => {
      const k = 'INTERACTIVE POINT OPEN:' + i, cur = getL(k), t = doorTgt[i];
      if (cur !== t) { setL(k, cur < t ? Math.min(t, cur + 10 * RATE) : Math.max(t, cur - 10 * RATE)); }
    });
  }, 250);

  const now = () => Date.now();
  let client = null;
  const svgIcon = (c) => 'data:image/svg+xml;base64,' + btoa(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="20" rx="5" fill="${c}"/><circle cx="12" cy="12" r="5" fill="#fff"/></svg>`);
  const SVC = [
    ['Deboarding', 'Deboarding', 'deboarding'], ['Catering', 'Catering', 'catering'], ['Refueling', 'Refuel', 'refueling'],
    ['Boarding', 'Boarding', 'boarding'], ['Departure', 'Pushback', 'departure'], ['OperateStairs', 'Stairs', 'operatestairs'],
    ['GPU', 'GPU', 'gpu'], ['DeIce', 'De-Ice', 'deice'], ['Water', 'Water', 'water'], ['Lavatory', 'Lavatory', 'lavatory'], ['Cleaning', 'Cleaning', 'cleaning'],
  ];
  const LV = { Deboarding: 'L:FSDT_GSX_DEBOARDING_STATE', Catering: 'L:FSDT_GSX_CATERING_STATE', Refueling: 'L:FSDT_GSX_REFUELING_STATE',
    Boarding: 'L:FSDT_GSX_BOARDING_STATE', Departure: 'L:FSDT_GSX_DEPARTURE_STATE', DeIce: 'L:FSDT_GSX_DEICE_STATE' };
  const SEM = { 1: 'available', 2: 'unavailable', 3: 'bypassed', 4: 'requested', 5: 'performing', 6: 'completed', 7: 'completing' };
  const raw = { Deboarding: 1, Catering: 1, Refueling: 1, Boarding: 1, Departure: 2, OperateStairs: 1, GPU: 1, DeIce: 2, Water: 1, Lavatory: 1, Cleaning: 1 };
  const prog = {}; const status = {}; const waiting = {}; const oper = {};
  const st = {
    services: [], menuShown: false, menu: { title: '', header: '', subtitle: '', layout: 'list', entries: [], icons: [], iconsSvg: [], iconWide: [], disabled: [], document: '' },
    message: { text: '', visible: false }, simbrief: { status: 'loaded', error: '', gen: 1 }, prompt: null, search: { active: false, session: 0 },
    startup: { active: MODE === 'boot', sid: 42, bars: [] }, statusHtml: '', receipt: null, commandIcons: {},
    handlerData: { aircraft: { title: 'Dornier 328JET', icaoType: 'J328', refueling: true }, airport: { icao: 'KMTJ' }, gate: { uiName: 'Parking 3' }, simbrief: null },
    airport: { icao: 'KMTJ', name: 'Montrose Rgnl' }, parking: 'Parking 3', aircraft: 'Dornier 328JET',
  };
  let running = MODE === '1';
  const services = () => SVC.map(([id, dn, ic]) => {
    const r = raw[id], o = { id, displayName: dn, state: SEM[r] || 'unknown', stateRaw: r, stateText: r === 5 ? dn : '', icon: ic, canTrigger: r === 1, canBypass: false };
    if (r >= 4) { if (prog[id]) { o.progress = prog[id]; o.progressText = prog[id].unit === 'pax' ? `${prog[id].current}/${prog[id].total}` : `${Math.round(prog[id].current)}%`; }
      if (status[id]) { o.statusText = status[id]; } if (waiting[id]) { o.waiting = true; } }
    if (oper[id]) { o.operator = oper[id]; }
    return o;
  });
  const send = (o) => { if (client && client.readyState === 1) { const f = Object.assign({ v: 1, ts: Math.floor(now() / 1000) }, o); setTimeout(() => client && client.onmessage && client.onmessage({ data: JSON.stringify(f) }), 5); } };
  const patch = (k) => { if (k === 'services') { st.services = services(); } send({ type: 'patch', path: '/' + k, value: st[k] }); };
  const setRaw = (id, r) => { raw[id] = r; if (LV[id]) { setL(LV[id], r); } patch('services'); };
  Object.keys(LV).forEach((id) => setL(LV[id], raw[id]));
  setL('L:FSDT_GSX_COUATL_STARTED', running ? 1 : 0);
  let msgT = 0;
  const msg = (t) => { st.message = { text: t, visible: true }; msgT = now() + 6000 / RATE; patch('message'); };

  // ---- menus
  let menuKind = 'main', onPick = null;
  const openMenu = (title, sub, entries, pick, o = {}) => {
    st.menu = { title, header: title, subtitle: sub, layout: 'list', entries, icons: entries.map(() => ''), iconsSvg: entries.map((_, i) => (o.icons ? svgIcon(['#ff9500', '#34c759', '#0a84ff', '#5856d6'][i % 4]) : '')),
      iconWide: entries.map(() => false), disabled: entries.map((_, i) => !!(o.disabled && o.disabled[i])), document: '' };
    st.menuShown = true; onPick = pick; menuKind = o.kind || 'x'; patch('menu'); patch('menuShown');
  };
  const closeMenu = () => { st.menuShown = false; st.menu = Object.assign({}, st.menu, { entries: [], icons: [], iconsSvg: [], iconWide: [], disabled: [] }); onPick = null;
    if (st.search.active) { st.search = { active: false, session: st.search.session }; patch('search'); } patch('menu'); patch('menuShown'); };
  const GATES = ['Parking 1', 'Parking 2', 'Parking 3', 'Parking 4', 'Ramp 5', 'Ramp 6', 'Gate A1', 'Gate A2', 'Gate B1', 'Gate B2', 'Cargo 1', 'GA Ramp 7'];
  const mainMenu = () => {
    const items = [['Request Deboarding', 'Deboarding'], ['Request Catering', 'Catering'], ['Request Refueling', 'Refueling'], ['Request Boarding', 'Boarding'],
      ['Request Pushback', 'Departure'], ['Operate stairs', 'OperateStairs'], ['Reposition at another gate', null], ['Save parking position', null]];
    openMenu('Activate Services at KMTJ/Montrose Rgnl', 'Ramp | Parking 3', items.map(x => x[0]), (i) => {
      const id = items[i][1];
      if (id) { trigger(id); return; }
      if (i === 6) { gateMenu(''); return; }
      if (i === 7) { closeMenu(); st.prompt = { kind: 'text', gen: (st.prompt ? st.prompt.gen : 6) + 1, title: 'Save parking position', description: 'Name for this position', default: 'Stand 3', maxLength: 32 }; patch('prompt'); }
    }, { icons: true, disabled: items.map(x => x[1] && raw[x[1]] !== 1), kind: 'main' });
  };
  const gateMenu = (q) => {
    const list = GATES.filter(g => g.toLowerCase().indexOf(q.toLowerCase()) >= 0);
    if (!st.search.active) { st.search = { active: true, session: st.search.session + 1 }; patch('search'); }
    openMenu('Select a parking at KMTJ', 'Type to search', list, (i) => { closeMenu(); msg('Parking changed to ' + list[i]); st.parking = list[i]; patch('parking'); }, { kind: 'gate' });
  };
  const operators = (title, id, then) => openMenu(title, '', ['Mountain Ground Handling', 'Peak Aviation Services', 'Random operator'], (i) => { oper[id] = ['Mountain Ground Handling', 'Peak Aviation Services', 'Mountain Ground Handling'][i]; closeMenu(); then(); }, { kind: 'op' });

  // ---- services
  const jobs = [];
  const later = (ms, fn) => jobs.push({ t: now() + ms / RATE, fn });
  function trigger(id) {
    if (raw[id] !== 1) { return false; }
    if (id === 'Refueling') { operators('Select fuel operator', id, () => startRefuel()); return true; }
    if (id === 'Boarding') { operators('Select handling operator', id, () => startBoard()); return true; }
    if (id === 'Catering') { operators('Select catering operator', id, () => startCater()); return true; }
    if (id === 'Departure') { openMenu('Select pushback direction', 'Ramp | Parking 3', ['Push back, nose left', 'Push back, nose right', 'Push straight back'], () => { closeMenu(); startPush(); }, { kind: 'push' }); return true; }
    if (id === 'Deboarding') { closeMenu(); startDeboard(); return true; }
    closeMenu(); setRaw(id, 5); later(5000, () => setRaw(id, 6)); return true;
  }
  let fuelLast = -1, fuelStill = 0, fuelSeen = false;
  function startRefuel() {
    setRaw('Refueling', 4); msg('The fuel truck is on its way');
    later(2000, () => { setRaw('Refueling', 5); status.Refueling = 'Truck positioning'; patch('services'); });
    later(4000, () => { setL('L:FSDT_GSX_FUELHOSE_CONNECTED', 1); status.Refueling = 'Hose connected\nUse the aircraft’s refuel panel'; msg('Use the aircraft’s refuel panel to load fuel'); patch('services'); });
    fuelLast = -1; fuelStill = 0; fuelSeen = false;
  }
  const tanks = () => getL('FUEL TANK LEFT MAIN QUANTITY') + getL('FUEL TANK RIGHT MAIN QUANTITY');
  function startBoard() {
    setRaw('Boarding', 4); msg('Boarding requested');
    later(1500, () => { setRaw('Boarding', 5); setL('L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE', 1); setL('L:FSDT_GSX_AIRCRAFT_CARGO_1_TOGGLE', 1); waiting.Boarding = true;
      status.Boarding = 'Waiting for the main door'; msg('Waiting for your action: open the main door'); board.on = true; patch('services'); });
  }
  function startDeboard() { setRaw('Deboarding', 5); setL('L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE', 1); waiting.Deboarding = true; deb.on = true; patch('services'); }
  function startCater() { setRaw('Catering', 4); later(1500, () => { setRaw('Catering', 5); setL('L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE', 1); cat.on = true; }); }
  function startPush() { setRaw('Departure', 5); setL('L:FSDT_VAR_Frozen', 1); msg('Release the parking brake'); later(8000, () => { setRaw('Departure', 6); setL('L:FSDT_VAR_Frozen', 0); msg('Pushback complete, set the parking brake'); }); }
  const board = { on: false, k: 0, cargo: 0, t: 0 }, deb = { on: false, k: 0, cargo: 0, t: 0 }, cat = { on: false, t: 0 };
  setInterval(() => {
    const t = now();
    for (let i = jobs.length - 1; i >= 0; i--) { if (t >= jobs[i].t) { const j = jobs.splice(i, 1)[0]; j.fn(); } }
    if (msgT && t > msgT) { msgT = 0; st.message = { text: '', visible: false }; patch('message'); }
    if (st.startup.active && running === false && MODE === 'boot') {
      const b = st.startup.bars; if (!b.length) { b.push({ i: 1, label: 'Loading airports', progress: 0 }); }
      const last = b[b.length - 1]; last.progress = Math.min(100, last.progress + 12 * RATE);
      if (last.progress >= 100) { if (b.length < 3) { b.push({ i: b.length + 1, label: ['Loading airports', 'Loading aircraft', 'Starting services'][b.length], progress: 0 }); } else { st.startup = { active: false, sid: 42, bars: [] }; running = true; setL('L:FSDT_GSX_COUATL_STARTED', 1); send({ type: 'event', topic: 'engine', gsxRunning: true }); send({ type: 'snapshot', ...Object.assign({}, st, { services: services() }) }); return; } }
      send({ type: 'event', topic: 'startup', model: st.startup });
    }
    // boarding: needs the main door open; 1 passenger per 0.5 s, cargo 4 %/0.5 s once the baggage door is open
    if (board.on && t - board.t > 500 / RATE) {
      board.t = t;
      const dOpen = getL('INTERACTIVE POINT OPEN:0') > 90, bOpen = getL('INTERACTIVE POINT OPEN:2') > 90, tot = Math.max(1, getL('L:FSDT_GSX_NUMPASSENGERS') || 20);
      if (dOpen && getL('L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE')) { setL('L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE', 0); waiting.Boarding = false; status.Boarding = 'Passengers boarding'; }
      if (bOpen && getL('L:FSDT_GSX_AIRCRAFT_CARGO_1_TOGGLE')) { setL('L:FSDT_GSX_AIRCRAFT_CARGO_1_TOGGLE', 0); }
      if (dOpen && board.k < tot) { board.k++; setL('L:FSDT_GSX_NUMPASSENGERS_BOARDING', board.k); setL('L:FSDT_GSX_NUMPASSENGERS_BOARDING_TOTAL', board.k); }
      if (bOpen && board.cargo < 100) { board.cargo = Math.min(100, board.cargo + 4); setL('L:FSDT_GSX_BOARDING_CARGO_PERCENT', board.cargo); }
      prog.Boarding = { current: board.k, total: tot, unit: 'pax' }; status.Boarding = `Boarding\n${board.k}/${tot} passengers\nBaggage ${board.cargo}%`;
      if (board.k >= tot && board.cargo >= 100) { board.on = false; delete prog.Boarding; delete status.Boarding; setRaw('Boarding', 6); setRaw('Departure', 1); msg('Boarding complete'); }
      else { patch('services'); }
    }
    if (deb.on && t - deb.t > 500 / RATE) {
      deb.t = t;
      const dOpen = getL('INTERACTIVE POINT OPEN:0') > 90, tot = Math.max(1, getL('L:FSDT_GSX_NUMPASSENGERS') || 10);
      if (dOpen && getL('L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE')) { setL('L:FSDT_GSX_AIRCRAFT_EXIT_1_TOGGLE', 0); waiting.Deboarding = false; }
      if (dOpen && deb.k < tot) { deb.k++; setL('L:FSDT_GSX_NUMPASSENGERS_DEBOARDING', deb.k); setL('L:FSDT_GSX_NUMPASSENGERS_DEBOARDING_TOTAL', deb.k); }
      if (dOpen) { deb.cargo = Math.min(100, deb.cargo + 5); setL('L:FSDT_GSX_DEBOARDING_CARGO_PERCENT', deb.cargo); }
      prog.Deboarding = { current: deb.k, total: tot, unit: 'pax' };
      if (deb.k >= tot && deb.cargo >= 100) { deb.on = false; delete prog.Deboarding; setRaw('Deboarding', 6); msg('Deboarding complete'); } else { patch('services'); }
    }
    if (cat.on && getL('INTERACTIVE POINT OPEN:1') > 90 && getL('L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE')) {
      setL('L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE', 0); cat.on = false;
      later(4000, () => { setL('L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE', 1); msg('Catering complete, close the service door'); setRaw('Catering', 6); });
    }
    if (raw.Catering === 6 && getL('L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE') && getL('INTERACTIVE POINT OPEN:1') < 2) { setL('L:FSDT_GSX_AIRCRAFT_SERVICE_1_TOGGLE', 0); }
    // custom refuel detection: done once the tanks rose and then held for 3 s (or nothing happens for 60 s)
    if (raw.Refueling === 5 && getL('L:FSDT_GSX_FUELHOSE_CONNECTED')) {
      const q = tanks();
      if (fuelLast >= 0 && q > fuelLast + 0.01) { fuelSeen = true; fuelStill = t; status.Refueling = `Refuelling\n${Math.round(q * 6.7)} lb`; patch('services'); }
      if (fuelLast < 0) { fuelStill = t; }
      fuelLast = q;
      if ((fuelSeen && t - fuelStill > 3000 / RATE) || t - fuelStill > 60000 / RATE) { setL('L:FSDT_GSX_FUELHOSE_CONNECTED', 0); delete status.Refueling; setRaw('Refueling', 6); msg('Refuelling complete'); }
    }
  }, 250);

  // ---- the socket
  class MockSocket {
    constructor(url) {
      this.url = url; this.readyState = 0; this.onopen = null; this.onmessage = null; this.onclose = null; this.onerror = null;
      window.__gsxUrl = url; window.__gsxSent = window.__gsxSent || [];
      if (MODE === 'refused') { setTimeout(() => { this.readyState = 3; if (this.onerror) { this.onerror({}); } if (this.onclose) { this.onclose({}); } }, 20); return; }
      client = this;
      setTimeout(() => { this.readyState = 1; if (this.onopen) { this.onopen({}); }
        send({ type: 'hello', protocol: 1, engine: 'couatl', sim: 'MSFS', gsxRunning: running, authRequired: false, capabilities: ['state', 'services', 'menu', 'prompts', 'settings', 'handlerData', 'handlerSet', 'gate'] }); }, 30);
    }
    send(txt) {
      const m = JSON.parse(txt); window.__gsxSent.push(m);
      const res = (ok, code, payload) => send(Object.assign({ type: 'result', ok }, m.id ? { id: m.id } : {}, ok ? (payload ? { payload } : {}) : { error: { code, message: code } }));
      if (m.type === 'subscribe') { res(true); st.services = services(); send(Object.assign({ type: 'snapshot' }, running || MODE === 'boot' ? st : { services: [], menuShown: false, menu: st.menu, startup: st.startup })); return; }
      if (m.type !== 'command') { return; }
      if (!running && m.verb !== 'state.get') { res(false, 'gsx_not_running'); return; }
      const a = m.args || {};
      switch (m.verb) {
        case 'service.trigger': res(trigger(a.service) !== false || raw[a.service] === 1, 'not_available'); break;
        case 'menu.open': mainMenu(); res(true); break;
        case 'menu.close': closeMenu(); res(true); break;
        case 'menu.toggle': if (st.menuShown) { closeMenu(); } else { mainMenu(); } res(true); break;
        case 'menu.pick': case 'prompt.answer': {
          const i = m.verb === 'menu.pick' ? a.index : a.choiceIndex;
          if (!st.menuShown || !(i >= 0 && i < st.menu.entries.length)) { res(false, 'bad_args'); break; }
          if (st.menu.disabled[i]) { res(false, 'disabled'); break; }
          res(true); const f = onPick; if (f) { f(i); } break;
        }
        case 'menu.search': if (st.search.active) { gateMenu(String(a.text || '')); } res(true); break;
        case 'input.submit': if (st.prompt && a.gen === st.prompt.gen) { st.prompt = null; patch('prompt'); msg(`Parking position saved as “${a.text}”`); } res(true); break;
        case 'input.cancel': if (st.prompt && a.gen === st.prompt.gen) { st.prompt = null; patch('prompt'); } res(true); break;
        case 'command.run':
          if (a.command === 'RELOAD_SIMBRIEF') { st.simbrief = { status: 'loaded', error: '', gen: st.simbrief.gen + 1 }; patch('simbrief'); res(true); }
          else if (a.command === 'RESTART_COUATL') { res(true); send({ type: 'event', topic: 'engine', gsxRunning: false, restarting: true }); }
          else { res(false, 'bad_args'); }
          break;
        case 'handler.set':
          if (a.target === 'aircraft' && st.handlerData.aircraft) { st.handlerData = Object.assign({}, st.handlerData, { aircraft: Object.assign({}, st.handlerData.aircraft, { [a.name]: a.value }) }); res(true); patch('handlerData'); }
          else { res(false, 'no_context'); }
          break;
        case 'state.get': res(true); send(Object.assign({ type: 'snapshot' }, st)); break;
        default: res(false, 'unknown_verb');
      }
    }
    close() { this.readyState = 3; if (client === this) { client = null; } }
  }
  MockSocket.OPEN = 1;
  window.WebSocket = MockSocket;
  window.__gsxMock = { st, raw, trigger, mainMenu, msg, setRaw };
})();
