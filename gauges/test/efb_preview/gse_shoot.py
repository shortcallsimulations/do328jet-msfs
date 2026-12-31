# DO328 EFB v1.99G ground equipment carts - preview functional test + shots: python3 gse_shoot.py <out dir>
import http.server, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1]
ROOT = '/tmp/claude-0/efbprev_gse'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json', 'gsx_mock.js', 'gsx_host.js'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))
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
    getv = lambda pg, n: pg.evaluate(f"SimVar.GetSimVarValue('{n}', 'number')")
    def tap(pg, loc):
        bb = loc.bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); time.sleep(0.5)
    pin = lambda pg, label: pg.locator('.appv.on .acp-pin', has=pg.locator('.acp-lab', has_text=re.compile('^' + re.escape(label) + '$'))).locator('.acp-dot').first
    sw = lambda pg, label: pg.locator('.appv.on .row', has=pg.locator('.row-l', has_text=re.compile('^' + re.escape(label) + '$'))).locator('.switch').first
    rowv = lambda pg, label: pg.locator('.appv.on .row', has=pg.locator('.row-l', has_text=re.compile('^' + re.escape(label) + '$'))).first.inner_text()
    for dk in (0, 1):
        pg = new('gsx=0' + ('&dark=1' if dk else ''), 'ground')
        setv(pg, 'SIM ON GROUND', 1); setv(pg, 'GROUND VELOCITY', 0)
        tap(pg, pin(pg, 'Ground power'))
        check(sw(pg, 'GPU').count() == 1, 'Ground power card has the GPU switch')
        tap(pg, sw(pg, 'GPU')); check(getv(pg, 'L:DO328_GSE_GPU') == 1, 'GPU on -> L:DO328_GSE_GPU 1')
        time.sleep(0.6); shot(pg, f'gse01_gpu_on{"_dark" if dk else ""}')
        check('Parked' in rowv(pg, 'GPU'), 'GPU row says Parked: %r' % rowv(pg, 'GPU'))
        check('Connected' in rowv(pg, 'External power'), 'v1.99G2: our GPU alone (sim offers none) -> External power Connected: %r' % rowv(pg, 'External power'))
        setv(pg, 'LINE CONNECTION ON:9', 1); time.sleep(0.8)
        check('In use' in rowv(pg, 'External power'), 'v1.99G2: EPR closed -> External power In use: %r' % rowv(pg, 'External power'))
        if not dk: shot(pg, 'gse06_ext_in_use')
        setv(pg, 'LINE CONNECTION ON:9', 0); time.sleep(0.8)
        # v1.99GA: AC external power row (plug 1XD) - available only after EXT DC is in use (TMJ 11.2)
        check('After EXT DC' in rowv(pg, 'AC external power'), 'v1.99GA: GPU parked, EXT DC off -> AC row After EXT DC: %r' % rowv(pg, 'AC external power'))
        setv(pg, 'LINE CONNECTION ON:9', 1); time.sleep(0.8)
        check('Available' in rowv(pg, 'AC external power'), 'v1.99GA: EXT DC in use -> AC Available: %r' % rowv(pg, 'AC external power'))
        setv(pg, 'LINE CONNECTION ON:30', 1); time.sleep(0.8)
        check('In use' in rowv(pg, 'AC external power'), 'v1.99GA: AC EPR closed -> AC In use: %r' % rowv(pg, 'AC external power'))
        if not dk: shot(pg, 'gse07_dc_ac_in_use')
        setv(pg, 'LINE CONNECTION ON:9', 0); setv(pg, 'LINE CONNECTION ON:30', 0)
        # v1.99GA: GSX's GPU through the handler L:var, our cart off -> external power Connected, GPU switch off
        tap(pg, sw(pg, 'GPU')); setv(pg, 'L:DO328_GSX_GPU', 1); time.sleep(0.8)
        check(getv(pg, 'L:DO328_GSE_GPU') == 0 and 'Connected' in rowv(pg, 'External power'), 'v1.99GA: GSX GPU only -> External power Connected: %r' % rowv(pg, 'External power'))
        if not dk: shot(pg, 'gse08_gsx_gpu')
        setv(pg, 'L:DO328_GSX_GPU', 0); tap(pg, sw(pg, 'GPU'))
        tap(pg, pin(pg, 'Cond. air'))
        tap(pg, sw(pg, 'Conditioned air cart'))
        check(getv(pg, 'L:DO328_GSE_ACU') == 1 and getv(pg, 'L:DO328_DOOR_LP_AIR') == 100, 'A/C cart on -> GSE_ACU 1 + GND AIR door 100')
        time.sleep(0.6); shot(pg, f'gse02_acu_on{"_dark" if dk else ""}')
        check('Connected' in rowv(pg, 'Conditioned air cart'), 'A/C row says Connected')
        if not dk:
            # the systems host takes the cart away when moving: door stays open -> "Panel open", switch still on; off closes both
            setv(pg, 'L:DO328_GSE_ACU', 0); time.sleep(1.0); shot(pg, 'gse03_panel_open')
            check('Panel open' in rowv(pg, 'Conditioned air cart'), 'cart gone, door open -> Panel open: %r' % rowv(pg, 'Conditioned air cart'))
            tap(pg, sw(pg, 'Conditioned air cart'))
            check(getv(pg, 'L:DO328_GSE_ACU') == 0 and getv(pg, 'L:DO328_DOOR_LP_AIR') == 0, 'switch off -> cart and door closed')
            # moving: switching on is refused (toast), nothing set
            setv(pg, 'GROUND VELOCITY', 6); tap(pg, sw(pg, 'Conditioned air cart')); time.sleep(0.3); shot(pg, 'gse04_moving_refused')
            check(getv(pg, 'L:DO328_GSE_ACU') == 0 and getv(pg, 'L:DO328_DOOR_LP_AIR') == 0, 'moving: A/C cart refused')
            tap(pg, pin(pg, 'Ground power')); setv(pg, 'L:DO328_GSE_GPU', 0); time.sleep(0.6); tap(pg, sw(pg, 'GPU'))
            check(getv(pg, 'L:DO328_GSE_GPU') == 0, 'moving: GPU refused')
            setv(pg, 'GROUND VELOCITY', 0); setv(pg, 'SIM ON GROUND', 0); tap(pg, sw(pg, 'GPU'))
            check(getv(pg, 'L:DO328_GSE_GPU') == 0, 'airborne: GPU refused')
            # Air & Oxygen page switch drives the same pair
            setv(pg, 'SIM ON GROUND', 1)
            pg.evaluate("window.__do328Efb.shell.openApp('ground')"); time.sleep(0.4)
            tap(pg, pg.locator('.appv.on .side .row.tap', has_text=re.compile('^Air & Oxygen')).first); time.sleep(0.5)
            tap(pg, sw(pg, 'Conditioned air cart'))
            check(getv(pg, 'L:DO328_GSE_ACU') == 1 and getv(pg, 'L:DO328_DOOR_LP_AIR') == 100, 'Air & Oxygen page: cart on')
            shot(pg, 'gse05_air_page')
            tap(pg, sw(pg, 'Conditioned air cart'))
            check(getv(pg, 'L:DO328_GSE_ACU') == 0 and getv(pg, 'L:DO328_DOOR_LP_AIR') == 0, 'Air & Oxygen page: cart off')
            # v1.99GH: HP air-start cart - Air & Oxygen page and the map's HP air card drive the cart + the HP door together
            tap(pg, sw(pg, 'HP air cart'))
            check(getv(pg, 'L:DO328_GSE_ASU') == 1 and getv(pg, 'L:DO328_DOOR_EXT_AIR') == 100, 'v1.99GH Air & Oxygen page: HP air cart on -> GSE_ASU 1 + HP door 100')
            shot(pg, 'gse09_hp_air_page')
            tap(pg, sw(pg, 'HP air cart'))
            check(getv(pg, 'L:DO328_GSE_ASU') == 0 and getv(pg, 'L:DO328_DOOR_EXT_AIR') == 0, 'v1.99GH Air & Oxygen page: HP air cart off -> both cleared')
        if True:
            pg.evaluate("window.__do328Efb.shell.openApp('ground')"); time.sleep(0.4)
            tap(pg, pg.locator('.appv.on .side .row.tap', has_text=re.compile('^Ground Services|^Services')).first); time.sleep(0.6)
            tap(pg, pin(pg, 'HP air'))
            tap(pg, sw(pg, 'HP air cart'))
            check(getv(pg, 'L:DO328_GSE_ASU') == 1 and getv(pg, 'L:DO328_DOOR_EXT_AIR') == 100, 'v1.99GH map HP air card: cart on -> GSE_ASU 1 + HP door 100')
            time.sleep(0.6); check('Connected' in rowv(pg, 'HP air cart'), 'v1.99GH HP air row says Connected: %r' % rowv(pg, 'HP air cart'))
            shot(pg, f'gse10_hp_air_map{"_dark" if dk else ""}')
            setv(pg, 'L:DO328_GSE_ASU', 0); time.sleep(1.0)
            check('Panel open' in rowv(pg, 'HP air cart'), 'v1.99GH cart gone (moved), HP door open -> Panel open: %r' % rowv(pg, 'HP air cart'))
            tap(pg, sw(pg, 'HP air cart'))
            check(getv(pg, 'L:DO328_GSE_ASU') == 0 and getv(pg, 'L:DO328_DOOR_EXT_AIR') == 0, 'v1.99GH switch off -> cart and HP door closed')
        pg.close()
    b.close()
check(not errs, 'no page errors %r' % errs[:5])
print('ALL PASS' if not fails else '%d FAIL' % fails)
