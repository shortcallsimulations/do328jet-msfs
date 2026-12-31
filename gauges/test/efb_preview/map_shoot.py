# DO328 EFB v1.84 servicing map / failures overview - preview shots: python3 map_shoot.py <out dir> [ground|fail|all]
import http.server, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1]; WHAT = sys.argv[2] if len(sys.argv) > 2 else 'all'
ROOT = '/tmp/claude-0/efbprev_map'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json', 'fail_host.js', 'gsx_mock.js', 'gsx_host.js'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))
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
    def new(q, app):
        pg = b.new_page(viewport={'width': 744, 'height': 1133})
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/preview/index.html?{q}'); pg.wait_for_function('window.__ready === true'); time.sleep(0.8)
        pg.evaluate(f"window.__do328Efb.shell.openApp('{app}')"); time.sleep(0.8)
        return pg
    shot = lambda pg, n: pg.screenshot(path=os.path.join(OUT, n + '.png'))
    setv = lambda pg, n, v: pg.evaluate(f"SimVar.SetSimVarValue('{n}', 'number', {v})")
    def tap(pg, loc):
        bb = loc.bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); time.sleep(0.5)
    pin = lambda pg, label: pg.locator('.appv.on .acp-pin', has=pg.locator('.acp-lab', has_text=re.compile('^' + re.escape(label) + '$'))).locator('.acp-dot').first
    if WHAT in ('ground', 'all'):
        for dk in (0, 1):
            pg = new('gsx=1&gsxrate=4' + ('&dark=1' if dk else ''), 'ground')
            check(pg.locator('.gsx .acp-pin').count() == 15, f'map pins: {pg.locator(".gsx .acp-pin").count()}')
            shot(pg, f'g01_map{"_dark" if dk else ""}')
            tap(pg, pin(pg, 'Refuel')); shot(pg, f'g02_refuel{"_dark" if dk else ""}')
            if not dk:
                setv(pg, 'L:DO328_MX_COWL_L', 1); setv(pg, 'L:DO328_DOOR_EXT_AIR', 100); time.sleep(1.5)
                tap(pg, pin(pg, 'LH engine')); shot(pg, 'g03_engine_open')
                tap(pg, pin(pg, 'Service door')); shot(pg, 'g04_service')
                setv(pg, 'L:DO328_DOOR_MAIN', 100); setv(pg, 'L:DO328_DOOR_SERVICE', 100)
                pg.evaluate("window.__gsxMock.setRaw('Catering', 5)"); pg.evaluate("window.__gsxMock.setRaw('Boarding', 5)"); time.sleep(1.2)
                tap(pg, pin(pg, 'Main door')); shot(pg, 'g06_boarding_doors')
            pg.close()
        pg = new('gsx=0', 'ground'); shot(pg, 'g05_offline'); pg.close()
    if WHAT in ('fail', 'all'):
        for dk in (0, 1):
            pg = new('host=1&rate=60' + ('&dark=1' if dk else ''), 'failures')
            check(pg.locator('.fail .acp-pin').count() == 14, f'failure map pins: {pg.locator(".fail .acp-pin").count()}')
            shot(pg, f'f01_overview{"_dark" if dk else ""}')
            setv(pg, 'L:DO328_FAIL_STALL_LH', 1); setv(pg, 'L:DO328_FAIL_ELPMP_RH', 1); setv(pg, 'L:DO328_FAIL_HYD_A', 1); time.sleep(1.2)
            shot(pg, f'f02_failed{"_dark" if dk else ""}')
            if not dk:
                tap(pg, pin(pg, 'LH engine')); shot(pg, 'f03_lh_engine')
                check(pg.locator('.appv.on .nav-btn.back').count() == 1, 'back to Overview from a map page')
                tap(pg, pg.locator('.appv.on .nav-btn.back')); time.sleep(0.3)
                tap(pg, pin(pg, 'Gear & brakes')); shot(pg, 'f04_gear')
                # arm a hydraulic failure for 30 min -> orange on the overview
                pg.locator('.fail .side .row', has_text='Oxygen').first.click(); time.sleep(0.3)
                pg.locator('.appv.on .frow', has_text='Oxygen line leak').locator('.row-lc').click(); time.sleep(0.4)
                pg.locator('.sheet .nav-btn.bold').click(); time.sleep(0.8)
                pg.locator('.fail .side .row', has_text='Overview').first.click(); time.sleep(0.8)
                time.sleep(4); check(pg.locator('.fail .acp-pin.p-orange').count() == 1, 'armed oxygen failure: orange pin'); shot(pg, 'f05_armed')
            pg.close()
    print('errors:', errs[:5]); print('ALL PASS' if not fails else f'{fails} FAIL')
