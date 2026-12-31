// Node shims for the msfs-sdk / Coherent globals used by the FMS benches.  Import this FIRST.
const V: Record<string, number> = {};
const ids: string[] = [];
(globalThis as any).__SV = V;
(globalThis as any).SimVar = {
  GetRegisteredId: (n: string) => { ids.push(n); return ids.length - 1; },
  GetSimVarValueFastReg: (id: number) => V[ids[id]] ?? 0,
  GetSimVarValueFastRegString: () => '',
  GetSimVarValue: (n: string) => V[n] ?? 0,
  SetSimVarValue: (n: string, _u: string, v: number) => { V[n] = v; return Promise.resolve(); },
};
(globalThis as any).Coherent = { call: () => Promise.resolve(), on: () => ({ clear() { /* */ } }), trigger: () => { /* */ } };
(globalThis as any).RegisterViewListener = () => ({ on() { /* */ }, call: () => Promise.resolve(), unregister() { /* */ } });
(globalThis as any).RegisterGenericDataListener = () => ({ onDataReceived() { /* */ }, send() { /* */ } });
(globalThis as any).Facilities = { getMagVar: () => (globalThis as any).__MAGVAR ?? 0 };
(globalThis as any).BaseInstrument = class { };
(globalThis as any).registerInstrument = () => { /* */ };
export const SV = V;
(globalThis as any).RunwayDesignator = { RUNWAY_DESIGNATOR_NONE: 0, RUNWAY_DESIGNATOR_LEFT: 1, RUNWAY_DESIGNATOR_RIGHT: 2, RUNWAY_DESIGNATOR_CENTER: 3,
  RUNWAY_DESIGNATOR_WATER: 4, RUNWAY_DESIGNATOR_A: 5, RUNWAY_DESIGNATOR_B: 6, 0: 'RUNWAY_DESIGNATOR_NONE', 1: 'RUNWAY_DESIGNATOR_LEFT', 2: 'RUNWAY_DESIGNATOR_RIGHT', 3: 'RUNWAY_DESIGNATOR_CENTER' };
(globalThis as any).Avionics = { Utils: { DEG2RAD: Math.PI / 180, RAD2DEG: 180 / Math.PI, diffAngle: (a: number, b: number) => { let d = b - a; while (d > 180) { d -= 360; } while (d <= -180) { d += 360; } return d; },
  fmod: (a: number, b: number) => a - b * Math.floor(a / b), clampAngle: (a: number) => ((a % 360) + 360) % 360 } };
(globalThis as any).Utils = { Clamp: (v: number, a: number, b: number) => Math.min(b, Math.max(a, v)), Translate: (v: number, a: number, b: number, c: number, d: number) => c + (v - a) * (d - c) / (b - a), RemoveAllChildren: () => { /* */ } };
(Date.prototype as any).appTime = function (): number { return (globalThis as any).__APPTIME ?? Date.now(); };
