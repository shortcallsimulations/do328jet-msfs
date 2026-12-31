/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - QRH app (v0.46).  The 328JET Quick Reference Handbook as an electronic checklist in an iPad split view: sidebar
// with Normal / Emergency / Abnormal, search and the procedures for the active EICAS / warning-panel messages; detail pane with the
// checklist (tap a step to tick it, tap a condition to choose that branch - the other alternatives grey out, the blue cursor
// marks what needs the crew next).  New red / amber messages raise a banner that opens their procedure (Settings > QRH).
// Data: qrh/src/*.qrh -> qrh_parse.py -> efb/qrh/qrhData.ts.  Logic: efb/qrh/model.ts (no DOM, tested by test/qrh_bench.ts).
import { CAS_TABLE, CAS_WORDS } from '../../shared/CasTable';
import { CAS } from '../../shared/LVars';
import { ICON } from '../icons';
import { AppDef, Shell } from '../Shell';
import { navButton, section } from '../kit';
import { QChap, QLine, QProc, Run, chapterOf, proc, procsForCas, qrh, search } from '../qrh/model';
import { K } from '../state';
import { Scroller, el, onTap, onTapStop, sget, svg } from '../ui';

const num = (name: string): number => { try { return SimVar.GetSimVarValue(name, 'number') as number; } catch (e) { return 0; } };
const TAB_KIND: QChap['kind'][] = ['normal', 'emergency', 'abnormal'];
const CHAP_SHORT: Record<string, string> = { normal: 'Normal', emer: 'Emergency' };

export function qrhApp(): AppDef {
  let api: QrhApi | null = null;
  return {
    id: 'qrh', name: 'QRH', icon: 'qrh', tile: 't-qrh',
    build: (root, shell) => { api = new QrhApi(root, shell); },
    onOpen: () => { if (api) { api.opened(); } },
  };
}

class QrhApi {
  private runs = new Map<string, Run>();
  private tab = 0;
  private cur: QProc | null = null;
  private back: string[] = [];
  private query = ''; private searching = false;
  private sideOn = true;
  private active: string[] = []; private alertProcs: QProc[] = [];
  private seq = -1; private polled = false;
  // DOM
  private split: HTMLElement; private side: HTMLElement; private list: Scroller; private segEls: HTMLElement[] = [];
  private sTxt: HTMLElement; private sCancel: HTMLElement;
  private dNavL: HTMLElement; private dTitle: HTMLElement; private dReset: HTMLElement; private dsc: Scroller;
  private lineEls: HTMLElement[] = []; private progFill: HTMLElement | null = null; private progBox: HTMLElement | null = null; private progTxt: HTMLElement | null = null; private foot: HTMLElement | null = null;
  private noneEls = new Map<number, HTMLElement>();
  private sideRows = new Map<string, { root: HTMLElement; st: HTMLElement }>();

  constructor(root: HTMLElement, private readonly shell: Shell) {
    qrh();
    this.split = el('div', 'split qrh', root);
    // ---- sidebar: title, search, segmented, list
    this.side = el('div', 'side qside', this.split);
    const head = el('div', 'qs-head', this.side);
    el('div', 'ltitle side-t', head, 'QRH');
    const sr = el('div', 'qs-search', head);
    const sf = el('div', 'sfield', sr); sf.appendChild(svg(ICON.search, 'ico s-ico'));
    this.sTxt = el('span', 's-txt', sf, 'Search'); el('span', 'caret s-caret', sf);
    this.sCancel = el('div', 'nav-btn s-cancel', sr, 'Cancel');
    onTap(sf, () => this.startSearch()); onTap(this.sCancel, () => this.endSearch());
    const seg = el('div', 'seg qs-seg', head);
    ['Normal', 'Emergency', 'Abnormal'].forEach((t, i) => { const e = el('div', 'seg-i', seg, t); this.segEls.push(e); onTap(e, () => { this.tab = i; this.drawSide(); }); });
    this.list = new Scroller(el('div', 'qs-list', this.side));
    // ---- detail
    const detail = el('div', 'detail qdetail', this.split);
    const nav = el('div', 'navbar', detail);
    this.dNavL = el('div', 'nav-l', nav);
    this.dTitle = el('div', 'nav-title', nav);
    const nr = el('div', 'nav-r', nav);
    this.dReset = navButton(nr, { label: 'Reset', run: () => this.resetCur() });
    this.dsc = new Scroller(el('div', 'pg-body', detail));
    this.drawNavL();
    this.drawSide();
    this.show(proc('normal-cockpit-prep'));
    shell.tick(() => this.poll());
    shell.qrhOpen = (id) => { this.back = []; if (this.searching) { this.endSearch(); } this.show(proc(id)); };
  }

