# DO328 EFB Failures app preview + functional test (v0.47): python3 fail_shoot.py <out dir>
# Runs the EFB with the systems host's failure scheduler emulated in the page (fail_host.js, ?host=1; sim time x60 with rate=60).
import http.server, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/failshots'
ROOT = '/tmp/claude-0/efbprev_root'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json', 'fail_host.js'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))

class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
fails = 0
def check(c, m):
    global fails
    print(('ok   ' if c else 'FAIL ') + m)
    if not c: fails += 1

with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(q=''):
        pg = b.new_page(viewport={'width': 744, 'height': 1133})
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/preview/index.html?host=1&rate=60&{q}'); pg.wait_for_function('window.__ready === true'); time.sleep(0.7)
        pg.evaluate("window.__do328Efb.shell.openApp('failures')"); time.sleep(0.5)
        return pg
    shot = lambda pg, n: pg.screenshot(path=os.path.join(OUT, n + '.png'))
    side = lambda pg, t: pg.locator('.fail .side .row', has_text=re.compile('^' + re.escape(t))).first.click()
    lv = lambda pg, n: pg.evaluate(f"SimVar.GetSimVarValue('{n}')")
    pg = new()
    side(pg, 'Engines'); time.sleep(0.4)
    check(pg.locator('.frow', has_text='LH compressor stall').count() == 1 and pg.locator('.frow', has_text='RH compressor stall').count() == 1, 'v1.83 Engines group lists LH / RH compressor stall')
    shot(pg, 'v183_01_engines')
    pg.locator('.frow', has_text='LH compressor stall').locator('.btn').click(); time.sleep(0.5)
    check(lv(pg, 'L:DO328_FAIL_STALL_LH') == 1, 'v1.83 Fail sets L:DO328_FAIL_STALL_LH')
    shot(pg, 'v183_02_stall_failed')
    pg.locator('.frow', has_text='RH compressor stall').locator('.row-lc').click(); time.sleep(0.5)
    check(pg.locator('.sheet .sheet-title').inner_text() == 'RH compressor stall', 'v1.83 arm sheet opens for RH compressor stall')
    shot(pg, 'v183_03_stall_arm_sheet')
    print('errors:', errs)
    b.close()
print('ALL PASS' if not fails else '%d FAILED' % fails)
