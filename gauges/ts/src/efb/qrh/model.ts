// DO328JET EFB - QRH data model (v0.46).  The checklist data comes from the 328JET QRH via the .qrh sources in sys/qrh (QRH_DSL.md,
// qrh_parse.py -> qrh.json -> qrhData.ts).  This module has no DOM: branch analysis, the run state of one checklist (ticks, chosen
// branches, the "next item" cursor) and the CAS -> procedure index.  Tested by sys/test/qrh_bench.ts.
import { QRH_JSON } from './qrhData';

export type QLine =
  | ['s', string, string, string, string, string]        // step: num, challenge, response, crew (normal checklist), link id
  | ['i', string, string]                                // instruction / timing line, link id
  | ['c', number, string]                                // condition, level 1..3
  | ['n' | 'k' | 'w', string, string]                    // note / caution / warning, link id
  | ['e']                                                // END
  | ['t', string, string[], string[][]];                 // table: title, header, rows
export interface QProc { id: string; title: string; sub: string; cas: string[]; casAll?: string[]; alert: '' | 'W' | 'C' | 'S'; page: string; lines: QLine[] }
export interface QChap { id: string; title: string; kind: 'normal' | 'emergency' | 'abnormal'; procs: QProc[] }
export interface QDoc { version: number; chapters: QChap[] }

let doc: QDoc | null = null;
const byId = new Map<string, { p: QProc; c: QChap }>();
export function qrh(): QDoc {
  if (!doc) {
    doc = JSON.parse(QRH_JSON) as QDoc;
    for (const c of doc.chapters) { for (const p of c.procs) { byId.set(p.id, { p, c }); } }
  }
  return doc;
}
export function proc(id: string): QProc | null { qrh(); const e = byId.get(id); return e ? e.p : null; }
export function chapterOf(id: string): QChap | null { qrh(); const e = byId.get(id); return e ? e.c : null; }

// ------------------------------------------------------------------------------------------------ branch structure
/** owner[i] = indices of the condition lines enclosing line i (outermost first); group[i] = alternative group of condition line i.
 *  A condition is open until the next condition of the same or a lower level, or until an END (which closes the innermost one).
 *  Conditions under the same parent are alternatives of one group until a plain line appears directly under that parent. */
export interface Flow { owner: number[][]; group: number[]; members: Map<number, number[]> }
export function analyse(p: QProc): Flow {
  const owner: number[][] = []; const group: number[] = []; const members = new Map<number, number[]>();
  const stack: { i: number; lv: number }[] = [];
  const cur = new Map<number, number>();     // parent cond index (-1 = root) -> current group id
  let g = 0;
  p.lines.forEach((ln, i) => {
    group[i] = -1;
    if (ln[0] === 'c') {
      while (stack.length && stack[stack.length - 1].lv >= ln[1]) { stack.pop(); }
      const parent = stack.length ? stack[stack.length - 1].i : -1;
      let gid = cur.get(parent);
      if (gid === undefined) { gid = ++g; cur.set(parent, gid); members.set(gid, []); }
      group[i] = gid; (members.get(gid) as number[]).push(i);
      owner[i] = stack.map(s => s.i);
      stack.push({ i, lv: ln[1] });
    } else if (ln[0] === 'e') {
      owner[i] = stack.map(s => s.i);
      if (stack.length) { stack.pop(); }
    } else {
      owner[i] = stack.map(s => s.i);
      cur.delete(stack.length ? stack[stack.length - 1].i : -1);   // plain line under this parent: later conditions start a new group
    }
  });
  return { owner, group, members };
}

// ------------------------------------------------------------------------------------------------ run state of one checklist
export class Run {
  public readonly flow: Flow;
  public ticks = new Set<number>();
  /** group id -> chosen condition line index, or -1 = none of them applies */
  public sel = new Map<number, number>();
  constructor(public readonly p: QProc) { this.flow = analyse(p); }

