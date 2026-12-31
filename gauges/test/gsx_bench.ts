// Offline test of the v0.49 GSX integration: plan / station maths (shared/Gsx.ts), the systems host's GsxLogic (payload, fuel, doors -
// GSX's documented L:vars only) and the EFB's Remote API client store (efb/gsx/GsxClient.ts) with a fake WebSocket.
// Run: esbuild --bundle --platform=node test/gsx_bench.ts --outfile=test/gsx_bench.js && node test/gsx_bench.js
/* eslint-disable @typescript-eslint/no-explicit-any */
const V: Record<string, number> = {}; const DS: Record<string, string> = {}; const K: string[] = [];
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string): number => V[n] || 0,
  SetSimVarValue: (n: string, _u: string, v: number): Promise<void> => { if (n.startsWith('K:')) { K.push(n.slice(2) + ':' + v); } else { V[n] = v; } return Promise.resolve(); },
};
(globalThis as any).GetStoredData = (k: string): string => DS[k] || '';
(globalThis as any).SetStoredData = (k: string, v: string): void => { DS[k] = v; };

import { GS, GSXL, GSXV, GSX_KEYS, boardStations, deboardStations, makePlan, readGsxCfg } from '../ts/src/shared/Gsx';
import { SEATS, autoSeat, compute, defaultLoad } from '../ts/src/shared/Wb';
import { GsxLogic } from '../ts/src/systems/GsxLogic';
import { RefuelLogic } from '../ts/src/systems/RefuelLogic';
import { TankLogic } from '../ts/src/systems/TankLogic';
import { GsxClient } from '../ts/src/efb/gsx/GsxClient';

let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const st = (): number[] => Array.from({ length: 10 }, (_, i) => V[`PAYLOAD STATION WEIGHT:${i + 1}`] || 0);
const sum = (a: number[]): number => a.reduce((x, y) => x + y, 0);

// ---------------------------------------------------------------- plan maths
const load = { ...defaultLoad(), seats: autoSeat(24), bags: 20, cargo: 300, bins: 120, fuel: 5200 };
const plan = makePlan(load, 1234);
const full = boardStations(plan, plan.pax, 100), wb = compute(load).stationLb;
check(plan.pax === 24 && plan.zones.length === 24 && plan.hold === 900, `plan: ${plan.pax} pax, hold ${plan.hold} lb`);
check(full.every((v, i) => Math.abs(v - wb[i]) <= 1), 'boarding complete = the W&B loadsheet stations exactly');
const zs = plan.zones.slice(); check(zs.every((z, i) => i === 0 || z >= zs[i - 1]), 'passengers board front rows first');
const half = boardStations(plan, 12, 50);
check(sum(half.slice(3, 7)) === 12 * load.paxWt && half[7] === 450 && half[8] === 60 && half[0] === load.crew.ca, 'half way: 12 pax, half the hold and bins, crew aboard');
const deb = deboardStations(full, 0.5, 100);
check(Math.abs(sum(deb.slice(3, 7)) - sum(full.slice(3, 7)) / 2) <= 2 && deb[7] === 0 && deb[0] === full[0], 'deboarding: half the cabin off, hold empty, crew stays');
check(readGsxCfg('').fuel && readGsxCfg('{"fuel":false}').fuel === false && readGsxCfg('garbage').doors, 'settings: defaults, partial JSON, garbage');

