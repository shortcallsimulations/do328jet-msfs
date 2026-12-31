# DO328 EFB Ground app 'Maintenance' page preview / functional test (v0.56): python3 mx_shoot.py <out dir>
# The systems host's MxLogic runs in the page (air_host.js, ?air=1): engine cowls, oil access doors, belly service bays.
import http.server, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/mxshots'
ROOT = '/tmp/claude-0/efbprev_mx'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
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
    pg = b.new_page(viewport={'width': 744, 'height': 1133})
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.goto(f'http://127.0.0.1:{port}/preview/index.html?air=1'); pg.wait_for_function('window.__ready === true'); time.sleep(0.8)
    pg.evaluate("window.__do328Efb.shell.openApp('ground')"); time.sleep(0.8)
    shot = lambda n: pg.screenshot(path=os.path.join(OUT, n + '.png'))
    lv = lambda n: pg.evaluate(f"SimVar.GetSimVarValue('{n}')") or 0
    sv = lambda n, v: pg.evaluate(f"SimVar.SetSimVarValue('{n}', 'number', {v})")
    def tap(loc):
        bb = loc.bounding_box(); pg.mouse.click(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2); time.sleep(0.4)
    rowl = lambda t: pg.locator('.appv.on .pg-body .row', has=pg.locator('.row-l', has_text=re.compile('^' + re.escape(t) + '$'))).first
    sw = lambda t: rowl(t).locator('.switch').first
    val = lambda t: rowl(t).locator('.row-v').first.inner_text()
    toasts = lambda: pg.evaluate("Array.from(document.querySelectorAll('.bn-t')).map(e => e.innerText.replace(/\\n/g, ' ')).join(' | ')")
    tap(pg.locator('.gsx .side .row', has_text=re.compile('^Maintenance')).first); time.sleep(0.8); shot('mx_page')
    check(pg.locator('.appv.on .pg-body .row').count() == 8, 'eight panels listed (2 cowls, 2 oil doors, 4 belly panels)')
    check(val('LH engine cowl') == 'Closed', 'all closed at first: ' + val('LH engine cowl'))
    tap(sw('LH engine cowl')); time.sleep(1.2)
    p1 = lv('L:DO328_COWL_POS_L')
    check(lv('L:DO328_MX_COWL_L') == 1 and 5 < p1 < 20, f'LH cowl: command 1, opening ({p1:.1f} % after ~1.2 s of 12 s)')
    check(val('LH engine cowl').startswith('Opening'), 'row reads ' + val('LH engine cowl')); shot('mx_opening')
    pg.evaluate("window.__mx.update(Date.now())")
    sv('L:DO328_COWL_POS_L', 99.9); time.sleep(0.6)
    check(lv('L:DO328_COWL_POS_L') == 100 and val('LH engine cowl') == 'Open', 'LH cowl open: ' + val('LH engine cowl'))
    side_badge = pg.locator('.gsx .side .row', has_text=re.compile('^Maintenance')).locator('.row-v').first.inner_text()
    check(side_badge == '1', 'sidebar badge: one panel open (' + side_badge + ')')
    tap(sw('Hydraulic bay B')); time.sleep(2.5)
    check(lv('L:DO328_DOOR_HYD_B') == 100, 'hydraulic bay B open (existing door L:var, 2 s travel)')
    # RH engine running: its cowl may not open
    sv('GENERAL ENG COMBUSTION:2', 1); sv('TURB ENG N2:2', 62); time.sleep(0.4)
    tap(sw('RH engine cowl')); time.sleep(0.5)
    check(lv('L:DO328_MX_COWL_R') == 0 and lv('L:DO328_COWL_POS_R') == 0, 'RH engine running: cowl stays shut')
    check('Shut the engine down first' in toasts(), 'toast: ' + toasts()[:80])
    check(val('RH oil access door') == 'Engine running', 'RH oil door row: ' + val('RH oil access door')); shot('mx_eng_running')
    # LH engine start with the cowl open: it closes by itself
    sv('GENERAL ENG STARTER:1', 1); time.sleep(1.0)
    check(lv('L:DO328_MX_COWL_L') == 0 and lv('L:DO328_COWL_POS_L') < 100, f"engine start: LH cowl closing ({lv('L:DO328_COWL_POS_L'):.0f} %)")
    check('engine start' in toasts(), 'toast: ' + toasts()[:120]); shot('mx_autoclose')
    sv('GENERAL ENG STARTER:1', 0); sv('GENERAL ENG COMBUSTION:2', 0); sv('TURB ENG N2:2', 0)
    # moving: the bay closes too
    sv('GROUND VELOCITY', 6); time.sleep(1.0)
    check(lv('L:DO328_MX_HYD_B') == 0 and lv('L:DO328_DOOR_HYD_B') < 100, 'taxiing: hydraulic bay B closing')
    check(val('Oxygen service panel') == 'Moving', 'blocked text while moving: ' + val('Oxygen service panel'))
    sv('GROUND VELOCITY', 0); time.sleep(2.5)
    check(lv('L:DO328_DOOR_HYD_B') == 0, 'bay B shut')
    tap(sw('Oxygen service panel')); tap(sw('LH oil access door')); time.sleep(2.2)
    check(lv('L:DO328_DOOR_O2_SERVICE') == 100 and lv('L:DO328_OIL_POS_L') == 100, 'oxygen service panel + LH oil door open'); shot('mx_two_open')
    tap(pg.locator('.appv.on .actions .btn', has_text='Close everything').first); time.sleep(2.2)
    check(lv('L:DO328_DOOR_O2_SERVICE') == 0 and lv('L:DO328_OIL_POS_L') == 0, 'Close everything')
    sv('SIM ON GROUND', 0); time.sleep(0.5)
    check(val('Hydraulic bay A') == 'In flight', 'airborne: ' + val('Hydraulic bay A')); shot('mx_airborne')
    errs = [e for e in errs if 'ws://127.0.0.1:8744' not in e]
    check(not errs, 'no console errors' + ('' if not errs else ': ' + '; '.join(errs[:3])))
    b.close()
print('ALL PASS' if not fails else f'{fails} FAILED')
