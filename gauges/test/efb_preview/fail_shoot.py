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
    check(pg.locator('.fail .acp-pin').count() == 14 and pg.locator('.appv.on .nav-title').inner_text() == 'Overview', 'opens on the aircraft overview (v1.84)')
    shot(pg, '00_overview')
    side(pg, 'Active'); time.sleep(0.3)
    check(pg.locator('.appv.on .empty-t').inner_text() == 'No active failures', 'Active page empty')
    shot(pg, '01_active_empty')
    side(pg, 'Electrical'); time.sleep(0.3)
    shot(pg, '02_electrical')
    pg.locator('.frow', has_text='LH DC generator').locator('.btn').click(); time.sleep(0.5)
    check(lv(pg, 'L:DO328_FAIL_GEN_LH') == 1, 'Fail sets L:DO328_FAIL_GEN_LH')
    check(pg.locator('.frow.on', has_text='LH DC generator').count() == 1 and pg.locator('.fail .side .row', has_text='Active').locator('.badge').inner_text() == '1', 'row shows FAILED, sidebar badge 1')
    shot(pg, '03_gen_failed')
    # arm INV 2 in 1 minute (sim time x60 -> ~1 s)
    pg.locator('.frow', has_text='Inverter 2').locator('.row-lc').click(); time.sleep(0.4)
    check(pg.locator('.sheet .sheet-title').inner_text() == 'Inverter 2', 'tapping a failure opens the arm sheet')
    pg.locator('.sheet .st-b').first.click(); time.sleep(0.1)
    for k in range(8): pg.locator(".sheet .st-b").first.click(); time.sleep(0.08)
    check('1 min' in pg.locator('.sheet .row-v').first.inner_text(), 'trigger set to 1 min: ' + pg.locator('.sheet .row-v').first.inner_text())
    shot(pg, '04_arm_sheet')
    pg.locator('.sheet .nav-btn.bold').click(); time.sleep(0.6)
    side(pg, 'Armed'); time.sleep(0.3)
    check(pg.locator('.appv.on .row', has_text='Inverter 2').count() >= 1 or lv(pg, 'L:DO328_FAIL_INV_2') == 1, 'armed list shows Inverter 2 (or it already fired)')
    shot(pg, '05_armed')
    time.sleep(2.5)
    check(lv(pg, 'L:DO328_FAIL_INV_2') == 1, 'Inverter 2 fails after 1 min of sim time')
    side(pg, 'History'); time.sleep(0.3)
    check(pg.locator('.appv.on .row', has_text='Inverter 2').count() == 1, 'history logs it')
    shot(pg, '06_history')
    # random failures
    side(pg, 'Random'); time.sleep(0.3)
    shot(pg, '07_random')
    pg.locator('.appv.on .btn.filled', has_text='Arm random').click(); time.sleep(0.8)
    side(pg, 'Armed'); time.sleep(0.3)
    check('2 random failures' in pg.locator('.appv.on').inner_text(), 'random: 2 hidden failures armed')
    shot(pg, '08_armed_random')
    # flight instruments: AHRS 1 sheet -> QRH link
    side(pg, 'Flight Instruments'); time.sleep(0.3)
    shot(pg, '09_instruments')
    pg.locator('.frow', has_text='AHRS 1').locator('.row-lc').click(); time.sleep(0.4)
    shot(pg, '10_ahrs_sheet')
    pg.locator('.sheet .fs-qrh .row').first.click(); time.sleep(0.6)
    check('AHRS' in pg.locator('.appv.on .qh-t').inner_text(), 'QRH link opens ' + pg.locator('.appv.on .qh-t').inner_text())
    shot(pg, '11_qrh_from_failures')
    pg.evaluate("window.__do328Efb.shell.openApp('failures')"); time.sleep(0.4)
    side(pg, 'Reset all'); time.sleep(0.3); pg.locator('.al-btn', has_text='Reset').click(); time.sleep(0.8)
    check(lv(pg, 'L:DO328_FAIL_GEN_LH') == 0 and lv(pg, 'L:DO328_FAIL_INV_2') == 0, 'reset all repairs everything')
    side(pg, 'Armed'); time.sleep(0.4)
    check(pg.locator('.appv.on .empty-t').inner_text() == 'Nothing armed', 'reset all disarms everything')
    pg.close()
    pg = new('dark=1')
    side(pg, 'Engines'); time.sleep(0.3)
    pg.locator('.frow', has_text='LH engine flameout').locator('.btn').click(); time.sleep(0.4)
    shot(pg, '12_engines_dark')
    pg.close()
    pg = b.new_page(viewport={'width': 744, 'height': 1133}); pg.goto(f'http://127.0.0.1:{port}/preview/index.html'); pg.wait_for_function('window.__ready === true'); time.sleep(0.8)
    shot(pg, '13_home'); pg.close()
    b.close()
print('errors:', errs[:10])
print('ALL PASS' if not fails and not errs else f'{fails} FAILED, {len(errs)} errors')