// ---------------------------------------------------------------- host: payload
DS[GSX_KEYS.PLAN] = JSON.stringify(plan); DS[GSX_KEYS.CFG] = '';
const h = new GsxLogic(); let now = 100000;
const tick = (n = 1, ms = 100): void => { for (let i = 0; i < n; i++) { now += ms; h.update(now); } };
V[GSXV.BOARD] = GS.AVAILABLE; V[GSXV.DEBOARD] = GS.AVAILABLE; V['FUEL WEIGHT PER GALLON'] = 6.7;
tick(12);
check(V[GSXV.NUMPAX] === 24 && V[GSXV.NUMPILOTS] === 2 && V[GSXV.NUMCREW] === 1, 'empty cabin: GSX told to board the 24 loadsheet passengers, 2 pilots, 1 FA');
V[GSXV.BOARD] = GS.PERFORMING; V[GSXV.PAX_B] = 6; V[GSXV.PAX_B_TOT] = 6; V[GSXV.CARGO_B_PCT] = 25; tick(2);
check(sum(st().slice(3, 7)) === 6 * load.paxWt && st()[7] === 225, 'boarding 6/24: 6 passengers, 25 % of the hold');
V[GSXV.NUMPAX] = 12; V[GSXV.PAX_B_TOT] = 6; tick(2);
check(sum(st().slice(3, 7)) === 12 * load.paxWt, 'GSX boarding its own count (12): its fraction applied to the loadsheet (6/12 -> 12 of 24)');
V[GSXV.NUMPAX] = 24; V[GSXV.PAX_B] = 2; V[GSXV.PAX_B_TOT] = 20; tick(2);
check(sum(st().slice(3, 7)) === 20 * load.paxWt, 'second bus: the running total counts (20)');
V[GSXV.BOARD] = GS.COMPLETED; tick(2);
check(st().every((v, i) => Math.abs(v - wb[i]) <= 1), 'boarding completed: exact loadsheet');
// arrival: the passengers on board drive the deboarding count
V[GSXV.BOARD] = GS.AVAILABLE; V[GSXV.NUMPAX] = 0; tick(12);
check(V[GSXV.NUMPAX] === 24, 'on arrival GSX is told the 24 on board');
V[GSXV.DEBOARD] = GS.PERFORMING; V[GSXV.PAX_D] = 0; V[GSXV.PAX_D_TOT] = 0; tick(2);
check(sum(st().slice(3, 7)) === 24 * load.paxWt, 'deboarding starts with everyone aboard');
V[GSXV.PAX_D_TOT] = 18; V[GSXV.CARGO_D_PCT] = 40; tick(2);
check(Math.abs(sum(st().slice(3, 7)) - 6 * load.paxWt) <= 2 && Math.abs(st()[7] - 540) <= 1, 'deboarding 18/24: 6 left, 60 % of the hold left');
V[GSXV.NUMPAX] = 5; tick(2);
check(Math.abs(sum(st().slice(3, 7)) - 6 * load.paxWt) <= 2, 'NUMPASSENGERS is not rewritten while GSX is counting');
V[GSXV.DEBOARD] = GS.COMPLETED; tick(2);
check(sum(st().slice(3, 9)) === 0 && st()[0] === load.crew.ca, 'deboarding completed: cabin, hold and bins empty, crew stays');
// payload sync off: stations untouched
DS[GSX_KEYS.CFG] = JSON.stringify({ payload: false }); tick(12);
V[GSXV.BOARD] = GS.PERFORMING; V[GSXV.PAX_B_TOT] = 10; tick(3);
check(sum(st().slice(3, 7)) === 0, 'payload sync off: GSX boarding leaves the stations alone');
V[GSXV.BOARD] = GS.AVAILABLE; DS[GSX_KEYS.CFG] = ''; tick(12);