  public opened(): void { this.poll(); }

  // ------------------------------------------------------------------------------------------------ sidebar
  private drawSide(): void {
    this.segEls.forEach((e, i) => e.classList.toggle('on', i === this.tab));
    this.split.classList.toggle('searching', this.searching);
    const L = this.list.inner; L.innerHTML = ''; this.sideRows.clear();
    if (this.alertProcs.length && !this.searching) {
      const s = section(L, 'Active alerts');
      for (const p of this.alertProcs) { this.sideRow(s, p, true); }
    }
    if (this.searching) {
      const hits = this.query ? search(this.query) : [];
      if (!this.query) { el('div', 'qs-hint', L, 'Type a procedure name or an EICAS message.'); }
      else if (!hits.length) { el('div', 'qs-hint', L, `No results for “${this.query}”`); }
      else { const s = section(L, hits.length + (hits.length === 1 ? ' result' : ' results')); hits.slice(0, 60).forEach(p => this.sideRow(s, p, true)); }
    } else {
      const kind = TAB_KIND[this.tab];
      for (const c of qrh().chapters.filter(ch => ch.kind === kind)) {
        const s = section(L, kind === 'abnormal' ? c.title : (kind === 'normal' ? 'Checklists' : 'Procedures'));
        for (const p of c.procs) { this.sideRow(s, p, false); }
      }
      if (kind === 'normal') {
        const s = section(L);
        const r = el('div', 'row tap qs-reset', s); el('div', 'row-l', r, 'Reset all checklists');
        onTap(r, () => this.shell.alert('Reset all checklists?', 'Clears every ticked item and chosen branch on this iPad.', [
          { label: 'Cancel' }, { label: 'Reset', bold: true, red: true, run: () => { this.runs.clear(); this.drawSide(); if (this.cur) { this.show(this.cur, true); } } }]));
      }
    }
    this.list.set(0);
    this.paintSide();
  }
  private sideRow(list: HTMLElement, p: QProc, chap: boolean): void {
    const r = el('div', 'row tap qrow', list);
    el('div', 'qdot' + (p.alert ? ' l' + p.alert : ''), r);
    const lc = el('div', 'row-lc', r); el('div', 'row-l', lc, p.title);
    const sub = [chap ? (CHAP_SHORT[(chapterOf(p.id) as QChap).id] || (chapterOf(p.id) as QChap).title) : '', p.sub].filter(x => x).join(' · ');
    if (sub) { el('div', 'row-sub show', lc, sub); }
    const st = el('div', 'qst', r);
    onTap(r, () => { this.back = []; this.show(p); if (this.searching) { this.endSearch(true); } });
    this.sideRows.set(p.id + (chap ? '#a' : ''), { root: r, st });
  }
  /** selection + progress marks in the sidebar */
  private paintSide(): void {
    this.sideRows.forEach((v, key) => {
      const id = key.replace('#a', ''); const run = this.runs.get(id);
      v.root.classList.toggle('sel', !!this.cur && this.cur.id === id);
      v.st.innerHTML = '';
      if (run && run.started()) {
        if (run.next() < 0) { v.st.appendChild(svg(ICON.check, 'ico qst-ok')); } else { const s = run.steps(); el('span', 'qst-n', v.st, `${s.done}/${s.total}`); }
      }
    });
  }

  // ------------------------------------------------------------------------------------------------ search (on-screen keyboard)
  private startSearch(): void {
    this.searching = true; this.drawSide(); this.paintSearch();
    this.shell.kb.show({
      key: (k) => { this.query += k; this.paintSearch(); this.drawSide(); },
      back: () => { this.query = this.query.slice(0, -1); this.paintSearch(); this.drawSide(); },
      enter: () => { this.shell.kb.hide(); }, hide: () => { /* keep the results */ },
    });
  }
  private endSearch(keepKb = false): void {
    this.searching = false; this.query = ''; if (!keepKb || this.shell.kb.visible()) { this.shell.kb.hide(); }
    this.paintSearch(); this.drawSide();
  }
  private paintSearch(): void {
    this.sTxt.textContent = this.query || 'Search'; this.sTxt.classList.toggle('ph', !this.query);
    this.split.classList.toggle('searching', this.searching);
  }

