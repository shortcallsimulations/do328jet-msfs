/// <reference types="@microsoft/msfs-types/js/simvar" />
// DO328JET EFB - placeholder app (Charts) and the home-screen widgets (flight, clock, loadsheet).
import { compute } from '../../shared/Wb';
import { ICON } from '../icons';
import { AppDef, Shell, Widget } from '../Shell';
import { page } from '../kit';
import { STATE } from '../state';
import { el, grp, hm, onTap, pad2, svg } from '../ui';

function placeholder(id: string, name: string, icon: keyof typeof ICON, tile: string, title: string, msg: string): AppDef {
  return {
    id, name, icon, tile, build: (root: HTMLElement): void => {
      const pv = page(root, { title: name });
      const e = el('div', 'empty', pv.body); const ic = el('div', 'empty-ico ' + tile, e); ic.appendChild(svg(ICON[icon]));
      el('div', 'empty-t', e, title); el('div', 'empty-m', e, msg);
    },
  };
}
export const chartsApp = (): AppDef => placeholder('charts', 'Charts', 'charts', 't-charts', 'Navigraph Charts',
  'Charts will appear here once this add-on is registered with Navigraph. You’ll sign in with your Navigraph account (charts need a Navigraph Ultimate subscription).');

// ------------------------------------------------------------------------------------------------ widgets
export function flightWidget(shell: Shell): (p: HTMLElement) => Widget {
  return (p) => {
    const w = el('div', 'wdg medium', p); onTap(w, () => shell.openApp('simbrief'));
    const head = el('div', 'wdg-head', w); const hi = el('div', 'wdg-ico t-sb', head); hi.appendChild(svg(ICON.simbrief)); el('div', 'wdg-app', head, 'FLIGHT');
    const route = el('div', 'wdg-route', w); const sub = el('div', 'wdg-sub', w); const row = el('div', 'wdg-row', w);
    const cells = ['Block fuel', 'Time en route', 'Passengers', 'Cruise'].map(t => { const c = el('div', 'wdg-cell', row); el('div', 'wdg-cl', c, t); return el('div', 'wdg-cv', c); });
    return {
      root: w, update: (): void => {
        const o = STATE.ofp;
        if (!o) { route.textContent = 'No flight plan'; sub.textContent = 'Tap to download your latest SimBrief OFP'; row.style.display = 'none'; return; }
        const s = o.sum; row.style.display = 'flex';
        route.textContent = `${s.origin.icao}  →  ${s.dest.icao}`; sub.textContent = [s.flight, s.aircraft.icao, s.altn.icao && 'altn ' + s.altn.icao].filter(x => x).join(' · ');
        cells[0].textContent = STATE.w(s.fuel.block); cells[1].textContent = s.eteMin ? hm(s.eteMin) : '—'; cells[2].textContent = String(s.pax);
        cells[3].textContent = s.cruiseFt ? 'FL' + String(Math.round(s.cruiseFt / 100)).padStart(3, '0') : '—';
      },
    };
  };
}
export function clockWidget(): (p: HTMLElement) => Widget {
  return (p) => {
    const w = el('div', 'wdg small clock');
    p.appendChild(w);
    el('div', 'wdg-app', w, 'UTC'); const big = el('div', 'clk-big', w); const lcl = el('div', 'clk-sub', w); const date = el('div', 'clk-sub dim', w);
    return {
      root: w, update: (): void => {
        const z = SimVar.GetSimVarValue('E:ZULU TIME', 'seconds') as number, l = SimVar.GetSimVarValue('E:LOCAL TIME', 'seconds') as number;
        const f = (t: number): string => `${pad2(Math.floor(t / 3600) % 24)}:${pad2(Math.floor(t / 60) % 60)}`;
        big.textContent = f(z); lcl.textContent = 'Local ' + f(l);
        const d = SimVar.GetSimVarValue('E:ZULU DAY OF MONTH', 'number') as number, mo = SimVar.GetSimVarValue('E:ZULU MONTH OF YEAR', 'number') as number;
        date.textContent = d ? `${d} ${['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'][Math.max(0, mo - 1)] || ''}` : '';
      },
    };
  };
}
export function loadWidget(shell: Shell): (p: HTMLElement) => Widget {
  return (p) => {
    const w = el('div', 'wdg small'); p.appendChild(w); onTap(w, () => shell.openApp('wb'));
    const head = el('div', 'wdg-head', w); const hi = el('div', 'wdg-ico t-wb', head); hi.appendChild(svg(ICON.wb)); el('div', 'wdg-app', head, 'LOADSHEET');
    const tow = el('div', 'ld-big', w); const cg = el('div', 'clk-sub', w); const st = el('div', 'ld-st', w);
    return {
      root: w, update: (): void => {
        const r = compute(STATE.load);
        tow.textContent = grp(STATE.units === 'kg' ? r.tow.lb * 0.45359237 : r.tow.lb); cg.textContent = `TOW ${STATE.units} · CG ${r.tow.mac.toFixed(1)} %`;
        st.textContent = r.ok ? '✓ Within limits' : '! Check limits'; st.className = 'ld-st ' + (r.ok ? 'ok' : 'bad');
      },
    };
  };
}