// ---------------------------------------------------------------- host: fuel (v0.51: through the aircraft's refuel panel - RefuelLogic / TankLogic)
const tanks = new TankLogic(), refuel = new RefuelLogic();
const tickF = (n = 1, ms = 100): void => { for (let i = 0; i < n; i++) { now += ms; h.update(now); tanks.update(ms / 1000); refuel.update(now, ms / 1000, tanks); } };
for (const b of [8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${b}`] = 27; }
V['SIM ON GROUND'] = 1; DS['DO328_WB'] = JSON.stringify({ n: 1, load: { fuel: 5200 } });
V['FUEL TANK LEFT MAIN QUANTITY'] = 200; V['FUEL TANK RIGHT MAIN QUANTITY'] = 180;
tickF(12);
check(V[GSXV.SET_DETECT_CUST_REFUEL] === 1 && V[GSXV.SET_PROGRESS_REFUEL] === -1, 'GSX asked to detect our refuelling and not to fill the tanks itself');
check(V['L:DO328_FUEL_PRESEL'] === 5200, `SimBrief source: preselect = the W&B block fuel (${V['L:DO328_FUEL_PRESEL']})`);
V[GSXV.REFUEL] = GS.REQUESTED; tickF(2);
check(V[GSXL.FUELING] === 1, 'refuel requested: waiting for the truck');
V[GSXV.REFUEL] = GS.PERFORMING; tickF(20);
check(V[GSXL.FUELING] === 1, 'truck there, no hose yet: still waiting');
V[GSXV.FUELHOSE] = 1; tickF(1); tickF(60);
const L1 = V['FUEL TANK LEFT MAIN QUANTITY'], R1 = V['FUEL TANK RIGHT MAIN QUANTITY'];
check(V[GSXL.FUELING] === 2 && V['L:DO328_DOOR_REFUEL'] === 100 && V['L:DO328_REFUEL_MASTER'] === 1 && V['L:DO328_REFUEL_GSX_TRUCK'] === 1,
  'hose on: refuel access panel open, MASTER ON, GSX truck on the coupling');
check(R1 > 180 && L1 > 200 && V['L:DO328_REFUEL_VALVE_L'] + V['L:DO328_REFUEL_VALVE_R'] >= 1, `refuel valves open (valve tests one side at a time), both wings filling (L ${L1.toFixed(1)} R ${R1.toFixed(1)})`);
const g0 = L1 + R1; tickF(600); const rate = (V['FUEL TANK LEFT MAIN QUANTITY'] + V['FUEL TANK RIGHT MAIN QUANTITY'] - g0);   // gal in 60 s
check(Math.abs(rate - 132.1) < 3, `rate ${rate.toFixed(1)} US gal/min (500 l/min, F-FU p19)`);
tickF(3000);
const tot = (V['FUEL TANK LEFT MAIN QUANTITY'] + V['FUEL TANK RIGHT MAIN QUANTITY']) * 6.7;
check(Math.abs(tot - 5200) < 2 && V[GSXL.FUELING] === 3 && Math.abs(V['FUEL TANK LEFT MAIN QUANTITY'] - V['FUEL TANK RIGHT MAIN QUANTITY']) < 0.05, `stops at the preselect (${tot.toFixed(0)} lb), wings balanced`);
check(V['L:DO328_REFUEL_MASTER'] === 0 && V['L:DO328_DOOR_REFUEL'] === 0 && V['L:DO328_REFUEL_GSX_TRUCK'] === 0, 'done: MASTER OFF, hose off, access panel closed');
tickF(60); check(V['L:DO328_FUEL_PRESEL'] === 0, 'MASTER OFF > 5 s: the cockpit preselect is cancelled (FUEL page dashes)');
V[GSXV.REFUEL] = GS.COMPLETED; tickF(5); V[GSXV.REFUEL] = GS.AVAILABLE; tickF(2);
check(V[GSXL.FUELING] === 0, 'next turnaround: idle again');
V[GSXV.REFUEL] = GS.PERFORMING; V[GSXV.FUELHOSE] = 1; tickF(50);
check(V[GSXL.FUELING] === 4, 'tanks already at the preselect (taken again from the W&B): nothing to load');
V[GSXV.REFUEL] = GS.AVAILABLE; tickF(2);
DS[GSX_KEYS.CFG] = JSON.stringify({ autoFuel: false }); tickF(12);
DS['DO328_WB'] = JSON.stringify({ n: 2, load: { fuel: 6000 } }); tickF(12);
check(V['L:DO328_FUEL_PRESEL'] === 6000, 'new loadsheet: preselect 6000');
V[GSXV.REFUEL] = GS.PERFORMING; tickF(400);
check(V[GSXL.FUELING] === 1, 'manual start: waits even after 40 s with the hose on');
V[GSXL.FUEL_REQ] = 1; tickF(2);
check(V[GSXL.FUELING] === 2 && V[GSXL.FUEL_REQ] === 0, 'EFB start request -> refuelling (request cleared)');
tickF(100); V[GSXL.FUEL_REQ] = 2; tickF(2); const q = V['FUEL TANK LEFT MAIN QUANTITY']; tickF(20);
check(V[GSXL.FUELING] === 3 && V['FUEL TANK LEFT MAIN QUANTITY'] === q && q * 6.7 > 2600, 'EFB stop request -> stopped');
V[GSXV.REFUEL] = GS.AVAILABLE; DS[GSX_KEYS.CFG] = JSON.stringify({ fuel: false }); tickF(60);
check(V[GSXV.SET_DETECT_CUST_REFUEL] === 0 && V[GSXV.SET_PROGRESS_REFUEL] === 0, 'fuel sync off: GSX settings released');
DS[GSX_KEYS.CFG] = ''; tick(12);

// ---------------------------------------------------------------- host: doors
K.length = 0;
V[GSXV.EXIT1] = 1; tick(1);
check(K.length === 1 && K[0] === 'OPEN_AIRCRAFT_DOORS:1', 'GSX waits for the main door: opened once (' + K.join() + ')');
tick(50); check(K.length === 1, 'no repeat while the door moves');
tick(110); check(K.length === 2 && K[1] === 'OPEN_AIRCRAFT_DOORS:1', 'one retry after 15 s when nothing moved');
tick(200); check(K.length === 2, 'no further retries');
V[GSXV.EXIT1] = 0; V['INTERACTIVE POINT OPEN:0'] = 100; tick(2);
V[GSXV.EXIT1] = 1; tick(1);
check(K[2] === 'CLOSE_AIRCRAFT_DOORS:1', 'GSX waits again with the door open: closed');
V[GSXV.CARGO1] = 1; V[GSXV.SERVICE1] = 1; tick(1);
check(K.indexOf('OPEN_AIRCRAFT_DOORS:3') >= 0 && K.indexOf('OPEN_AIRCRAFT_DOORS:2') >= 0, 'baggage (ip 2) and service (ip 1) doors');
DS[GSX_KEYS.CFG] = JSON.stringify({ doors: false }); tick(12); K.length = 0;
V[GSXV.EXIT1] = 0; tick(1); V[GSXV.EXIT1] = 1; tick(2);
check(K.length === 0, 'door automation off: GSX waits for the crew');

// ---------------------------------------------------------------- EFB client (fake socket)
class FakeWs {
  public static last: FakeWs | null = null; public sent: any[] = [];
  public onopen: any = null; public onmessage: any = null; public onclose: any = null; public onerror: any = null;
  constructor(public url: string) { FakeWs.last = this; }
  public send(t: string): void { this.sent.push(JSON.parse(t)); }
  public close(): void { /* */ }
  public push(o: any): void { this.onmessage({ data: JSON.stringify(o) }); }
}
(globalThis as any).WebSocket = FakeWs;
let on = true; const c = new GsxClient(() => 8744, () => on); const keys: string[] = []; c.on(k => keys.push(k));
c.tick(1000);
const ws = FakeWs.last as FakeWs;
check(ws.url === 'ws://127.0.0.1:8744' && c.conn === 'connecting', 'connects to ws://127.0.0.1:8744');
ws.onopen({});
check(c.conn === 'open' && ws.sent[0].type === 'subscribe' && ws.sent[0].channels.indexOf('state') >= 0, 'subscribes to state on open');
ws.push({ v: 1, type: 'hello', gsxRunning: true, capabilities: ['state', 'menu'] });
ws.push({ v: 1, type: 'snapshot', ts: 1, services: [{ id: 'Boarding', state: 'available' }], menuShown: false, message: { text: '', visible: false } });
check(c.gsxRunning && (c.state.services as any[]).length === 1 && !('ts' in c.state), 'hello + snapshot seed the store');
ws.push({ v: 1, type: 'patch', path: '/menuShown', value: true }); ws.push({ v: 1, type: 'patch', path: '/message', value: null });
check(c.state.menuShown === true && !('message' in c.state) && keys.indexOf('menuShown') >= 0, 'patches replace / remove a top-level key');
let res: any = null; void c.cmd('menu.pick', { index: 2 }).then(r => { res = r; });
const cmd = ws.sent[ws.sent.length - 1];
check(cmd.type === 'command' && cmd.verb === 'menu.pick' && cmd.args.index === 2 && /^d328-/.test(cmd.id), 'command frame with an id');
ws.push({ v: 1, type: 'result', id: cmd.id, ok: false, error: { code: 'disabled' } });
setTimeout(() => {
  check(res && res.ok === false && res.error.code === 'disabled', 'result resolves the matching command');
  ws.push({ v: 1, type: 'event', topic: 'engine', gsxRunning: false, restarting: true });
  check(!c.gsxRunning && c.restarting, 'engine restart event');
  ws.push({ v: 1, type: 'event', topic: 'startup', model: { active: true, bars: [{ i: 1, label: 'x', progress: 50 }] } });
  check(!!c.state.startup && c.state.startup.active, 'startup progress event');
  ws.onclose({});
  check(c.conn === 'off', 'socket closed -> off');
  c.tick(Date.now() + 500); check(FakeWs.last === ws, 'waits before reconnecting'); c.tick(Date.now() + 5000); check(FakeWs.last !== ws, 'reconnects after the back-off');
  on = false; c.tick(Date.now() + 20000); check(c.conn === 'off', 'switched off in Options -> disconnected');
  void SEATS;
  console.log(fails ? `${fails} FAILED` : 'ALL PASS');
}, 10);
