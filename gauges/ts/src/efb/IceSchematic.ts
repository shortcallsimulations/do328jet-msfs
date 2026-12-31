// DO328JET EFB - 328 Systems > ICE: live ice & rain protection on our airframe (v1.93j, 2026-11-18; design r1 approved: "Deploy").
// Plan view of OUR exterior model (acplanData PLAN, the FUEL page's scale 0.33, nose up): pneumatic boots along the wing / stabiliser /
// fin leading edges in their five inflation groups (F-IR p15: 1 outer wing, 2 HT RH outer + HT LH inner + fin upper, 3 HT RH inner +
// HT LH outer + fin lower, 4 middle wing, 5 inner wing), de-ice bleed valves + manifold, engine intake anti-ice, windshield panes,
// probes, ice detector, horn heat.  Spanwise boot split and probe / detector positions INFERRED.  Live keys ICE / OH / FAIL (IceLogic).
// Same conventions as Elec / Fuel / Hyd / AirSchematic (SVG presentation attributes only, HTML overlays).
import { FAIL, ICE, OH } from '../shared/LVars';
import { CBS } from '../shared/OhGen';
import { PLAN } from './acplanData';
import { el, onTap, onTapStop } from './ui';

type Num = (n: string, u?: string) => number;
type SetL = (n: string, v: number) => void;
type Pt = [number, number];
type Side = 'L' | 'R';
const NS = 'http://www.w3.org/2000/svg';
const K = {
  on: '#34C759', ice: '#5AC8FA', dead: '#454B54', amber: '#FFB000', txt: '#E8EAED', dim: '#9AA0A6', faint: '#5F6670', bg: '#14161A',
  box: '#1E2228', boxE: '#3A404A', wing: '#1A1D22', nac: '#22262D', pale: '#C9CDD2', bootIn: '#0E1116',
};
const FB = 'D328DINB, D328B, Arial, sans-serif';
const FR = 'D328DINR, D328R, Arial, sans-serif';
export const ISC_H = 786;
const CX = 372, SC = 0.33, Y0 = 44;
const SX = (px: number): number => CX + (px - 1200) * SC;
const SY = (py: number): number => Y0 + (py - 251) * SC;
const MX = (x: number, s: Side): number => s === 'L' ? x : 2 * CX - x;
/** plan path (optionally one sub-path) -> screen */
const planD = (key: keyof typeof PLAN, only?: number[]): string => PLAN[key].split('M').filter(x => x.trim()).filter((_, i) => !only || only.indexOf(i) >= 0).map(sub => {
  const n = (sub.match(/-?\d+\.?\d*/g) || []).map(Number); const pts: string[] = [];
  for (let i = 0; i + 1 < n.length; i += 2) { pts.push(SX(n[i]).toFixed(1) + ',' + SY(n[i + 1]).toFixed(1)); }
  return 'M' + pts.join(' L') + (sub.indexOf('Z') >= 0 ? ' Z' : '');
}).join(' ');
/** LH wing leading edge (plan px -> py): straight from the nacelle (789, 1018) to the tip fairing (272, 1084) */
const leW = (px: number): number => px >= 789 ? 1018 : 1018 + (789 - px) * 66 / 517;
/** LH stabiliser leading edge: (1167, 2166) -> (886, 2224) */
const leT = (px: number): number => 2166 + (1167 - px) * 58 / 281;
const GROUP = ['outer wing', 'tail: RH outer, LH inner, fin upper', 'tail: RH inner, LH outer, fin lower', 'middle wing', 'inner wing'];
const MODES = ['OFF', 'SLOW', 'FAST', 'SINGLE'];
const PERIOD = [42, 180, 60, 42];
const ICE_CBS = ['E6', 'E20', 'E14', 'E18', 'E24', 'E8', 'E22', 'E23', 'E11', 'E13', 'E21', 'E12', 'E19'];

class Node {
  private last: Record<string, string> = {};
  constructor(public readonly e: Element) { }
  public set(a: string, v: string | number): void { const s = String(v); if (this.last[a] !== s) { this.last[a] = s; this.e.setAttribute(a, s); } }
  public text(s: string): void { if (this.last.$t !== s) { this.last.$t = s; this.e.textContent = s; } }
}

export class IceSchematic {
  private svg: SVGSVGElement; private flowL: HTMLElement; private wrap: HTMLElement; private cardEl: HTMLElement;
  private ups: (() => void)[] = []; private flows: Record<string, HTMLElement> = {};
  private st: Record<string, number> = {};
  private sel = ''; private selBox!: Node;
  private cardT!: HTMLElement; private cardS!: HTMLElement; private cardL!: HTMLElement; private cardB!: HTMLElement;
  private cbSheet: HTMLElement | null = null; private cbUpd: (() => void)[] = [];

