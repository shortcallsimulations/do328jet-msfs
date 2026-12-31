// v0.36 audio control panel bench (AudioLogic.ts): cold-start defaults, receivers / volume / transmitter / ident filter / DME channels /
// marker, EMER and power loss, against a mock sim that applies the key events.
//   node fms_build.mjs acp_bench.ts acp_bench.js && node acp_bench.js
import { AudioLogic, ACP_LV } from '../ts/src/systems/AudioLogic';
import { CB } from '../ts/src/shared/Cb';
let T = 1_000_000; (Date as any).now = () => T;
const V: Record<string, number> = {};
const K: string[] = [];
const set = (n: string, v: number): void => { V[n] = v; };
(globalThis as any).SimVar = {
  GetSimVarValue: (n: string) => (n in V ? V[n] : 0),
  SetSimVarValue: (n: string, _u: string, v: number) => {
    if (!n.startsWith('K:')) { V[n] = v; return Promise.resolve(); }
    const e = n.slice(2); K.push(`${e}=${v}`);
    const m: Record<string, () => void> = {
      COM1_RECEIVE_SELECT: () => set('COM RECEIVE:1', v), COM2_RECEIVE_SELECT: () => set('COM RECEIVE:2', v),
      COM1_VOLUME_SET: () => set('COM VOLUME:1', v), COM2_VOLUME_SET: () => set('COM VOLUME:2', v),
      COM1_TRANSMIT_SELECT: () => { set('COM TRANSMIT:1', 1); set('COM TRANSMIT:2', 0); },
      COM2_TRANSMIT_SELECT: () => { set('COM TRANSMIT:2', 1); set('COM TRANSMIT:1', 0); },
      RADIO_VOR1_IDENT_SET: () => set('NAV SOUND:1', v), RADIO_VOR2_IDENT_SET: () => set('NAV SOUND:2', v),
      NAV1_VOLUME_SET_EX1: () => set('NAV VOLUME:1', v), NAV2_VOLUME_SET_EX1: () => set('NAV VOLUME:2', v),
      RADIO_ADF_IDENT_SET: () => set('ADF SOUND:1', v), RADIO_ADF2_IDENT_SET: () => set('ADF SOUND:2', v), ADF_VOLUME_SET: () => set('ADF VOLUME:1', v),
      RADIO_DME1_IDENT_SET: () => set('DME SOUND:1', v), RADIO_DME2_IDENT_SET: () => set('DME SOUND:2', v),
      MARKER_SOUND_TOGGLE: () => set('MARKER SOUND', V['MARKER SOUND'] ? 0 : 1),
      MARKER_BEACON_SENSITIVITY_HIGH: () => set('MARKER BEACON SENSITIVITY HIGH', v),
    };
    if (m[e]) { m[e](); }
    return Promise.resolve();
  },
};
let fails = 0;
const check = (c: boolean, m: string): void => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) { fails++; } };
const acp = new AudioLogic();
const tick = (s: number): void => { for (let i = 0; i < s * 10; i++) { T += 100; CB.refresh(); acp.update(T); } };
for (const i of [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]) { V[`ELECTRICAL BUS VOLTAGE:${i}`] = 28; }
V['COM TRANSMIT:2'] = 1;
tick(2);
check(V[ACP_LV.INIT] === 1 && V[ACP_LV.MIC('L')] === 1 && V[ACP_LV.MIC('R')] === 2, 'cold start: defaults written once (MIC VHF1 / VHF2)');
check(V['COM RECEIVE:1'] === 1 && V['COM RECEIVE:2'] === 1, 'VHF1 / VHF2 receive on');
check(V['COM TRANSMIT:1'] === 1 && V['COM TRANSMIT:2'] === 0, 'transmitter = COM 1 (captain MIC VHF1)');
check(V['COM VOLUME:1'] === Math.round(75 * 0.75), `COM 1 volume = knob x HEADPHONE (${V['COM VOLUME:1']})`);
check(!V['NAV SOUND:1'] && !V['ADF SOUND:1'] && V['MARKER SOUND'] === 1 && V['MARKER BEACON SENSITIVITY HIGH'] === 1, 'NAV / ADF ident off, marker on, HI SENS');
// receivers
V[ACP_LV.ON('L', 'VHF2')] = 0; V[ACP_LV.ON('L', 'NAV1')] = 1; V[ACP_LV.VOL('L', 'NAV1')] = 40; V[ACP_LV.MIC('L')] = 2; tick(2);
check(V['COM RECEIVE:2'] === 0 && V['NAV SOUND:1'] === 1 && V['NAV VOLUME:1'] === 30 && V['COM TRANSMIT:2'] === 1, 'VHF2 latched off, NAV1 out at 40 % (30 after the master), MIC VHF2 -> COM 2 TX');
// ident filter: VOICE
V[ACP_LV.IDV('L')] = 2; tick(2);
check(V['NAV SOUND:1'] === 0, 'ID/VOICE/BOTH at VOICE filters the ident');
V[ACP_LV.IDV('L')] = 0; tick(2);
check(V['NAV SOUND:1'] === 1, 'back to ID: ident audible');
// DME dual channel
V[ACP_LV.ON('L', 'DME')] = 1; V[ACP_LV.VOL('L', 'DME')] = 20; tick(2);
check(V['DME SOUND:1'] === 1 && !V['DME SOUND:2'], 'DME out, turned ccw: DME 1 ident only');
V[ACP_LV.VOL('L', 'DME')] = 80; tick(2);
check(!V['DME SOUND:1'] && V['DME SOUND:2'] === 1, 'turned cw: DME 2 only');
// marker mute / LO SENS
V[ACP_LV.MUTE('L')] = 1; tick(2);
check(V['MARKER SOUND'] === 0, 'MUTE: marker audio off');
V[ACP_LV.MUTE('L')] = 0; tick(2);
check(V['MARKER SOUND'] === 1 && V['MARKER BEACON SENSITIVITY HIGH'] === 0, 'LO SENS: marker on, low sensitivity');
// F/O panel does not drive the sim
const n0 = K.length; V[ACP_LV.ON('R', 'VHF1')] = 0; V[ACP_LV.MIC('R')] = 1; tick(2);
check(K.length === n0, 'F/O panel changes: no sim events');
// power loss (ESS BUS) and EMER
V['ELECTRICAL BUS VOLTAGE:10'] = 0; tick(2);
check(V['COM RECEIVE:1'] === 0 && V['COM RECEIVE:2'] === 0 && V['NAV SOUND:1'] === 0 && V[ACP_LV.PWR('L')] === 0, 'ACP 1 unpowered: no radio audio');
V[ACP_LV.EMER('L')] = 1; tick(2);
check(V['COM RECEIVE:1'] === 1 && V['COM TRANSMIT:1'] === 1 && V['COM RECEIVE:2'] === 0, 'EMER: COM 1 receive + transmit without power');
V['ELECTRICAL BUS VOLTAGE:10'] = 28; V[ACP_LV.EMER('L')] = 0; tick(2);
check(V['COM RECEIVE:1'] === 1 && V['COM TRANSMIT:2'] === 1, 'power back, EMER off: panel settings again (MIC VHF2)');
// rate limit: a sim that refuses the event is not spammed
const n1 = K.length; V[ACP_LV.ON('L', 'VHF2')] = 1;
(globalThis as any).SimVar.SetSimVarValue = (n: string, _u: string, v: number) => { if (n.startsWith('K:')) { K.push(n.slice(2) + '=' + v); } else { V[n] = v; } return Promise.resolve(); };
tick(5);
check(K.length - n1 <= 6, `stuck sim setting: at most one event a second (${K.length - n1} in 5 s)`);
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