  // ------------------------------------------------------------------------------------------------ detail: one checklist
  private run(p: QProc): Run { let r = this.runs.get(p.id); if (!r) { r = new Run(p); this.runs.set(p.id, r); } return r; }
  private drawNavL(): void {
    this.dNavL.innerHTML = '';
    if (this.back.length) {
      const prev = proc(this.back[this.back.length - 1]);
      const b = el('div', 'nav-btn back', this.dNavL); b.appendChild(svg(ICON.chevL)); el('span', 'qback-t', b, prev ? shortTitle(prev.title) : 'Back');
      onTap(b, () => { const id = this.back.pop(); const p = id ? proc(id) : null; if (p) { this.show(p, true); } });
    } else {
      navButton(this.dNavL, { icon: 'sidebar', run: () => { this.sideOn = !this.sideOn; this.split.classList.toggle('noside', !this.sideOn); if (this.cur) { this.show(this.cur, true); } } });
    }
  }
  private show(p: QProc | null, _keepBack = false): void {
    if (!p) { return; }
    this.cur = p;
    const r = this.run(p); const c = chapterOf(p.id) as QChap;
    this.dTitle.textContent = shortTitle(p.title);
    this.drawNavL();
    const B = this.dsc.inner; B.innerHTML = ''; this.lineEls = []; this.noneEls.clear(); this.dsc.top();
    // header
    const h = el('div', 'qh', B);
    el('div', 'qh-k', h, `${c.title}  ·  QRH ${p.page}`.toUpperCase());
    el('div', 'qh-t', h, p.title);
    if (p.sub) { el('div', 'qh-s', h, p.sub); }
    const msgs = [...p.cas, ...(p.casAll || [])];
    if (msgs.length) {
      const ch = el('div', 'qh-cas', h);
      const lvl = (t: string): string => { const d = CAS_TABLE.find(x => x.t === t); return d ? d.l : 'C'; };
      msgs.forEach(t => el('div', 'cas-chip l' + lvl(t) + (this.active.indexOf(t) >= 0 ? ' live' : ''), ch, t));
      if (p.casAll && p.casAll.length) { el('div', 'qh-all', h, 'Both messages together'); }
    }
    if (c.kind === 'normal') { el('div', 'qh-mode', h, /silent/i.test(p.title) ? 'Silent checklist — read by PNF' : 'Challenge / response'); }
    const pr = el('div', 'qprog', h); this.progBox = pr; const bar = el('div', 'qprog-bar', pr); this.progFill = el('div', 'qprog-fill', bar); this.progTxt = el('div', 'qprog-t', pr);
    // body
    const body = el('div', 'qbody' + (c.kind === 'normal' ? ' normal' : ''), B);
    p.lines.forEach((ln, i) => { this.lineEls[i] = this.line(body, p, r, ln, i); });
    this.foot = el('div', 'qfoot', B);
    this.paint(false);
    this.paintSide();
  }

