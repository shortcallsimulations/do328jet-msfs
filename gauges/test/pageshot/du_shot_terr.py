#!/usr/bin/env python3
"""Run a whole DU / RMU instrument bundle headless (Chromium / Playwright) with stubbed VCockpit + msfs-sdk globals (traffic + weather
build): the sdk's SimVar replacement (data/SimVars.ts -> the sim's 'simvar' object + Coherent setValueReg_*) is stubbed onto window.SV.
usage: python3 du_shot.py <Pfd|Mfd|Rmu> <tag> <index> <out prefix> <script.json>
script.json: {"sv": {...}, "store": {...}, "steps": ["KEY1", "KNOB_INC", "WAIT 10", "SET L:X=1", "SHOT", ...]}
 - KEYn / KNOB_INC / KNOB_DEC = bezel H events (DO328_<MFD1|PFD1>_...), RMU: "RMU <key>" bumps L:DO328_RMU<n>_N_<key>
 - every step runs 3 ticks of 100 ms (WAIT n: n ticks); SHOT saves <prefix>_<n>.png
prints console errors / warnings and the final values of the L:vars listed in "report"."""
import sys, os, json, asyncio
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
STUB = r"""
window.SV = {}; window.STORE = {}; window.FLOWS = 0; window.REGN = []; window.REGM = new Map();
const reg = n => { let i = window.REGM.get(n); if (i === undefined) { i = window.REGN.length; window.REGN.push(n); window.REGM.set(n, i); } return i; };
window.simvar = { getValueReg: id => { const v = window.SV[window.REGN[id]]; return v === undefined ? 0 : v; }, getValueReg_String: id => {
  const v = window.SV[window.REGN[id]]; return typeof v === 'string' ? v : ''; } };
window.SimVar = { GetSimVarValue: (n, u) => { const v = window.SV[n]; return v === undefined ? 0 : v; },
                  SetSimVarValue: (n, u, v) => { window.SV[n] = v; return Promise.resolve(); }, GetRegisteredId: (n) => reg(n),
                  GetSimVarValueFastReg: id => window.simvar.getValueReg(id), GetSimVarValueFastRegString: () => '' };
window.GetStoredData = k => window.STORE[k] || null; window.SetStoredData = (k, v) => { window.STORE[k] = v; };
window.LaunchFlowEvent = () => { window.FLOWS++; };
window.Coherent = { on: () => ({ clear() {} }), trigger: () => {},
  call: (f, id, v) => { if (f === 'setValueReg_Number' || f === 'setValueReg_Bool') { window.SV[window.REGN[id]] = +v; return Promise.resolve(); }
                        if (f === 'setValueReg_String') { window.SV[window.REGN[id]] = v; return Promise.resolve(); } return new Promise(() => {}); } };
window.TERR_M = (lat, lon) => { const CL = Math.cos(39.5 * Math.PI / 180), n = (lat - 39.5) * 60, e = (lon + 106.0) * 60 * CL;
  if (Math.hypot(e + 7, n) < 1.2) { return -9999; }
  let h = 1500 + 900 * Math.exp(-((n - 6) * (n - 6)) / 1.2) * (Math.abs(e) < 9 ? 1 : Math.exp(-((Math.abs(e) - 9) ** 2) / 4)) + 1500 * Math.exp(-((n - 4) ** 2 + (e - 4) ** 2) / 1.5);
  if (Math.hypot(e, n + 3) < 1.5) { h = 1650; } return h; };
window.PROFILE_CALLS = 0;
window.RegisterViewListener = (name, cb) => { const l = { on() {}, off() {}, trigger() {}, unregister() {}, call: (f, pts, n) => {
    if (f !== 'GET_WORLD_ELEVATIONS_PATH' || !window.TERR_ON) { return new Promise(() => {}); }
    window.PROFILE_CALLS++; const a = pts[0], b = pts[pts.length - 1], o = [];
    for (let i = 0; i < n; i++) { const f2 = i / (n - 1); o.push(window.TERR_M(a.lat + (b.lat - a.lat) * f2, a.long + (b.long - a.long) * f2)); }
    return Promise.resolve({ elevations: o }); } };
  if (cb) { setTimeout(cb, 0); } return l; };
window.TERR_ON = true;
window.RegisterGenericDataListener = () => ({ onDataReceived() {}, send() {} });
window.BaseInstrument = class extends HTMLElement { connectedCallback() {} Update() {} get instrumentIndex() { return 1; } };
window.registerInstrument = (n, c) => customElements.define(n, c);
window.RunwayDesignator = { RUNWAY_DESIGNATOR_NONE: 0 };
window.Facilities = { getMagVar: () => 0 };
window.LatLong = class { constructor(a, b) { this.lat = a; this.long = b; } };
window.LatLongDummy = 1;


window.GameState = { mainmenu: 0, loading: 1, briefing: 2, ingame: 3 };
"""
def main():
    kind, tag, idx, pre, scr = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], json.load(open(sys.argv[5]))
    dev = {'Pfd': 'PFD', 'Mfd': 'MFD', 'Rmu': 'RMU'}[kind] + str(idx)
    bundle = os.path.join(TS, 'build', 'Rmu' if kind == 'Rmu' else 'DU', kind + '.js')
    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 768, 'height': 876})
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.set_content('<html><body style="margin:0;background:#000"><div id="mount"></div></body></html>')
            await pg.add_script_tag(content=STUB)
            await pg.evaluate('([s, st]) => { Object.assign(window.SV, s); Object.assign(window.STORE, st); }', [scr.get('sv', {}), scr.get('store', {})])
            await pg.add_script_tag(path=bundle)
            await pg.evaluate(f"""() => {{ const e = document.createElement('{tag}'); e.setAttribute('Url', 'x.html?Index={idx}');
                document.getElementById('mount').appendChild(e); window.INST = e;
                window.T = 1e6; Date.now = () => window.T; }}""")
            async def tick(n=1):
                for _ in range(n): await pg.evaluate('() => { window.T += 100; window.INST.Update(); }')
            await tick(25)
            shot = 0
            for k in scr.get('steps', []):
                if k == 'SHOT':
                    shot += 1; await pg.screenshot(path=f'{pre}_{shot}.png'); continue
                if k.startswith('WAIT'): await tick(int(k.split()[1])); continue
                if k.startswith('SET '):
                    n, v = k[4:].split('='); await pg.evaluate('([n, v]) => { window.SV[n] = isNaN(+v) ? v : +v; }', [n, v]); await tick(3); continue
                if k.startswith('STORE '):
                    n, v = k[6:].split('=', 1); await pg.evaluate('([n, v]) => { window.STORE[n] = v.replace(/__NOW__/g, String(window.T)); }', [n, v]); await tick(1); continue
                if k.startswith('RMU '):
                    key = k[4:]; await pg.evaluate(f'() => {{ const n = "L:DO328_RMU{idx}_N_{key}"; window.SV[n] = (window.SV[n] || 0) + 1; }}'); await tick(6); continue
                await pg.evaluate(f'() => window.INST.onInteractionEvent(["DO328_{dev}_{k}"])'); await tick(3)
            rep = await pg.evaluate('(ks) => ks.map(k => [k, window.SV[k]])', scr.get('report', []))
            await b.close(); return errs, rep
    errs, rep = asyncio.run(run())
    print('errors:', errs[:12]); print('report:', rep)
main()
