# DO328 EFB Ground app 'Air & Oxygen' page + Failures 'Oxygen' group preview / functional test (v0.50): python3 air_shoot.py <out dir>
# The systems host's AirLogic runs in the page (air_host.js, ?air=1).
import http.server, json, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/airshots'
ROOT = '/tmp/claude-0/efbprev_air'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json', 'fail_host.js', 'air_host.js'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))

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
    def new(q='air=1', app=True):
        pg = b.new_page(viewport={'width': 744, 'height': 1133})
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/preview/index.html?{q}'); pg.wait_for_function('window.__ready === true'); time.sleep(0.8)
        if app: pg.evaluate("window.__do328Efb.shell.openApp('ground')"); time.sleep(0.8)
        return pg
    shot = lambda pg, n: pg.screenshot(path=os.path.join(OUT, n + '.png'))
    lv = lambda pg, n: pg.evaluate(f"SimVar.GetSimVarValue('{n}')")
    def tap(pg, loc):
        bb = loc.bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); time.sleep(0.4)
    side = lambda pg, t: tap(pg, pg.locator('.gsx .side .row', has_text=re.compile('^' + re.escape(t))).first)
    tile = lambda pg, t: pg.locator('.gs-tile', has=pg.locator('.gs-name', has_text=re.compile('^' + t + '$'))).first
    sent = lambda pg, verb: pg.evaluate(f"(window.__gsxSent||[]).filter(m => m.verb === '{verb}')")

    pg = new()
    side(pg, 'Air & Oxygen'); time.sleep(1.5); shot(pg, 'air_page')
    t = pg.locator('.appv.on .pg-body .row', has_text='HP air cart').locator('.switch').first; tap(pg, t); time.sleep(1.2)
    check(lv(pg, 'L:DO328_DOOR_EXT_AIR') == 100 and lv(pg, 'L:DO328_AIR_EXT_AIR') == 1 and lv(pg, 'L:DO328_LT_BLEED_EXT_EXT') == 1, 'HP cart: EXT AIR panel open, cart connected, EXT legend lit')
    t = pg.locator('.appv.on .pg-body .row', has_text='Conditioned air cart').locator('.switch').first; tap(pg, t); time.sleep(0.5)
    check(lv(pg, 'L:DO328_DOOR_LP_AIR') == 100, 'LP cart: GND AIR panel open')
    tap(pg, pg.locator('.appv.on .seg-i', has_text='NORM').first)
    check(lv(pg, 'L:DO328_OXY_CREW_ON') == 1, 'pilots on oxygen: NORM')
    pg.evaluate('window.__air.oxy.mass = 72'); time.sleep(1.0); shot(pg, 'air_low')
    q = pg.locator('.appv.on .pg-body .row', has_text='Quantity').locator('.row-v').first
    check('orange' in (q.get_attribute('class') or '') and q.inner_text().startswith('72 %'), 'quantity 72 %: amber readout ' + q.inner_text())
    tap(pg, pg.locator('.appv.on .actions .btn', has_text='Service oxygen').first); time.sleep(0.6)
    check(pg.evaluate('window.__air.oxy.mass') > 99.9 and lv(pg, 'L:DO328_OXY_SERVICE') == 0, 'service: bottles back to 100 %')
    pg.evaluate("SimVar.SetSimVarValue('SIM ON GROUND', 'number', 0)"); time.sleep(0.6)
    check(not pg.locator('.appv.on .actions .btn', has_text='Service oxygen').first.is_visible(), 'airborne: no servicing button')
    shot(pg, 'air_airborne')
    pg.evaluate("window.__do328Efb.shell.openApp('failures')"); time.sleep(0.8)
    tap(pg, pg.locator('.appv.on .side .row', has_text=re.compile('^Oxygen')).first); time.sleep(0.5)
    rows = pg.locator('.appv.on .pg-body .row').count()
    check(rows >= 5, f'Failures app: Oxygen group with {rows} rows'); shot(pg, 'fail_oxygen')
    tap(pg, pg.locator('.appv.on .side .row', has_text=re.compile('^Air')).first); time.sleep(0.5); shot(pg, 'fail_air')
    check(pg.locator('.appv.on .pg-body .row').count() >= 24, 'Failures app: Air & Pressurization group with the new failures')
    errs = [e for e in errs if 'ws://127.0.0.1:8744' not in e]   # the Ground app dials GSX (no stand-in here)
    check(not errs, 'no console errors' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    b.close()
print('ALL PASS' if not fails else f'{fails} FAILED')