  constructor(page: HTMLElement, upd: (() => void)[], private num: Num, private setL: SetL) {
    const root = el('div', 'esc', page);
    this.wrap = el('div', 'esc-wrap', root); this.wrap.style.height = ISC_H + 'px';
    this.svg = document.createElementNS(NS, 'svg') as SVGSVGElement;
    this.svg.setAttribute('width', '744'); this.svg.setAttribute('height', String(ISC_H)); this.svg.setAttribute('viewBox', `0 0 744 ${ISC_H}`);
    this.wrap.appendChild(this.svg);
    this.flowL = el('div', 'esc-flows', this.wrap); this.flowL.style.height = ISC_H + 'px';
    this.draw();
    this.cardEl = el('div', 'esc-card', root);
    this.cardT = el('div', 'esc-ct', this.cardEl, 'Tap any part of the ice protection');
    this.cardS = el('div', 'esc-cs', this.cardEl, '');
    this.cardL = el('div', 'esc-cl', this.cardEl, 'Boots, de-ice bleed, engine anti-ice, windshield, probes, horns and the ice detector show what they do and their live state.');
    this.cardB = el('div', 'esc-cb', this.cardEl, 'Ice protection breakers ›'); this.cardB.style.display = 'none';
    onTap(this.cardB, () => this.openCb());
    upd.push(() => this.update());
  }

