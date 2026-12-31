/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - Honeywell AV-850A audio control panels (v0.36, 2026-10-09; the author: 'the audio panels need to be coded and animated as well').
// Sources: FCOM Communications 'AUDIO INTEGRATING SYSTEM' / 'Audio Control Panel' (front panel controls), build_pedestal.py v3.9 (nodes),
// make_cfg.py acp_components (clicks / clips).  Panel state lives in L:vars, one set per panel (s = L captain / R first officer):
//   L:DO328_ACP_<s>_MIC        selected MICROPHONE key 1 VHF1, 2 VHF2, 3 AUX, 4 HF, 5 INT, 6 PA (interlocked, latched in)
//   L:DO328_ACP_<s>_EMER       EMER latched (mic + receive straight to / from COM 1; speakers off; ACP circuitry bypassed)
//   L:DO328_ACP_<s>_ON_<ch>    1 = knob out (unlatched): receivers VHF1 VHF2 AUX HF INT NAV1 NAV2 ADF1 ADF2 DME MLS on; ST out = speaker
//                              on; MKR out = adjustable level (in = the internal minimum); MICMASK 1 = in (MIC), 0 = out (MASK)
//   L:DO328_ACP_<s>_VOL_<ch>   0..100 knob level (DME / MLS: 50 = centre = both channels minimum, < 50 channel 1, > 50 channel 2);
//                              SPEAKER / HEADPHONE masters
//   L:DO328_ACP_<s>_IDV        ident filter 0 ID, 1 BOTH, 2 VOICE;   L:DO328_ACP_<s>_MUTE  marker 0 LO SENS, 1 MUTE, 2 HI SENS
// The sim has one listener: the captain's panel (ACP 1: ESS BUS, CB B26 AUDIO 1) drives the sim's radio audio - COM 1 / 2 receive +
// volume, the transmitter (VHF1 / VHF2 MIC keys), NAV / ADF / DME ident audio + volume, marker audio and sensitivity.  ACP 2 (DC BUS 2)
// keeps its own settings for the F/O seat (INFERRED - no second listener).  Without power or with EMER the captain hears COM 1 only
// (FCOM: emergency mode 'connects the microphone ... directly to the selected COM transmitter and the received audio ... directly
// to the headphone'); unpowered and not in EMER = no radio audio.  Volume = knob x HEADPHONE (or SPEAKER with ST out, the louder).
import { CB } from '../shared/Cb';
import { clamp, dc, num, setL } from '../shared/SimUtil';

export const ACP_CH = ['VHF1', 'VHF2', 'AUX', 'HF', 'INT', 'NAV1', 'NAV2', 'ADF1', 'ADF2', 'DME', 'MLS', 'ST', 'MKR', 'MICMASK'] as const;
export const ACP_LV = {
  MIC: (s: string): string => `L:DO328_ACP_${s}_MIC`,
  EMER: (s: string): string => `L:DO328_ACP_${s}_EMER`,
  ON: (s: string, ch: string): string => `L:DO328_ACP_${s}_ON_${ch}`,
  VOL: (s: string, ch: string): string => `L:DO328_ACP_${s}_VOL_${ch}`,
  IDV: (s: string): string => `L:DO328_ACP_${s}_IDV`,
  MUTE: (s: string): string => `L:DO328_ACP_${s}_MUTE`,
  INIT: 'L:DO328_ACP_INIT',
  PWR: (s: string): string => `L:DO328_ACP_${s}_PWR`,
} as const;
/** cold-start settings (a typical set-up: both VHF on, VHF1 (capt) / VHF2 (F/O) selected, NAV / ADF / DME off, speaker on) */
const DEF_ON: Record<string, number> = { VHF1: 1, VHF2: 1, AUX: 0, HF: 0, INT: 1, NAV1: 0, NAV2: 0, ADF1: 0, ADF2: 0, DME: 0, MLS: 0, ST: 1, MKR: 1, MICMASK: 1 };
const DEF_VOL: Record<string, number> = { VHF1: 75, VHF2: 65, AUX: 50, HF: 50, INT: 60, NAV1: 60, NAV2: 60, ADF1: 60, ADF2: 60, DME: 50, MLS: 50,
  ST: 50, MKR: 60, SPEAKER: 60, HEADPHONE: 75 };

