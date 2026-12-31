/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - small helpers shared by the system logic modules (systems pass 3, 2026-10-06).
import { BUS, CIRC } from './ElecTopology';

export const num = (name: string, unit = 'number'): number => SimVar.GetSimVarValue(name, unit) as number;
export const setL = (name: string, value: number): void => { SimVar.SetSimVarValue(name, 'number', value); };
export const clamp = (v: number, a: number, b: number): number => Math.min(b, Math.max(a, v));
/** DC bus "available" band used by EICAS (TMJ 24 13.1): 18 < V < 32. */
export const dcOk = (v: number): boolean => v > 18 && v < 32;
/** AC bus "available" band (TMJ 24 13.1): 98 < V < 132. */
export const acOk = (v: number): boolean => v > 98 && v < 132;
export type BusKey = keyof typeof BUS;
export const busV = (b: BusKey): number => num(`ELECTRICAL BUS VOLTAGE:${BUS[b]}`, 'volts');
export const dc = (b: BusKey): boolean => dcOk(busV(b));
export const ac = (b: BusKey): boolean => acOk(busV(b));
/** Overhead annunciator lamp supply (INFERRED: either DC bus or the ESS bus), shared with ElecLogic / ApuLogic. */
export const lampPower = (): boolean => dc('DC_BUS_1') || dc('DC_BUS_2') || dc('ESS_BUS');

/** Sends toggle / set events at most every `gap` ms per key, so a slow simvar update cannot make us toggle twice. */
export class Pacer {
  private last: Record<string, number> = {};
  constructor(private readonly gap = 500) { }
  public ready(key: string, now: number): boolean {
    const t = this.last[key];
    if (t !== undefined && now - t < this.gap) { return false; }
    this.last[key] = now; return true;
  }
}

/** Keeps a modular-electrical circuit switch (CIRCUIT SWITCH ON:i) at the wanted state. */
export function setCircuit(p: Pacer, name: keyof typeof CIRC, want: boolean, now: number): void {
  const i = CIRC[name];
  const isOn = num(`CIRCUIT SWITCH ON:${i}`, 'bool') > 0.5;
  if (isOn !== want && p.ready('circ' + i, now)) { SimVar.SetSimVarValue('K:ELECTRICAL_CIRCUIT_TOGGLE', 'number', i); }
}

/** Momentary overhead push-buttons: the click spot writes 1; `pressed` is true once per push and the L:var is reset to 0 after
 *  0.3 s so the cap springs back out (model behaviour: push animation follows the L:var). */
export class Momentary {
  private t: Record<string, number> = {};
  public pressed(lvar: string, now: number): boolean {
    const v = num(lvar) > 0.5; const t = this.t[lvar] || 0;
    if (!v) { this.t[lvar] = 0; return false; }
    if (!t) { this.t[lvar] = now; return true; }
    if (now - t > 300) { setL(lvar, 0); }
    return false;
  }
}
