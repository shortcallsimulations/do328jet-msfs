#!/usr/bin/env python3
"""Smoke test of the whole MFD instrument bundle (build/DU/Mfd.js) in headless Chromium with stubbed VCockpit globals (FMS build 2).
usage: python3 mfd_inst_shot.py <snapshot .json from map_bench> <out prefix> [keys...]
- keys: bezel events played one per tick after power-up, e.g. KEY4 (FMS menu) KEY3 (SCROLL FORE) KNOB_INC; 'SHOT' = screenshot here
- the flight plan arrives through the data-store fallback (GetStoredData 'DO328_MAP_FPL'); LaunchFlowEvent calls are counted
- prints console errors and a summary"""
import sys, os, json, asyncio
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
STUB = r"""
window.SV = {}; window.STORE = {}; window.FLOWS = 0;
window.SimVar = { GetSimVarValue: (n, u) => { const v = window.SV[n]; return v === undefined ? 0 : v; },
                  SetSimVarValue: (n, u, v) => { window.SV[n] = v; return Promise.resolve(); }, GetRegisteredId: () => 0,
                  GetSimVarValueFastReg: () => 0, GetSimVarValueFastRegString: () => '' };
window.GetStoredData = k => window.STORE[k] || null; window.SetStoredData = (k, v) => { window.STORE[k] = v; };
window.LaunchFlowEvent = () => { window.FLOWS++; };
window.Coherent = { on: () => ({ clear() {} }), call: () => new Promise(() => {}), trigger: () => {} };
window.RegisterViewListener = () => ({ on() {}, call: () => new Promise(() => {}), unregister() {} });
window.RegisterGenericDataListener = () => ({ onDataReceived() {}, send() {} });
window.BaseInstrument = class extends HTMLElement { connectedCallback() {} Update() {} get instrumentIndex() { return 1; } };
window.registerInstrument = (n, c) => customElements.define(n, c);
window.RunwayDesignator = { RUNWAY_DESIGNATOR_NONE: 0 };
window.Facilities = { getMagVar: () => 0 };
"""
def main():
    snap = json.load(open(sys.argv[1])); pre = sys.argv[2]; keys = sys.argv[3:]
    sv = dict(snap['sv']); sv['ELECTRICAL BUS VOLTAGE:8'] = 28; sv['L:DO328_OH_DIM_EFIS1_INNER'] = 100
    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 768, 'height': 876})
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.set_content('<html><body style="margin:0;background:#000"><div id="mount"></div></body></html>')
            await pg.add_script_tag(content=STUB)
            await pg.evaluate('([s, f]) => { Object.assign(window.SV, s); window.STORE["DO328_MAP_FPL"] = JSON.stringify(f); }', [sv, snap['plan']])
            await pg.add_script_tag(path=os.path.join(TS, 'build', 'DU', 'Mfd.js'))
            await pg.evaluate("""() => { const e = document.createElement('do328-mfd'); e.setAttribute('Url', 'x.html?Index=1');
                document.getElementById('mount').appendChild(e); window.MFD = e;
                window.T = 1e6; Date.now = () => window.T; }""")
            async def tick(n=1):
                for _ in range(n): await pg.evaluate('() => { window.T += 100; window.MFD.Update(); }')
            await tick(25)                                        # power-up blank 1.5 s
            shot = 0
            for k in keys:
                if k == 'SHOT':
                    shot += 1; await pg.screenshot(path=f'{pre}_{shot}.png'); continue
                await pg.evaluate(f'() => window.MFD.onInteractionEvent(["DO328_MFD1_{k}"])'); await tick(3)
            await tick(3); shot += 1; await pg.screenshot(path=f'{pre}_{shot}.png')
            info = await pg.evaluate('() => ({ flows: window.FLOWS, rng: window.SV["L:DO328_MFD1_RNG"], fmt: window.SV["L:DO328_MFD1_FMT"], xfer: window.STORE["DO328_MAP_XFER"] || "" })')
            await b.close(); return errs, info
    errs, info = asyncio.run(run())
    print('errors:', errs); print(info)
main()