const K = (ev: string, v = 0): void => { SimVar.SetSimVarValue(`K:${ev}`, 'number', v); };

export interface AcpSim {
  com1Rx: boolean; com2Rx: boolean; com1Vol: number; com2Vol: number; tx: 0 | 1 | 2;
  nav1Id: boolean; nav2Id: boolean; nav1Vol: number; nav2Vol: number; adf1Id: boolean; adf2Id: boolean; adfVol: number;
  dme1Id: boolean; dme2Id: boolean; mkr: boolean; mkrHi: boolean;
}

/** what the sim's radio audio should be, from the captain's panel state (pure - unit tested in sys/test/acp_bench.ts) */
export function acpTarget(get: (n: string) => number, powered: boolean): AcpSim {
  const s = 'L', on = (c: string): boolean => get(ACP_LV.ON(s, c)) > 0.5, vol = (c: string): number => clamp(get(ACP_LV.VOL(s, c)), 0, 100);
  const emer = get(ACP_LV.EMER(s)) > 0.5, mic = Math.round(get(ACP_LV.MIC(s)));
  const out: AcpSim = { com1Rx: false, com2Rx: false, com1Vol: 0, com2Vol: 0, tx: 0, nav1Id: false, nav2Id: false, nav1Vol: 0, nav2Vol: 0,
    adf1Id: false, adf2Id: false, adfVol: 0, dme1Id: false, dme2Id: false, mkr: false, mkrHi: false };
  if (emer) { out.com1Rx = true; out.com1Vol = vol('HEADPHONE'); out.tx = 1; return out; }
  if (!powered) { return out; }
  const master = Math.max(vol('HEADPHONE'), on('ST') ? vol('SPEAKER') : 0) / 100;
  const lvl = (c: string): number => Math.round(vol(c) * master);
  out.com1Rx = on('VHF1'); out.com1Vol = lvl('VHF1');
  out.com2Rx = on('VHF2'); out.com2Vol = lvl('VHF2');
  out.tx = mic === 1 ? 1 : mic === 2 ? 2 : 0;
  const ident = Math.round(get(ACP_LV.IDV(s))) !== 2;                      // VOICE filters the morse ident out
  out.nav1Id = on('NAV1') && ident; out.nav1Vol = lvl('NAV1');
  out.nav2Id = on('NAV2') && ident; out.nav2Vol = lvl('NAV2');
  out.adf1Id = on('ADF1') && ident; out.adf2Id = on('ADF2') && ident; out.adfVol = lvl('ADF1');
  const d = vol('DME');
  out.dme1Id = on('DME') && d < 45; out.dme2Id = on('DME') && d > 55;
  const m = Math.round(get(ACP_LV.MUTE(s)));
  out.mkr = m !== 1; out.mkrHi = m === 2;
  return out;
}

export class AudioLogic {
  private last: Record<string, number> = {};
  private sentT: Record<string, number> = {};

  private init(): void {
    if (num(ACP_LV.INIT) > 0.5) { return; }
    for (const s of ['L', 'R']) {
      for (const c of ACP_CH) { setL(ACP_LV.ON(s, c), DEF_ON[c] ?? 0); }
      for (const c of Object.keys(DEF_VOL)) { setL(ACP_LV.VOL(s, c), DEF_VOL[c]); }
      setL(ACP_LV.MIC(s), s === 'L' ? 1 : 2); setL(ACP_LV.EMER(s), 0); setL(ACP_LV.IDV(s), 1); setL(ACP_LV.MUTE(s), 2);
    }
    setL(ACP_LV.INIT, 1);
  }
  /** a sim setting that differs from the target: its set event, at most once a second */
  private sync(key: string, have: number, want: number, now: number, send: () => void, tol = 0.5): void {
    if (Math.abs(have - want) <= tol) { return; }
    if (now - (this.sentT[key] ?? -1e9) < 1000) { return; }
    this.sentT[key] = now; send();
  }

