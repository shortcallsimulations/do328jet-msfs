/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET - overhead circuit-breaker state (v3, 2026-10-06).  CbLogic.refresh() reads the 139 CB L:vars once per systems tick; the
// logic modules ask CB.ok('<row><col>') (handout ids, e.g. 'C14' = ELPMP LH) before powering a function.
import { CBS } from './OhGen';

const pulled = new Set<string>();
export const CB = {
  /** breaker in (not pulled) */
  ok: (id: string): boolean => !pulled.has(id),
  pulled: (): string[] => Array.from(pulled),
  refresh(): void {
    pulled.clear();
    for (const c of CBS) { if ((SimVar.GetSimVarValue(c.lvar, 'number') as number) > 0.5) { pulled.add(c.id); } }
  },
};
