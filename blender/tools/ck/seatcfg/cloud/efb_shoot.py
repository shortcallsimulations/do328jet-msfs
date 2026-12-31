# seatcfg: EFB W&B + Settings screenshots / functional test of the cabin layout switch with a given Efb.js (preview harness, Chromium)
#   python3 efb_shoot.py <Efb.js> <out dir>
import http.server, os, shutil, socketserver, sys, threading, time, json
from playwright.sync_api import sync_playwright
H = '/home/claude/do328/sys/test/efb_preview'; TS = '/home/claude/do328/sys/ts'; JS, OUT = sys.argv[1], sys.argv[2]
ROOT = '/tmp/claude-0/efbprev_seat'; E = os.path.join(ROOT, 'Pages/VCockpit/Instruments/DO328/EFB')
shutil.rmtree(ROOT, ignore_errors=True); os.makedirs(os.path.join(E, 'fonts')); os.makedirs(os.path.join(ROOT, 'preview')); os.makedirs(OUT, exist_ok=True)
for f in ('Efb.css', 'wall.jpg'): shutil.copy(os.path.join(TS, 'src/html', f), E)
for f in os.listdir(os.path.join(TS, 'src/html/fonts')): shutil.copy(os.path.join(TS, 'src/html/fonts', f), os.path.join(E, 'fonts'))
shutil.copy(JS, os.path.join(E, 'Efb.js'))
for f in ('index.html', 'ofp_fixture.json'): shutil.copy(os.path.join(H, f), os.path.join(ROOT, 'preview'))
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
R = {}; errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 744, 'height': 1133})
    pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.goto(f'http://127.0.0.1:{port}/preview/index.html'); pg.wait_for_function('window.__ready === true'); time.sleep(0.8)
    ev = lambda js: pg.evaluate(js)
    ev("window.__do328Efb.shell.openApp('wb')"); time.sleep(1.2)
    tap = lambda txt: ev("(() => { const e = Array.from(document.querySelectorAll('.seg-i, .btn')).filter(x => x.offsetParent && x.textContent.trim() === %s)[0];"
                         " if (!e) return false; for (const t of ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click']) e.dispatchEvent(new MouseEvent(t, {bubbles: true})); return true; })()" % json.dumps(txt))
    seats = lambda: ev("Array.from(document.querySelectorAll('.cabin .seat:not(.crew)')).map(e => [e.textContent, e.style.left, e.style.top, e.classList.contains('on')])")
    lv = lambda: ev("SimVar.GetSimVarValue('L:DO328_CABIN_LAYOUT')")
    tap('Full'); time.sleep(0.5)
    R['31'] = dict(n=len(seats()), on=sum(1 for s in seats() if s[3]), lv=lv(), pax=ev("document.querySelector('.row-v') && Array.from(document.querySelectorAll('.row')).filter(r => r.innerText.startsWith('Passengers'))[0].innerText"))
    pg.screenshot(path=os.path.join(OUT, 'wb_31.png'))
    for lay in ('30', '32'):
        R['tap' + lay] = tap(lay); time.sleep(0.8)
        ss = seats(); R[lay] = dict(n=len(ss), on=sum(1 for s in ss if s[3]), lv=lv(), store=ev("GetStoredData('DO328_EFB_CABIN_LAYOUT')"),
                                     lh=[s[:3] for s in ss if s[2] in ('118px', '88px')],
                                     pax=ev("Array.from(document.querySelectorAll('.row')).filter(r => r.innerText.startsWith('Passengers'))[0].innerText"))
        tap('Full'); time.sleep(0.5); R[lay]['full_on'] = sum(1 for s in seats() if s[3])
        pg.screenshot(path=os.path.join(OUT, 'wb_%s.png' % lay))
    # layout changed from outside (other iPad / systems): the W&B follows after the 5 s start guard
    ev("SimVar.SetSimVarValue('L:DO328_CABIN_LAYOUT', 'number', 0)"); time.sleep(6.5)
    R['ext31'] = dict(n=len(seats()), on=sum(1 for s in seats() if s[3]))
    ev("window.__do328Efb.shell.openApp('settings')"); time.sleep(1.0)
    ev("(() => { const r = Array.from(document.querySelectorAll('.row')).filter(x => x.offsetParent && x.innerText.trim().startsWith('Aircraft'))[0]; if (r) for (const t of ['pointerdown','mousedown','pointerup','mouseup','click']) r.dispatchEvent(new MouseEvent(t, {bubbles: true})); })()"); time.sleep(0.8)
    ev("(() => { const s = Array.from(document.querySelectorAll('.list-h, .sec-h, .section-h, div')).filter(e => e.offsetParent && e.textContent.trim() === 'Cabin layout')[0]; if (s) s.scrollIntoView(); })()"); time.sleep(0.4)
    pg.screenshot(path=os.path.join(OUT, 'settings_aircraft.png'))
    R['settings_has_layout'] = ev("document.body.innerText.indexOf('Cabin layout') >= 0")
    b.close()
R['errors'] = errs[:10]
print(json.dumps(R, indent=1))