  public update(now: number): void {
    this.init();
    const p1 = dc('ESS_BUS') && CB.ok('B26'), p2 = dc('DC_BUS_2');
    setL(ACP_LV.PWR('L'), p1 ? 1 : 0); setL(ACP_LV.PWR('R'), p2 ? 1 : 0);
    const t = acpTarget(num, p1);
    const b = (v: boolean): number => (v ? 1 : 0);
    this.sync('c1rx', num('COM RECEIVE:1', 'bool'), b(t.com1Rx), now, () => K('COM1_RECEIVE_SELECT', b(t.com1Rx)));
    this.sync('c2rx', num('COM RECEIVE:2', 'bool'), b(t.com2Rx), now, () => K('COM2_RECEIVE_SELECT', b(t.com2Rx)));
    if (t.com1Rx) { this.sync('c1v', num('COM VOLUME:1', 'percent'), t.com1Vol, now, () => K('COM1_VOLUME_SET', t.com1Vol), 2); }
    if (t.com2Rx) { this.sync('c2v', num('COM VOLUME:2', 'percent'), t.com2Vol, now, () => K('COM2_VOLUME_SET', t.com2Vol), 2); }
    if (t.tx === 1) { this.sync('tx1', num('COM TRANSMIT:1', 'bool'), 1, now, () => K('COM1_TRANSMIT_SELECT')); }
    if (t.tx === 2) { this.sync('tx2', num('COM TRANSMIT:2', 'bool'), 1, now, () => K('COM2_TRANSMIT_SELECT')); }
    this.sync('n1id', num('NAV SOUND:1', 'bool'), b(t.nav1Id), now, () => K('RADIO_VOR1_IDENT_SET', b(t.nav1Id)));
    this.sync('n2id', num('NAV SOUND:2', 'bool'), b(t.nav2Id), now, () => K('RADIO_VOR2_IDENT_SET', b(t.nav2Id)));
    if (t.nav1Id) { this.sync('n1v', num('NAV VOLUME:1', 'percent'), t.nav1Vol, now, () => K('NAV1_VOLUME_SET_EX1', t.nav1Vol), 2); }
    if (t.nav2Id) { this.sync('n2v', num('NAV VOLUME:2', 'percent'), t.nav2Vol, now, () => K('NAV2_VOLUME_SET_EX1', t.nav2Vol), 2); }
    this.sync('a1id', num('ADF SOUND:1', 'bool'), b(t.adf1Id), now, () => K('RADIO_ADF_IDENT_SET', b(t.adf1Id)));
    this.sync('a2id', num('ADF SOUND:2', 'bool'), b(t.adf2Id), now, () => K('RADIO_ADF2_IDENT_SET', b(t.adf2Id)));
    if (t.adf1Id) { this.sync('av', num('ADF VOLUME:1', 'percent'), t.adfVol, now, () => K('ADF_VOLUME_SET', t.adfVol), 2); }
    this.sync('d1id', num('DME SOUND:1', 'bool'), b(t.dme1Id), now, () => K('RADIO_DME1_IDENT_SET', b(t.dme1Id)));
    this.sync('d2id', num('DME SOUND:2', 'bool'), b(t.dme2Id), now, () => K('RADIO_DME2_IDENT_SET', b(t.dme2Id)));
    this.sync('mkr', num('MARKER SOUND', 'bool'), b(t.mkr), now, () => K('MARKER_SOUND_TOGGLE'));
    this.sync('mkhi', num('MARKER BEACON SENSITIVITY HIGH', 'bool'), b(t.mkrHi), now, () => K('MARKER_BEACON_SENSITIVITY_HIGH', b(t.mkrHi)));
    void this.last;
  }
}
