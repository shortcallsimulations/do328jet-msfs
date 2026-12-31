# PFD readout odometer filmstrip: python3 roll_shoot.py <out png>
import http.server, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = sys.argv[1]
class Q(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), Q); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
SPD = [198.5, 199.0, 199.3, 199.5, 199.7, 199.9, 200.0, 200.4]
ALT = [24660, 24690, 24950, 24970, 24990, 25000, 9985, 10010]
tiles = []; errs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 768, 'height': 876}); pg.on('pageerror', lambda e: errs.append(str(e)))
    for v, a in zip(SPD, ALT):
        pg.goto(f'http://127.0.0.1:{port}/index.html?ias={v}&alt={a}'); time.sleep(0.5)
        s = pg.screenshot(clip={'x': 60, 'y': 235, 'width': 120, 'height': 95}); f1 = f'/tmp/_r1.png'; open(f1, 'wb').write(s)
        s2 = pg.screenshot(clip={'x': 610, 'y': 235, 'width': 110, 'height': 95}); f2 = f'/tmp/_r2.png'; open(f2, 'wb').write(s2)
        tiles.append((v, a, Image.open(f1).copy(), Image.open(f2).copy()))
    b.close()
k = 2; tw = 120 * k; th = 95 * k
im = Image.new('RGB', (len(tiles) * (tw + 8), 2 * (th + 22)), (40, 40, 40)); d = ImageDraw.Draw(im)
for i, (v, a, s, al) in enumerate(tiles):
    x = i * (tw + 8); im.paste(s.resize((tw, th)), (x, 18)); d.text((x + 4, 3), f'IAS {v}', fill=(255, 255, 0))
    im.paste(al.resize((110 * k, th)), (x, th + 40)); d.text((x + 4, th + 25), f'ALT {a}', fill=(255, 255, 0))
im.save(OUT); print('errors:', errs[:3])
