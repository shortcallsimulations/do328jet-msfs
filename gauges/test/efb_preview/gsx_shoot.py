# DO328 EFB Ground (GSX) app preview + functional test (v0.49): python3 gsx_shoot.py <out dir>
# The GSX Remote API and GSX's L:vars come from the stand-in gsx_mock.js; the systems host's GsxLogic runs in the page (gsx_host.js).
import http.server, json, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/gsxshots'
ROOT = '/tmp/claude-0/efbprev_gsx'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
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
    def new(q='gsx=1&gsxrate=4', app=True):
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
    # v1.84: the services sit on the servicing map - tap the point, then the service row
    LOC = {'Refuel': 'Refuel', 'Boarding': 'Main door', 'Deboarding': 'Main door', 'Stairs': 'Main door', 'Cleaning': 'Main door', 'Catering': 'Service door',
           'Pushback': 'Pushback', 'GPU': 'Ground power', 'Water': 'Lav & water', 'Lavatory': 'Lav & water', 'De-Ice': 'De-ice'}
    pin = lambda pg, label: pg.locator('.appv.on .acp-pin', has=pg.locator('.acp-lab', has_text=re.compile('^' + re.escape(label) + '$'))).locator('.acp-dot').first
    def tile(pg, t):
        if pg.locator('.appv.on .gs-loc-t', has_text=re.compile('^' + re.escape(LOC[t]) + '$')).count() == 0: tap(pg, pin(pg, LOC[t]))
        return pg.locator('.appv.on .gs-svc', has=pg.locator('.row-l', has_text=re.compile('^' + re.escape(t) + '$'))).first
    def board_ok(pg):
        n = 0
        for t in LOC:
            if tile(pg, t).count() == 1: n += 1
        return n
    sent = lambda pg, verb: pg.evaluate(f"(window.__gsxSent||[]).filter(m => m.verb === '{verb}')")

    pg = new()
    # loadsheet: 20 passengers, 500 lb in the hold, block fuel 100 lb above what the tanks hold (a short pump)
    pg.evaluate("""(() => { const s = window.__do328Efb.state; s.load.seats = s.load.seats.map((_, i) => i < 20); s.load.bags = 10; s.load.cargo = 200;
      s.load.fuel = Math.round((SimVar.GetSimVarValue('FUEL TANK LEFT MAIN QUANTITY') + SimVar.GetSimVarValue('FUEL TANK RIGHT MAIN QUANTITY')) * 6.7 + 100); s.saveLoad(); })()""")
    time.sleep(1.5)
    plan = json.loads(pg.evaluate("GetStoredData('DO328_GSX_PLAN')"))
    check(plan['pax'] == 20 and plan['hold'] == 500 and len(plan['zones']) == 20, f"plan written for the host: {plan['pax']} pax, hold {plan['hold']} lb")
    check(pg.locator('.gsx .acp-pin').count() == 15 and pg.locator('.appv.on .list-h', has_text='More GSX services').count() == 0, f"servicing map: {pg.locator('.gsx .acp-pin').count()} points, every GSX service placed")
    check(board_ok(pg) == 11, f"all 11 GSX services found at their points: {board_ok(pg)}")
    tap(pg, pin(pg, 'Main door'))
    check('KMTJ' in pg.locator('.gsx .side .row-sub').first.inner_text(), 'sidebar status shows the airport: ' + pg.locator('.gsx .side .row-sub').first.inner_text())
    check(lv(pg, 'L:FSDT_GSX_NUMPASSENGERS') == 20, 'host told GSX to board 20 passengers')
    check(len(sent(pg, 'handler.set')) == 1 and sent(pg, 'handler.set')[0]['args']['value'] is False, 'aircraft.refueling switched off in GSX (custom fuel panel)')
    shot(pg, '01_services')
    # refuel: tap -> GSX asks for the operator (menu page follows) -> pick -> truck -> hose -> host pumps
    tap(pg, tile(pg, 'Refuel')); time.sleep(0.6)
    check(pg.evaluate("window.__do328Efb.shell.isOpen('ground')") and pg.locator('.gs-mh-t').count() == 1 and 'fuel operator' in pg.locator('.gs-mh-t').inner_text(), 'the GSX question opens the menu page')
    shot(pg, '02_menu_operator')
    tap(pg, pg.locator('.gs-opt').first); time.sleep(0.4)
    side(pg, 'Loading'); time.sleep(2.0)
    check(lv(pg, 'L:DO328_GSX_FUELING') == 2, 'host pumping once the hose is on (FUELING 2)')
    check(lv(pg, 'L:DO328_REFUEL_MASTER') == 1 and lv(pg, 'L:DO328_DOOR_REFUEL') == 100, 'ground crew: refuel access panel open, MASTER ON')
    shot(pg, '03_loading_refuel')
    f0 = lv(pg, 'FUEL TANK LEFT MAIN QUANTITY') + lv(pg, 'FUEL TANK RIGHT MAIN QUANTITY')
    time.sleep(4.0)
    f1 = lv(pg, 'FUEL TANK LEFT MAIN QUANTITY') + lv(pg, 'FUEL TANK RIGHT MAIN QUANTITY')
    check(1.0 < (f1 - f0) < 9.0, f'fuel rises through the refuel panel (~132 gal/min with the valve-test pause: {(f1 - f0):.2f} gal in 4 s)')
    time.sleep(10)
    tgt = plan['fuel'] / 6.7
    check(abs(lv(pg, 'FUEL TANK LEFT MAIN QUANTITY') + lv(pg, 'FUEL TANK RIGHT MAIN QUANTITY') - tgt) < 0.2 and lv(pg, 'L:DO328_GSX_FUELING') == 3, 'filled to the preselect (W&B block fuel), then complete')
    time.sleep(1.5)
    check(lv(pg, 'L:FSDT_GSX_REFUELING_STATE') == 6, 'GSX (stand-in) saw the fuel stop and completed the refuelling')
    # boarding: operator, door + baggage door opened by the host, progressive payload
    side(pg, 'Services'); time.sleep(0.3)
    tap(pg, tile(pg, 'Boarding')); time.sleep(0.5)
    if pg.locator('.gs-opt').count() < 2:
        shot(pg, 'dbg_boarding'); print('DBG sent', sent(pg, 'service.trigger'), pg.evaluate('JSON.stringify(window.__gsxMock.raw)'), pg.locator('.appv.on .detail .nav-title').inner_text())
    tap(pg, pg.locator('.gs-opt').nth(1)); time.sleep(1.2)
    keys = pg.evaluate('window.__doorKeys || []')
    check('OPEN_AIRCRAFT_DOORS:1' in keys and 'OPEN_AIRCRAFT_DOORS:3' in keys, f'host opened the main and baggage doors for GSX: {keys}')
    side(pg, 'Services'); time.sleep(0.2)
    shot(pg, '04_boarding_wait')
    time.sleep(2.2)
    zones = [lv(pg, f'PAYLOAD STATION WEIGHT:{i}') for i in (4, 5, 6, 7)]
    check(0 < sum(zones) < 20 * plan['paxWt'], f'mid-boarding the cabin is partly loaded ({sum(zones):.0f} lb)')
    shot(pg, '05_boarding')
    time.sleep(4.0)
    zones = [lv(pg, f'PAYLOAD STATION WEIGHT:{i}') for i in (4, 5, 6, 7)]
    check(lv(pg, 'L:FSDT_GSX_BOARDING_STATE') == 6 and abs(sum(zones) - 20 * plan['paxWt']) < 1 and lv(pg, 'PAYLOAD STATION WEIGHT:8') == 500, f'boarding complete: {sum(zones):.0f} lb in the cabin, {lv(pg, "PAYLOAD STATION WEIGHT:8"):.0f} lb in the hold')
    check(lv(pg, 'PAYLOAD STATION WEIGHT:1') == 190 and lv(pg, 'PAYLOAD STATION WEIGHT:3') == 190, 'crew stations set')
    shot(pg, '06_boarding_done')
    # GSX menu: open, prompt (save position), gate search
    side(pg, 'GSX Menu'); time.sleep(0.3); shot(pg, '07_menu_empty')
    tap(pg, pg.locator('.appv.on .detail .nav-r .nav-btn')); time.sleep(0.5)
    check(pg.locator('.gs-opt').count() == 8 and pg.locator('.gs-opt.dis').count() >= 2, f"main menu mirrored: {pg.locator('.gs-opt').count()} options, {pg.locator('.gs-opt.dis').count()} greyed")
    shot(pg, '08_menu_main')
    tap(pg, pg.locator('.gs-opt', has_text='Save parking position')); time.sleep(0.6)
    check(pg.locator('.sheet .sheet-title').inner_text() == 'Save parking position' and pg.locator('.kb.on').count() == 1, 'GSX text prompt -> iPad sheet + keyboard')
    shot(pg, '09_prompt')
    pg.locator('.kb-k', has_text=re.compile('^x$')).first.click(); time.sleep(0.15)
    tap(pg, pg.locator('.sheet .nav-btn.bold')); time.sleep(0.5)
    sub = sent(pg, 'input.submit')
    check(len(sub) == 1 and sub[0]['args']['text'] == 'Stand 3x' and sub[0]['args']['gen'] == 7, f'input.submit with the prompt gen: {sub}')
    tap(pg, pg.locator('.appv.on .detail .nav-r .nav-btn')); time.sleep(0.5)
    tap(pg, pg.locator('.gs-opt', has_text='Reposition')); time.sleep(0.5)
    check(pg.locator('.gs-search').count() == 1, 'gate search field shown while GSX search is active')
    tap(pg, pg.locator('.gs-search'))
    for k in ('g', 'a'): pg.locator('.kb-k', has_text=re.compile('^' + k + '$')).first.click(); time.sleep(0.3)
    time.sleep(0.4)
    opts = pg.locator('.gs-opt').all_inner_texts()
    check(len(opts) == 5 and all('ga' in o.lower() for o in opts), f'search filters the gates: {opts}')
    shot(pg, '10_search')
    pg.locator('.kb-k.hide').first.click(); time.sleep(0.3)
    tap(pg, pg.locator('.gs-opt').first); time.sleep(0.5)
    # pushback
    side(pg, 'Services'); time.sleep(0.3)
    tap(pg, tile(pg, 'Pushback')); time.sleep(0.5)
    check('pushback direction' in pg.locator('.gs-mh-t').inner_text(), 'pushback asks for the direction')
    tap(pg, pg.locator('.gs-opt').first); time.sleep(0.4); side(pg, 'Services'); time.sleep(0.6)
    check('In progress' in tile(pg, 'Pushback').inner_text(), 'pushback in progress')
    shot(pg, '11_pushback')
    side(pg, 'Loading'); time.sleep(0.5); pg.mouse.move(550, 700); pg.mouse.wheel(0, 600); time.sleep(0.3); shot(pg, '12_loading_doors')
    side(pg, 'Options'); time.sleep(0.4); shot(pg, '13_options')
    # banner while the app is closed
    pg.evaluate("window.__do328Efb.shell.goHome()"); time.sleep(0.3)
    pg.evaluate("window.__gsxMock.msg('Pushback complete, set the parking brake')"); time.sleep(0.8)
    check(pg.locator('.banner.on .bn-app').inner_text().upper() == 'GROUND', 'GSX message as a banner on the home screen')
    shot(pg, '14_home_banner')
    pg.close()
    # dark, refused, boot, down
    pg = new('gsx=1&dark=1'); shot(pg, '15_services_dark'); pg.close()
    pg = new('gsx=refused'); time.sleep(0.5)
    check('isn’t connected' in pg.locator('.appv.on .gs-off-t').inner_text() and pg.locator('.appv.on .gs-off .btn').count() == 1, 'no server: explanation + Try Again (map stays usable)'); shot(pg, '16_refused'); pg.close()
    pg = new('gsx=boot', app=True); time.sleep(0.5)
    check(pg.locator('.gs-boot').count() == 1, 'engine starting: progress bars'); shot(pg, '17_boot')
    time.sleep(7.5)
    check(board_ok(pg) == 11, 'after boot the services appear on the map'); pg.close()
    pg = new('gsx=down'); check('isn’t running' in pg.locator('.appv.on .gs-off-t').inner_text(), 'server up, GSX not running'); pg.close()
    b.close()
print('errors:', errs[:10])
print('ALL PASS' if not fails and not errs else f'{fails} FAILED, {len(errs)} errors')