  /** line i is on a path the crew has ruled out */
  public inactive(i: number): boolean {
    const chain = this.p.lines[i][0] === 'c' ? [...this.flow.owner[i], i] : this.flow.owner[i];
    for (const c of chain) {
      const s = this.sel.get(this.flow.group[c]);
      if (s !== undefined && s !== c) { return true; }
    }
    return false;
  }
  /** first thing that needs the crew: an unanswered condition group or an unticked step (-1 = checklist complete) */
  public next(): number {
    const L = this.p.lines;
    for (let i = 0; i < L.length; i++) {
      const t = L[i][0];
      if (t !== 's' && t !== 'c') { continue; }
      if (this.inactive(i)) { continue; }
      if (t === 'c') { if (!this.sel.has(this.flow.group[i])) { return i; } continue; }
      if (!this.ticks.has(i)) { return i; }
    }
    return -1;
  }
  public tick(i: number): void { if (this.ticks.has(i)) { this.ticks.delete(i); } else { this.ticks.add(i); } }
  /** choose / un-choose a condition (choosing clears ticks and choices inside the alternatives it rules out) */
  public choose(i: number): void {
    const gid = this.flow.group[i];
    if (this.sel.get(gid) === i) { this.sel.delete(gid); return; }
    this.sel.set(gid, i); this.prune();
  }
  public none(gid: number): void { this.sel.set(gid, -1); this.prune(); }
  public undo(gid: number): void { this.sel.delete(gid); }
  private prune(): void {
    for (const t of [...this.ticks]) { if (this.inactive(t)) { this.ticks.delete(t); } }
  }
  public reset(): void { this.ticks.clear(); this.sel.clear(); }
  public steps(): { done: number; total: number } {
    let done = 0, total = 0;
    this.p.lines.forEach((ln, i) => { if (ln[0] === 's' && !this.inactive(i)) { total++; if (this.ticks.has(i)) { done++; } } });
    return { done, total };
  }
  public started(): boolean { return this.ticks.size > 0 || this.sel.size > 0; }
}

// ------------------------------------------------------------------------------------------------ CAS -> procedures
const LEVEL = { W: 0, C: 1, S: 2, '': 3 };
let casIdx: Map<string, QProc[]> | null = null;
let casAllList: QProc[] = [];
function buildCas(): void {
  casIdx = new Map(); casAllList = [];
  for (const c of qrh().chapters) {
    for (const p of c.procs) {
      for (const t of p.cas) { const a = casIdx.get(t) || []; a.push(p); casIdx.set(t, a); }
      if (p.casAll && p.casAll.length) { casAllList.push(p); }
    }
  }
}
/** procedures answering the active messages: double-failure procedures (all of their messages active) first, then by alert level,
 *  in the order the messages are given (the EICAS order) */
export function procsForCas(active: string[]): QProc[] {
  if (!casIdx) { buildCas(); }
  const on = new Set(active); const out: QProc[] = []; const seen = new Set<string>();
  for (const p of casAllList) { if ((p.casAll as string[]).every(t => on.has(t)) && !seen.has(p.id)) { seen.add(p.id); out.push(p); } }
  const single: QProc[] = [];
  for (const t of active) { for (const p of (casIdx as Map<string, QProc[]>).get(t) || []) { if (!seen.has(p.id)) { seen.add(p.id); single.push(p); } } }
  single.sort((a, b) => LEVEL[a.alert] - LEVEL[b.alert]);
  return out.concat(single);
}
export function hasProc(casText: string): boolean { if (!casIdx) { buildCas(); } return ((casIdx as Map<string, QProc[]>).get(casText) || []).length > 0; }

/** search titles, subtitles and CAS texts (all words must match) */
export function search(q: string): QProc[] {
  const words = q.toLowerCase().split(/\s+/).filter(w => w);
  if (!words.length) { return []; }
  const out: QProc[] = [];
  for (const c of qrh().chapters) {
    for (const p of c.procs) {
      const hay = (p.title + ' ' + p.sub + ' ' + p.cas.join(' ') + ' ' + (p.casAll || []).join(' ') + ' ' + c.title).toLowerCase();
      if (words.every(w => hay.indexOf(w) >= 0)) { out.push(p); }
    }
  }
  return out;
}
