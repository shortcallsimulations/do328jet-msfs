#!/usr/bin/env python3
"""Render the MFD MAP / PLAN format headless (Chromium / Playwright) for layout work (FMS build 2).
usage: python3 map_shot.py <snapshot .json from map_bench> <out.png> [state json]
- snapshot: {"plan": DispPlan, "sv": {sim vars}} (map_bench.js <dir>)
- state json: {"fmt": 0|1, "rng": idx, "wptId": true, "navApt": true, "des": {"gi": -1, "free": null, "follow": true}, "menu": "MAIN 1/2"}
- navaids / airports: the bench fixture's (ABC VOR-DME, XYZ VORTAC, KAAA / KBBB airports, a fictitious NDB)
- prints console errors (empty list = clean)"""
import sys, os, json, asyncio, subprocess, tempfile
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
ESB = '/opt/npm-tools/node_modules/.bin/esbuild'
FACS = [{'id': 'ABC', 'lat': 45.30, 'lon': -92.70, 'k': 'VD'}, {'id': 'XYZ', 'lat': 45.80, 'lon': -91.40, 'k': 'VT'},
        {'id': 'KAAA', 'lat': 45.00, 'lon': -93.00, 'k': 'A'}, {'id': 'KBBB', 'lat': 46.00, 'lon': -91.00, 'k': 'A'},
        {'id': 'QN', 'lat': 45.55, 'lon': -92.05, 'k': 'N'}, {'id': 'DEF', 'lat': 45.15, 'lon': -92.10, 'k': 'V'}]
def main():
    a = sys.argv[1:]
    snap = json.load(open(a[0])); out = os.path.abspath(a[1])
    st = {'fmt': 0, 'rng': 3, 'wptId': True, 'navApt': True, 'des': {'gi': -1, 'free': None, 'follow': True}, 'menu': 'MAIN 1/2'}
    if len(a) > 2: st.update(json.load(open(a[2])) if a[2].endswith('.json') else json.loads(a[2]))
    td = tempfile.mkdtemp(prefix='mapshot_')
    entry = os.path.join(td, 'entry.ts')
    du = os.path.join(TS, 'src', 'du')
    open(entry, 'w').write(f"""
import {{ MapPage }} from {json.dumps(os.path.join(du, 'MapPage'))};
import {{ W, H, svg, line, text, X, Y, S, C, KEY_X, KNOB_X }} from {json.dumps(os.path.join(du, 'DuKit'))};
const host = document.getElementById('host')!;
const root = svg('svg', {{ width: W, height: H, viewBox: `0 0 ${{W}} ${{H}}` }}); host.appendChild(root);
const pg = svg('g', {{}}, root);
const page = new MapPage(pg, 1);
// menu block as on the MFD
line(pg, X(0.056), Y(0.882), X(0.934), Y(0.882), C.cyan, Math.max(2, S(0.0025)));
const st = (window as any).ST;
text(pg, W / 2, Y(0.902), st.menu, {{ anchor: 'middle', size: S(0.0285) }});
const labels = st.menu === 'FMS' ? [['WAYPNT', 'IDENT'], ['NAVAID', 'AIR PRT'], ['SCROLL', 'FORE'], ['SCROLL', 'BACK'], ['CURSOR', '']]
  : [['DISPLAY', ''], ['RADAR', ''], ['SYSTEM', ''], ['FMS', ''], ['MFD', 'FORMAT']];
labels.forEach((l, k) => {{ text(pg, KEY_X[k + 1], Y(0.937), l[0], {{ anchor: 'middle', size: S(0.027) }}); text(pg, KEY_X[k + 1], Y(0.937) + S(0.0285), l[1], {{ anchor: 'middle', size: S(0.027) }}); }});
text(pg, KNOB_X - S(0.02), Y(0.914), 'RNG', {{ anchor: 'middle', size: S(0.027) }});
let t = 1000000; Date.now = () => t;
for (let k = 0; k < 3; k++) {{ t += 100; page.update(t, (window as any).PLAN, (window as any).FACS, st); }}
(window as any).__done = true;
""")
    bundle = os.path.join(td, 'bundle.js')
    r = subprocess.run([ESB, entry, '--bundle', '--format=iife', '--target=es2017', '--outfile=' + bundle, '--log-level=error'], capture_output=True, text=True)
    if r.returncode != 0: print('BUILD ERROR\n' + r.stderr); sys.exit(1)
    mock = """window.SV = window.SV || {};
window.SimVar = { GetSimVarValue: (n, u) => { const v = window.SV[n]; return v === undefined ? 0 : v; },
                  SetSimVarValue: (n, u, v) => { window.SV[n] = v; return Promise.resolve(); } };"""
    async def run():
        async with async_playwright() as p:
            b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 768, 'height': 876})
            errs = []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.set_content('<html><body style="margin:0;background:#000"><div id="host" style="width:768px;height:876px"></div></body></html>')
            await pg.add_script_tag(content=mock)
            await pg.evaluate('([s, p, f, st]) => { window.SV = s; window.PLAN = p; window.FACS = f; window.ST = st; }', [snap['sv'], snap['plan'], FACS, st])
            await pg.add_script_tag(path=bundle)
            await pg.screenshot(path=out); await b.close(); return errs
    print(asyncio.run(run()))
main()
