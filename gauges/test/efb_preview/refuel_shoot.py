# DO328 EFB Ground app 'Refuel' page (preselect source, refuel panel, truck) + W&B fuel option preview / functional test (v0.51)
# python3 refuel_shoot.py <out dir>
# The systems host's AirLogic runs in the page (air_host.js, ?air=1).
import http.server, json, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/refuelshots'
ROOT = '/tmp/claude-0/efbprev_refuel'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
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
    side(pg, 'Refuel'); time.sleep(1.0); shot(pg, 'refuel_closed')
    check(pg.locator('.appv.on .rp-cover').first.is_visible(), 'access panel closed: cover shown')
    tap(pg, pg.locator('.appv.on .btn', has_text='Use').first); time.sleep(0.6)
    check(lv(pg, 'L:DO328_FUEL_PRESEL') == 3000, 'Use: preselect = the W&B block fuel (3000)')
    tap(pg, pg.locator('.appv.on .rp-cover').first); time.sleep(0.6)
    check(lv(pg, 'L:DO328_DOOR_REFUEL') == 100 and not pg.locator('.appv.on .rp-cover').first.is_visible(), 'cover tapped: access panel open')
    tap(pg, pg.locator('.appv.on .rp-tg.rp-t-master .rp-zone').first); time.sleep(0.8)
    check(lv(pg, 'L:DO328_REFUEL_MASTER') == 1 and lv(pg, 'L:DO328_REFUEL_POWER') == 3, 'MASTER up: panel live')
    d = pg.locator('.appv.on .rp-disp').all_inner_texts()
    check(d[0] == '750' and d[1] == '750' and d[2] == '3000', f'displays: remaining {d[0]} / {d[1]}, preselect {d[2]}')
    shot(pg, 'refuel_live')
    tap(pg, pg.locator('.appv.on .row', has_text='Fuel truck connected').locator('.switch').first); time.sleep(7)
    check(lv(pg, 'L:DO328_REFUEL_STATE') == 2 and lv(pg, 'L:DO328_REFUEL_VALVE_L') == 1, 'truck connected: automatic refuel, valves OPEN')
    check(pg.locator('.appv.on .rp-lamp.vt.on').count() == 2 and pg.locator('.appv.on .rp-lamp.hz.on').count() == 0, 'OPEN lights on, CLSD lights off')
    shot(pg, 'refuel_running')
    # manual source: stepper and the INC / DEC toggle
    tap(pg, pg.locator('.appv.on .seg-i', has_text='Manual').first); time.sleep(0.8)
    tap(pg, pg.locator('.appv.on .row', has_text='Preselect').locator('.st-b').nth(1)); time.sleep(0.5)
    check(lv(pg, 'L:DO328_FUEL_PRESEL') == 3100, 'manual: + = 3100')
    z = pg.locator('.appv.on .rp-tg.rp-t-inc .rp-zone').first; bb = z.bounding_box()
    pg.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); pg.mouse.down(); time.sleep(1.1); pg.mouse.up(); time.sleep(0.4)
    ps = lv(pg, 'L:DO328_FUEL_PRESEL')
    check(0 < ps < 200, f'panel INC held 1 s: cockpit preselect cancelled, counted from 0 to {ps}')
    # side switch to REFUEL (manual)
    tap(pg, pg.locator('.appv.on .rp-tg.rp-t-side').first.locator('.rp-zone').first); time.sleep(0.6)
    check(lv(pg, 'L:DO328_REFUEL_SW_L') == 1 and lv(pg, 'L:DO328_REFUEL_STATE') == 3, 'LH switch up: manual refuel')
    shot(pg, 'refuel_manual')
    tap(pg, pg.locator('.appv.on .btn', has_text='Close access panel').first); time.sleep(0.8)
    check(lv(pg, 'L:DO328_REFUEL_MASTER') == 0 and lv(pg, 'L:DO328_DOOR_REFUEL') == 0, 'Close access panel: MASTER off, panel closed')
    # options: W&B Apply without the fuel
    pg.locator('.appv.on .row', has_text='W&B Apply also loads the fuel').locator('.switch').first.dispatch_event('mouseup'); time.sleep(0.4)
    check(pg.evaluate("JSON.parse(GetStoredData('DO328_FUEL_CFG')).wbInstant") is False, 'option saved: W&B Apply leaves the fuel')
    pg.evaluate("window.__do328Efb.shell.openApp('wb')"); time.sleep(0.6)
    tap(pg, pg.locator('.appv.on .nav-r .nav-btn').first); time.sleep(0.5)
    t = pg.locator('.al-m').first.inner_text()
    check('refuel panel' in t, 'W&B Apply alert: the fuel goes in through the refuel panel')
    errs = [e for e in errs if 'ws://127.0.0.1:8744' not in e]
    check(not errs, 'no console errors' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    b.close()
print('ALL PASS' if not fails else f'{fails} FAILED')
