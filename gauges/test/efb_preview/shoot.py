# DO328 EFB preview screenshots: python3 shoot.py <out dir> - serves a mirror of the EFB package folder + this harness on localhost
import http.server, os, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/efbshots'
ROOT = '/tmp/claude-0/efbprev_root'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
SCENES = [l.split('|') for l in (sys.argv[2] if len(sys.argv) > 2 else 'home|').split('@@')]
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    for name, js, *q in SCENES:
        pg = b.new_page(viewport={'width': 744, 'height': 1133})
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/preview/index.html?{q[0] if q else ""}'); pg.wait_for_function('window.__ready === true'); time.sleep(0.6)
        if js: pg.evaluate(js); time.sleep(1.0)
        pg.screenshot(path=os.path.join(OUT, name + '.png')); pg.close()
    b.close()
print('errors:', errs[:10])
