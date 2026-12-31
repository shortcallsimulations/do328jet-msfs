# DO328 EFB Performance app (v0.55) preview / functional test: python3 perf_shoot.py <out dir>
# The FMS runway service and the sim weather are mocked (perf_mock.js, ?perf=1); the SimBrief fixture OFP is EKCH 22R -> EDDH 23.
import http.server, json, os, shutil, socketserver, subprocess, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); TS = os.path.join(HERE, '../../ts'); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/perfshots'
ROOT = '/tmp/claude-0/efbprev_perf'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(os.path.join(TS, 'build/EFB/Efb.js'), E)
for f in ('index.html', 'ofp_fixture.json', 'perf_mock.js'): shutil.copy(os.path.join(HERE, f), os.path.join(ROOT, 'preview'))
ESB = '/opt/npm-tools/node_modules/esbuild/bin/esbuild'
subprocess.run([ESB, '--bundle', '--platform=node', os.path.join(HERE, 'perf_expect.ts'), '--outfile=' + os.path.join(ROOT, 'exp.js'), '--log-level=error'], check=True)
EXP = json.loads(subprocess.run(['node', os.path.join(ROOT, 'exp.js')], capture_output=True, text=True).stdout)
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
    pg.goto(f'http://127.0.0.1:{port}/preview/index.html?perf=1'); pg.wait_for_function('window.__ready === true'); time.sleep(0.5)
    pg.evaluate("fetch('/preview/ofp_fixture.json').then(r => r.json()).then(j => window.__do328Efb.state.setOfp(j))"); time.sleep(0.6)
    pg.evaluate("window.__do328Efb.shell.openApp('perf')"); time.sleep(2.8)
    tiles = lambda: pg.evaluate("Array.from(document.querySelectorAll('.pf-card')).filter(c => c.offsetParent).map(c => Array.from(c.querySelectorAll('.pf-tv')).map(t => t.textContent))")
    t = tiles(); print('     tiles', t, 'expected', EXP['to'])
    check(t and t[0] == [str(x) for x in EXP['to'][:4]], 'take-off: EKCH 22R from the OFP, sim weather, present weight - taxi: V1 / VR / V2 / VSEC = the model')
    txt = pg.evaluate("document.querySelector('.pf-card').innerText")
    check(('%.1f' % EXP['to'][4]) in txt and ('{:,}'.format(EXP['to'][5])) in txt, 'T/O N1 and the field length shown')
    pg.screenshot(path=os.path.join(OUT, 'perf_to.png'))
    pg.locator('.btn:visible', has_text='Send to EICAS').first.click(); time.sleep(0.3)
    sv = lambda k: pg.evaluate(f"window.SimVar.GetSimVarValue('{k}')")
    check([sv('L:DO328_REF_V1'), sv('L:DO328_REF_VR'), sv('L:DO328_REF_V2'), sv('L:DO328_REF_VSEC'), sv('L:DO328_REF_TO_FLAPS')] == EXP['to'][:4] + [12] and abs(sv('L:DO328_REF_N1T_TO') - EXP['to'][4]) < 0.05,
          'Send to EICAS: REF DATA T/O SPD + T/O PWR N1 written')
    # runway picker -> 30
    pg.locator('.row:visible', has_text='Runway').first.click(); time.sleep(0.4)
    pg.screenshot(path=os.path.join(OUT, 'perf_rwys.png'))
    pg.locator('.sheet .row-l').get_by_text('30', exact=True).click(); time.sleep(2.5)
    t = tiles(); rv = pg.locator('.row:visible', has_text='Runway').first.locator('.row-v').inner_text()
    txt = pg.evaluate("document.querySelector('.pf-card').innerText")
    check(t and t[0] == [str(x) for x in EXP['to30']] and rv.startswith('30 ') and 'Head 3 kt' in txt, f'runway 30 picked ({rv}): headwind 3 kt shown, speeds {t[0] if t else None}')
    # landing tab
    pg.locator('.seg-i:visible', has_text='Landing').first.click(); time.sleep(2.8)
    t = tiles(); print('     tiles', t, 'expected', EXP['ld'])
    check(t and t[0][:2] == [str(EXP['ld'][0]), str(EXP['ld'][1])] and t[0][2] == '%.1f' % EXP['ld'][2], 'landing: EDDH 23, METAR, planned LW: VREF / APP / GA N1 = the model')
    pg.screenshot(path=os.path.join(OUT, 'perf_ldg.png'))
    pg.locator('.btn:visible', has_text='Send to EICAS').first.click(); time.sleep(0.3)
    check([sv('L:DO328_REF_VFLO'), sv('L:DO328_REF_VAPP'), sv('L:DO328_REF_LDG_FLAPS')] == [EXP['ld'][0], EXP['ld'][1], 32], 'Send to EICAS: LANDG VFLO (VREF) / APP / flaps written')
    # flaps 20
    pg.locator('.seg-i:visible', has_text='20').first.click(); time.sleep(0.5)
    t2 = tiles(); check(t2 and int(t2[0][0]) == int(t[0][0]) + 10, f'flaps 20: VREF {t2[0][0] if t2 else None} (= VREF 32 + 10, QRH)')
    pg.evaluate("window.__do328Efb.shell.setAppearance && window.__do328Efb.shell.setAppearance('dark')"); time.sleep(0.6)
    pg.screenshot(path=os.path.join(OUT, 'perf_ldg_dark.png'))
    check(not errs, 'no console errors ' + str(errs[:3]))
    b.close()
print(fails and f'{fails} FAILED' or 'ALL PASS')
