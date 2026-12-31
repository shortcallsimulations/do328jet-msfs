#!/usr/bin/env python3
"""Render the RM-855 RMU gauge headless (Chromium / Playwright) and drive it through its click counters.
usage: python3 rmu_shot.py <out.png> [script.json] [--index 1|2]
script.json: {"sv": {simvar: value, ...}, "store": {key: str}, "steps": [{"ticks": n, "set": {simvar: value}, "inc": [simvar, ...]}, ...]}
  every step first applies 'set', then +1 on each 'inc' var (a model click), then runs n gauge updates of 60 ms.
Prints console errors and the final values of the K: events / L:vars written by the gauge."""
import sys, os, json, asyncio, subprocess, tempfile
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
ESB = '/opt/npm-tools/node_modules/.bin/esbuild'
def main():
    a = sys.argv[1:]; idx = 1
    if '--index' in a: i = a.index('--index'); idx = int(a[i + 1]); del a[i:i + 2]
    out = os.path.abspath(a[0]); sc = json.load(open(a[1])) if len(a) > 1 else {}
    td = tempfile.mkdtemp(prefix='rmushot_'); bundle = os.path.join(td, 'bundle.js')
    r = subprocess.run([ESB, os.path.join(TS, 'src', 'rmu', 'RmuInstrument.ts'), '--bundle', '--format=iife', '--target=es2017',
                        '--outfile=' + bundle, '--log-level=error'], capture_output=True, text=True)
    if r.returncode != 0: print('BUILD ERROR\n' + r.stderr); sys.exit(1)
    mock = """window.SV = {}; window.LOG = []; window.STORE = {};
window.SimVar = { GetSimVarValue: (n, u) => { const v = window.SV[n]; return v === undefined ? 0 : v; },
  SetSimVarValue: (n, u, v) => { if (n.indexOf('K:') >= 0) { window.LOG.push(n + '=' + v); } window.SV[n] = v; return Promise.resolve(); } };
window.GetStoredData = (k) => window.STORE[k] || ''; window.SetStoredData = (k, v) => { window.STORE[k] = v; };
class BaseInstrument extends HTMLElement { connectedCallback() {} Update() {} get instrumentIndex() { return 1; } }
window.BaseInstrument = BaseInstrument; window.registerInstrument = (n, c) => customElements.define(n, c);
window.T = 5000000; Date.now = () => window.T;"""
    run_js = """async (a) => { const [sc, idx] = a; Object.assign(window.SV, sc.sv || {}); Object.assign(window.STORE, sc.store || {});
  const e = document.createElement('do328-rmu'); e.setAttribute('Url', 'Rmu.html?Index=' + idx);
  const c = document.createElement('div'); c.id = 'InstrumentContent'; c.style.cssText = 'position:absolute;left:0;top:0;width:576px;height:666px'; e.appendChild(c);
  document.body.appendChild(e);
  // sim behaviour for the K events used (radio sets / swaps)
  const apply = () => { for (const s of window.LOG.splice(0)) { const [k, v0] = s.split('='); const v = parseFloat(v0); const n = k.replace('K:', '');
      const m = { COM_STBY_RADIO_SET_HZ: 'COM STANDBY FREQUENCY:1', COM2_STBY_RADIO_SET_HZ: 'COM STANDBY FREQUENCY:2', COM_RADIO_SET_HZ: 'COM ACTIVE FREQUENCY:1',
        COM2_RADIO_SET_HZ: 'COM ACTIVE FREQUENCY:2', NAV1_STBY_SET_HZ: 'NAV STANDBY FREQUENCY:1', NAV2_STBY_SET_HZ: 'NAV STANDBY FREQUENCY:2',
        NAV1_RADIO_SET_HZ: 'NAV ACTIVE FREQUENCY:1', NAV2_RADIO_SET_HZ: 'NAV ACTIVE FREQUENCY:2' }[n];
      if (m) { window.SV[m] = v / 1e6; } else if (n === 'ADF_ACTIVE_SET' || n === 'ADF2_ACTIVE_SET') { window.SV['ADF ACTIVE FREQUENCY:' + (n[3] === '2' ? 2 : 1)] = parseInt(v.toString(16), 10) / 1000; }
      else if (/^(COM_STBY|COM2|NAV1|NAV2)_RADIO_SWAP$/.test(n)) { const t = n[0] === 'C' ? 'COM' : 'NAV', i = n === 'COM_STBY_RADIO_SWAP' ? 1 : parseInt(n[3], 10);
        const A = t + ' ACTIVE FREQUENCY:' + i, S = t + ' STANDBY FREQUENCY:' + i, x = window.SV[A]; window.SV[A] = window.SV[S]; window.SV[S] = x; }
      else if (/^COM_\\d_SPACING_MODE_SWITCH$/.test(n)) { const q = 'COM SPACING MODE:' + n[4]; window.SV[q] = 1 - (window.SV[q] || 0); }
      else if (n === '1:XPNDR_SET') { window.SV['TRANSPONDER CODE:1'] = parseInt(v.toString(16), 10); }
      window.HIST = (window.HIST || []).concat([s]); } };
  for (let k = 0; k < 40; k++) { window.T += 60; e.Update(); apply(); }
  for (const st of (sc.steps || [])) { Object.assign(window.SV, st.set || {}); for (const v of (st.inc || [])) { window.SV[v] = (window.SV[v] || 0) + 1; }
    for (let k = 0; k < (st.ticks || 3); k++) { window.T += 60; e.Update(); apply(); } }
  return { hist: window.HIST || [], sv: Object.fromEntries(Object.entries(window.SV).filter(([k]) => k.indexOf('L:DO328') === 0 || k.indexOf('FREQUENCY') >= 0 || k.indexOf('TRANSPONDER') >= 0 || k.indexOf('SPACING') >= 0)), store: window.STORE }; }"""
    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 576, 'height': 666})
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.set_content('<html><body style="margin:0;background:#000"></body></html>')
            await pg.add_script_tag(content=mock); await pg.add_script_tag(path=bundle)
            res = await pg.evaluate(run_js, [sc, idx])
            await pg.screenshot(path=out); await b.close(); return errs, res
    errs, res = asyncio.run(run())
    print('errors:', errs); print(json.dumps(res, indent=0)[:3000])
main()
