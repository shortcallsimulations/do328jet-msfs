#!/usr/bin/env python3
"""Render the CD-850 clearance-delivery head gauge headless (Chromium / Playwright) - v0.78 (8.33 kHz pass).
usage: python3 cdh_shot.py <out.png> [script.json]
script.json: {"sv": {simvar: value}, "steps": [{"ticks": n, "set": {simvar: value}}]} - every step applies 'set', then n updates of 60 ms.
Prints console errors and the K: events sent."""
import sys, os, json, asyncio, subprocess, tempfile
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
ESB = '/opt/npm-tools/node_modules/.bin/esbuild'
def main():
    a = sys.argv[1:]; out = os.path.abspath(a[0]); sc = json.load(open(a[1])) if len(a) > 1 else {}
    td = tempfile.mkdtemp(prefix='cdhshot_'); bundle = os.path.join(td, 'bundle.js')
    r = subprocess.run([ESB, os.path.join(TS, 'src', 'cdh', 'CdhInstrument.ts'), '--bundle', '--format=iife', '--target=es2017',
                        '--outfile=' + bundle, '--log-level=error'], capture_output=True, text=True)
    if r.returncode != 0: print('BUILD ERROR\n' + r.stderr); sys.exit(1)
    mock = """window.SV = {}; window.LOG = [];
window.SimVar = { GetSimVarValue: (n, u) => { const v = window.SV[n]; return v === undefined ? 0 : v; },
  SetSimVarValue: (n, u, v) => { if (n.indexOf('K:') >= 0) { window.LOG.push(n + '=' + v); } window.SV[n] = v; return Promise.resolve(); } };
window.GetStoredData = () => ''; window.SetStoredData = () => {};
class BaseInstrument extends HTMLElement { connectedCallback() {} Update() {} }
window.BaseInstrument = BaseInstrument; window.registerInstrument = (n, c) => customElements.define(n, c);
window.T = 5000000; Date.now = () => window.T;"""
    run_js = """async (sc) => { Object.assign(window.SV, sc.sv || {});
  const e = document.createElement('do328-cdh'); document.body.appendChild(e);
  const apply = () => { for (const s of window.LOG.splice(0)) { const [k, v0] = s.split('='); const v = parseFloat(v0);
      if (k === 'K:COM_RADIO_SET_HZ') { window.SV['COM ACTIVE FREQUENCY:1'] = v / 1e6; } else if (k === 'K:NAV1_RADIO_SET_HZ') { window.SV['NAV ACTIVE FREQUENCY:1'] = v / 1e6; }
      window.HIST = (window.HIST || []).concat([s]); } };
  for (let k = 0; k < 50; k++) { window.T += 60; e.Update(); apply(); }
  for (const st of (sc.steps || [])) { Object.assign(window.SV, st.set || {}); for (let k = 0; k < (st.ticks || 3); k++) { window.T += 60; e.Update(); apply(); } }
  return { hist: window.HIST || [], com: window.SV['COM ACTIVE FREQUENCY:1'], nav: window.SV['NAV ACTIVE FREQUENCY:1'] }; }"""
    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 640, 'height': 324})
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.set_content('<html><body style="margin:0;background:#000"></body></html>')
            await pg.add_script_tag(content=mock); await pg.add_script_tag(path=bundle)
            res = await pg.evaluate(run_js, sc)
            await pg.screenshot(path=out); await b.close(); return errs, res
    errs, res = asyncio.run(run())
    print('errors:', errs); print(json.dumps(res)[:2000])
main()
