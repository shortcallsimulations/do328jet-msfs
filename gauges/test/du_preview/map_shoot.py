# MFD profile preview screenshots: python3 map_shoot.py <out dir> <tag>  (crops the lower band)
import http.server, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]; TAG = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
SC = [('close', 'plan=close&alt=17000&sel=13000&to=16.6&rng=1'), ('route', 'plan=route&alt=21100&to=11.1'), ('climb', 'plan=climb'), ('climb_r100', 'plan=climb&rng=4'), ('desc', 'plan=desc&alt=17000&sel=7000&to=3')]
errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for n, q in SC:
        pg = b.new_page(viewport={'width': 768, 'height': 876}); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(f'http://127.0.0.1:{port}/map.html?{q}'); time.sleep(1.0)
        pg.screenshot(path=os.path.join(OUT, f'{TAG}_{n}.png'), clip={'x': 140, 'y': 555, 'width': 470, 'height': 230}); pg.close()
    b.close()
print('errors:', errs[:5])
