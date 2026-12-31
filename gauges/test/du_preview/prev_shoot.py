# v0.72 preview ('ghost needles') screenshots: python3 prev_shoot.py <out dir>
import http.server, os, socketserver, sys, threading, time, urllib.parse
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/prevshots'; os.makedirs(OUT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
FMS = 'DO328_NAVSRC_1=1,DO328_FMS_VALID=1,DO328_FMS_DTK=95,DO328_FMS_XTK=0.1,DO328_FMS_FSD=1,DO328_FMS_TO_DIST=8.3,DO328_FMS_VDEV_ON=1,DO328_FMS_VDEV=-120'
ILS = {'NAV OBS:1': 72, 'NAV HAS NAV:1': 1, 'NAV HAS LOCALIZER:1': 1, 'NAV HAS GLIDE SLOPE:1': 1, 'NAV CDI:1': 60, 'NAV GSI:1': -40, 'NAV HAS DME:1': 1, 'NAV DME:1': 12.4, 'NAV IDENT:1': 'IDAB', 'GROUND VELOCITY': 200}
def sv(d): return urllib.parse.quote('|'.join(f'{k}~{v}' for k, v in d.items()), safe='')
SC = [('pfd_fms_noprev', 'index.html', f'lv={FMS}&sv={sv(ILS)}', None),
      ('pfd_prev_rose', 'index.html', f'lv={FMS},DO328_NAV_PREV_1=1&sv={sv(ILS)}', None),
      ('pfd_prev_crs', 'index.html', f'lv={FMS},DO328_NAV_PREV_1=1&sv={sv(ILS)}', "V['NAV OBS:1'] = 75"),
      ('pfd_prev_arc', 'index.html', f'lv={FMS},DO328_NAV_PREV_1=1,DO328_PFD_FMT_1=1&sv={sv(ILS)}', None),
      ('pfd_prev_nostation', 'index.html', f'lv={FMS},DO328_NAV_PREV_1=1&sv={sv({"NAV OBS:1": 72})}', None),
      ('map_prev', 'map.html', f'plan=desc&lv=DO328_NAV_PREV_1=1&sv={sv(ILS)}', None),
      ('map_prev_crs', 'map.html', f'plan=desc&lv=DO328_NAV_PREV_1=1&sv={sv(ILS)}', "V['NAV OBS:1'] = 75")]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for n, page, q, js in SC:
        pg = b.new_page(viewport={'width': 768, 'height': 876}); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/{page}?{q}'); time.sleep(0.8)
        if js: pg.evaluate(js); time.sleep(0.6)
        pg.screenshot(path=os.path.join(OUT, n + '.png')); pg.close()
    b.close()
print('errors:', errs[:5])