  private line(parent: HTMLElement, p: QProc, r: Run, ln: QLine, i: number): HTMLElement {
    const depth = r.flow.owner[i].length;
    const ind = (e: HTMLElement): void => { if (depth) { e.style.marginLeft = (depth * 16) + 'px'; } };
    switch (ln[0]) {
      case 's': {
        const e = el('div', 'qs-step' + (ln[3] ? '' : ' nor'), parent); ind(e);
        el('div', 'q-n', e, ln[1] || '•');
        const tx = el('div', 'q-tx', e);
        el('span', 'q-c', tx, ln[2]);
        if (ln[3]) { el('span', 'q-lead', tx); el('span', 'q-r', tx, ln[3]); }
        if (ln[4]) { el('div', 'q-who', e, ln[4]); }
        const box = el('div', 'q-box', e); box.appendChild(svg(ICON.check, 'ico'));
        onTap(e, () => { r.tick(i); this.paint(true); });
        if (ln[5]) { this.link(parent, ln[5], depth); }
        return e;
      }
      case 'c': {
        const e = el('div', 'qs-cond lv' + ln[1], parent); ind(e);
        el('div', 'q-radio', e); el('div', 'q-ct', e, ln[2]);
        onTap(e, () => { r.choose(i); this.paint(true); });
        // "does not apply" pill on the last alternative of the group
        const g = r.flow.group[i]; const mem = r.flow.members.get(g) || [];
        if (mem[mem.length - 1] === i) {
          const n = el('div', 'q-na', e);
          onTapStop(n, () => { if (r.sel.get(g) === -1) { r.undo(g); } else { r.none(g); } this.paint(true); });
          this.noneEls.set(g, n);
        }
        return e;
      }
      case 'i': { const e = el('div', 'qs-i', parent, ln[1]); ind(e); if (ln[2]) { this.link(parent, ln[2], depth); } return e; }
      case 'n': case 'k': case 'w': {
        const e = el('div', 'qs-note ' + ln[0], parent); ind(e);
        el('div', 'qn-k', e, ln[0] === 'n' ? 'NOTE' : ln[0] === 'k' ? 'CAUTION' : 'WARNING'); el('div', 'qn-t', e, ln[1]);
        if (ln[2]) { this.link(parent, ln[2], depth); }
        return e;
      }
      case 'e': { const e = el('div', 'qs-end', parent); ind(e); el('span', 'qe-l', e); el('span', 'qe-t', e, 'END'); el('span', 'qe-l', e); return e; }
      case 't': {
        const e = el('div', 'qs-tbl', parent); ind(e);
        if (ln[1]) { el('div', 'qt-t', e, ln[1]); }
        const tb = el('div', 'qt', e); const cols = Math.max(ln[2].length, ...ln[3].map(rw => rw.length));
        const wide = cols >= 5;
        if (wide) { e.classList.add('wide'); }
        if (ln[2].length) { const hr = el('div', 'qt-r h', tb); ln[2].forEach(c => el('div', 'qt-c', hr, c)); }
        for (const rw of ln[3]) {
          const tr = el('div', 'qt-r' + (rw.slice(1).every(c => !c) ? ' sec' : ''), tb);
          for (let k = 0; k < cols; k++) { el('div', 'qt-c', tr, rw[k] || ''); }
        }
        return e;
      }
    }
    return el('div', '', parent);
  }
  private link(parent: HTMLElement, id: string, depth: number): void {
    const t = proc(id); if (!t) { return; }
    const a = el('div', 'qs-link', parent); if (depth) { a.style.marginLeft = (depth * 16 + 40) + 'px'; }
    a.appendChild(svg(ICON.link, 'ico')); el('span', '', a, t.title + (t.sub ? ' — ' + t.sub : ''));
    onTap(a, () => { if (this.cur) { this.back.push(this.cur.id); } this.show(t, true); });
  }

  /** classes for ticked / inactive / chosen / cursor, progress, footer */
  private paint(reveal: boolean): void {
    const p = this.cur; if (!p) { return; }
    const r = this.run(p); const nx = r.next();
    p.lines.forEach((ln, i) => {
      const e = this.lineEls[i]; if (!e) { return; }
      const off = r.inactive(i);
      e.classList.toggle('off', off);
      e.classList.toggle('cur', i === nx || (nx >= 0 && ln[0] === 'c' && p.lines[nx][0] === 'c' && r.flow.group[nx] === r.flow.group[i] && !off));
      if (ln[0] === 's') { e.classList.toggle('done', r.ticks.has(i)); }
      if (ln[0] === 'c') { e.classList.toggle('on', r.sel.get(r.flow.group[i]) === i); }
    });
    this.noneEls.forEach((n, g) => {
      const s = r.sel.get(g); const mem = r.flow.members.get(g) || [];
      const pending = s === undefined && nx >= 0 && p.lines[nx][0] === 'c' && r.flow.group[nx] === g;   // only on the question the cursor is at
      n.textContent = s === -1 ? 'N/A  ✓' : (mem.length > 1 ? 'None apply' : 'N/A');
      n.classList.toggle('shown', pending || s === -1); n.classList.toggle('set', s === -1);
    });
    const s = r.steps(); const ref = !p.lines.some(l => l[0] === 's' || l[0] === 'c');   // reference pages (bus equipment lists)
    const done = nx < 0 && !ref;
    if (this.progFill && this.progTxt) {
      if (this.progBox) { this.progBox.style.display = ref ? 'none' : 'flex'; }
      this.progFill.style.width = (s.total ? Math.round(100 * s.done / s.total) : (done ? 100 : 0)) + '%';
      this.progFill.classList.toggle('ok', done);
      this.progTxt.textContent = done ? 'Complete' : `${s.done} of ${s.total}`;
    }
    this.dReset.style.visibility = r.started() ? 'visible' : 'hidden';
    if (this.foot) {
      this.foot.innerHTML = '';
      if (done) {
        const c = chapterOf(p.id) as QChap;
        const card = el('div', 'qdone', this.foot); const ic = el('div', 'qdone-i', card); ic.appendChild(svg(ICON.check));
        el('div', 'qdone-t', card, c.kind === 'normal' ? `${p.title.replace(/\s*\(silent\)/i, '')} checklist completed` : 'Procedure completed');
        if (c.kind === 'normal') {
          const k = c.procs.indexOf(p); const n = c.procs[k + 1];
          if (n) { const b = el('div', 'btn filled qnext', this.foot); el('span', '', b, 'Next: ' + n.title); b.appendChild(svg(ICON.chevR)); onTap(b, () => { this.back = []; this.show(n); }); }
        }
        if (this.back.length) {
          const prev = proc(this.back[this.back.length - 1]);
          if (prev) { const b = el('div', 'btn tinted qnext', this.foot); b.appendChild(svg(ICON.chevL)); el('span', '', b, 'Back to ' + shortTitle(prev.title)); onTap(b, () => { this.back.pop(); this.show(prev, true); }); }
        }
      }
    }
    if (reveal) {
      if (nx >= 0 && this.lineEls[nx]) { this.dsc.reveal(this.lineEls[nx]); } else if (done && this.foot) { this.dsc.reveal(this.foot, 300); }
    }
    this.paintSide();
  }
  private resetCur(): void { if (!this.cur) { return; } this.run(this.cur).reset(); this.paint(false); this.dsc.top(); }

