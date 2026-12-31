// DO328JET FMS - persistent 'custom data base' (FMS build 3, 2026-10-09): stored flight plans, pilot waypoints, retained PERF INIT values,
// NOTAM'd navaids.  The sim's data store (SetStoredData / GetStoredData, kept between sessions); an in-memory map where it does not exist
// (benches, headless).
declare function GetStoredData(k: string): string | null;
declare function SetStoredData(k: string, v: string): void;
declare function DeleteStoredData(k: string): void;
const MEM = new Map<string, string>();

export const Store = {
  get(k: string): string {
    try { if (typeof GetStoredData === 'function') { return GetStoredData(k) || ''; } } catch (e) { /* no store */ }
    return MEM.get(k) || '';
  },
  set(k: string, v: string): void {
    try { if (typeof SetStoredData === 'function') { SetStoredData(k, v); return; } } catch (e) { /* no store */ }
    MEM.set(k, v);
  },
  del(k: string): void {
    try { if (typeof DeleteStoredData === 'function') { DeleteStoredData(k); return; } if (typeof SetStoredData === 'function') { SetStoredData(k, ''); return; } } catch (e) { /* */ }
    MEM.delete(k);
  },
  json<T>(k: string, def: T): T { const s = Store.get(k); if (!s) { return def; } try { return JSON.parse(s) as T; } catch (e) { return def; } },
  setJson(k: string, v: unknown): void { Store.set(k, JSON.stringify(v)); },
};
