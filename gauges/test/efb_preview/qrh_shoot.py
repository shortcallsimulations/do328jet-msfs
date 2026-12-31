# DO328 EFB QRH preview + functional test (v0.46): python3 qrh_shoot.py <out dir>
# Serves the EFB package files + the preview harness, drives the QRH app with real mouse clicks and saves screenshots.
import http.server, json, os, re, shutil, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/qrhshots'
ROOT = '/tmp/claude-0/efbprev_root'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))
CAS = [m.group(1) for m in re.finditer(r'\{ k: "[^"]+", t: "([^"]+)"', open(os.path.join(TS, 'src/shared/CasTable.ts'), encoding='utf-8').read())]

def cas_js(msgs):
    w = [0] * 12
    for t in msgs:
        i = CAS.index(t); w[i // 30] |= 1 << (i % 30)
    return ';'.join(f"SimVar.SetSimVarValue('L:DO328_CAS_{k}','number',{v})" for k, v in enumerate(w)) + \
        ";SimVar.SetSimVarValue('L:DO328_CAS_SEQ','number',(SimVar.GetSimVarValue('L:DO328_CAS_SEQ')||0)+1)"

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
        pg.goto(f'http://127.0.0.1:{port}/preview/index.html?{q}'); pg.wait_for_function('window.__ready === true'); time.sleep(0.7)
        return pg
    shot = lambda pg, n: pg.screenshot(path=os.path.join(OUT, n + '.png'))
    side = lambda pg, t: pg.locator('.qside .qrow', has_text=t).first.click()
    # 1 - banner for a new caution on the home screen, tap opens the procedure
    pg = new()
    pg.evaluate(cas_js(['L PACK FAIL'])); time.sleep(0.8)
    check(pg.locator('.banner.on').count() == 1 and 'PACK FAIL' in pg.locator('.banner').inner_text(), 'new L PACK FAIL raises the QRH banner')
    shot(pg, '01_banner')
    pg.locator('.banner').click(); time.sleep(0.6)
    check(pg.locator('.appv.on .qh-t').inner_text().startswith('L or R PACK FAIL'), 'tapping the banner opens L or R PACK FAIL')
    check(pg.locator('.cas-chip.live').count() == 1, 'the live message chip is lit')
    shot(pg, '02_pack_fail')
    # the cursor waits at the first condition group; choose the main bleed branch, then the nested OVPRSS condition
    pg.locator('.qs-cond', has_text='MAIN ENGINE BLEED').click(); time.sleep(0.2)
    steps = pg.locator('.qs-step:not(.off)')
    check(pg.locator('.qs-step.cur').count() == 1 and 'ECS BLEED' in pg.locator('.qs-step.cur').inner_text(), 'cursor moves to step 1 of the chosen branch')
    check(pg.locator('.qs-cond.off', has_text='APU BLEED SUPPLY').count() == 1, 'the APU bleed alternative greys out')
    pg.locator('.qs-step.cur').click(); time.sleep(0.15); pg.locator('.qs-step.cur').click(); time.sleep(0.2)
    pg.locator('.qs-cond', has_text='OVPRSS or OVHT').click(); time.sleep(0.2)
    pg.locator('.qs-step.cur').click(); time.sleep(0.15); pg.locator('.qs-step.cur').click(); time.sleep(0.2)
    pg.locator('.qs-cond', has_text='CAUTION extinguished').first.click(); time.sleep(0.4)
    check(pg.locator('.qdone').count() == 1, 'procedure completes along main bleed -> OVPRSS -> extinguished')
    shot(pg, '03_pack_fail_done')
    pg.close()
    # 2 - normal checklist: tick through Taxi, complete -> next checklist button
    pg = new()
    pg.evaluate("window.__do328Efb.shell.openApp('qrh')"); time.sleep(0.5)
    side(pg, 'Cockpit Preparation')
    for k in range(12): pg.locator('.qs-step.cur').click(); time.sleep(0.05)
    time.sleep(0.3)
    check('12 of' in pg.locator('.qprog-t').inner_text(), 'ticking 12 cockpit preparation items: ' + pg.locator('.qprog-t').inner_text())
    shot(pg, '04_normal_cockpit_prep')
    side(pg, 'Taxi')
    while pg.locator('.qs-step.cur').count(): pg.locator('.qs-step.cur').click(); time.sleep(0.04)
    time.sleep(0.3)
    check(pg.locator('.qnext').count() >= 1 and 'Before Takeoff' in pg.locator('.qnext').first.inner_text(), 'completed Taxi offers "Next: Before Takeoff"')
    check(pg.locator('.qside .qrow.sel .qst-ok').count() == 1, 'sidebar shows the tick for the completed checklist')
    shot(pg, '05_normal_taxi_done')
    pg.close()
    # 3 - emergency: engine fire before V1, branch selection, cross reference link with back navigation
    pg = new()
    pg.evaluate("window.__do328Efb.shell.openApp('qrh')"); time.sleep(0.4)
    pg.locator('.qs-seg .seg-i', has_text='Emergency').click(); time.sleep(0.3)
    side(pg, 'ENGINE FAILURE before V1')
    for k in range(3): pg.locator('.qs-step.cur').click(); time.sleep(0.08)
    pg.locator('.qs-cond', has_text='In case of ENGINE FIRE').click(); time.sleep(0.3)
    for k in range(3): pg.locator('.qs-step.cur').click(); time.sleep(0.08)
    shot(pg, '06_emer_fire_v1')
    pg.locator('.qs-link').first.click(); time.sleep(0.4)
    check(pg.locator('.appv.on .qh-t').inner_text().startswith('GROUND EVACUATION'), 'link opens GROUND EVACUATION')
    check(pg.locator('.qdetail .nav-btn.back').count() == 1, 'back button to the fire procedure')
    shot(pg, '07_emer_link')
    pg.locator('.qdetail .nav-btn.back').click(); time.sleep(0.3)
    check('ENG FIRE' in pg.locator('.appv.on .qh-t').inner_text() and '6 of' in pg.locator('.qprog-t').inner_text(), 'back keeps the ticks: ' + pg.locator('.qprog-t').inner_text())
    pg.close()
    # 4 - several alerts at once (double DC GEN failure first), abnormal tab, dark mode
    pg = new('dark=1')
    pg.evaluate("window.__do328Efb.shell.openApp('qrh')"); time.sleep(0.3)
    pg.evaluate(cas_js(['LH ENG FIRE', 'L DC GEN FAIL', 'R DC GEN FAIL', 'HYD A PMP FAIL', 'L PACK FAIL'])); time.sleep(0.6)
    al = pg.locator('.qside .sect').first.inner_text()
    check('ACTIVE ALERTS' in al.upper() and al.upper().index('L – R DC GEN FAIL') < al.upper().index('L OR R DC GEN FAIL'), 'alerts list: double-failure procedure before the single one')
    pg.locator('.qs-seg .seg-i', has_text='Abnormal').click(); time.sleep(0.3)
    side(pg, 'HYD A PMP FAIL')
    shot(pg, '08_alerts_dark')
    pg.close()
    # 5 - DC bus equipment list, sidebar hidden (full width table)
    pg = new()
    pg.evaluate("window.__do328Efb.shell.openApp('qrh')"); time.sleep(0.3)
    pg.locator('.qs-seg .seg-i', has_text='Abnormal').click(); time.sleep(0.3)
    pg.locator('.qside .qrow', has_text='DC BUSSES').first.click(); time.sleep(0.3)
    pg.locator('.qdetail .nav-l .nav-btn').click(); time.sleep(0.4)
    check(pg.locator('.split.noside').count() == 1, 'sidebar toggle hides the sidebar')
    shot(pg, '09_bus_list_full')
    pg.close()
    # 6 - search with the keyboard
    pg = new()
    pg.evaluate("window.__do328Efb.shell.openApp('qrh')"); time.sleep(0.3)
    pg.locator('.sfield').click(); time.sleep(0.4)
    for ch in 'smoke':
        pg.locator('.kb-k', has_text=re.compile('^' + ch + '$', re.I)).first.click(); time.sleep(0.05)
    time.sleep(0.3)
    n = pg.locator('.qside .qrow').count()
    check(n >= 4, f'search "smoke" finds {n} procedures')
    shot(pg, '10_search')
    pg.locator('.qside .qrow', has_text='ELECTRICAL SMOKE').first.click(); time.sleep(0.4)
    check(pg.locator('.appv.on .qh-t').inner_text().startswith('ELECTRICAL SMOKE'), 'search result opens the procedure and closes search')
    shot(pg, '11_elec_smoke')
    pg.close()
    # 7 - settings page
    pg = new()
    pg.evaluate("window.__do328Efb.shell.openApp('settings')"); time.sleep(0.3)
    pg.locator('.side .row', has_text='QRH').first.click(); time.sleep(0.3)
    shot(pg, '12_settings_qrh')
    pg.close()
    b.close()
print('errors:', errs[:10])
print('ALL PASS' if not fails and not errs else f'{fails} FAILED, {len(errs)} errors')