  // ------------------------------------------------------------------------------------------------ CAS watch (5 Hz, cheap)
  private poll(): void {
    const seq = Math.round(num(CAS.SEQ));
    if (seq === this.seq && this.polled) { return; }
    this.seq = seq;
    const act: string[] = [];
    for (let w = 0; w < CAS_WORDS; w++) {
      const v = Math.round(num(CAS.word(w))); if (!v) { continue; }
      for (let b = 0; b < 30; b++) { if (v & (1 << b)) { const d = CAS_TABLE[30 * w + b]; if (d) { act.push(d.t); } } }
    }
    const order = (t: string): number => { const d = CAS_TABLE.find(x => x.t === t); return d ? ({ W: 0, C: 1, S: 2 } as Record<string, number>)[d.l] : 3; };
    act.sort((a, b) => order(a) - order(b));
    const before = new Set(this.active); const fresh = this.polled ? act.filter(t => !before.has(t)) : [];
    this.active = act; this.polled = true;
    const procs = procsForCas(act);
    const changed = procs.map(p => p.id).join() !== this.alertProcs.map(p => p.id).join();
    this.alertProcs = procs;
    if (changed && !this.searching) { const y = this.list.pos(); this.drawSide(); this.list.set(-y); }
    if (this.cur) { this.paintCasChips(); }
    // banner / auto-open for new red and amber messages that have a procedure
    const newProcs = procsForCas(fresh.filter(t => order(t) <= 1)).filter(p => p.alert === 'W' || p.alert === 'C' || (p.casAll && p.casAll.some(t => fresh.indexOf(t) >= 0)));
    if (newProcs.length) {
      const p = newProcs[0];
      const banner = sget(K.QRH_BANNER) !== '0', auto = sget(K.QRH_AUTO) === '1';
      if (auto && (this.shell.openId() === null || this.shell.openId() === 'qrh')) { this.back = []; this.show(p); this.shell.openApp('qrh'); }
      else if (banner) {
        const msg = fresh.filter(t => p.cas.indexOf(t) >= 0 || (p.casAll || []).indexOf(t) >= 0).join(', ');
        this.shell.toast(p.title, (msg && msg !== p.title ? msg + ' · ' : '') + 'Tap to open the procedure', p.alert === 'W' ? 'alert' : 'warn', {
          app: 'QRH', icon: 'qrh', ms: 8000, tap: () => { this.back = []; this.show(p); this.shell.openApp('qrh'); },
        });
      }
    }
  }
  private paintCasChips(): void {
    const chips = this.dsc.inner.querySelectorAll('.cas-chip');
    for (let k = 0; k < chips.length; k++) { const c = chips[k] as HTMLElement; c.classList.toggle('live', this.active.indexOf(c.textContent || '') >= 0); }
  }
}

function shortTitle(t: string): string { return t.length > 30 ? t.slice(0, 28).replace(/\s+\S*$/, '') + '…' : t; }