  // ======================================================================== helpers (as AirSchematic)
  private s(tag: string, a: Record<string, string | number>, p?: Element): Node {
    const e = document.createElementNS(NS, tag);
    for (const k of Object.keys(a)) { e.setAttribute(k, String(a[k])); }
    (p || this.svg).appendChild(e); return new Node(e);
  }
  private t(x: number, y: number, s: string, size: number, col: string, anchor = 'middle', bold = true): Node {
    const n = this.s('text', { x, y, 'font-size': size, fill: col, 'text-anchor': anchor, 'font-family': bold ? FB : FR });
    n.e.textContent = s; return n;
  }
  private pl(pts: Pt[], col: () => string, w = 4): void {
    const n = this.s('polyline', { points: pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' '), fill: 'none', stroke: K.dead, 'stroke-width': w,
      'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
    this.ups.push(() => n.set('stroke', col()));
  }
  private flow(id: string, ...paths: Pt[][]): void {
    const g = el('div', 'esc-fg', this.flowL); g.style.display = 'none';
    const step = 13, speed = 60, period = 1.2; let dist = 0;
    for (const pts of paths) for (let i = 0; i + 1 < pts.length; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; const L = Math.hypot(x1 - x0, y1 - y0); if (L < 1) { continue; }
      const ux = (x1 - x0) / L, uy = (y1 - y0) / L; const ang = Math.atan2(uy, ux) * 180 / Math.PI;
      for (let d = 5; d < L - 2; d += step) {
        const c = el('div', 'esc-fw', g);
        c.style.left = (x0 + ux * d - 3.5) + 'px'; c.style.top = (y0 + uy * d - 3.5) + 'px';
        c.style.transform = `rotate(${(ang + 45).toFixed(0)}deg)`;
        c.style.animationDelay = (-(period - ((dist + d) / speed) % period)).toFixed(2) + 's';
      }
      dist += L;
    }
    this.flows[id] = g;
  }
  private show(id: string, on: boolean): void { const g = this.flows[id]; if (g) { const v = on ? 'block' : 'none'; if (g.style.display !== v) { g.style.display = v; } } }
  private tap(id: string, x: number, y: number, w: number, h: number): void {
    const d = el('div', 'esc-hit', this.wrap);
    d.style.left = x.toFixed(0) + 'px'; d.style.top = y.toFixed(0) + 'px'; d.style.width = w.toFixed(0) + 'px'; d.style.height = h.toFixed(0) + 'px';
    onTap(d, () => this.select(id, x, y, w, h));
  }
  private valve(x: number, y: number, r: number, vertical: boolean, open: () => number, col: () => string): void {
    const c = this.s('circle', { cx: x, cy: y, r, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    const b = this.s('line', { x1: x - r + 2.5, y1: y, x2: x + r - 2.5, y2: y, stroke: K.dead, 'stroke-width': 2.4, 'stroke-linecap': 'round' });
    this.ups.push(() => {
      const o = Math.max(0, Math.min(1, open())); const a = (vertical ? 90 : 0) + (1 - o) * 90; const cl = col();
      b.set('transform', `rotate(${a.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})`); b.set('stroke', cl); c.set('stroke', cl);
    });
  }
  /** a pneumatic boot along a leading edge: outline = armed (cycle selected), filled = inflating, amber = failed group */
  private boot(pts: Pt[], grp: number): void {
    const p = pts.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' ');
    const o = this.s('polyline', { points: p, fill: 'none', stroke: K.dead, 'stroke-width': 9, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
    const i = this.s('polyline', { points: p, fill: 'none', stroke: K.bootIn, 'stroke-width': 4.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
    this.ups.push(() => {
      const g = (k: string): number => this.st[k] || 0;
      const mode = g('MODE') > 0.5, fail = mode && (Math.round(g('BMASK')) & (1 << (grp - 1))) !== 0, inf = Math.round(g('STEP')) === grp;
      o.set('stroke', fail ? K.amber : (mode || inf ? K.on : K.dead)); i.set('stroke', inf ? K.on : (fail ? K.amber : K.bootIn));
    });
  }
  /** label block: name + live status, with a thin leader to the part */
  private label(x: number, y: number, anchor: string, name: string, status: () => [string, string], lead?: Pt): void {
    this.t(x, y, name, 10.5, K.faint, anchor);
    const st = this.t(x, y + 16, '', 12.5, K.dim, anchor);
    if (lead) { const lx = anchor === 'end' ? x + 4 : x - 4; this.s('line', { x1: lx, y1: y + 4, x2: lead[0], y2: lead[1], stroke: K.faint, 'stroke-width': 1 }); }
    this.ups.push(() => { const [s, c] = status(); st.text(s); st.set('fill', c); });
  }

  // ======================================================================== drawing (portrait 744, nose up)
  private draw(): void {
    const g = (k: string): number => this.st[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const press = (): boolean => g('BP') > 0.5;
    // airframe (as the FUEL page) + all glass dark
    for (const k of ['tail', 'wingL', 'wingR', 'fus'] as (keyof typeof PLAN)[]) {
      this.s('path', { d: planD(k), fill: K.wing, stroke: K.boxE, 'stroke-width': 1.4, 'stroke-linejoin': 'round' });
    }
    this.s('path', { d: planD('nacL'), fill: K.nac, stroke: K.boxE, 'stroke-width': 1.4 }); this.s('path', { d: planD('nacR'), fill: K.nac, stroke: K.boxE, 'stroke-width': 1.4 });
    this.s('path', { d: planD('glass'), fill: '#0C0F13', stroke: '#30363F', 'stroke-width': 0.8 });
    this.selBox = this.s('rect', { x: 0, y: 0, width: 0, height: 0, rx: 8, fill: 'none', stroke: '#FFFFFF', 'stroke-opacity': 0.6, 'stroke-width': 2, 'stroke-dasharray': '6 4', visibility: 'hidden' });

    // ---------------------------------------------------------------- header: ice detector message, outside air
    const pill = this.s('rect', { x: 16, y: 10, width: 168, height: 26, rx: 13, fill: K.bg, stroke: K.dead, 'stroke-width': 1.6 });
    const pt = this.t(100, 28, '', 12.5, K.faint);
    this.ups.push(() => {
      const fail = on('DETFAIL'), det = on('DET'), test = on('TEST');
      const c = fail ? K.amber : (det || test ? K.ice : K.dead);
      pill.set('stroke', c); pill.set('fill', det && !fail ? '#0D3346' : K.bg);
      pt.text(fail ? 'ICE DETECTOR FAIL' : (test ? 'DETECTOR TEST' : (det ? 'ICE DETECTED' : 'no ice detected'))); pt.set('fill', fail || det || test ? c : K.faint);
    });
    this.tap('DET', 16, 10, 168, 26);
    const oat = this.t(728, 28, '', 12, K.dim, 'end', false);
    this.ups.push(() => oat.text('SAT ' + Math.round(g('SAT')) + ' °C · TAT ' + Math.round(g('TAT')) + ' °C'));

    // ---------------------------------------------------------------- de-ice bleed manifold behind the leading edges + tail spine
    const manY = (px: number): number => SY(leW(px)) + 11;
    const manL: Pt[] = [[SX(279), manY(279)], [SX(530), manY(530)], [SX(789), manY(789)], [SX(1034), manY(1034)], [CX, manY(1034)]];
    const manR: Pt[] = manL.map(p => [2 * CX - p[0], p[1]] as Pt);
    const yM = manY(1034);
    this.pl(manL, () => press() ? K.on : K.dead, 3); this.pl(manR, () => press() ? K.on : K.dead, 3);
    this.pl([[CX, yM], [CX, SY(1880) - 4]], () => press() ? K.on : K.dead, 3);

    // ---------------------------------------------------------------- per side
    for (const s of ['L', 'R'] as Side[]) {
      const M = (x: number): number => MX(x, s); const sp = (px: number): number => s === 'L' ? px : 2400 - px;
      const W = (px: number, off = -4): Pt => [SX(sp(px)), SY(leW(px)) + off];
      const out = s === 'L' ? 'end' : 'start';
      // boots: outer (1), middle (4), inner (5)
      this.boot([W(282), W(400), W(528)], 1); this.boot([W(542), W(660), W(780)], 4); this.boot([W(905), W(1030)], 5);
      this.t(M(SX(405)), SY(leW(405)) - 14, '1 OUTER', 9.5, K.faint); this.t(M(SX(660)), SY(leW(660)) - 14, '4 MIDDLE', 9.5, K.faint);
      this.t(M(SX(967)), SY(leW(967)) - 14, '5 INNER', 9.5, K.faint);
      // engine intake anti-ice (lip of the nacelle)
      const ny = SY(816), nx0 = SX(sp(800)), nx1 = SX(sp(888));
      const lipC = (): string => on('EAF' + s) ? K.amber : (on('EAI' + s) && g('N' + s) > 20 ? K.on : K.dead);
      const lip = this.s('polyline', { points: `${nx0.toFixed(1)},${(ny + 7).toFixed(1)} ${(nx0 + (nx1 - nx0) * 0.2).toFixed(1)},${(ny - 0.5).toFixed(1)} ${((nx0 + nx1) / 2).toFixed(1)},${(ny - 2.5).toFixed(1)} ${(nx0 + (nx1 - nx0) * 0.8).toFixed(1)},${(ny - 0.5).toFixed(1)} ${nx1.toFixed(1)},${(ny + 7).toFixed(1)}`,
        fill: 'none', stroke: K.dead, 'stroke-width': 5, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' });
      this.ups.push(() => lip.set('stroke', lipC()));
      this.label(M(228), ny + 6, out, 'ENG ANTI-ICE', () => on('EAF' + s) ? ['FAULT', K.amber] : (on('EAI' + s) ? (g('N' + s) > 20 ? ['ON', K.on] : ['valve open', K.dim]) : ['off', K.faint]));
      this.tap('ENG' + s, s === 'L' ? 140 : 452, ny - 10, 152, 46);
      // de-ice bleed valve: nacelle -> manifold
      const vx = SX(sp(845)), vy = yM + 20;
      this.pl([[vx, SY(1180)], [vx, vy + 8]], () => on('BP' + s) ? K.on : K.dead, 3); this.pl([[vx, vy - 8], [vx, yM]], () => on('BP' + s) ? K.on : (press() ? K.on : K.dead), 3);
      this.valve(vx, vy, 7, true, () => g('BV' + s), () => on('BP' + s) ? K.on : (on('BV' + s) ? K.pale : K.dead));
      this.tap('BLEED' + s, vx - 16, vy - 14, 32, 40);
      this.flow('feed' + s, [[vx, SY(1180)], [vx, vy + 9]], [[vx, vy - 9], [vx, yM]]);
      // manifold chevrons per wing group (from the nacelle junction)
      const J = (px: number): Pt => [SX(sp(px)), manY(px)];
      this.flow('w1' + s, [J(845), J(789), J(530), J(279)]); this.flow('w4' + s, [J(845), J(789), J(530)]); this.flow('w5' + s, [J(845), J(1034), [CX + (s === 'L' ? -40 : 40), yM]]);
      this.flow('c' + s, [J(845), J(1034), [CX, yM]]);
      // windshield panes (glass sub-paths 23 / 22 LH front / side, 24 / 21 RH)
      const pane = this.s('path', { d: planD('glass', s === 'L' ? [22, 23] : [21, 24]), fill: '#0C0F13', stroke: '#30363F', 'stroke-width': 1 });
      this.ups.push(() => {
        const heat = on('WS' + s), fail = on('WSF' + s);
        pane.set('fill', fail ? K.amber : (heat ? K.on : '#0C0F13')); pane.set('fill-opacity', fail || heat ? 0.75 : 1);
        pane.set('stroke', fail ? K.amber : (heat ? K.on : '#30363F'));
      });
      this.label(M(300), 96, out, s === 'L' ? 'WINDSHIELD 1' : 'WINDSHIELD 2', () => on('WSF' + s) ? ['FAIL', K.amber] : (on('WS' + s) ? ['heating', K.on] : ['off', K.faint]), [M(346), 104]);
      this.tap('WS' + s, s === 'L' ? 196 : 384, 84, 164, 34);
      // probes: 1 LH / 2 RH; standby LH lower; ice detector RH lower (positions INFERRED)
      const probe = (y: number, k: string, fk: string): void => {
        const x0 = M(SX(1081)), x1 = M(SX(1081) - 11);
        const ln = this.s('line', { x1: x0, y1: y, x2: x1, y2: y, stroke: K.dead, 'stroke-width': 3, 'stroke-linecap': 'round' });
        const dt = this.s('circle', { cx: x1, cy: y, r: 2.6, fill: K.dead });
        this.ups.push(() => { const c = on(fk) ? K.amber : (on(k) ? K.on : K.dead); ln.set('stroke', c); dt.set('fill', c); });
      };
      const py1 = SY(600), py2 = SY(650), pyd = SY(700);
      probe(py1, 'PR' + s, 'PRF' + s);
      this.label(M(300), py1 - 12, out, s === 'L' ? 'PROBES 1' : 'PROBES 2', () => on('PRF' + s) ? ['FAIL', K.amber] : (on('PR' + s) ? ['heating', K.on] : ['off', K.faint]), [M(SX(1081) - 15), py1]);
      this.tap('PR' + s, s === 'L' ? 196 : 412, py1 - 26, 136, 34);
      if (s === 'L') {
        probe(py2, 'PRS', 'PRFS');
        this.label(300, py2 + 8, 'end', 'STBY PROBES', () => on('PRFS') ? ['FAIL', K.amber] : (on('PRS') ? ['heating', K.on] : ['off', K.faint]), [SX(1081) - 15, py2]);
        this.tap('PRS', 196, py2 - 6, 136, 34);
      } else {
        const dx = SX(2400 - 1081), dsq = this.s('rect', { x: dx + 3, y: pyd - 4, width: 9, height: 8, rx: 2, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
        this.ups.push(() => dsq.set('stroke', on('DETFAIL') ? K.amber : (on('DET') || on('TEST') ? K.ice : (on('DETPWR') ? K.pale : K.dead))));
        this.label(444, pyd - 2, 'start', 'ICE DETECTOR', () => on('DETFAIL') ? ['FAIL', K.amber] : (on('TEST') ? ['TEST', K.ice] : (on('SIG') ? ['ICE', K.ice] : ['ok', K.dim])), [dx + 14, pyd]);
        this.tap('DET', 412, pyd - 16, 150, 34);
      }
      // stabiliser horn heat (LH also the rudder horn)
      const hx = s === 'L' ? SX(861) : SX(1506), hy = SY(2258);
      const hr = this.s('rect', { x: hx, y: hy, width: 12, height: 22, rx: 4, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
      this.ups.push(() => { const c = on('HF' + s) ? K.amber : (on('H' + s) ? K.on : K.dead); hr.set('stroke', c); hr.set('fill', on('H' + s) ? c : K.bg); hr.set('fill-opacity', on('H' + s) ? 0.6 : 1); });
      this.label(s === 'L' ? hx - 8 : hx + 20, hy + 6, out, 'HORN HEAT', () => on('HF' + s) ? ['FAIL', K.amber] : (on('H' + s) ? ['on', K.on] : ['off', K.faint]));
      this.tap('HORN' + s, s === 'L' ? hx - 92 : hx - 4, hy - 8, 108, 40);
    }
    // rudder horn (LH HORN switch)
    const rr = this.s('rect', { x: SX(1180), y: SY(2312), width: 14, height: 16, rx: 4, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
    this.ups.push(() => { const c = on('HFL') ? K.amber : (on('HL') ? K.on : K.dead); rr.set('stroke', c); rr.set('fill', on('HL') ? c : K.bg); rr.set('fill-opacity', on('HL') ? 0.6 : 1); });

    // ---------------------------------------------------------------- tail boots: HT LH inner (2) / outer (3), RH inner (3) / outer (2), fin upper (2) / lower (3)
    const T = (px: number): Pt => [SX(px), SY(leT(px)) - 3], TR = (px: number): Pt => [SX(2400 - px), SY(leT(px)) - 3];
    this.boot([T(1160), T(1030)], 2); this.boot([T(1022), T(892)], 3); this.boot([TR(1160), TR(1030)], 3); this.boot([TR(1022), TR(892)], 2);
    this.boot([[CX, SY(2015)], [CX, SY(2135)]], 2); this.boot([[CX, SY(1885)], [CX, SY(2005)]], 3);
    for (const [x, y, n] of [[SX(1095), SY(leT(1095)) - 14, '2'], [SX(957), SY(leT(957)) - 14, '3'], [SX(1305), SY(leT(1095)) - 14, '3'], [SX(1443), SY(leT(957)) - 14, '2'],
      [CX + 12, SY(2080) + 3, '2'], [CX + 12, SY(1945) + 3, '3']] as [number, number, string][]) { this.t(x, y, n, 9.5, K.faint); }
    this.tap('BOOTS', 60, SY(leW(400)) - 26, 270, 44); this.tap('BOOTS', 414, SY(leW(400)) - 26, 270, 44); this.tap('BOOTS', 290, SY(1880), 164, SY(2240) - SY(1880));
    this.flow('tail', [[CX, yM], [CX, SY(1880) - 6]]);

    // ---------------------------------------------------------------- airfoil de-ice panel (left middle)
    const py = 410;
    this.s('rect', { x: 16, y: py, width: 296, height: 196, rx: 10, fill: '#191C21', stroke: K.boxE, 'stroke-width': 2 });
    this.t(32, py + 26, 'AIRFOIL DE-ICE', 14, K.txt, 'start'); const md = this.t(296, py + 26, '', 14, K.dim, 'end');
    this.s('rect', { x: 32, y: py + 38, width: 264, height: 6, rx: 3, fill: '#0E1116' });
    const bar = this.s('rect', { x: 32, y: py + 38, width: 0, height: 6, rx: 3, fill: K.on });
    const ct = this.t(32, py + 62, '', 11, K.dim, 'start', false), cp = this.t(296, py + 62, '', 11, K.dim, 'end', false);
    this.ups.push(() => {
      const m = Math.round(g('MODE')), bf = on('BFAIL') && m > 0;
      md.text(MODES[m] + (bf ? ' FAIL' : '')); md.set('fill', bf ? K.amber : (m > 0 ? K.on : K.faint));
      const per = PERIOD[m] || 42, tc = m > 0 ? Math.min(per, g('CT')) : 0;
      bar.set('width', (264 * tc / per).toFixed(1)); bar.set('fill', bf ? K.amber : K.on);
      ct.text(m === 0 ? 'selector OFF' : (m === 3 ? 'single sequence ' + Math.round(tc) + ' / 42 s' : 'cycle ' + Math.round(tc) + ' / ' + per + ' s'));
      const p = Math.round(g('BP')); cp.text(p === 3 ? 'bleed: both engines' : (p === 1 ? 'bleed: LH engine' : (p === 2 ? 'bleed: RH engine' : 'NO BLEED PRESSURE')));
      cp.set('fill', p === 0 && m > 0 ? K.amber : (p === 0 ? K.faint : K.dim));
    });
    GROUP.forEach((name, i) => {
      const y = py + 88 + i * 21, grp = i + 1;
      const d = this.s('circle', { cx: 40, cy: y - 4, r: 5, fill: K.bg, stroke: K.dead, 'stroke-width': 2 });
      const tx = this.t(54, y, grp + '  ' + name, 12, K.dim, 'start', false);
      this.ups.push(() => {
        const m = g('MODE') > 0.5, fail = m && (Math.round(g('BMASK')) & (1 << i)) !== 0, inf = Math.round(g('STEP')) === grp;
        const c = fail ? K.amber : (inf ? K.on : (m ? K.on : K.dead));
        d.set('stroke', c); d.set('fill', inf ? K.on : (fail ? K.amber : K.bg)); tx.set('fill', fail ? K.amber : (inf ? K.txt : (m ? K.dim : K.faint)));
      });
    });
    this.tap('BOOTS', 16, py, 296, 196);

    // ---------------------------------------------------------------- de-ice bleed panel (right middle)
    this.s('rect', { x: 432, y: py, width: 296, height: 110, rx: 10, fill: '#191C21', stroke: K.boxE, 'stroke-width': 2 });
    this.t(448, py + 26, 'DE-ICE BLEED', 14, K.txt, 'start');
    (['L', 'R'] as Side[]).forEach((s, i) => {
      const y = py + 52 + i * 22;
      this.valve(456, y - 4, 7, false, () => g('BV' + s), () => on('BP' + s) ? K.on : (on('BV' + s) ? K.pale : K.dead));
      this.t(472, y, s === 'L' ? 'LH' : 'RH', 12, K.txt, 'start'); const tx = this.t(500, y, '', 12, K.dim, 'start', false);
      this.ups.push(() => { tx.text(on('BV' + s) ? (on('BP' + s) ? 'open · pressure' : 'open · no pressure (engine)') : 'closed (AIRFOIL pb out)'); tx.set('fill', on('BP' + s) ? K.dim : K.faint); });
    });
    this.t(448, py + 98, 'Either engine can inflate all the boots.', 10.5, K.faint, 'start', false);
    this.tap('BLEEDL', 432, py, 296, 110);

    // legend
    let lx = 16; const ly = ISC_H - 12;
    const items: [string, string, string][] = [['f', K.on, 'heating / boot inflating'], ['o', K.on, 'boots armed'], ['f', K.ice, 'ice'], ['f', K.amber, 'fail'], ['f', K.dead, 'off']];
    for (const [kind, c, s] of items) {
      this.s('rect', { x: lx, y: ly - 4, width: 22, height: 7, rx: 3.5, fill: kind === 'f' ? c : K.bootIn, stroke: kind === 'o' ? c : 'none', 'stroke-width': 1.6 });
      this.t(lx + 28, ly + 4, s, 12, K.dim, 'start', false); lx += 42 + s.length * 6.2 + 12;
    }
  }

  // ======================================================================== state + update (5 Hz)
  private update(): void {
    const S = this.st, n = this.num, b = (v: boolean): number => (v ? 1 : 0);
    S.SAT = n('AMBIENT TEMPERATURE', 'celsius'); S.TAT = n('TOTAL AIR TEMPERATURE', 'celsius');
    S.NL = n('TURB ENG N2:1', 'percent'); S.NR = n('TURB ENG N2:2', 'percent');
    S.DET = n(ICE.DETECTED); S.SIG = n(ICE.SIGNAL); S.TEST = n(ICE.TEST); S.DETFAIL = b(n(FAIL.ICE_DET) > 0.5 || n(ICE.DET_UNPWR) > 0.5);
    S.DETPWR = b(n(ICE.DET_UNPWR) < 0.5);
    S.EAIL = n(ICE.ENG_AI_L); S.EAIR = n(ICE.ENG_AI_R); S.EAFL = b(n('L:DO328_ICE_ENG_FAULT_L') > 0.5); S.EAFR = b(n('L:DO328_ICE_ENG_FAULT_R') > 0.5);
    S.WSL = n(ICE.WSHLD_1); S.WSR = n(ICE.WSHLD_2);
    S.WSFL = b(n(OH.WSHLD_1) > 0.5 && n(FAIL.WSHLD_1) > 0.5); S.WSFR = b(n(OH.WSHLD_2) > 0.5 && n(FAIL.WSHLD_2) > 0.5);
    S.PRL = n(ICE.PROBE_1); S.PRR = n(ICE.PROBE_2); S.PRS = n(ICE.PROBE_S);
    S.PRFL = b(n(OH.PROBES_1) > 0.5 && n(ICE.PROBE_1) < 0.5); S.PRFR = b(n(OH.PROBES_2) > 0.5 && n(ICE.PROBE_2) < 0.5); S.PRFS = b(n(OH.PROBES_STBY) > 0.5 && n(ICE.PROBE_S) < 0.5);
    S.HL = n(ICE.HORN_L); S.HR = n(ICE.HORN_R); S.HFL = b(n(OH.HORN_LH) > 0.5 && n(FAIL.HORN_LH) > 0.5); S.HFR = b(n(OH.HORN_RH) > 0.5 && n(FAIL.HORN_RH) > 0.5);
    S.BVL = n(ICE.BLEED_L); S.BVR = n(ICE.BLEED_R); const bp = Math.round(n(ICE.BLEED_P)); S.BP = bp; S.BPL = b((bp & 1) !== 0); S.BPR = b((bp & 2) !== 0);
    S.MODE = Math.round(n(ICE.MODE)); S.STEP = Math.round(n(ICE.STEP)); S.CT = n(ICE.CYCLE_T); S.BFAIL = n(ICE.BOOTS_FAIL); S.BMASK = n('L:DO328_ICE_BOOTS_FAIL_MASK');
    for (const u of this.ups) { u(); }
    // flows while a boot group inflates: from the engines with pressure through the manifold to that group
    const st = S.STEP, inf = st > 0;
    for (const s of ['L', 'R'] as Side[]) {
      const p = S['BP' + s] > 0.5, any = S.BP > 0;
      this.show('feed' + s, inf && p);
      this.show('w1' + s, inf && st === 1 && any); this.show('w4' + s, inf && st === 4 && any); this.show('w5' + s, inf && st === 5 && any);
      this.show('c' + s, inf && (st === 2 || st === 3) && p);
    }
    this.show('tail', inf && (st === 2 || st === 3));
    if (this.sel) { this.updCard(); }
    if (this.cbSheet) { for (const u of this.cbUpd) { u(); } }
  }

  // ======================================================================== info card
  private select(id: string, x: number, y: number, w: number, h: number): void {
    this.sel = id;
    this.selBox.set('x', x - 5); this.selBox.set('y', y - 5); this.selBox.set('width', w + 10); this.selBox.set('height', h + 10); this.selBox.set('visibility', 'visible');
    const base = id === 'PRS' ? 'PRS' : id.replace(/[LR]$/, ''); const c = CARD[base] || CARD[id]; if (!c) { return; }
    const sd = id.endsWith('L') ? 'LH ' : (id.endsWith('R') ? 'RH ' : '');
    this.cardT.textContent = (c.side ? sd : '') + c.t; this.cardL.textContent = c.l; this.cardB.style.display = 'block'; this.updCard();
  }
  private updCard(): void {
    const g = (k: string): number => this.st[k] || 0; const on = (k: string): boolean => g(k) > 0.5;
    const id = this.sel, s = id.slice(-1);
    let out = '';
    if (id === 'DET') { out = on('DETFAIL') ? 'ICE DETECTOR FAIL' : (on('TEST') ? 'Test running' : (on('DET') ? 'ICE DETECTED' + (on('SIG') ? ' - ice building now' : ' (held 5 min)') : 'No ice detected')); }
    else if (id === 'PRS') { out = on('PRFS') ? 'FAIL - switched on, not heating' : (on('PRS') ? 'Heating' : 'Off'); }
    else if (id === 'BOOTS') {
      const m = Math.round(g('MODE')), st = Math.round(g('STEP'));
      out = MODES[m] + (m ? ' · ' + (st ? 'group ' + st + ' inflating (' + GROUP[st - 1] + ')' : 'between inflations') : '') + (on('BFAIL') && m ? ' · AIRFOIL DEICE FAIL' : '');
    } else {
      const base = id.replace(/[LR]$/, '');
      if (base === 'ENG') { out = on('EAF' + s) ? 'FAULT' : (on('EAI' + s) ? 'Valve open' + (g('N' + s) > 20 ? ' - heating the intake' : ' - engine not running') : 'Off'); }
      else if (base === 'BLEED') { out = on('BV' + s) ? (on('BP' + s) ? 'Open - pressure available' : 'Open - no pressure (engine below ~48 % N2)') : 'Closed (AIRFOIL pb out)'; }
      else if (base === 'WS') { out = on('WSF' + s) ? 'FAIL' : (on('WS' + s) ? 'Heating front + side panes' : 'Off'); }
      else if (base === 'PR') { out = on('PRF' + s) ? 'FAIL - switched on, not heating' : (on('PR' + s) ? 'Heating' : 'Off'); }
      else if (base === 'HORN') { out = on('HF' + s) ? 'FAIL' : (on('H' + s) ? 'Heating' : 'Off'); }
    }
    if (this.cardS.textContent !== out) { this.cardS.textContent = out; }
  }

  // ======================================================================== ice protection breakers
  private openCb(): void {
    if (this.cbSheet) { this.cbSheet.remove(); }
    const sh = el('div', 'esc-cbs', this.cardEl.parentElement as HTMLElement); this.cbSheet = sh; this.cbUpd = [];
    const cbs = ICE_CBS.map(id => CBS.find(b => b.id === id)).filter(b => !!b) as typeof CBS;
    const head = el('div', 'esc-cbh', sh); const ht = el('div', 'esc-cbht', head);
    el('div', 'esc-cbt', ht, 'ICE & RAIN PROTECTION BREAKERS');
    el('div', 'esc-cbst', ht, `${cbs.length} overhead breakers · tap one to pull / push it (same as the overhead)`);
    const x = el('div', 'esc-cbx', head, '✕'); onTapStop(x, () => { if (this.cbSheet) { this.cbSheet.remove(); this.cbSheet = null; this.cbUpd = []; } });
    const grid = el('div', 'esc-cbg', sh); grid.style.marginTop = '14px';
    for (const b of cbs) {
      const tile = el('div', 'esc-cbtile', grid);
      el('div', 'esc-cbl', tile, b.label.replace(/\(.*?\)/g, '').trim());
      const ft = el('div', 'esc-cbf', tile); el('span', 'esc-cba', ft, b.amps.replace('7.5', '7½') + ' A'); const st = el('span', 'esc-cbd', ft, '');
      onTapStop(tile, () => this.setL(b.lvar, this.num(b.lvar) > 0.5 ? 0 : 1));
      this.cbUpd.push(() => { const out = this.num(b.lvar) > 0.5; const c = 'esc-cbtile' + (out ? ' out' : ''); if (tile.className !== c) { tile.className = c; st.textContent = out ? 'OUT' : ''; st.className = 'esc-cbd' + (out ? ' out' : ''); } });
    }
    const foot = el('div', 'esc-cbft', sh); const ps = el('div', 'esc-cbp', foot, ''); const all = el('div', 'esc-cball', foot, 'PUSH ALL IN');
    onTapStop(all, () => { for (const b of cbs) { this.setL(b.lvar, 0); } });
    this.cbUpd.push(() => { const p = cbs.filter(b => this.num(b.lvar) > 0.5); const s = p.length ? `${p.length} pulled: ` + p.map(b => b.label.replace(/\(.*?\)/g, '').trim() + ' (' + b.id + ')').join(', ') : 'All breakers in';
      if (ps.textContent !== s) { ps.textContent = s; ps.className = 'esc-cbp' + (p.length ? ' a' : ''); } });
    for (const u of this.cbUpd) { u(); }
  }
}

/** info cards (our words; IceLogic header, F-ICE / T-ICE). side: prefix LH / RH */
const CARD: Record<string, { t: string; l: string; side?: boolean }> = {
  DET: { t: 'ICE DETECTOR', l: 'The detector probe (115 VAC BUS 1) senses ice building up: the ICE light for 60 s per detection and ICE DETECTED on the EICAS until 5 minutes after the last one. TEST lights FAIL and ICE.' },
  BOOTS: { t: 'AIRFOIL DE-ICE BOOTS', l: 'Pneumatic boots in five groups, each inflated for 2 s, 10 s apart (42 s). FAST repeats every minute, SLOW every 3 minutes; SINGLE (selector OFF) runs one sequence. A group that does not inflate shows amber (AIRFOIL DEICE FAIL).' },
  BLEED: { t: 'DE-ICE BLEED VALVE', side: true, l: 'AIRFOIL pb in = open. The valve also opens if it loses ESS power. Pressure comes once the engine is above about 48 % N2; either engine can inflate all the boots.' },
  ENG: { t: 'ENGINE ANTI-ICE', side: true, l: 'Hot bleed air heats the nacelle lip and intake. ENGINE pb in = valve open; it also fails open if its control power is lost.' },
  WS: { t: 'WINDSHIELD HEAT', side: true, l: 'WSHLD 1 heats the LH front and side panes (control ESS BUS, heating AC BUS 1); WSHLD 2 the RH panes (MAIN BUS, AC BUS 2). FAIL when the controller reports a fault.' },
  PR: { t: 'PROBE HEAT', side: true, l: 'PROBES 1 heats the LH probes (ESS BUS), PROBES 2 the RH probes (NON-ESS BUS 2). FAIL = switched on but not heating.' },
  PRS: { t: 'STANDBY PROBE HEAT', l: 'Heats the standby pitot-static probes from DC BUS 2. FAIL = switched on but not heating.' },
  HORN: { t: 'HORN HEAT', side: true, l: 'Heats the elevator balance horn - the LH switch also heats the rudder horn. LH: ESS + AC BUS 1, RH: DC BUS 2 + AC BUS 2.' },
};
