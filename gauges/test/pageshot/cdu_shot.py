#!/usr/bin/env python3
"""Render CDU screens headless (Chromium / Playwright) with the gauge's CduRenderer, from the fms_cdu_bench dump.
usage: CDU_SHOTS=/tmp/s.json node fms_cdu_bench.js; python3 pageshot/cdu_shot.py /tmp/s.json out.png [title-substring ...]
Contact sheet, 3 columns, each CDU_W x 400 px screen (CduRenderer) with its bench title.  Prints console errors (empty list = clean)."""
import sys, os, json, asyncio, subprocess, tempfile
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.abspath(os.path.join(HERE, '..', '..', 'ts'))
ESB = '/opt/npm-tools/node_modules/.bin/esbuild'
shots = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2]); pick = sys.argv[3:]
if pick: shots = [s for s in shots if any(p.lower() in s['title'].lower() for p in pick)]
td = tempfile.mkdtemp(prefix='cdushot_'); entry = os.path.join(td, 'entry.ts')
ren = os.path.join(TS, 'src', 'fms', 'cdu', 'CduRenderer'); grid = os.path.join(TS, 'src', 'fms', 'cdu', 'Grid')
open(entry, 'w').write(f"""
import {{ CduRenderer, CDU_W }} from {json.dumps(ren)};
import {{ Grid }} from {json.dumps(grid)};
const shots = (window as any).SHOTS as {{ title: string; rows: any }}[];
const host = document.getElementById('host')!;
shots.forEach((s, i) => {{
  const cell = document.createElement('div'); cell.style.cssText = `position:absolute;left:${{(i % 3) * (CDU_W + 20) + 10}}px;top:${{Math.floor(i / 3) * 440 + 10}}px;width:${{CDU_W}}px;height:430px;`;
  const lab = document.createElement('div'); lab.textContent = s.title; lab.style.cssText = 'color:#888;font:13px Arial;height:22px;';
  const box = document.createElement('div'); box.style.cssText = `position:relative;width:${{CDU_W}}px;height:400px;outline:1px solid #333;`;
  cell.appendChild(lab); cell.appendChild(box); host.appendChild(cell);
  const g = new Grid(); (g as any).rows.splice(0, 9, ...s.rows);
  new CduRenderer(box).draw(g);
}});
""")
bundle = os.path.join(td, 'bundle.js')
r = subprocess.run([ESB, entry, '--bundle', '--format=iife', '--target=es2017', '--outfile=' + bundle, '--log-level=error'], capture_output=True, text=True)
if r.returncode != 0: print('BUILD ERROR\n' + r.stderr); sys.exit(1)
rows = (len(shots) + 2) // 3
async def run():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1940, 'height': rows * 440 + 20})
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.set_content('<html><body style="margin:0;background:#111"><div id="host"></div></body></html>')
        await pg.evaluate('(s) => { window.SHOTS = s; }', shots)
        await pg.add_script_tag(path=bundle)
        await pg.screenshot(path=out, full_page=True); await b.close(); return errs
print(asyncio.run(run()))
