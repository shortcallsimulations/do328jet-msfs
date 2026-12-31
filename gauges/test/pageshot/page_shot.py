#!/usr/bin/env python3
"""Render ONE MFD system page headless (Chromium / Playwright) for layout work.
usage: python3 page_shot.py <module .ts path> <ClassName> <out.png> [sim-vars .json] [--ticks N] [--menu SYSTEM 2/3]
- the module must export `class <ClassName> implements SysPage` with constructor(parent: Element) and update(now, flash)
- the page is drawn on a 768 x 876 black DU raster exactly like the MFD (DuKit frame), with the SYSTEM menu block under it
- sim-vars json: {"L:DO328_...": 1, "ELECTRICAL BUS VOLTAGE:8": 28, ...}; anything missing reads 0
- prints console errors (empty list = clean)"""
import sys, os, json, asyncio, subprocess, tempfile
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
ESB = '/opt/npm-tools/node_modules/.bin/esbuild'
def main():
    a = sys.argv[1:]
    ticks = 30; menu = 'SYSTEM'
    if '--ticks' in a: i = a.index('--ticks'); ticks = int(a[i + 1]); del a[i:i + 2]
    if '--menu' in a: i = a.index('--menu'); menu = a[i + 1]; del a[i:i + 2]
    mod, cls, out = os.path.abspath(a[0]), a[1], os.path.abspath(a[2])
    sv = json.load(open(a[3])) if len(a) > 3 else {}
    td = tempfile.mkdtemp(prefix='pageshot_')
    entry = os.path.join(td, 'entry.ts')
    kit = os.path.join(TS, 'src', 'du', 'DuKit')
    open(entry, 'w').write(f"""
import {{ {cls} }} from {json.dumps(mod[:-3])};
import {{ W, H, svg, line, text, X, Y, S, C }} from {json.dumps(kit)};
const host = document.getElementById('host')!;
const root = svg('svg', {{ width: W, height: H, viewBox: `0 0 ${{W}} ${{H}}` }}); host.appendChild(root);
const pg = svg('g', {{}}, root);
const page = new {cls}(pg);
// menu block as on the MFD (separator, title)
line(root, X(0.056), Y(0.882), X(0.934), Y(0.882), C.cyan, Math.max(2, S(0.0025)));
text(root, W / 2, Y(0.902), {json.dumps(menu)}, {{ anchor: 'middle', size: S(0.0285) }});
let t = 1000000; const real = Date.now; Date.now = () => t;
for (let k = 0; k < {ticks}; k++) {{ t += 100; page.update(t, Math.floor(t / 500) % 2 === 0); }}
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
            await pg.evaluate('(s) => { window.SV = s; }', sv)
            await pg.add_script_tag(path=bundle)
            await pg.screenshot(path=out); await b.close(); return errs
    print(asyncio.run(run()))
main()
