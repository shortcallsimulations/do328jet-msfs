# PFD preview screenshots (v0.47 failure flags): python3 pfd_shoot.py <out dir>
import http.server, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/pfdshots'; os.makedirs(OUT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
SC = [('normal', ''), ('adc1', 'lv=DO328_ADC_VALID_1=0'), ('ahrs1_init', 'lv=DO328_AHRS_VALID_1=0'), ('ahrs1_rev', 'lv=DO328_AHRS_VALID_1=0,DO328_REV_ATTHDG=1'),
      ('ahrs1_arc', 'lv=DO328_AHRS_VALID_1=0,DO328_PFD_FMT_1=1'), ('pfd2_adc1', 'side=2&lv=DO328_ADC_VALID_1=0')]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for n, q in SC:
        pg = b.new_page(viewport={'width': 768, 'height': 876}); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(f'http://127.0.0.1:{port}/index.html?{q}'); time.sleep(1.0); pg.screenshot(path=os.path.join(OUT, n + '.png')); pg.close()
    b.close()
print('errors:', errs[:5])
